import json
import unittest

from engine import BY_ID, retrieve
from search import CATALOGUE


class EngineTests(unittest.TestCase):
    def test_contextual_benchmark(self):
        turns = {}
        for case in json.loads(CATALOGUE.with_name("queries.json").read_text()):
            chain = turns.get(case["previous"], []) + [case["query"]]
            turns[case["id"]] = chain
            ids = [p["id"] for p in retrieve(chain)["items"]]
            with self.subTest(case=case["id"]):
                expected = case["relevant_ids"]
                if case["preference"]:
                    self.assertEqual(ids[:len(expected)], expected)
                else:
                    self.assertCountEqual(ids, expected)

    def test_empty_and_ineligible(self):
        self.assertEqual(len(retrieve([])["items"]), 45)
        self.assertEqual(retrieve(["pink rimless"])["items"], [])
        self.assertEqual(retrieve(["vintage under 999"])["items"], [])
        with self.assertRaises(ValueError):
            retrieve(["round under 12 kg"])


if __name__ == "__main__":
    unittest.main()
