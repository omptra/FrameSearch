import json
import unittest

from search import CATALOGUE, build_index, indexed_search, next_turn, rank_bm25, rank_tfidf


class ConversationTests(unittest.TestCase):
    def test_exact_cases_with_history(self):
        products = json.loads(CATALOGUE.read_text())
        index = build_index(products)
        history = {}
        for case in json.loads(CATALOGUE.with_name("queries.json").read_text()):
            if case["preference"]:
                continue
            previous = history[case["previous"]] if case["previous"] else None
            state = next_turn(previous, case["query"])
            history[case["id"]] = state
            with self.subTest(case=case["id"]):
                matches = indexed_search(products, index, state)
                self.assertCountEqual([p["id"] for p in matches], case["relevant_ids"])
                for rank in (rank_bm25, rank_tfidf):
                    self.assertCountEqual([p for p, _ in rank(products, index, state)], matches)

    def test_refinements_preserve_bounds_and_history(self):
        base = next_turn(None, "round under 20g under 2000 without gold")
        black = next_turn(base, "only black")
        updated = next_turn(black, "lower budget to 1500")
        self.assertIsNone(base.primary)
        self.assertEqual(black.max_inr, 1999)
        self.assertEqual(updated.max_inr, 1500)
        self.assertEqual(updated.max_grams, 20)
        self.assertEqual(updated.excluded, "gold")
        self.assertEqual(updated.primary, "black")
        self.assertEqual(next_turn(updated, "only blue").primary, "blue")

    def test_no_silent_reset(self):
        with self.assertRaises(ValueError):
            next_turn(None, "only black")
        with self.assertRaises(ValueError):
            next_turn(next_turn(None, "round"), "set budget to 1,00")

    def test_replace_initial_color(self):
        state = next_turn(next_turn(None, "brown round"), "only black")
        self.assertEqual(state.terms, {"round"})
        self.assertEqual(state.primary, "black")
