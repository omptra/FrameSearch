import json
import unittest

from search import CATALOGUE, build_index, indexed_search, search, tokenize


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

    def test_plural_and_singular(self):
        index = build_index(self.products)
        for query in ("silver aviator", "Silver AVIATORS", "aviators silver silver"):
            matches = indexed_search(self.products, index, query)
            self.assertEqual([p["id"] for p in matches], ["FS029"])
        self.assertEqual(tokenize("rimless"), {"rimless"})

    def test_index_matches_scan_across_repeated_lookups(self):
        index = build_index(self.products)
        cases = json.loads(CATALOGUE.with_name("queries.json").read_text())
        queries = [case["query"] for case in cases]
        queries.extend(["", "pink rimless", "pink cat-eyes", "brown unknown",
                        "brown round", "round", "brown", "silver", "aviator"])
        for query in queries:
            with self.subTest(query=query):
                self.assertEqual(indexed_search(self.products, index, query),
                                 search(self.products, query))
