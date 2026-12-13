# FrameSearch

Search eyewear by description or reference photo, refine the results in conversation, and rotate a frame in 3D. FrameSearch runs locally and lets you compare keyword, semantic, and visual retrieval on the same catalogue.

![FrameSearch home screen with interactive blue glasses, color swatches and a search bar](docs/preview.jpg)

[Search experiments](docs/SEARCH.md) · [Architecture](docs/ARCHITECTURE.md) · [Evaluation](docs/EVALUATION.md) · [Roadmap](docs/ROADMAP.md)

## Try it in a terminal

The keyword search needs only Python 3.12 and the files in this repository.

```sh
git clone https://github.com/omptra/FrameSearch.git
cd FrameSearch
python3.12 search.py --explain "round under ₹2,000"
python3.12 search.py --explain "round up to ₹2,000"
```

Look for **FS003**. It costs exactly ₹2,000, so it appears only in the second search. The parser applies the price limit before ranking.

## Run the web app

Tested on x86-64 Linux with Python 3.12, Cairo, Bash, curl and sha256sum. Run these commands from the repository root. The first setup downloads quantized MiniLM and CLIP models, verifies their checksums and builds the Studio index. Indexing takes several minutes on CPU.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash setup_model.sh
bash setup_clip.sh
python studio_vectors.py
python -m uvicorn api:app --host 127.0.0.1 --port 8621
```

Open **[FrameSearch on localhost](http://127.0.0.1:8621/)**. On subsequent runs, activate the environment and run just the Uvicorn command. Search runs locally without API keys.

| Try this | What to look for |
| --- | --- |
| Search `round up to 2000`, then `only black`, then `raise budget to 2500` | The shape and color stay active when the budget changes. |
| Search `under 1500, preferably pink` | Pink frames rank first. Other colors remain eligible within budget. |
| Choose **Find similar** or upload a photo | CLIP compares the reference with catalogue illustrations. |
| Open a product and choose **View in 3D** | Drag to rotate, use the arrow keys or press Home to reset. |
| Select the heart on a frame | Saved frames persist in that browser and origin. |

The camera accepts still PNG, JPEG and WebP files up to 5 MB and 12 megapixels. The app processes uploads in memory. The 3D previews are approximate and cannot predict fit. Browsers without WebGL 2 show a static illustration.

## How retrieval works

In **Auto** mode, FrameSearch chooses a retrieval path based on the input. If no frames satisfy the hard constraints, the search returns an empty result.

```mermaid
flowchart TD
    A["Search or follow-up"] --> B["FastAPI · Resolve conversation history"]
    B --> C["Apply availability, constraints and known keywords"]
    D[("Catalogue and keyword index")] --> C
    C --> E{"Eligible frames?"}
    E -->|No| F["No matches"]
    E -->|Yes| G{"Search input"}
    G -->|Text| H["BM25 keyword search"]
    H -->|Matches| R["Apply soft preferences"]
    H -->|No exact match| I["MiniLM plus any known keywords"]
    I --> R
    G -->|Photo| J["CLIP image similarity"]
    J --> R
    G -->|Photo and text| K["Fuse CLIP, MiniLM and keyword ranks"]
    K --> R
    G -->|Filters only| R
    R --> L["Apply UI filters, sort and paginate"]
    L --> M["Browse frames and open 3D previews"]
```

1. **Parse and filter.** [search.py](search.py) recognizes price and weight limits, color exclusions and preferences. Follow-ups can replace a budget or primary color.
2. **Select a search method.** [engine.py](engine.py) tries BM25 for text and can fall back to hybrid search when exact keywords miss. A reference photo activates visual retrieval. Open **How results were selected** to inspect the route.
3. **Compare and rank.** [MiniLM](semantic.py) embeds text and [CLIP](visual.py) embeds images and text. Each model compares normalized vectors in its own space. Reciprocal rank fusion combines ranked lists. Soft preferences reorder eligible results.
4. **Explore.** [FastAPI](api.py) serves the catalogue and a [JavaScript frontend](web/) with filters, sorting, pagination and a Three.js viewer.

## Data and limitations

Both catalogues are **synthetic**. Prices, stock, product names and dimensions are fictional. The repository contains no retailer photos or scraped listings.

| Catalogue | Contents | Used by |
| --- | --- | --- |
| [Studio CSV](data/studio.csv) | 1,000 styles × 5 colors × 2 sizes = 10,000 variants | Web default, CLI with `--studio` |
| [Original catalogue](data/products.json) | 50 products and [22 development queries](data/queries.json) | CLI default and regression tests |

The two sizes share an illustration and vectors. Running `python catalogue.py` replaces the CSV using a fixed seed. Rebuild vectors with `python studio_vectors.py` after changing the catalogue or renderer. Model files and indexes stay in the ignored virtual environment.

All four retrieval modes matched the expected sets for 18 exact development cases with conversation history. The other four queries have illustrative preferences. These checks do not establish relevance on real photos or unseen queries. See [benchmark results and known failures](docs/EVALUATION.md).

## Development

With the virtual environment active and both models installed, run the following from the project root.

```sh
python -m unittest discover -s tests
python evaluate.py
python benchmark.py
```

**VS Code Live Server** is optional. Open the repository folder, start the **FrameSearch API** task if Uvicorn is stopped, then open `web/index.html` and click **Go Live**. The preview on [port 5500](http://127.0.0.1:5500/) uses the backend on port 8621. Restart the API after Python changes.

For desktop, mobile and WebGL smoke tests, keep the API running and use a second terminal with the environment activated and Google Chrome installed.

```sh
python -m pip install playwright==1.66.0
python tests/browser_smoke.py
python tests/webgl_smoke.py
```

Set `FRAMESEARCH_URL=http://127.0.0.1:5500` to test Live Server instead. Three.js, DM Sans and Caveat are bundled with their licenses in [web/vendor](web/vendor/).
