"""Offline tests for the editorial policy and zero-shot cache layer."""
import datetime
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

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


@mock.patch.dict(os.environ, {}, clear=True)
class EditorialModelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.policy = ai.load_policy()
        self.version = self.policy["prompt_version"]
        self.path = os.path.join(self.root, self.policy["llm"]["cache_file"])
        self.now = datetime.datetime.now(datetime.timezone.utc)
        self.item = {"id": "a", "source": "paper", "title": "Library opens", "why": "City news",
                     "added": self.now.timestamp(), "date": self.now.date().isoformat()}
        for name in ("_openrouter_request", "time.sleep"):
            patch = mock.patch("editorial_ai." + name)
            obj = patch.start()
            self.addCleanup(patch.stop)
            if name == "_openrouter_request":
                self.request = obj

    def seed(self, days=1):
        key = ai.item_cache_key(self.item, ai.PREVIOUS_MODEL, self.version)
        entry = {"cache_key": key, "model": ai.PREVIOUS_MODEL, "prompt_version": self.version,
                 "classified_at": (self.now - datetime.timedelta(days=days)).isoformat(),
                 "relevance": 75, "quality": 70, "content_type": "industry",
                 "low_signal": False, "editorial_use": "context"}
        ai.save_cache(self.path, {"entries": {key: entry}})
        return key, entry

    @staticmethod
    def reply(*ids):
        results = [{"id": uid, "editorial_use": "context", "relevance": 73,
                    "quality": 68, "content_type": "industry"} for uid in ids]
        return {"choices": [{"message": {"content": json.dumps({"results": results})}}]}

    def refresh(self, *items):
        return ai.refresh_llm_cache(items, self.policy, {}, root=self.root, api_key="offline")

    def test_primary_config_and_unchanged_cache(self):
        model = "deepseek/deepseek-v4.1-flash-1214"
        self.assertEqual(self.policy["llm"]["model"], model)
        self.assertEqual(ai.DEFAULT_MODEL, model)
        self.assertEqual(self.policy["llm"]["fallback_model"], "openai/gpt-4.1-nano")
        workflow = (Path(ai.ROOT) / ".github/workflows/update-data.yml").read_text()
        self.assertIn("EDITORIAL_LLM_MODEL: " + model, workflow)
        key, entry = self.seed()
        self.refresh(self.item)
        self.request.assert_not_called()
        new = dict(self.item, id="b", title="Library expands")
        self.request.return_value = self.reply("b")
        cache = self.refresh(self.item, new)
        self.request.assert_called_once()
        payload = self.request.call_args.args[0]
        self.assertEqual(payload["model"], model)
        self.assertEqual(payload["reasoning"], {"effort": "none"})
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertTrue(payload["provider"]["require_parameters"])
        self.assertEqual(cache["entries"][key], entry)
        self.assertEqual(ai.load_cache(self.path), cache)
        ai.evaluate_editorial_policy({"items": [self.item, new]}, self.policy, {}, cache, now=self.now)
        self.assertEqual(self.item["editorial"]["model"], ai.PREVIOUS_MODEL)
        self.assertEqual(self.item["editorial"]["cache_key"], key)
        self.assertEqual(new["editorial"]["model"], model)

    def test_preserve_deferred_or_failed_renewal(self):
        key, entry = self.seed(46)
        self.policy["llm"]["max_items_per_run"] = 1
        self.request.return_value = self.reply("b")
        new = dict(self.item, id="b", title="Library moves")
        cache = self.refresh(self.item, new)
        self.request.assert_called_once()
        self.assertEqual(cache["entries"][key], entry)
        self.assertEqual(len(cache["entries"]), 2)
        self.request.return_value = self.reply()  # No classification for the requested ID.
        self.assertEqual(self.refresh(self.item, new), cache)
        self.request.return_value = self.reply("a")
        renewed = self.refresh(self.item, new)["entries"]
        self.assertNotIn(key, renewed)
        self.assertEqual(len(renewed), 2)
        self.assertEqual(renewed[ai.item_cache_key(self.item, ai.DEFAULT_MODEL, self.version)]["model"],
                         ai.DEFAULT_MODEL)

    def test_change_and_fallback_provenance(self):
        key, _ = self.seed()
        self.item["title"] = "Library reopens"
        self.request.side_effect = [ValueError("offline")] * 3 + [self.reply("a")]
        entries = self.refresh(self.item)["entries"]
        self.assertNotIn(key, entries)
        last = self.request.call_args.args[0]
        self.assertNotIn("reasoning", last)
        self.assertEqual(last["model"], ai.FALLBACK_MODEL)
        self.assertEqual(next(iter(entries.values()))["model"], ai.FALLBACK_MODEL)
        self.refresh(self.item)
        self.assertEqual(self.request.call_count, 4)

    def test_budget_and_prompt_version(self):
        key, entry = self.seed(46)
        self.policy["llm"]["budget"]["daily"] = 0
        self.assertEqual(self.refresh(self.item)["entries"], {key: entry})
        self.request.assert_not_called()
        for model, version in ((ai.DEFAULT_MODEL, "changed"), ("other", self.version)):
            self.assertIsNone(ai._cached_signal({key: entry}, self.item, model, version)[1])


if __name__ == "__main__":
    unittest.main()
