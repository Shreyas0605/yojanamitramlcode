# Historical rule-set backfill: report

Generated 2026-12-01 22:58 by `backfill/report.py` from `backfill/work.db`. Every number is computed from the database: none is entered by hand.

## Processing status

| | Schemes | % of active |
|---|---|---|
| Scheme records discovered | 4411 | – |
| Active (approved, processed) | 4397 | 100% |
| **Complete rule set** | **660** | 15.0% |
| of which already complete before the backfill (kept) | 564 | |
| of which completed by the backfill | 96 | |
| Review required (incomplete; never 'eligible') | 281 | 6.4% |
| Failed | 8 | 0.2% |
| Not yet processed | 3448 | 78.4% |

Manual-review list: `backfill/manual_review.csv` (289 schemes, with the reasons).

## Validation of every stored rule set

| Check | Result |
|---|---|
| Rule sets checked | 941 |
| Invalid JSON | 0 |
| Logic references to missing requirements | 0 sets |
| Evaluated by the real engine without errors | 941 (errors: 0) |
| **Incomplete set shown as eligible (safety)** | **0** |
| Requirements with source evidence | 100.0% |
| Evidence found in the scheme's own text | 99.3% |
| Requirements on an attribute missing from the registry | 0 |
| Conditional requirements whose 'applies when' fact is not registered (cannot be asked; the scheme stays 'possible', never wrongly eligible) | 13 |

## Requirements and attributes

| | Count |
|---|---|
| Requirements | 9200 |
| on standard attributes | 1962 (21.3%) |
| on custom x_ attributes | 4375 (47.6%) |
| as verbatim condition questions | 2863 (31.1%) |
| negative / exclusion operators | 63 |
| conditional (`applies_when`) | 231 |
| acquirable | 1024 |
| optional | 198 |
| AND groups / OR groups | 2479 / 480 |
| Rule sets with nested logic (3+ levels) | 385 |
| Custom attributes in registry / created by backfill | 7454 / 329 |
| New custom attributes whose label already existed (possible duplicates) | 0 |
| Custom attributes used by current sets / used by 2+ schemes | 3838 / 340 |

## Extraction quality (same pipeline and model, measured on the answer-keyed benchmarks)

The real catalogue has no answer key, so quality is the benchmark result of this exact configuration: the ym-req-v3 pipeline with NVIDIA `nemotron-3.5-super`, independently scored.

| Metric | Original benchmark (30) | Extended benchmark (27) |
|---|---|---|
| mandatory recall | 100.0% | 90.9% |
| semantic correctness of extracted | 100.0% | 95.7% |
| logic structural correctness | 100.0% | 85.2% |
| negative conditions | 100.0% | 95.0% |
| custom attributes | 100.0% | 93.7% |
| subjective handling | 100.0% | 75.0% |
| evidence traceability | 100.0% | 100.0% |
| E2E original: wrongly told eligible | 0 / 723 | |
| E2E extended: wrongly told eligible | | 21 / 1028 |

## Operations

* Provider calls recorded in the backfill's rule sets: 593; retries 31; call errors 41.
* Providers and models: nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b (589), None/None (1), nvidia_alt/nvidia/nemotron-3-ultra-550b-a55b (3).
* Cost: ₹0. This is the free NVIDIA API; no Claude or other paid API was used. Token counts are not returned in a form the pipeline records.

## Most frequent review reasons

* 49× independent verification could not be completed
* 43× an exception clause is not attached to the condition it modifies
* 24× some condition units are not represented by a requirement
* 5× verification disputes the logic: The logic tree requires ALL of [#, #,
* 4× a conditional rule could not be represented safely (#, #, #)
* 4× a conditional rule could not be represented safely (#)
* 3× verification disputes the logic: # is not included in the logic tree; 
* 3× produced invalid output: nvidia: invalid_output (- requirements.#.new_
* 3× verification disputes the logic: # and # are not eligibility condition
* 3× verification disputes the logic: # is marked as a requirement unit but
* 2× verification disputes the logic: The logic tree uses ALL of [#-#], but
* 2× verification disputes the logic: The logic tree requires ANY of [#, #,
