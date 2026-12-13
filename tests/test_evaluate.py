import json
import math
import unittest

from evaluate import CATALOGUE, JUDGMENTS, metrics


class EvaluationTests(unittest.TestCase):
    def test_accent_before_primary(self):
        result = metrics(["a", "b"], {"a": 1, "b": 2, "c": 2}, 2)
        self.assertEqual(result["P@2"], 0.5)
        self.assertEqual(result["R@2"], 0.5)
        self.assertEqual(result["MRR"], 0.5)
        discount = 1 / math.log2(3)
        self.assertAlmostEqual(result["NDCG@2"], (1 + 3*discount) / (3 + 3*discount))

    def test_empty_and_duplicate_results(self):
        self.assertFalse(any(metrics([], {"a": 2}).values()))
        with self.assertRaises(ValueError):
            metrics(["a", "a"], {"a": 2})

    def test_color_labels(self):
        products = json.loads(CATALOGUE.read_text())
        for color, labels in json.loads(JUDGMENTS.read_text()).items():
            for label, field in (("primary", "primary_color"), ("accent", "secondary_color")):
                self.assertCountEqual(labels[label], [
                    p["id"] for p in products if p["available"] and p[field] == color
                ])
