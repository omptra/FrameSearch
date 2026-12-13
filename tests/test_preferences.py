import json
import subprocess
import sys
import unittest

from search import CATALOGUE, build_index, indexed_search, parse_query, preference_score


class PreferenceTests(unittest.TestCase):
    def test_illustrative_results_and_constraints(self):
        products = json.loads(CATALOGUE.read_text())
        index = build_index(products)
        for case in json.loads(CATALOGUE.with_name("queries.json").read_text()):
            if not case["preference"]:
                continue
            with self.subTest(case=case["id"]):
                query = parse_query(case["query"])
                candidates = indexed_search(products, index, query)
                candidates.sort(key=lambda p: preference_score(p, query), reverse=True)
                examples = case["relevant_ids"]
                self.assertEqual([p["id"] for p in candidates[:len(examples)]], examples)
                self.assertGreater(len(candidates), len(examples))
                for p in candidates:
                    self.assertTrue(p["available"])
                    limits = case["required"]
                    if "price_lt" in limits:
                        self.assertLess(p["price_inr"], limits["price_lt"])
                    if "shape" in limits:
                        self.assertEqual(p["shape"], limits["shape"])

    def test_soft_color_never_overrides_exclusions(self):
        result = subprocess.check_output(
            [sys.executable, str(CATALOGUE.parent.parent / "search.py"),
             "--rank", "bm25", "under 1500 without pink, preferably pink"], text=True)
        self.assertIn("FS001", result)
        self.assertNotIn("Pink", result)

    def test_plain_color_stays_required(self):
        self.assertEqual(parse_query("dark brown").terms, {"dark", "brown"})
