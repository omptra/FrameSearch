# Development roadmap

## Local prototype

- Synthetic catalogue, keyword scan, inverted index, TF-IDF and BM25.
- Structured constraints, soft preferences and controlled follow-up phrases.
- MiniLM text similarity, CLIP image retrieval and reciprocal rank fusion.
- FastAPI, local web interface, reference photos and traceable automatic routing.
- Development benchmarks and desktop and mobile browser smoke tests.

## Evidence needed next

1. Source licensed photos of real frames, record their provenance and map them to verified attributes. Keep the synthetic cases for regression tests.
2. Label unseen text and reference-image queries independently. Measure ranking quality, empty results and constraint violations separately.
3. Inspect errors where fixed routing fails. Test a planning agent only if cases need dynamic tool selection. Compare it to Auto on task success, latency and cost.
4. Revisit storage and vector indexing when catalogue scale or observed timing warrants it.
