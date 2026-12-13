# Search experiments

Run these commands from the project root after [setup](../README.md#run-the-web-app).

## Run the keyword baseline

```sh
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

The leading number in ranked mode is a score for this query. Higher scores appear first. Catalogue order breaks ties. See [the scoring example](EVALUATION.md) for why all brown frames tie.

## Experiment with BM25

```sh
python search.py --rank bm25 --b 0 black
python search.py --rank bm25 --b 0 brown
python search.py --rank bm25 brown
```

Use `--k1` (default 1.2) to control how much repetition helps. At zero, each matched term contributes its rarity weight just once. Use `--b` (default 0.75) to adjust length normalization from zero to one. Compare the order within each run. The scores have different scales across ranking methods.

Run `python evaluate.py` to compare all three orderings on the [synthetic color benchmark](EVALUATION.md).

## Filter by price

```sh
python search.py --explain "round under ₹2,000"
python search.py --rank bm25 "round up to ₹2,000"
```

End the query with one whole-rupee cap. “Under” and “below” exclude the limit. “Up to” and “₹2,000 or less” include it. All ranking modes filter before scoring. Price-only queries keep catalogue order. Ranges are unsupported.

## Combine attributes

```sh
python search.py --explain "titanium under 13 grams and under ₹1500 without black"
python search.py "gold accents on green frames"
```

Add one trailing weight limit (g or grams), one price cap and one color exclusion in any order. “Under” and “below” are strict. “Up to” includes the boundary. Exclusions check both colors. The accents pattern specifies which color goes where. Rectangular and rectangle match the same keyword, as do gray and grey.

## Refine a search

Run `python search.py --chat` and enter these lines in order.

```text
round up to ₹2,000
only black
raise the budget to ₹2,500
/reset
/quit
```

This rule-based session supports primary color changes and inclusive budget replacements (set, raise or lower). Each turn searches the full catalogue with the updated constraints. Use /reset before starting an unrelated search. History lasts only until reset or exit.

## Try soft preferences

```sh
python search.py --explain "under 1500, preferably pink"
python search.py --explain "light oval frames, ideally silver"
python search.py --explain "something between round and square, preferably brownish, under 2000"
```

The CLI sorts eligible products by preference points, using the selected keyword ranking to break ties. Alternatives remain visible. Supported phrases are listed in `SOFT_PATTERNS` in search.py. Matching uses catalogue labels and weights, without image analysis.

## Optional local semantic search

For a fresh Python 3.12 virtual environment, install the CPU dependencies and download the checksum-verified MiniLM files once.

```sh
.venv/bin/python -m pip install -r requirements-semantic.txt
bash setup_model.sh
.venv/bin/python search.py --rank semantic "vintage titanium under 1500 without black"
```

Queries run locally. Recognized catalogue words remain mandatory. Unfamiliar words influence cosine similarity instead of blocking retrieval. The CLI returns every eligible candidate, even for weak matches. Use the default keyword mode for strict matching. Run tests with the virtual environment to include model checks.

## Hybrid ranking

With MiniLM installed, run `.venv/bin/python search.py --rank hybrid "vintage titanium under 1500 without black"`. Known keywords stay mandatory. BM25 scores those keywords while MiniLM also sees unfamiliar words. If no keywords are recognized, the CLI uses semantic scores alone.
