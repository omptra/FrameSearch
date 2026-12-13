import json
import unittest

from search import CATALOGUE, search, tokenize


class KeywordTests(unittest.TestCase):
    def setUp(self):
        self.products = json.loads(CATALOGUE.read_text())

    def test_normalization(self):
        self.assertEqual(tokenize("CAT-eye, cat_eye!"), {"cat", "eye"})

    def test_all_terms_across_fields(self):
        results = search(self.products, "ROUND brown titanium frames")
        self.assertEqual([p["id"] for p in results], ["FS039"])

    def test_whole_words(self):
        self.assertFalse(search(self.products, "roun"))

    def test_unavailable_variant(self):
        self.assertFalse(search(self.products, "pink rimless"))

    def test_empty_and_unsupported(self):
        for query in ("", "!!!", "frames", "round <2000", "round without black"):
            with self.subTest(query=query):
                self.assertEqual(search(self.products, query), [])
