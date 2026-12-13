# Development roadmap

1. **Catalogue and judgments.** Validate synthetic records and example answers with the Python standard library.
2. **Keyword baseline (in progress).** The scan and inverted index agree on the example queries. Raw TF-IDF and BM25 are available. Collect graded judgments before choosing a default ranker.
3. **Constraints.** Parse price boundaries, colors and exclusions. Check exact sets and empty answers before adding soft preferences.
4. **Visual retrieval.** Collect permitted images and human judgments. Compare pretrained image-text embeddings with keyword retrieval. Start with exact similarity and measure whether indexing is needed.
5. **Hybrid search.** Fuse ranked lists by reciprocal rank. Inspect cases where the combined list loses good matches. Recheck hard constraints.
6. **Interface and conversation.** Expose the tested pipeline through an API and UI. Track refinements explicitly and test budget overrides with Q02–Q04.
7. **Agentic experiments.** Identify cases requiring dynamic tool selection. Compare against fixed workflows on success, latency and cost before adopting an agent.
