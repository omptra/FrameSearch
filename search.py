"""Exact keyword baseline for the synthetic FrameSearch catalogue."""
import argparse
import json
import math
import re
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from catalogue import PALETTE, load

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

    ordered_terms: tuple[str, ...] = ()
    preferences: tuple[tuple[str, str], ...] = ()

    def has_filters(self) -> bool:
        return bool(self.preferences) or any(v is not None for v in (self.max_inr, self.max_grams, self.excluded, self.accent, self.primary))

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
        if self.primary and colors[0] != self.primary:
            return False
        return not self.accent or colors[1] == self.accent


AMOUNT = r"(?:₹|rs\.?|inr)?\s*(\d{1,3}(?:,\d{3})+|\d{1,9})(?:\s+rupees)?"
CAP = re.compile(r"\b(under|below|up\s+to)\s+" + AMOUNT + r"$")
OR_LESS = re.compile(r"(?:^|\s)(?:for\s+)?" + AMOUNT + r"\s+or\s+less$")


WEIGHT = re.compile(r"\b(under|below|up\s+to)\s+(\d{1,6}(?:\.\d+)?)\s*(?:g|grams?)$")
COLOR = "(" + "|".join([*PALETTE, "gray"]) + ")"
EXCLUSION = re.compile(r"\b(?:no|without|exclude|not)\s+" + COLOR + r"(?:\s+anywhere)?$")
ACCENT = re.compile(r"\b" + COLOR + r"\s+accents?\s+on\s+" + COLOR + r"\b")


SOFT_PATTERNS = (
    (r"\b(?:something\s+)?between round and square\b", "shape", "rounded_square"),
    (r"\b(?:somewhat|slightly) round\b", "shape", "round"),
    (r"\bslightly transparent\b", "transparency", "translucent"),
    (r"\b(?:lightweight|light(?=\s+(?:oval|round|square|frames|glasses)\b))\b", "weight", "low"),
    (r"\b(?:preferably|ideally)\s+" + COLOR + r"(?:ish)?\b", "primary_color", None),
    (r"\b(?:dark|light)\s+" + COLOR + r"\b", "shade_color", None),
)


def extract_preferences(text: str, query: Query) -> str:
    for pattern, field, value in SOFT_PATTERNS:
        match = re.search(pattern, text)
        if not match:
            continue
        if field == "shade_color":
            if not query.preferences:
                continue
            query.preferences += (("color_shade", match[0].split()[0]),)
            field = "primary_color"
        target = value or ALIASES.get(match[1], match[1])
        query.preferences += ((field, target),)
        text = text[:match.start()] + " " + text[match.end():]
    return text.strip(" ,")


def preference_score(product: dict, query: Query) -> float:
    """Heuristic points for preferences only. Eligibility is checked separately."""
    points = 0.0
    for field, target in query.preferences:
        if field == "weight":
            points += max(0.0, min(1.0, (30 - product["weight_grams"]) / 20))
        elif product[field] == target:
            points += 2.0 if field in {"shape", "primary_color"} else 1.0
        elif field == "shape":
            neighbors = {"round": {"oval": 1, "rounded_square": 1},
                         "rounded_square": {"round": 1, "square": 1}}
            points += neighbors.get(target, {}).get(product[field], 0)
    return points


def parse_query(query: str | Query) -> Query:
    if isinstance(query, Query):
        return query
    text = query.casefold().strip()
    parsed = Query(set())
    text = extract_preferences(text, parsed)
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
    if re.search(r"[\d₹<>]", re.sub(r"\btr90\b", "", text)) or parsed.terms & {"no", "not", "without", "exclude"}:
        return Query(set())
    parsed.ordered_terms = tuple(t for t in tokens(text) if t in parsed.terms)
    return parsed


def product_tokens(product: dict) -> list[str]:
    words = tokens(" ".join(product[field] or "" for field in FIELDS))
    if "size" in product:
        words.append({"S": "small", "L": "large"}[product["size"]])
    return words


def search(products: list[dict], query: str | Query) -> list[dict]:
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


def indexed_search(products: list[dict], index: Index, query: str | Query) -> list[dict]:
    parsed = parse_query(query)
    if not parsed.terms:
        return [] if not parsed.has_filters() else [p for p in products if parsed.accepts(p)]
    postings = [index.get(term, set()) for term in parsed.terms]
    postings.sort(key=len)
    # intersection creates a new set, preserving the index for future queries.
    positions = set.intersection(*postings)
    return [products[i] for i in sorted(positions) if parsed.accepts(products[i])]


def rank_tfidf(products: list[dict], index: Index, query: str | Query) -> list[tuple[dict, float]]:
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


def rank_bm25(products: list[dict], index: Index, query: str | Query, *,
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


ONLY_COLOR = re.compile(r"only\s+" + COLOR + r"(?:\s+(?:ones|frames))?(?:\s+now)?")
BUDGET = re.compile(r"(?:actually\s+)?(?:raise|lower|set)\s+(?:the\s+)?budget\s+to\s+" + AMOUNT)


def next_turn(previous: Query | None, text: str) -> Query:
    """Keep earlier constraints unless the user explicitly changes that field."""
    text = text.strip().casefold()
    color = ONLY_COLOR.fullmatch(text)
    budget = BUDGET.fullmatch(text)
    if color or budget:
        if previous is None:
            raise ValueError("Start with a search before refining it.")
        if color:
            terms = {word for word in previous.terms if not re.fullmatch(COLOR, word)}
            if previous.accent:
                terms.add(previous.accent)
            return replace(previous, terms=terms, primary=ALIASES.get(color[1], color[1]))
        amount = budget[1].replace(",", "")
        if len(amount) <= 9:
            return replace(previous, max_inr=int(amount))
        raise ValueError("Budget too large.")
    if previous is not None:
        raise ValueError("Try 'only black', 'set budget to 2000', or /reset for a new search.")
    parsed = parse_query(text)
    if not parsed.terms and not parsed.has_filters():
        raise ValueError("Enter keywords or a supported filter.")
    return parsed


def semantic_search(products: list[dict], index: Index, query: Query) -> list[tuple[dict, float]]:
    """Keep known catalogue words mandatory and use embeddings for unfamiliar wording."""
    if not query.terms and not query.has_filters():
        return []
    import semantic

    required = query.terms.intersection(index)
    positions = [i for i, product in enumerate(products)
                 if query.accepts(product) and all(i in index[t] for t in required)]
    words = [word for word in query.ordered_terms if word in query.terms]
    return semantic.rank(products, positions, " ".join(words))


def fuse_ranks(*lists: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
    """Reciprocal rank fusion. Equal scores share the first position of a tie."""
    scores: Counter[str] = Counter()
    items = {}
    for ranking in lists:
        previous = None
        for position, (product, score) in enumerate(ranking, 1):
            if score != previous:
                rank = position
                previous = score
            pid = product["id"]
            items[pid] = product
            scores[pid] += 1 / (60 + rank)
    return [(items[pid], score) for pid, score in scores.most_common()]


def hybrid_search(products: list[dict], index: Index, query: Query) -> list[tuple[dict, float]]:
    semantic_hits = semantic_search(products, index, query)
    # Unknown words still inform MiniLM but cannot contribute lexical evidence.
    known = query.terms.intersection(index)
    if not known:
        return semantic_hits
    lexical = rank_bm25(products, index, replace(query, terms=known))
    return fuse_ranks(semantic_hits, lexical)


def display(products: list[dict], index: Index, query: Query,
            args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if args.explain:
        parsed = query
        if parsed.max_inr is not None:
            print(f"Maximum price: ₹{parsed.max_inr}")
        if parsed.max_grams is not None:
            operator = "<=" if parsed.inclusive_weight else "<"
            print(f"Weight: {operator} {parsed.max_grams:g} g")
        if parsed.excluded:
            print(f"Exclude primary or accent: {parsed.excluded}")
        if parsed.primary and not parsed.accent:
            print(f"Primary color: {parsed.primary}")
        if parsed.accent:
            print(f"Primary: {parsed.primary}, accent: {parsed.accent}")
        for term in sorted(parsed.terms):
            ids = [products[i]["id"] for i in sorted(index.get(term, set()))]
            print(f"{term}: {', '.join(ids) or '(none)'}")
    if args.rank in {"semantic", "hybrid"}:
        try:
            retrieve = hybrid_search if args.rank == "hybrid" else semantic_search
            results = retrieve(products, index, query)
        except ImportError:
            parser.error("Use .venv/bin/python and install requirements-semantic.txt")
        except FileNotFoundError as error:
            parser.error(str(error))
    elif args.rank == "bm25":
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
    if query.preferences:
        results.sort(key=lambda pair: preference_score(pair[0], query), reverse=True)
        if args.explain:
            print("Preferences:", ", ".join(f"{k}={v}" for k, v in query.preferences))
    if not results:
        print("No matches or unsupported query.")
    for item, score in results:
        prefix = "" if score is None else f"{score:.3f}  "
        if args.explain and query.preferences:
            prefix = f"preference={preference_score(item, query):.2f} " + prefix
        print(f"{prefix}{item['id']}  {item['name']}  {item['description']}  ₹{item['price_inr']}  {item['weight_grams']}g")


def main() -> None:
    parser = argparse.ArgumentParser(description="Match all keywords in available frames.")
    parser.add_argument("query", nargs="*")
    parser.add_argument("--studio", action="store_true", help="use the 10,000-row synthetic CSV")
    parser.add_argument("--chat", action="store_true", help="refine a search interactively")
    parser.add_argument("--explain", action="store_true", help="show each keyword's product IDs")
    parser.add_argument("--rank", choices=["catalogue", "tfidf", "bm25", "semantic", "hybrid"], default="catalogue")
    parser.add_argument("--k1", type=float, help="BM25 repetition parameter (default 1.2)")
    parser.add_argument("--b", type=float, help="BM25 length normalization (default 0.75)")
    args = parser.parse_args()
    if args.rank != "bm25" and (args.k1 is not None or args.b is not None):
        parser.error("--k1 and --b require --rank bm25")
    if not args.query and not args.chat:
        parser.error("provide a query or use --chat")
    products = list(load()) if args.studio else json.loads(CATALOGUE.read_text())
    index = build_index(products)
    state = None
    if args.query:
        initial = " ".join(args.query)
        try:
            state = next_turn(None, initial) if args.chat else parse_query(initial)
        except ValueError as error:
            parser.error(str(error))
    if state is not None:
        display(products, index, state, args, parser)
    if not args.chat:
        return
    print("Search, then try 'only black' or 'set budget to 2500'. /reset starts over. /quit exits.")
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text == "/quit":
            break
        if text == "/reset":
            state = None
            print("Search cleared.")
            continue
        try:
            state = next_turn(state, text)
        except ValueError as error:
            print(error)
            continue
        display(products, index, state, args, parser)


if __name__ == "__main__":
    main()
