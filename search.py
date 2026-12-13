"""Exact keyword baseline for the synthetic FrameSearch catalogue."""
import argparse
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

CATALOGUE = Path(__file__).parent / "data" / "products.json"
FIELDS = ("name", "description", "brand", "shape", "primary_color",
          "secondary_color", "color_shade", "transparency", "material", "rim_type")


# Explicit aliases avoid accidentally stripping the final s from "rimless".
ALIASES = {"rectangular": "rectangle", "gray": "grey", "hexagon": "hexagonal",
           "aviators": "aviator", "rectangles": "rectangle", "squares": "square",
           "ovals": "oval", "hexagons": "hexagonal", "eyes": "eye", "frames": "frame"}
Index = dict[str, set[int]]


def tokens(text: str) -> list[str]:
    """Split hyphens and underscores alike, preserving whole words."""
    words = re.findall(r"[^\W_]+", text.casefold())
    return [ALIASES.get(word, word) for word in words]


def tokenize(text: str) -> set[str]:
    return set(tokens(text))


@dataclass
class Query:
    terms: set[str]
    max_inr: int | None = None

    max_grams: float | None = None
    inclusive_weight: bool = False
    excluded: str | None = None
    accent: str | None = None
    primary: str | None = None

    def has_filters(self) -> bool:
        return any(v is not None for v in (self.max_inr, self.max_grams, self.excluded, self.accent))

    def accepts(self, product: dict) -> bool:
        if not product["available"] or (self.max_inr is not None and product["price_inr"] > self.max_inr):
            return False
        if self.max_grams is not None:
            weight = product["weight_grams"]
            if weight > self.max_grams or (weight == self.max_grams and not self.inclusive_weight):
                return False
        colors = (product["primary_color"], product["secondary_color"])
        if self.excluded and self.excluded in colors:
            return False
        return not self.accent or colors == (self.primary, self.accent)


AMOUNT = r"(?:₹|rs\.?|inr)?\s*(\d{1,3}(?:,\d{3})+|\d{1,9})(?:\s+rupees)?"
CAP = re.compile(r"\b(under|below|up\s+to)\s+" + AMOUNT + r"$")
OR_LESS = re.compile(r"(?:^|\s)(?:for\s+)?" + AMOUNT + r"\s+or\s+less$")


WEIGHT = re.compile(r"\b(under|below|up\s+to)\s+(\d{1,6}(?:\.\d+)?)\s*(?:g|grams?)$")
COLOR = r"(black|blue|brown|gold|green|grey|gray|pink|red|silver)"
EXCLUSION = re.compile(r"\b(?:no|without|exclude|not)\s+" + COLOR + r"(?:\s+anywhere)?$")
ACCENT = re.compile(r"\b" + COLOR + r"\s+accents?\s+on\s+" + COLOR + r"\b")


def parse_query(query: str) -> Query:
    text = query.casefold().strip()
    parsed = Query(set())
    # Consume one suffix at a time so filters can appear in either order.
    while text:
        if match := WEIGHT.search(text):
            if parsed.max_grams is not None:
                return Query(set())
            parsed.max_grams = float(match[2])
            parsed.inclusive_weight = match[1].startswith("up")
        elif match := EXCLUSION.search(text):
            if parsed.excluded:
                return Query(set())
            parsed.excluded = ALIASES.get(match[1], match[1])
        elif match := CAP.search(text) or OR_LESS.search(text):
            amount = match.groups()[-1].replace(",", "")
            if parsed.max_inr is not None or len(amount) > 9:
                return Query(set())
            strict = match[1] in {"under", "below"}
            parsed.max_inr = int(amount) - int(strict)
        else:
            break
        text = text[:match.start()].rstrip(" ,")
        text = re.sub(r"\band$", "", text).rstrip(" ,")

    if match := ACCENT.search(text):
        parsed.accent = ALIASES.get(match[1], match[1])
        parsed.primary = ALIASES.get(match[2], match[2])
        text = ACCENT.sub(r"\1 \2", text, count=1)
    parsed.terms = tokenize(text) - {"frame", "glasses", "anything", "in"}
    if re.search(r"[\d₹<>]", text) or parsed.terms & {"no", "not", "without", "exclude"}:
        return Query(set())
    return parsed


def product_tokens(product: dict) -> list[str]:
    return tokens(" ".join(product[field] or "" for field in FIELDS))


def search(products: list[dict], query: str) -> list[dict]:
    """Reference scan for checking the index."""
    parsed = parse_query(query)
    if not parsed.terms and not parsed.has_filters():
        return []
    return [p for p in products if parsed.accepts(p) and parsed.terms <= set(product_tokens(p))]


def build_index(products: list[dict]) -> Index:
    """Map terms to positions in this catalogue snapshot."""
    index: Index = {}
    for position, product in enumerate(products):
        if product["available"]:
            for term in set(product_tokens(product)):
                index.setdefault(term, set()).add(position)
    return index


def indexed_search(products: list[dict], index: Index, query: str) -> list[dict]:
    parsed = parse_query(query)
    if not parsed.terms:
        return [] if not parsed.has_filters() else [p for p in products if parsed.accepts(p)]
    postings = [index.get(term, set()) for term in parsed.terms]
    postings.sort(key=len)
    # intersection creates a new set, preserving the index for future queries.
    positions = set.intersection(*postings)
    return [products[i] for i in sorted(positions) if parsed.accepts(products[i])]


def rank_tfidf(products: list[dict], index: Index, query: str) -> list[tuple[dict, float]]:
    """Score only complete matches. Python's stable sort preserves ties."""
    matches = indexed_search(products, index, query)
    if not matches:
        return []
    total = sum(p["available"] for p in products)
    weights = {term: math.log(total / len(index[term]))
               for term in sorted(parse_query(query).terms)}
    ranked = []
    for product in matches:
        counts = Counter(product_tokens(product))
        score = sum(counts[term] * weight for term, weight in weights.items())
        ranked.append((product, score))
    return sorted(ranked, key=lambda pair: pair[1], reverse=True)


def rank_bm25(products: list[dict], index: Index, query: str, *,
              k1: float = 1.2, b: float = 0.75) -> list[tuple[dict, float]]:
    """Apply BM25 to the same eligible products as the exact keyword scan."""
    if not math.isfinite(k1) or k1 < 0 or not 0 <= b <= 1:
        raise ValueError("k1 must be finite and nonnegative, and b must be between 0 and 1")
    matches = indexed_search(products, index, query)
    if not matches:
        return []

    lengths = [len(product_tokens(p)) for p in products if p["available"]]
    total = len(lengths)
    average = sum(lengths) / total
    weights = {}
    for term in sorted(parse_query(query).terms):
        df = len(index[term])
        weights[term] = math.log1p((total - df + 0.5) / (df + 0.5))

    ranked = []
    for product in matches:
        words = product_tokens(product)
        counts = Counter(words)
        penalty = k1 * (1 - b + b * len(words) / average)
        score = 0.0
        for term, weight in weights.items():
            frequency = counts[term]
            score += weight * (frequency * (k1 + 1) / (frequency + penalty))
        ranked.append((product, score))
    return sorted(ranked, key=lambda pair: pair[1], reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Match all keywords in available frames.")
    parser.add_argument("query", nargs="+")
    parser.add_argument("--explain", action="store_true", help="show each keyword's product IDs")
    parser.add_argument("--rank", choices=["catalogue", "tfidf", "bm25"], default="catalogue")
    parser.add_argument("--k1", type=float, help="BM25 repetition parameter (default 1.2)")
    parser.add_argument("--b", type=float, help="BM25 length normalization (default 0.75)")
    args = parser.parse_args()
    if args.rank != "bm25" and (args.k1 is not None or args.b is not None):
        parser.error("--k1 and --b require --rank bm25")
    query = " ".join(args.query)
    products = json.loads(CATALOGUE.read_text())
    index = build_index(products)
    if args.explain:
        parsed = parse_query(query)
        if parsed.max_inr is not None:
            print(f"Maximum price: ₹{parsed.max_inr}")
        if parsed.max_grams is not None:
            operator = "<=" if parsed.inclusive_weight else "<"
            print(f"Weight: {operator} {parsed.max_grams:g} g")
        if parsed.excluded:
            print(f"Exclude primary or accent: {parsed.excluded}")
        if parsed.accent:
            print(f"Primary: {parsed.primary}, accent: {parsed.accent}")
        for term in sorted(parsed.terms):
            ids = [products[i]["id"] for i in sorted(index.get(term, set()))]
            print(f"{term}: {', '.join(ids) or '(none)'}")
    if args.rank == "bm25":
        try:
            results = rank_bm25(products, index, query,
                                k1=1.2 if args.k1 is None else args.k1,
                                b=0.75 if args.b is None else args.b)
        except ValueError as error:
            parser.error(str(error))
    elif args.rank == "tfidf":
        results = rank_tfidf(products, index, query)
    else:
        results = [(p, None) for p in indexed_search(products, index, query)]
    if not results:
        print("No matches or unsupported query.")
    for item, score in results:
        prefix = "" if score is None else f"{score:.3f}  "
        print(f"{prefix}{item['id']}  {item['name']}  {item['description']}  ₹{item['price_inr']}  {item['weight_grams']}g")


if __name__ == "__main__":
    main()
