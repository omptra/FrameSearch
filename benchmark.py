"""Warm local timings and rule-based retrieval diagnostics, no network calls."""
import json
from statistics import median, quantiles
from time import perf_counter

from engine import PRODUCTS, retrieve
from search import CATALOGUE


def cases():
    history = {}
    for case in json.loads(CATALOGUE.with_name("queries.json").read_text()):
        if case["preference"]:
            continue
        turns = history.get(case["previous"], []) + [case["query"]]
        history[case["id"]] = turns
        yield turns, set(case["relevant_ids"])


def run() -> None:
    exact = list(cases())
    # Unjudged style words test constraint preservation and fallback coverage only.
    probes = ["vintage titanium under 1500", "minimalist black under 2000",
              "circular under 1500", "vintage below 999"]
    for mode in ("keyword", "hybrid", "multi", "auto"):
        def ids(turns):
            return {p["id"] for p in retrieve(turns, mode)["items"]}

        correct = sum(ids(turns) == expected for turns, expected in exact)
        coverage = 0
        for text in probes:
            hits = ids([text])
            limit = int(text.split()[-1])
            assert all(p["price_inr"] < limit and p["available"] for p in PRODUCTS if p["id"] in hits)
            coverage += bool(hits)
        timings = []
        for _ in range(3):
            for turns in [t for t, _ in exact] + [[text] for text in probes]:
                start = perf_counter()
                ids(turns)
                timings.append((perf_counter() - start) * 1000)
        p95 = quantiles(timings, n=100, method="inclusive")[94]
        print(f"{mode:8} exact {correct}/{len(exact)}  nonempty probes {coverage}/4  "
              f"p50 {median(timings):.2f} ms  p95 {p95:.2f} ms")


if __name__ == "__main__":
    run()
