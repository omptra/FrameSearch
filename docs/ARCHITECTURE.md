# Catalogue design

Each record in `data/products.json` represents a purchasable variant. Keep its ID stable when editing descriptions. Two variants of the same design can differ in color, availability and price.

| Fields | Meaning |
| --- | --- |
| id, name, brand, description | Unique FS identifier and searchable display text |
| price_inr, available | Positive whole rupees and a boolean stock flag |
| shape, material, rim_type | Lowercase labels with underscores between words. Material describes the frame front. |
| primary_color, secondary_color, color_shade | Main color, optional accent and optional shade of the main color |
| transparency | Opaque, translucent or transparent frame front, independent of the lenses |
| weight_grams, frame_width_mm | Positive measurements for the complete frame |
| image_path | Null until licensed images are available |

A missing shade means unspecified. Never infer a precise transparency percentage from the label. The single shape field loses detail about mixed shapes. Start with explicit labels and collect failure cases before designing finer attributes.

## Planned search flow

Read JSON into memory. Parse the query into mandatory conditions, preferences and remaining terms. Determine eligibility independently of textual relevance. Rank eligible candidates and expose which fields matched. Keep evaluation annotations outside the search input.

A linear scan is easy to inspect for 50 products. Compare an inverted index against that reference before introducing database or vector infrastructure.

## Inverted index

The CLI builds an in-memory map from normalized terms to sets of available catalogue positions. It intersects the smallest sets first and sorts the surviving positions to restore catalogue order. The reference scan shares the tokenizer and eligibility rules. Both methods require every query keyword.

Reuse the index only with the same unchanged product list. Rebuild after edits, reordering or stock changes. Each CLI invocation pays the build cost, so repeated lookups in one process are the useful case for future timing comparisons.

## Local application

FastAPI serves a static HTML, CSS and JavaScript client. The browser sends up to 12 turns and an optional base64 image to POST /api/search. The server reconstructs state for each request. GET /frames/{id}.png renders a catalogue illustration on demand. The image_path field remains reserved for real product photos.

Auto tries exact keyword retrieval first and selects hybrid text retrieval on a miss when eligible products remain. With a photo it selects CLIP similarity or multimodal fusion depending on the presence of text. The UI exposes the selected steps. This bounded policy gives a comparison point for future planning experiments.

MiniLM represents text in 384 dimensions. CLIP represents images and text in a shared 512-dimensional space. Compare normalized vectors inside each model and combine their result ranks using reciprocal rank fusion. Only synthetic image vectors and catalogue text vectors are cached. At this scale exhaustive similarity scans fit in memory.

## Studio catalogue

The generator samples unique combinations of frame shape, material, compatible rim, finish and thickness. Style IDs group five colorways. Each design ID identifies one colorway shared by small and large sizes. Each SKU has its own width, weight and simulated availability. Both sizes share a single illustration and the same learned vectors. Explicit size keywords filter the underlying SKUs.

The CSV stores attributes. The illustration renderer produces PNGs on demand. A local NumPy archive stores normalized MiniLM and CLIP vectors keyed by design ID. Changing the CSV, generator or illustration code changes the cache key. Rebuild manually after changing the models or preprocessing. The API ranks the full eligible set before slicing each page.

These artificial correlations are intentional test fixtures. Neither the style count nor the row count measures the number of distinct real-world designs.

## Interactive viewer

The landing screen and product dialog share a single Three.js renderer. Switching views rebuilds the model from the shape, rim, material, color, thickness and aspect ratio. Meshes are procedural illustrations. The catalogue image index still uses the original PNGs so changing the viewer does not change retrieval scores.
