import unittest

from catalog_status import CATALOG, RECORD, REGISTRY, refresh_status


class ListingTest(unittest.TestCase):
    def run_check(self, old, reply, score=None, meta=None):
        data = {"cves": {RECORD: {"score": score}}}
        calls = []

        def read(url):
            calls.append(url)
            if url == REGISTRY:
                return meta if meta is not None else {"cve_id": RECORD, "state": "PUBLISHED"}
            self.assertEqual(url, CATALOG)
            if isinstance(reply, Exception):
                raise reply
            return reply

        refresh_status(data, old, read)
        self.assertLessEqual(len(calls), 2)
        return data

    def test_listing(self):
        empty = dict(format="NVD_CVE", version="2.0", startIndex=0, totalResults=0, vulnerabilities=[])
        found = dict(empty, totalResults=1, vulnerabilities=[{"cve": {"id": RECORD}}])
        self.assertNotIn("listing", self.run_check({}, {}, 8.0)["cves"][RECORD])
        pending = self.run_check({}, empty)
        last = pending["cves"][RECORD]["listing"]
        self.assertIs(last["nvd"], False)
        self.assertTrue(last["checkedAt"])
        for bad in (TimeoutError(), OSError("429"), ValueError("bad response"), None,
                    {}, dict(empty, totalResults=False), dict(found, vulnerabilities=[]),
                    dict(found, vulnerabilities=[{"cve": {"id": "unrelated"}}])):
            self.assertEqual(pending, self.run_check(pending, bad))
        self.assertEqual(pending, self.run_check(pending, empty, meta={"state": "RESERVED"}))
        for score in (None, 5.2):
            present = self.run_check(pending, found, score)
            self.assertIs(present["cves"][RECORD]["listing"]["nvd"], True)
            self.assertEqual(present, self.run_check(present, empty, score))

    def test_no_story(self):
        refresh_status({"cves": {}}, {}, lambda url: self.fail("unexpected request"))

