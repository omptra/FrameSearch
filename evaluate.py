"""Compare keyword rankers on synthetic primary-color preferences."""
import json
import math
from statistics import mean

from search import CATALOGUE, build_index, indexed_search, rank_bm25, rank_tfidf

JUDGMENTS = CATALOGUE.with_name("color_judgments.json")


def metrics(ids: list[str], grades: dict[str, int], k: int = 5) -> dict[str, float]:
    if k < 1 or len(set(ids)) != len(ids):
        raise ValueError("Use positive k and unique result IDs")
    scores = [grades.get(pid, 0) for pid in ids]
    hits = scores[:k].count(2)
    relevant = list(grades.values()).count(2)

    def dcg(values: list[int]) -> float:
        return sum((2**grade - 1) / math.log2(rank + 1)
                   for rank, grade in enumerate(values[:k], 1))

    ideal = dcg(sorted(grades.values(), reverse=True))
    return {
        f"P@{k}": hits / k,
        f"R@{k}": hits / relevant if relevant else 0.0,
        "MRR": 1 / (scores.index(2) + 1) if 2 in scores else 0.0,
        f"NDCG@{k}": dcg(scores) / ideal if ideal else 0.0,
    }


def main() -> None:
    products = json.loads(CATALOGUE.read_text())
    index = build_index(products)
    cases = json.loads(JUDGMENTS.read_text())
    for name, ranker in (("catalogue", None), ("tfidf", rank_tfidf), ("bm25", rank_bm25)):
        rows = []
        for query, labels in cases.items():
            grades = {pid: 1 for pid in labels["accent"]}
            grades.update({pid: 2 for pid in labels["primary"]})
            if ranker is None:
                matches = indexed_search(products, index, query)
            else:
                matches = [p for p, _ in ranker(products, index, query)]
            rows.append(metrics([p["id"] for p in matches], grades))
        print(f"{name:10}", "  ".join(
            f"{key}={mean(row[key] for row in rows):.3f}" for key in rows[0]))


if __name__ == "__main__":
    main()
