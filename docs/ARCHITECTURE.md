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
