"""Offline tests for the editorial policy and zero-shot cache layer."""
import datetime
import sys
import unittest

import editorial_ai as ai


class EditorialPolicyTests(unittest.TestCase):
    def test_policy_and_sources(self):
        policy = ai.load_policy()
        sources = ai.load_sources()
        self.assertGreaterEqual(len(sources), 58)
        self.assertGreater(policy["selection"]["breaking"]["min_score"], 50)
        self.assertIn("llm", policy)
        self.assertIn("cisa", sources)
        self.assertEqual(sources["cisa"]["kind"], "authority")

    def test_json_extraction_and_cache_key(self):
        self.assertEqual(ai._extract_json('```json\n{"results": [1]}\n```'), {"results": [1]})
        item = {"id": "x", "title": "T", "source": "cisa", "url": "https://example.org", "why": "w"}
        self.assertEqual(ai.item_cache_key(item, "m", "v"), ai.item_cache_key(item, "m", "v"))
        self.assertNotEqual(ai.item_cache_key(item, "m", "v"), ai.item_cache_key({**item, "title": "T2"}, "m", "v"))

    def test_deterministic_selection_breaking_and_rescue(self):
        policy = ai.load_policy()
        sources = ai.load_sources()
        model = policy["llm"]["model"]
        pv = policy["prompt_version"]
        now = datetime.datetime(2026, 12, 21, 12, 0, tzinfo=datetime.timezone.utc)
        critical = {
            "id": "crit", "title": "Critical Cisco RCE actively exploited", "why": "Attackers exploit CVE-2026-9999 in the wild.",
            "why_en": "Attackers exploit CVE-2026-9999 in the wild.", "source": "cisa", "url": "https://example.org/crit",
            "date": "2026-12-21", "added": int(now.timestamp()) - 3600, "cat": "vulnerabilita", "cats": ["vulnerabilita"],
            "genre": "advisory", "cve": ["CVE-2026-9999"], "severity": "critical", "cvss": 9.8,
            "pocs": [{"url": "https://github.com/acme/poc"}],
            "poc": {"available": True, "count": 1}, "fixes": [{"kind": "patch", "url": "https://example.org/patch"}],
            "refs": [], "scartata": False,
        }
        noise = {
            "id": "noise", "title": "Webinar: save on endpoint hygiene", "why": "Sponsored product showcase.",
            "why_en": "Sponsored product showcase.", "source": "darkreading", "url": "https://example.org/noise",
            "date": "2026-12-20", "added": int(now.timestamp()) - 7200, "cat": "altro", "cats": ["altro"],
            "genre": "media", "fixes": [], "pocs": [], "refs": [], "scartata": False,
        }
        rescued = {
            "id": "rescued", "title": "New mitigation for CVE-2026-8888", "why": "Official advisory with patch.",
            "why_en": "Official advisory with patch.", "source": "helpnet", "url": "https://example.org/rescued",
            "date": "2026-12-21", "added": int(now.timestamp()) - 1800, "cat": "vulnerabilita", "cats": ["vulnerabilita"],
            "genre": "media", "cve": ["CVE-2026-8888"], "severity": "high", "cvss": 8.0,
            "pocs": [], "poc": {"available": False}, "fixes": [{"kind": "advisory", "url": "https://example.org/adv"}],
            "refs": [], "scartata": True,
        }
        items = [critical, noise, rescued]
        cache_entries = {}
        for item, result in [
            (critical, {"editorial_use": "actionable", "content_type": "vulnerability", "relevance": 95, "quality": 90,
                        "low_signal": False, "topics": ["vulnerabilita"], "entities": ["Cisco"],
                        "story_subject": "cisco rce", "breaking_candidate": True, "reason": "Actively exploited critical RCE", "model": "test"}),
            (noise, {"editorial_use": "promotional", "content_type": "promotional", "relevance": 10, "quality": 15,
                     "low_signal": True, "topics": ["altro"], "entities": [], "story_subject": "", "breaking_candidate": False,
                     "reason": "Sponsored webinar", "model": "test"}),
            (rescued, {"editorial_use": "actionable", "content_type": "advisory", "relevance": 82, "quality": 80,
                       "low_signal": False, "topics": ["vulnerabilita"], "entities": [], "story_subject": "cve-2026-8888",
                       "breaking_candidate": False, "reason": "Official advisory", "model": "test"}),
        ]:
            cache_entries[ai.item_cache_key(item, model, pv)] = result
        stats = ai.evaluate_editorial_policy({"items": items}, policy, sources, {"entries": cache_entries}, now=now)
        self.assertFalse(critical["scartata"])
        self.assertTrue(critical["breaking"])
        self.assertTrue(critical["hot"])
        self.assertGreater(critical["editorial"]["score"], 80)
        self.assertTrue(any(e["kind"] == "cve" for e in critical["editorial"]["evidence"]))
        self.assertTrue(critical["editorial"]["decision"]["breaking"])
        self.assertTrue(noise["scartata"])
        self.assertFalse(noise.get("breaking", False))
        self.assertFalse(rescued["scartata"])
        self.assertGreaterEqual(rescued["editorial"]["score"], 40)
        self.assertEqual(stats["breaking"], 1)


if __name__ == "__main__":
    unittest.main()
