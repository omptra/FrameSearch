"""Exact keyword baseline for the synthetic FrameSearch catalogue."""
import argparse
import json
import re
from pathlib import Path

CATALOGUE = Path(__file__).parent / "data" / "products.json"
FIELDS = ("name", "description", "brand", "shape", "primary_color",
          "secondary_color", "color_shade", "transparency", "material", "rim_type")


def tokenize(text: str) -> set[str]:
    """Split hyphens and underscores alike, preserving whole words."""
    return set(re.findall(r"[^\W_]+", text.casefold()))


def search(products: list[dict], query: str) -> list[dict]:
    terms = tokenize(query) - {"frame", "frames", "glasses"}
    # Fail closed on unsupported numbers and exclusions, including punctuation.
    if not terms or re.search(r"[\d₹<>]", query) or terms & {"no", "not", "without", "exclude"}:
        return []

    results = []
    for product in products:
        if not product["available"]:
            continue
        text = " ".join(product[field] or "" for field in FIELDS)
        if terms <= tokenize(text):
            results.append(product)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Match all keywords in available frames.")
    parser.add_argument("query", nargs="+")
    query = " ".join(parser.parse_args().query)
    products = json.loads(CATALOGUE.read_text())
    results = search(products, query)
    if not results:
        print("No keyword matches. Numeric filters and exclusions are unsupported.")
    for item in results:
        print(f"{item['id']}  {item['name']}  {item['description']}  ₹{item['price_inr']}")


if __name__ == "__main__":
    main()
