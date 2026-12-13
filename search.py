"""Exact keyword baseline for the synthetic FrameSearch catalogue."""
import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

CATALOGUE = Path(__file__).parent / "data" / "products.json"
FIELDS = ("name", "description", "brand", "shape", "primary_color",
          "secondary_color", "color_shade", "transparency", "material", "rim_type")


# Explicit aliases avoid accidentally stripping the final s from "rimless".
ALIASES = {"aviators": "aviator", "rectangles": "rectangle", "squares": "square",
           "ovals": "oval", "hexagons": "hexagonal", "eyes": "eye", "frames": "frame"}
Index = dict[str, set[int]]


def tokens(text: str) -> list[str]:
    """Split hyphens and underscores alike, preserving whole words."""
    words = re.findall(r"[^\W_]+", text.casefold())
    return [ALIASES.get(word, word) for word in words]


def tokenize(text: str) -> set[str]:
    return set(tokens(text))


def query_terms(query: str) -> set[str]:
    terms = tokenize(query) - {"frame", "glasses"}
    if re.search(r"[\d₹<>]", query) or terms & {"no", "not", "without", "exclude"}:
        return set()
    return terms


def product_tokens(product: dict) -> list[str]:
    return tokens(" ".join(product[field] or "" for field in FIELDS))


def search(products: list[dict], query: str) -> list[dict]:
    """Reference scan for checking the index."""
    terms = query_terms(query)
    if not terms:
        return []
    return [p for p in products if p["available"] and terms <= set(product_tokens(p))]


def build_index(products: list[dict]) -> Index:
    """Map terms to positions in this catalogue snapshot."""
    index: Index = {}
    for position, product in enumerate(products):
        if product["available"]:
            for term in set(product_tokens(product)):
                index.setdefault(term, set()).add(position)
    return index


def indexed_search(products: list[dict], index: Index, query: str) -> list[dict]:
    postings = [index.get(term, set()) for term in query_terms(query)]
    if not postings:
        return []
    postings.sort(key=len)
    # intersection creates a new set, preserving the index for future queries.
    positions = set.intersection(*postings)
    return [products[i] for i in sorted(positions)]


def rank_tfidf(products: list[dict], index: Index, query: str) -> list[tuple[dict, float]]:
    """Score only complete matches. Python's stable sort preserves ties."""
    matches = indexed_search(products, index, query)
    if not matches:
        return []
    total = sum(p["available"] for p in products)
    weights = {term: math.log(total / len(index[term]))
               for term in sorted(query_terms(query))}
    ranked = []
    for product in matches:
        counts = Counter(product_tokens(product))
        score = sum(counts[term] * weight for term, weight in weights.items())
        ranked.append((product, score))
    return sorted(ranked, key=lambda pair: pair[1], reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Match all keywords in available frames.")
    parser.add_argument("query", nargs="+")
    parser.add_argument("--explain", action="store_true", help="show each keyword's product IDs")
    parser.add_argument("--rank", choices=["catalogue", "tfidf"], default="catalogue")
    args = parser.parse_args()
    query = " ".join(args.query)
    products = json.loads(CATALOGUE.read_text())
    index = build_index(products)
    if args.explain:
        for term in sorted(query_terms(query)):
            ids = [products[i]["id"] for i in sorted(index.get(term, set()))]
            print(f"{term}: {', '.join(ids) or '(none)'}")
    if args.rank == "tfidf":
        results = rank_tfidf(products, index, query)
    else:
        results = [(p, None) for p in indexed_search(products, index, query)]
    if not results:
        print("No keyword matches. Numeric filters and exclusions are unsupported.")
    for item, score in results:
        prefix = "" if score is None else f"{score:.3f}  "
        print(f"{prefix}{item['id']}  {item['name']}  {item['description']}  ₹{item['price_inr']}")


if __name__ == "__main__":
    main()
