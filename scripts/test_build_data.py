"""Verifiche offline del formato usato dall'interfaccia e dal workflow."""
import datetime
import json
import tempfile
import unittest
from unittest.mock import patch

import build_data as build


class SourceTests(unittest.TestCase):
    def test_offensive_sources_registered(self):
        for source in ("exploitdb", "fulldisclosure", "osssec", "watchtowr",
                       "projectdiscovery", "offsec", "hackthebox", "metasploit",
                       "intruder", "snyk", "wiz", "crowdstrike", "tenable", "qualys",
                       "checkpoint", "jfrog", "sonatype", "sysdig", "citizenlab",
                       "amnesty", "metasploit_blog"):
            self.assertIn(source, build.FEEDS)
            self.assertTrue(build.FEEDS[source][0].startswith("https://"))
            self.assertIn(source, build.BADGE)

    def test_overlapping_categories(self):
        it = {"title": "WordPress plugin exploit gives remote code execution with public PoC",
              "desc": "A web app vulnerability in a WordPress plugin, exploited by red team operators against internet-facing servers.",
              "source": "snyk", "url": "https://example.org/advisory"}
        cats = build.classify_categories(it, build.classify(it))
        self.assertEqual(cats[0], build.classify(it))
        self.assertIn("webapp", cats)
        self.assertIn("redteam", cats)
        self.assertLessEqual(len(cats), 5)
        self.assertIn("webapp", [c[0] for c in build.CATS])
        self.assertIn("redteam", [c[0] for c in build.CATS])


class LinkTests(unittest.TestCase):
    def test_http_policy(self):
        for code in (200, 206, 301, 308, 401, 403, 405, 429):
            self.assertTrue(build.valid_status(code))
        for code in (0, 400, 404, 410, 500, 503):
            self.assertFalse(build.valid_status(code))
        for url in ("file:///tmp/test", "https://", "http://127.0.0.1/", "http://[::1]/"):
            self.assertFalse(build.public_url(url))

    def test_reference_kinds(self):
        base = "https://example.org/"
        for path, tags, name, kind in [
            ("fix", ["patch"], "", "patch"),
            ("changes/commit/abc", [], "", "patch"),
            ("releases/tag/v1", [], "", "patch"),
            ("fix", ["patch"], "Emergency patch", "hotfix"),
            ("updates/hotfix-2", [], "", "hotfix"),
            ("information", ["vendor-advisory"], "", "advisory"),
            ("update-guide/1", [], "", "advisory"),
            ("support/article/1", [], "", "advisory"),
            ("security-advisory", [], "", "advisory"),
        ]:
            with self.subTest(path=path):
                ref = build.classify_fix({"url": base + path, "tags": tags, "name": name})
                self.assertEqual(ref, {"label": kind.capitalize(), "url": base + path, "kind": kind})
        self.assertIsNone(build.classify_fix({"url": base + "news"}))
        self.assertIsNone(build.classify_fix({"url": build.NVD + "CVE-2000-0001", "tags": ["patch"]}))

    def test_product_is_unambiguous(self):
        apps = [{"vendor": "Acme", "product": "Editor"}]
        self.assertEqual(build.affected_product({"affected": apps}), "Editor")
        apps.append({"vendor": "Acme", "product": "Viewer"})
        self.assertEqual(build.affected_product({"affected": apps}), "Acme")
        apps.append({"vendor": "Other", "product": "Viewer"})
        self.assertIsNone(build.affected_product({"affected": apps}))
        self.assertIsNone(build.affected_product({"affected": [{"product": "n/a"}]}))

    def test_missing_score_and_duplicate_links(self):
        cve = "CVE-2000-0001"
        source = "https://example.org/article"
        fix = "https://example.org/hotfix"
        dead = "https://example.org/patch"
        refs = [{"url": url, "tags": ["vendor-advisory"]} for url in
                (source.replace("https:", "http:"), fix, dead, build.NVD + cve)]
        items = [{"url": source, "cve": [cve], "refs": refs}]
        with patch.object(build, "fetch", return_value='{"containers":{"cna":{"references":[{"url":"https://example.org/hotfix"}]}}}'):
            cves = build.enrich_severity(items)
        self.assertIsNone(cves[cve]["score"])
        items[0]["fixes"].extend(filter(None, map(build.classify_fix, refs)))
        with patch.object(build, "check_links", side_effect=lambda urls: urls - {dead}):
            build.verify_items(items, cves, True)
        self.assertEqual(items[0]["refs"], [])
        self.assertEqual(items[0]["fixes"], [{"label": "Hotfix", "kind": "hotfix", "url": fix}])

    def test_multi_product_fixes(self):
        codes = ["CVE-2000-0001", "CVE-2000-0002"]
        items = [{"url": "https://example.org/news", "cve": codes, "refs": []}]
        entries = {code: {"score": None, "severity": "unknown", "product": product,
                          "fixes": [{"kind": "patch", "label": "Patch", "url": "https://example.org/"+product}]}
                   for code, product in zip(codes, ["One", "Two"])}
        with patch.object(build, "fetch_cve_severity", return_value=entries):
            cves = build.enrich_severity(items)
        with patch.object(build, "check_links", side_effect=lambda urls: urls):
            build.verify_items(items, cves, True)
        self.assertEqual([f["product"] for f in items[0]["fixes"]], ["One", "Two"])

    def test_multi_cve_poc_attribution(self):
        codes = ["CVE-2000-0001", "CVE-2000-0002"]
        items = [{"url": "https://example.org/news", "cve": codes, "refs": [], "fixes": [],
                  "source": "helpnet"}]
        cves = {code: {"url": build.NVD + code} for code in codes}
        repos = {
            codes[0]: [{"url": "https://github.com/acme/one", "name": "acme/one", "stars": 1}],
            codes[1]: [{"url": "https://github.com/acme/two", "name": "acme/two", "stars": 5}],
        }
        with patch.object(build, "fetch_poc_map", return_value=repos), \
             patch.object(build, "fetch_extra_poc_map", return_value={}), \
             patch.object(build, "check_links", side_effect=lambda urls: urls), \
             patch.object(build, "load_poc_archive", return_value={}):
            build.verify_items(items, cves, False)
        self.assertEqual([(p["repo"], p["cve"]) for p in items[0]["pocs"]],
                         [("acme/two", codes[1]), ("acme/one", codes[0])])
        self.assertEqual(items[0]["poc"]["count"], 2)

    def test_extra_poc_sources_and_origin_labels(self):
        cve = "CVE-2000-0001"
        items = [{"url": "https://example.org/news", "cve": [cve], "refs": [], "fixes": [], "source": "helpnet"}]
        cves = {cve: {"url": build.NVD + cve}}
        github_repo = {"url": "https://github.com/acme/poc", "name": "acme/poc", "stars": 9,
                       "origin": "PoC-in-GitHub"}
        extra = {cve: [
            {"url": "https://gitlab.com/acme/poc", "name": "acme/poc", "stars": 4, "origin": "GitLab"},
            {"url": "https://www.exploit-db.com/exploits/12345", "name": "EDB-12345", "stars": 0, "origin": "Exploit-DB"},
            {"url": "https://example.org/nvd-exploit", "name": "example.org/nvd-exploit", "stars": 0, "origin": "NVD"},
            {"url": "https://github.com/acme/poc", "name": "acme/poc", "stars": 9, "origin": "NVD"},
        ]}
        with patch.object(build, "fetch_poc_map", return_value={cve: [github_repo]}), \
             patch.object(build, "fetch_extra_poc_map", return_value=extra), \
             patch.object(build, "check_links", side_effect=lambda urls: urls), \
             patch.object(build, "load_poc_archive", return_value={}):
            build.verify_items(items, cves, False)
        pocs = items[0]["pocs"]
        self.assertEqual(len(pocs), 4)
        by_url = {p["url"]: p for p in pocs}
        self.assertEqual(by_url["https://github.com/acme/poc"]["origin"], "PoC-in-GitHub")
        self.assertEqual(by_url["https://gitlab.com/acme/poc"]["origin"], "GitLab")
        self.assertEqual(by_url["https://www.exploit-db.com/exploits/12345"]["origin"], "Exploit-DB")
        self.assertEqual(by_url["https://example.org/nvd-exploit"]["origin"], "NVD")
        self.assertEqual(items[0]["poc"]["count"], 4)
        self.assertIn("origin", items[0]["poc"])

    def test_extra_source_cache_and_origins(self):
        cve = "CVE-2099-0001"
        sources = {
            "nvd": [{"url": "https://example.org/nvd-poc", "name": "example.org/nvd-poc", "stars": 0}],
            "exploitdb": [{"url": "https://www.exploit-db.com/exploits/99999", "name": "EDB-99999", "stars": 0}],
            "gitlab": [{"url": "https://gitlab.com/acme/poc", "name": "acme/poc", "stars": 2}],
            "github_search": [{"url": "https://github.com/acme/search-poc", "name": "acme/search-poc", "stars": 5}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = tmp + "/exploit_sources.json"
            with patch.object(build, "EXTRA_SOURCES_FILE", path), \
                 patch.object(build, "fetch_nvd_exploits", return_value=sources["nvd"]) as nvd, \
                 patch.object(build, "fetch_exploitdb", return_value=sources["exploitdb"]) as edb, \
                 patch.object(build, "fetch_gitlab_projects", return_value=sources["gitlab"]) as gl, \
                 patch.object(build, "fetch_github_search", return_value=sources["github_search"]) as gh, \
                 patch.object(build, "_github_token", return_value="token"):
                result = build.fetch_extra_poc_map([cve])
                self.assertEqual({row["origin"] for row in result[cve]},
                                 {"NVD", "Exploit-DB", "GitLab", "GitHub Search"})
                self.assertEqual(len(json.load(open(path))["cves"][cve].keys()), 4)
                # A fresh cache means no second network call.
                again = build.fetch_extra_poc_map([cve])
                self.assertEqual(len(again[cve]), 4)
                self.assertEqual(nvd.call_count, 1)
                self.assertEqual(edb.call_count, 1)
                self.assertEqual(gl.call_count, 1)
                self.assertEqual(gh.call_count, 1)

    def test_unavailable_link(self):
        cve = "CVE-2000-0001"
        url = "https://example.org/news"
        items = [{"url": url, "cve": [cve], "refs": [], "fixes": []}]
        cves = {cve: {"url": build.NVD + cve}}
        with patch.object(build, "fetch_poc_map", return_value={cve: [{"url": url + "/gone"}]}), \
             patch.object(build, "fetch_extra_poc_map", return_value={}), \
             patch.object(build, "check_links", return_value={url}):
            build.verify_items(items, cves, False)
        self.assertNotIn("url", cves[cve])
        self.assertEqual(items[0]["poc"], {"available": False})
        self.assertTrue(items[0]["sourceLinkVerified"])


class ExtraSourceArchiveTests(unittest.TestCase):
    def test_extra_source_urls(self):
        import archive_pocs as archive
        self.assertEqual(archive.gitlab_path("https://gitlab.com/acme/team/poc"), "acme/team/poc")
        self.assertEqual(archive.exploitdb_id("https://www.exploit-db.com/exploits/50590"), "50590")
        self.assertIsNone(archive.exploitdb_id("https://www.exploit-db.com/exploits/not-a-number"))
        self.assertTrue(archive.default_local_rel("https://gitlab.com/acme/poc").startswith("archive/pocs/gitlab/"))
        self.assertEqual(archive.default_local_rel("https://www.exploit-db.com/exploits/50590"),
                         "archive/pocs/exploitdb/EDB-50590.md")
        self.assertTrue(archive.default_local_rel("https://example.org/exploit/1").startswith("archive/pocs/refs/"))
        self.assertTrue(archive.poc_url_valid("https://www.exploit-db.com/exploits/50590"))
        self.assertFalse(archive.poc_url_valid("http://example.org/poc"))
        self.assertFalse(archive.poc_url_valid("https://user:pass@example.org/poc"))

class StoryTests(unittest.TestCase):
    def test_auto_story_clustering(self):
        items = [
            {"id": "a", "source": "thn", "added": 3, "date": "2026-12-21", "cve": ["CVE-2026-1111"],
             "editorial": {"story_subject": "example breach"}, "scartata": False},
            {"id": "b", "source": "helpnet", "added": 2, "date": "2026-12-20", "cve": ["CVE-2026-1111"],
             "editorial": {"story_subject": "example breach"}, "scartata": False},
            {"id": "c", "source": "wired", "added": 1, "date": "2026-12-20", "cve": ["CVE-2026-2222"],
             "editorial": {"story_subject": "other issue"}, "scartata": False},
            {"id": "d", "source": "wired", "added": 0, "date": "2026-12-20", "cve": ["CVE-2026-2222"],
             "editorial": {"story_subject": "other issue"}, "scartata": False},
        ]
        stories = build.auto_cluster_stories(items, {})
        self.assertEqual(len(stories), 2)
        self.assertEqual({tuple(s["items"]) for s in stories}, {("a", "b"), ("c", "d")})
        self.assertTrue(all(it.get("story") for it in items))

class EditorialCoverageTests(unittest.TestCase):
    def test_kev_batch_and_editorial_archive(self):
        today = build.NOW.date()
        due = (today + datetime.timedelta(days=7)).isoformat()
        codes = [f"CVE-2000-{i:04d}" for i in range(1, 13)]
        def advisory(cve, age=0):
            return {"cveID": cve, "dateAdded": (today - datetime.timedelta(days=age)).isoformat(),
                    "vendorProject": "Fictional Vendor", "product": "Example", "dueDate": due}
        records = [advisory(cve) for cve in codes] + [advisory(codes[0]), advisory("CVE-2000-9999", 31)]
        expected_hn_url = "https://news.ycombinator.com/item?id=100000"
        def article(title, url):
            return {"source": "hackernews", "title": title, "url": url,
                    "dt": build.NOW - datetime.timedelta(minutes=1), "desc": "Software release discussion"}
        articles = [
            article("Tell HN: A synthetic role-playing discussion", expected_hn_url),
            article("Tell HN: A “synthetic” discussion", expected_hn_url + "&utm_source=rss"),
            article("Tell HN: Security update for an editor", "https://news.ycombinator.com/item?id=200000"),
        ]
        archive = [
            {"source": "hackernews", "id": entry_id, "url": url,
             "title": "Tell HN: Previous article", "date": today.isoformat(),
             "added": int(build.NOW.timestamp()), "cat": "altro", "genre": "media",
             "hot": True, "breaking": True, "scartata": False, "story": None, "refs": []}
            for entry_id, url in [("archived-duplicate", expected_hn_url),
                                  ("archived-only", "https://news.ycombinator.com/item?id=300000")]
        ]
        raw = json.dumps({"vulnerabilities": records}).encode()
        with patch.object(build, "load_feeds", return_value={"hackernews": b"rss"}), \
             patch.object(build, "parse_feed", return_value=articles), \
             patch.object(build, "fetch", side_effect=[OSError("blocked"), raw]) as get, \
             patch.object(build, "read_snapshot", return_value={"items": archive}), \
             patch.object(build, "fetch_cve_severity", return_value={}), \
             patch.object(build, "check_links", side_effect=lambda urls: urls), \
             patch.object(build, "fetch_poc_map", return_value={}) as poc_lookup, \
             patch.object(build, "fetch_extra_poc_map", return_value={}):
            data = build.build()
        self.assertEqual([call.args[0] for call in get.call_args_list], [build.KEV_URL, build.KEV_MIRROR_URL])
        kev = [it for it in data["items"] if it["source"] == "kev"]
        self.assertEqual(len(kev), len(codes))
        self.assertEqual({it["cve"][0] for it in kev}, set(codes))
        self.assertEqual(set(data["cves"]), set(codes))
        self.assertTrue(all(not it["scartata"] and not it.get("pocs") for it in kev))
        poc_lookup.assert_called_once()
        hn = {build.hn_item_id(it): it for it in data["items"] if it["source"] == "hackernews"}
        self.assertEqual(sum(it["source"] == "hackernews" for it in data["items"]), 3)
        self.assertTrue(hn["100000"]["scartata"])
        self.assertFalse(hn["200000"]["scartata"])
        self.assertTrue(hn["300000"]["scartata"])
        self.assertNotIn("breaking", hn["300000"])


if __name__ == "__main__":
    unittest.main()
