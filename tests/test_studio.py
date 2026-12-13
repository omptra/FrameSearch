import unittest
from collections import Counter
from catalogue import generate, PALETTE, SHAPES, MATERIALS
from engine import STUDIO, STUDIO_INDEX, retrieve
from search import indexed_search
from illustrations import illustration


class StudioTests(unittest.TestCase):
    def test_cardinality_and_regeneration(self):
        self.assertEqual(len(STUDIO), 10000)
        self.assertEqual(len({p["id"] for p in STUDIO}), 10000)
        self.assertEqual(set(Counter(p["style_id"] for p in STUDIO).values()), {10})
        self.assertEqual(set(Counter(p["design_id"] for p in STUDIO).values()), {2})
        self.assertEqual(len({(p["design_id"], p["size"]) for p in STUDIO}), 10000)
        self.assertEqual(STUDIO, [dict(p, image_path=None) for p in generate()])

    def test_variation(self):
        self.assertEqual({p["primary_color"] for p in STUDIO}, set(PALETTE))
        self.assertEqual({p["shape"] for p in STUDIO}, set(SHAPES))
        self.assertEqual({p["material"] for p in STUDIO}, set(MATERIALS))
        for shape in SHAPES:
            p = next(p for p in STUDIO if p["shape"] == shape)
            self.assertTrue(illustration(p).startswith(b"\x89PNG"))
        for p in STUDIO:
            self.assertEqual(p["source"], "synthetic")
            self.assertGreater(p["price_inr"], 0)
            self.assertNotEqual(p["primary_color"], p["secondary_color"])
            self.assertIn(p["rim_type"], MATERIALS[p["material"]][2])
            self.assertGreater(p["frame_width_mm"], 2*p["lens_width_mm"] + p["bridge_mm"])

    def test_search_filters(self):
        query = "small teal tr90 under 2000 without gold"
        expected = [p for p in STUDIO if p["available"] and p["size"]=="S"
                    and p["material"]=="tr90" and p["price_inr"] < 2000
                    and "teal" in (p["primary_color"], p["secondary_color"])
                    and "gold" not in (p["primary_color"], p["secondary_color"])]
        self.assertTrue(expected)
        self.assertEqual(indexed_search(STUDIO, STUDIO_INDEX, query), expected)
        self.assertCountEqual(retrieve([query], studio=True)["items"], expected)


if __name__ == "__main__":
    unittest.main()
