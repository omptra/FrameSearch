# FrameSearch

An independent learning project exploring eyewear search. The first milestone is a controlled catalogue and a set of questions that a future search engine should answer.

## Start here

With Python 3.10 or newer, run from the project root.

```sh
python3 -m unittest discover -s tests -v
```

No packages, credentials or model downloads are required. The tests check data consistency. Separate keyword tests exercise the linear scan.

## Try a boundary case

Compare Q01 and Q02 in [the queries](data/queries.json). Then find FS003 in [the catalogue](data/products.json). This round frame costs exactly ₹2,000. Changing “under” to “up to” admits one additional frame. A keyword search that drops both phrases loses that distinction.

All 50 products are fictional. The 22 examples include follow-ups, unavailable products, ambiguous preferences and empty answers.

- [Product schema and design](docs/ARCHITECTURE.md)
- [Evaluation methodology](docs/EVALUATION.md)
- [Development roadmap](docs/ROADMAP.md)

## Run the keyword baseline

```sh
python3 -m venv .venv
source .venv/bin/activate
python search.py brown round
python search.py "cat-eye pink"
```

The indexed search requires every distinct keyword, skips unavailable items and preserves catalogue order. It ignores “frame”, “frames” and “glasses”. Run `python search.py --explain "silver aviators"` to see which IDs match each word. A small alias table maps known plurals to the same tokens as their singular forms.

## Compare ranking with catalogue order

```sh
python search.py black
python search.py --rank tfidf --explain black
python search.py --rank tfidf brown
```

The leading number in ranked mode is a score for this query. Higher scores appear first. Catalogue order breaks ties. See [the scoring example](docs/EVALUATION.md) for why all brown frames tie.

## Experiment with BM25

```sh
python search.py --rank bm25 --b 0 black
python search.py --rank bm25 --b 0 brown
python search.py --rank bm25 brown
```

Use `--k1` (default 1.2) to control how much repetition helps. At zero, each matched term contributes its rarity weight just once. Use `--b` (default 0.75) to adjust length normalization from zero to one. Compare the order within each run. The scores have different scales across ranking methods.

Run `python evaluate.py` to compare all three orderings on the [synthetic color benchmark](docs/EVALUATION.md).

## Filter by price

```sh
python search.py --explain "round under ₹2,000"
python search.py --rank bm25 "round up to ₹2,000"
```

End the query with one whole-rupee cap. “Under” and “below” exclude the limit. “Up to” and “₹2,000 or less” include it. All ranking modes filter before scoring. Price-only queries keep catalogue order. Ranges and conversational changes are unsupported.

## Combine attributes

```sh
python search.py --explain "titanium under 13 grams and under ₹1500 without black"
python search.py "gold accents on green frames"
```

Add one trailing weight limit (g or grams), one price cap and one color exclusion in any order. “Under” and “below” are strict. “Up to” includes the boundary. Exclusions check both colors. The accents pattern specifies which color goes where. Rectangular and rectangle match the same keyword, as do gray and grey.
