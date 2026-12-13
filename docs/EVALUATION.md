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

## TF-IDF experiment

Use raw term frequency across searchable fields. For each distinct query word, multiply its occurrence count in the product by ln(available products / available products containing the word). Sum those contributions over the query. Only products matching every term qualify.

For “black”, 12 of 45 available products match. FS002 repeats the word in the name, description and primary color, scoring 3 × ln(45/12) ≈ 3.965. FS007 mentions it only as an accent, scoring 1.322. For “brown”, all nine matches have three occurrences and score 4.828.

This apparent preference for primary colors depends on duplicated catalogue wording. Changing a description can change the score without changing the frame. The exact-set checks cannot measure ranking quality. Collect graded judgments before comparing ranking methods.

## BM25 experiment

Keep the exact candidate set. For each unique query word, let f be its frequency in a record, L the record length divided by mean available record length, N the available count and df the number of available records containing the word. Sum these contributions.

```text
weight = ln(1 + (N - df + 0.5) / (df + 0.5))
contribution = weight × f × (k1 + 1) / (f + k1 × (1 - b + b × L))
```

With b set to zero and k1 at 1.2, three mentions of “black” earn 1.57 times the contribution of one mention. Raw TF-IDF gives a factor of three. With length held fixed, the frequency multiplier approaches 2.2 as repetitions increase.

All nine “brown” results tie at b = 0. At b = 0.75, FS015 scores 2.519 and FS001 scores 2.486. The single token “rimless” takes less space than “full_rim”, which splits into two. That difference has no obvious bearing on color relevance. Keep catalogue order as the default until graded judgments support a change.

This educational implementation recomputes record lengths per query. Cache lengths at index construction before evaluating repeated-query performance.

## Synthetic color benchmark

Run `python evaluate.py`. The separate color judgments cover black, gold and brown. Assume the shopper prefers the primary color (grade 2) over accents (1). Other products receive 0. Precision and recall at five and full-list reciprocal rank count only primary matches. Precision always divides by five. NDCG at five uses both grades with exponential gain. Each query has equal weight.

Catalogue order scored 0.771 mean NDCG@5. Both rankers scored 1.000. Primary colors recur in the generated descriptions, so this small diagnostic favors repetition. It cannot establish general relevance or justify choosing a default.

## Price caps

The raw Q01–Q18 comparison now matches 11 exact sets. Q01, Q02, Q14 and Q18 gained correct results. Q07 now applies the strict cap and still returns no matches. The price parser supports one trailing whole-rupee cap.

## Attribute filters

The raw Q01–Q18 comparison matches 16 exact sets after adding gram limits, exclusions, accent roles and aliases. Q03 and Q04 require prior context. This measures coverage on development examples only.

## Session evaluation

With previous turns supplied, all 18 exact development cases match. Q03 narrows Q02 to FS002. Q04 adds FS036 when the budget increases. Run `python -m unittest discover -s tests` to reproduce this check. The four subjective cases are excluded.

## Soft preferences

Q19–Q22 are development examples. The listed products appear first in the supplied order on all four. Other products are unjudged, so this check does not establish general ranking quality.

The CLI assigns two points for a preferred shape or primary color, one for neighboring shapes, one each for matching shade and transparency, and zero to one for low weight (linear from 30 g to 10 g, clipped). These are hand-set assumptions. “Light oval” means low weight here. “Slightly transparent” maps to translucent. Only explicitly recognized phrases are supported.

## Semantic diagnostic

The optional text ranker uses quantized all-MiniLM-L6-v2, masked mean pooling and normalized 384-dimensional vectors. Product vectors are cached within the process. Test “circular glasses under 2000” against the keyword baseline. The scan found no matches. Semantic retrieval returned eligible candidates, but only the third of its first five had shape round. This is a known failure on the synthetic catalogue. This case exercises MiniLM alone.

## Hybrid ranking

Each ranking contributes 1 / (60 + position), starting at position one. Tied scores share their first position. For “vintage titanium under 1500 without black”, full-query BM25 found no results. MiniLM ranked FS038 then FS012. Hybrid ranked FS038 then FS013. No vintage labels exist to judge which is better.

## Local routing benchmark

Run `.venv/bin/python benchmark.py` with the models installed. The table records one CPU run on the synthetic catalogue. Each mode warmed up before three repetitions of 18 contextual exact cases and four extra probes. Times cover 66 in-process retrieval calls per mode and exclude startup, HTTP and browser rendering.

| Mode | Exact sets | Nonempty probes | p50 ms | p95 ms |
|---|---:|---:|---:|---:|
| Keywords | 18/18 | 0/4 | 0.39 | 0.93 |
| Hybrid | 18/18 | 3/4 | 3.16 | 3.66 |
| Multimodal | 18/18 | 3/4 | 12.49 | 29.63 |
| Auto | 18/18 | 3/4 | 1.10 | 2.97 |

One probe has no affordable items. All probe results respected the price caps. Coverage alone says nothing about styling accuracy. The exact cases share eligibility rules across modes. No independent test set or human grades exist yet.

The CLIP self-match test retrieved FS001 first from its own illustration. For the unfiltered CLIP text prompt “round brown”, none of the first three illustrations were round. The web app enforces recognized catalogue words before visual ranking. Collect permitted product photos and independent judgments before claiming real-world performance.

## Studio validation

The 18 exact cases and four preference examples remain tied to the original catalogue. Studio tests check deterministic generation, compatible attributes, sizes, eligibility, pagination, vector dimensions and an image self-match. A search for the same frame image can match either size. No independent relevance labels exist for Studio.
