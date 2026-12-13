# Evaluation protocol

Use only query text and any preceding conversation as search input. The other fields are answer keys. Each follow-up stores the full resolved conditions so missing context can be detected.

- Q01–Q18 have exhaustive, unordered expected sets. Compare returned IDs with the complete set before applying display limits. Q06 and Q07 must return nothing.
- Q19–Q22 have illustrative preferred products. Unlisted eligible products are unjudged. Review these cases manually until the catalogue has complete relevance grades.
- All queries require stock. Excluding a color covers both main and accent colors. A requested primary color checks only the main one.

The tests independently compare annotated constraints with catalogue fields. They cannot decide whether a human would agree with the interpretation of “light” or “somewhat round.”

## Future measurements

Count hard violations per returned item and report empty answers separately to catch an engine that returns nothing. For fully judged nonempty queries, measure precision and recall at five, plus reciprocal rank of the first relevant result. Add NDCG at five for graded relevance. Record median and p95 query times with hardware, warmup and repetition counts.

Freeze catalogue and query versions across keyword, semantic and hybrid runs. Add unseen queries before making generalization claims. The synthetic catalogue repeats wording and associates particular materials with shapes, which can make retrieval look easier than it is.

## First keyword scan

Passing each raw query Q01–Q18 independently to search and comparing unordered ID sets yielded six exact sets. Q05, Q11, Q12 and Q16 returned the expected products. Q06 and Q07 matched empty sets, but Q07 only did so because digits are unsupported. This is a diagnostic across mixed tasks, including follow-ups without context. It does not establish price parsing or ranking quality.

## Normalized keyword search

With the same exact-set check, seven of eighteen queries matched. Q13 now finds FS029 because “aviators” maps to “aviator”. The scan and index return identical ordered results on all 22 queries. The gain comes from normalization. No latency comparison has been made.
