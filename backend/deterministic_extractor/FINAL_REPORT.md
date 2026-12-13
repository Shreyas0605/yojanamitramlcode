# Independent Deterministic Extractor — Final Run Report

## Run identity and completion

- Catalogue: `data/scheme_catalog.json.gz`
- Catalogue SHA-256: `cd369b746bc819201ec9b6ecc5747666c808cba354cd9d13d22a4a8e6c889982`
- Extractor version: `0.5.0`
- Schemes in source: **4,411**
- Schemes processed: **4,411**
- Per-scheme failures: **0**
- Run state: **complete and resumable**; checkpoint contains all 4,411 processed IDs.
- Runner-reported duration: **160.566 seconds** (about 184 seconds wall time including process startup/output).
- Output directory: `deterministic_extractor/output/0.5.0_cd369b746bc8/`
- All seven output JSON SHA-256 values match `extraction_manifest.json`.

This is an independent, standard-library Python data-processing package. It does not call AI services, modify production code/configuration, write to the production database, or feed results into the matching engine. The production database and attribute catalog were read-only references.

## Extraction totals

- Source statements examined: **257,326**
- Atomic condition/evidence records written: **109,343**, with unique condition IDs.
- Eligibility condition records by source classification: **19,407 `eligibility_condition` + 30,733 `eligibility_condition_candidate`**.
- Other source classifications: **1,671 exclusions, 556 exception-classified records, 568 priority conditions, 10,494 existing-standard attribute references, and 21,851 ambiguous records requiring review**. A further 24,063 subordinate logic atoms have no repeated source classification; their parent condition and logic group retain the source classification.
- Kind totals: **105,600 inclusion, 2,213 exclusion, 962 exception, and 568 priority** records. These are overlapping views of condition atoms, not additive partitions of source statements.
- Existing attribute registry read: **2,094 attributes** (110 standard, 1,984 custom).
- Distinct standard attributes used in this run: **35**.
- Proposed custom attributes: **13 unique proposals**; proposals remain pending review.
- Repeated custom-attribute proposal occurrences deduplicated: **1,694**.
- Statements/candidates in the unresolved review output: **85,647**.
- Top-level legacy condition rows: **21,521**; **21,470** link to schemes in this catalogue, **51** refer to scheme IDs absent from the 4,411 source records, **0** lack a scheme ID, and **0** are orphaned due to processing failure. All 21,521 rows are preserved in `legacy_condition_comparison.json`.

`condition_count` in the manifest is the number of emitted condition atoms. `classified_condition_count` is a scheme-summary aggregate of the extractor's primary eligibility/exclusion/exception/priority counters; it is not a mutually exclusive partition of `condition_count`. Source classification and `kind` counts above are the row-level views. `unresolved_count` is intentionally high: the engine records uncertainty for review instead of treating a phrase match as a verified rule.

## Benchmark and automated checks

The fixed benchmark contains 50 hand-labelled source sentences from 50 real catalogue schemes and 50 hand-labelled linguistic stress cases. Results from `python -m deterministic_extractor.benchmark`:

| Measure | Result |
|---|---:|
| Real-scheme sentence classification accuracy | 100% |
| Real-scheme attribute recall | 84 / 84 (100%) |
| Condition precision / recall | 100% / 100% |
| Synthetic stress-case attribute recall | 100% |
| Operator, value and negation exact match | 100% |
| Negation accuracy | 100% |
| AND/OR logic accuracy | 100% (18 logic cases) |
| Condition-kind accuracy | 100% |
| Custom attribute mapping / deduplication | 100% / 100% |
| Benchmark evidence validation errors | 0 |

The benchmark is a small, curated quality gate, not an unbiased estimate of accuracy across all 4,411 schemes or all possible language. Full-catalogue unresolved counts and the limitations below matter more than the perfect score on this sample.

All **14 automated tests passed**, including evidence traceability, read-only legacy comparison, resumable checkpoint behavior, gzip catalogue streaming, age-range/comparator handling, income-period distinction, certificate/land distinctions, list-valued fields, and the 50-scheme benchmark gate.

## Representative records

- **Simple condition:** the Jan Dhan Yojana eligibility sentence “The applicant must be a citizen of India” is retained with scheme ID, source field/sentence, span, mapped `is_citizen` attribute and review state.
- **Exception logic:** Jan Dhan's “Individuals already holding a full KYC compliant, standard bank account, unless they specifically request conversion to a Basic Savings Bank Deposit Account...” is represented with an `unless` logic expression and the exception text retained.
- **Custom proposal:** `x_certificate_holding` is proposed as a pending-review certificate attribute with source scheme references; it is not automatically approved or written into the existing registry.
- **Uncertain statements:** source sentences with unsupported or ambiguous meanings are retained in `unresolved_conditions.json` with their evidence and reason for review.

## Limitations and safe use

The parser is deterministic and conservative. It does not perform full dependency parsing, multilingual extraction, legal interpretation, or semantic entailment. A parsed `AND`/`OR`/exception tree is a syntactic candidate and may still need human verification, especially for nested or long legal clauses. Existing structured rules and legacy conditions are preserved as comparison evidence; textual overlap does not establish correctness. Custom attributes are proposals, not approved schema changes.

Treat these files as an independent audit and review dataset. Do not load them into production eligibility matching without a separate scheme-by-scheme validation and approval process.

## Reproduce or resume

From the repository root:

```powershell
py -3 -X utf8 -m unittest discover -s deterministic_extractor/tests -v
py -3 -X utf8 -m deterministic_extractor.benchmark
py -3 -X utf8 -m deterministic_extractor.runner --input data/scheme_catalog.json.gz --output-dir deterministic_extractor/output --checkpoint-every 50 --retry-limit 2
```

The same input hash and extractor version resumes from the existing checkpoint and skips completed scheme IDs. The completed run is under `deterministic_extractor/output/0.5.0_cd369b746bc8/`.
