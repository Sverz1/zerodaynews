"""Editorial language regressions. No network, collector or model needed."""
from copy import deepcopy
import hashlib
import unittest
from unittest.mock import patch

from reader_english import ITALIAN, italian, localize, reviewed


class EnglishEditionTests(unittest.TestCase):
    def setUp(self):
        self.texts = {
            "La biblioteca apre domani": "The library opens tomorrow",
            "La sede è nuova.": "The building is new.",
            "La sede è già aperta.": "The building is already open.",
            "Ingresso gratuito": "Free admission",
            "Biblioteche comunali": "Municipal libraries",
        }
        self.article = dict(id="test", source="certagid", title="La biblioteca apre domani",
                            why="La sede è nuova.", why_en="La sede è nuova.",
                            note="Ingresso gratuito", scartata=True)
        self.feed = {"items": [self.article],
                     "stories": [dict(id="books", label="Biblioteche comunali")]}

    def test_all_sources_and_views_keep_the_original(self):
        for source in ITALIAN:
            with self.subTest(source=source):
                data = deepcopy(self.feed)
                row = data["items"][0]
                row["source"] = source
                original = {k: v for k, v in row.items() if not k.endswith("_en")}
                self.assertEqual(localize(data, translate=self.texts.__getitem__)["translated"], 4)
                for key in ("title", "why", "note"):
                    self.assertEqual(row[key + "_en"], self.texts[row[key]])
                self.assertEqual(data["stories"][0]["label_en"], "Municipal libraries")
                self.assertEqual({key: row[key] for key in original}, original)

    def test_reuse_only_when_source_text_stays_the_same(self):
        previous = deepcopy(self.feed)
        localize(previous, translate=self.texts.__getitem__)
        self.article["why"] = "La sede è già aperta."
        self.article.pop("why_en")
        calls = []

        def translate(value):
            calls.append(value)
            return self.texts[value]

        stats = localize(self.feed, previous, translate)
        self.assertEqual(calls, ["La sede è già aperta."])
        self.assertEqual(stats["reused"], 3)
        self.assertEqual(self.article["why_en"], "The building is already open.")
        self.assertEqual(localize(self.feed, translate=self.fail)["translated"], 0)

    def test_edited_english_and_other_publishers(self):
        self.article.update(title_en="Library opens tomorrow", why_en="A new building.")
        self.feed["items"].append(dict(id="other", source="press", title="La biblioteca apre domani",
                                       note="Ingresso gratuito", note_en="Ingresso gratuito"))
        localize(self.feed, translate=self.texts.__getitem__)
        self.assertEqual(self.article["title_en"], "Library opens tomorrow")
        self.assertEqual(self.article["why_en"], "A new building.")
        self.assertEqual(self.feed["items"][1]["title_en"], "The library opens tomorrow")
        self.assertEqual(self.feed["items"][1]["note_en"], "Free admission")

    def test_names_and_quotes_do_not_block_english(self):
        titles = ["Università degli Studi di Roma La Sapienza",
                  'An exhibition called “La nuova sede apre domani”',
                  'New data from Agenda Digitale Sicurezza on the European market']
        data = {"items": [dict(id=str(n), source="press", title=t) for n, t in enumerate(titles)]}
        original = deepcopy(data)
        localize(data, translate=self.fail)
        self.assertEqual(data, original)

    def test_review_is_bound_to_the_actual_excerpt(self):
        digest = hashlib.sha256(self.article["why"].encode()).hexdigest()[:16]
        book = {"items": {"test": dict(title="Reviewed", why="Reviewed excerpt", revision=digest)},
                "stories": {}}
        with patch("reader_english.reviewed", return_value=book):
            previous = deepcopy(self.feed)
            localize(previous, translate=self.texts.__getitem__)
            self.assertEqual(previous["items"][0]["why_en"], "Reviewed excerpt")
            self.article["why"] = self.article["why_en"] = "La sede è già aperta."
            localize(self.feed, previous, self.texts.__getitem__)
            self.assertEqual(self.article["why_en"], "The building is already open.")

    def test_reject_empty_or_untranslated_copy_before_writing(self):
        for result in ("", "La biblioteca apre domani"):
            with self.subTest(result=result), self.assertRaises(ValueError):
                localize(deepcopy(self.feed), translate=lambda _: result)

    def test_checked_in_translations(self):
        book = reviewed()
        self.assertTrue(book["items"])
        for article_id, row in book["items"].items():
            with self.subTest(article_id=article_id):
                self.assertRegex(row["revision"], r"^[0-9a-f]{16}$")
                for field in ("title", "why"):
                    self.assertTrue(row[field].strip())
                    self.assertFalse(italian(row[field]))
        for label in book["stories"].values():
            self.assertTrue(label.strip())
            self.assertFalse(italian(label))
