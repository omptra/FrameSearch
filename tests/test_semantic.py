import importlib.util
import json
import unittest

from search import CATALOGUE, build_index, parse_query, semantic_search

MODEL = CATALOGUE.parent.parent / ".venv/minilm"
READY = all(importlib.util.find_spec(m) for m in ("onnxruntime", "tokenizers", "numpy")) and (
    MODEL / "model.onnx").exists()


@unittest.skipUnless(READY, "optional MiniLM environment required")
class SemanticTests(unittest.TestCase):
    def test_cosine_and_padding(self):
        import semantic
        vectors = semantic.embed(["round glasses", "a much longer text about round glasses"])
        self.assertEqual(vectors.shape, (2, 384))
        self.assertAlmostEqual(float(vectors[0] @ vectors[0]), 1, places=5)
        self.assertGreater(float(vectors[0] @ semantic.embed(["round glasses"])[0]), 0.99)

    def test_filters_survive_unseen_words(self):
        products = json.loads(CATALOGUE.read_text())
        index = build_index(products)
        query = parse_query("vintage titanium under 1500 without black")
        matches = semantic_search(products, index, query)
        self.assertTrue(matches)
        self.assertEqual(matches, sorted(matches, key=lambda pair: -pair[1]))
        for p, score in matches:
            self.assertTrue(p["available"])
            self.assertLess(p["price_inr"], 1500)
            self.assertEqual(p["material"], "titanium")
            self.assertNotIn("black", [p["primary_color"], p["secondary_color"]])
        self.assertFalse(semantic_search(products, index, parse_query("under 1,00")))

    def test_hybrid_keeps_constraints_and_unknown_words(self):
        from search import hybrid_search
        products = json.loads(CATALOGUE.read_text())
        index = build_index(products)
        query = parse_query("vintage titanium under 1500 without black")
        hits = hybrid_search(products, index, query)
        self.assertTrue(hits)
        self.assertCountEqual([p for p, _ in hits],
                              [p for p, _ in semantic_search(products, index, query)])
        unseen = parse_query("circular under 2000")
        self.assertEqual(hybrid_search(products, index, unseen),
                         semantic_search(products, index, unseen))


class FusionTests(unittest.TestCase):
    def test_ties_and_combined_votes(self):
        from search import fuse_ranks
        a, b, c = ({"id": name} for name in "abc")
        result = fuse_ranks([(a, 2), (b, 2), (c, 1)], [(b, 1), (a, 0)])
        self.assertEqual([p for p, _ in result], [b, a, c])
        self.assertAlmostEqual(result[0][1], 2 / 61)
        self.assertAlmostEqual(result[1][1], 1 / 61 + 1 / 62)
        self.assertEqual(fuse_ranks([], []), [])
