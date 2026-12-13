import math
import json
import unittest

from search import CATALOGUE, build_index, indexed_search, rank_bm25, rank_tfidf, search, tokenize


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
        for query in ("", "!!!", "frames", "round <2000", "round without"):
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

    def test_tfidf_counts_fields_and_excludes_unavailable(self):
        ranked = rank_tfidf(self.products, build_index(self.products), "black black")
        self.assertEqual(len(ranked), 12)
        self.assertEqual(ranked[0][0]["id"], "FS002")
        self.assertAlmostEqual(ranked[0][1], 3 * math.log(45 / 12))
        self.assertEqual(ranked[5][0]["id"], "FS007")
        self.assertAlmostEqual(ranked[5][1], math.log(45 / 12))

    def test_tfidf_ties_and_unknown_terms(self):
        index = build_index(self.products)
        ranked = rank_tfidf(self.products, index, "brown round")
        self.assertEqual([p["id"] for p, _ in ranked], ["FS001", "FS039"])
        for _, score in ranked:
            self.assertAlmostEqual(score, 5 * math.log(45 / 9))
        for query in ("", "round unknown", "round under 2000 kg"):
            self.assertEqual(rank_tfidf(self.products, index, query), [])

    def test_ranking_preserves_candidates(self):
        index = build_index(self.products)
        for term in index:
            expected = indexed_search(self.products, index, term)
            actual = rank_tfidf(self.products, index, term)
            self.assertCountEqual([p["id"] for p in expected],
                                  [p["id"] for p, _ in actual])

    def test_bm25_repetition_without_length_penalty(self):
        ranked = rank_bm25(self.products, build_index(self.products), "black", b=0)
        weight = math.log(46 / 12.5)
        self.assertAlmostEqual(ranked[0][1], weight * 3 * 2.2 / 4.2)
        self.assertAlmostEqual(ranked[-1][1], weight)

    def test_bm25_length_effect_and_stable_ties(self):
        base = self.products[0]
        pair = [dict(base, rim_type="full_rim"), dict(base, rim_type="rimless")]
        index = build_index(pair)
        ranked = rank_bm25(pair, index, "brown")
        self.assertIs(ranked[0][0], pair[1])
        self.assertGreater(ranked[0][1], ranked[1][1])
        for settings in ({"b": 0}, {"k1": 0}):
            tied = rank_bm25(pair, index, "brown", **settings)
            self.assertIs(tied[0][0], pair[0])
            self.assertEqual(tied[0][1], tied[1][1])

    def test_bm25_invalid_parameters(self):
        for settings in ({"k1": -1}, {"k1": math.inf}, {"b": 1.1}, {"b": math.nan}):
            with self.assertRaises(ValueError):
                rank_bm25([], {}, "round", **settings)

    def test_bm25_candidates(self):
        index = build_index(self.products)
        self.assertEqual(rank_bm25([], {}, "brown"), [])
        cases = json.loads(CATALOGUE.with_name("queries.json").read_text())
        for case in cases:
            query = case["query"]
            expected = indexed_search(self.products, index, query)
            ranked = rank_bm25(self.products, index, query)
            self.assertCountEqual([p for p, _ in ranked], expected)

    def test_price_cases_across_rankers(self):
        index = build_index(self.products)
        cases = json.loads(CATALOGUE.with_name("queries.json").read_text())
        for case in cases:
            if case["id"] not in {"Q01", "Q02", "Q07", "Q14", "Q18"}:
                continue
            query = case["query"]
            for rank in (rank_tfidf, rank_bm25):
                with self.subTest(query=query, rank=rank.__name__):
                    actual = [p["id"] for p, _ in rank(self.products, index, query)]
                    self.assertCountEqual(actual, case["relevant_ids"])

    def test_price_only_and_invalid_inputs(self):
        index = build_index(self.products)
        expected = [p for p in self.products if p["available"] and p["price_inr"] == 999]
        for query in ("under 1000", "up to Rs. 999", "₹999 or less"):
            self.assertEqual(indexed_search(self.products, index, query), expected)
        for query in ("under 1,00", "under 13 kilograms", "under 1000.50", "under 1500 under 2000"):
            self.assertEqual(indexed_search(self.products, index, query), [])

    def test_attribute_cases(self):
        index = build_index(self.products)
        for case in json.loads(CATALOGUE.with_name("queries.json").read_text()):
            if case["id"] in {"Q08", "Q09", "Q10", "Q15", "Q17"}:
                with self.subTest(query=case["query"]):
                    hits = indexed_search(self.products, index, case["query"])
                    self.assertCountEqual([p["id"] for p in hits], case["relevant_ids"])

    def test_combined_filters(self):
        index = build_index(self.products)
        for query in ("titanium up to 12.5g and under ₹1500 without black",
                      "titanium without black under 1500 below 13 grams"):
            self.assertEqual([p["id"] for p in indexed_search(self.products, index, query)],
                             ["FS013"])
        self.assertFalse(search(self.products, "round under 10.5g"))
        self.assertEqual(len(search(self.products, "round up to 10.5g")), 1)
        self.assertFalse(search(self.products, "green accents on gold frames"))
        self.assertEqual(search(self.products, "gray"), search(self.products, "grey"))
