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

The scan requires every distinct keyword, skips unavailable items and preserves catalogue order. It ignores “frame”, “frames” and “glasses”. Try “silver aviators” and “silver aviator” to see where exact word matching fails. Use descriptive keywords only. The baseline rejects digits and common exclusions and has no general constraint parser.
