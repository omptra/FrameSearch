import json
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
PRODUCTS = json.loads((DATA / "products.json").read_text())
CASES = json.loads((DATA / "queries.json").read_text())


def satisfies(product, field, value):
    # Check annotated conditions only. No natural language parsing.
    if field == "exclude_color":
        return value not in (product["primary_color"], product["secondary_color"])
    if field == "price_lt":
        return product["price_inr"] < value
    if field == "price_lte":
        return product["price_inr"] <= value
    if field == "weight_lt":
        return product["weight_grams"] < value
    return product[field] == value


class CatalogueTests(unittest.TestCase):
    def test_products(self):
        self.assertEqual(len(PRODUCTS), 50)
        self.assertEqual(len({p["id"] for p in PRODUCTS}), len(PRODUCTS))
        for p in PRODUCTS:
            with self.subTest(product=p["id"]):
                self.assertRegex(p["id"], r"^FS[0-9]{3}$")
                for field in ("name", "description", "brand", "shape", "primary_color",
                              "material", "rim_type"):
                    self.assertTrue(p[field].strip())
                for field in ("price_inr", "weight_grams", "frame_width_mm"):
                    self.assertGreater(p[field], 0)
                self.assertIs(type(p["price_inr"]), int)
                self.assertIs(type(p["available"]), bool)
                self.assertIn(p["transparency"], ("transparent", "translucent", "opaque"))
                self.assertIn(p["color_shade"], ("light", "dark", None))
                self.assertIsNone(p["image_path"])
                self.assertNotEqual(p["primary_color"], p["secondary_color"])

    def test_judgments(self):
        seen = set()
        for case in CASES:
            with self.subTest(query=case["id"]):
                self.assertNotIn(case["id"], seen)
                if case["previous"]:
                    self.assertIn(case["previous"], seen)
                seen.add(case["id"])
                self.assertTrue(case["query"].strip())
                self.assertIs(case["required"]["available"], True)
                allowed = {p["id"] for p in PRODUCTS if all(
                    satisfies(p, k, v) for k, v in case["required"].items()
                )}
                ids = case["relevant_ids"]
                self.assertEqual(len(ids), len(set(ids)))
                if case["preference"]:
                    self.assertTrue(ids and set(ids) <= allowed)
                else:
                    self.assertEqual(set(ids), allowed)
