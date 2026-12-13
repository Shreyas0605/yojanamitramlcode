# Pipeline Validation Report — Scope 251_265_v2

Generated: 2026-12-03T11:24:36.568105+00:00  

This report is generated from the live models, the 8-layer validator, the exception dispositions and the engine validation. It is not hand-maintained.

## Scope and accounting

- Schemes: **15**; catalogue order preserved: **True**
- Eligibility requirements: **110**; procedural/moved: **2**; traceability-linked: **112**
- Accounting check (eligibility + procedural = linked): **True**

## Layer status

| Layer | pass | warn | fail |
|---|---|---|---|
| source_integrity | 2 | 13 | 0 |
| requirement_integrity | 10 | 5 | 0 |
| attribute_integrity | 7 | 7 | 1 |
| logic_integrity | 15 | 0 | 0 |
| evidence_integrity | 15 | 0 | 0 |
| questionnaire_integrity | 15 | 0 | 0 |
| engine_integrity | 15 | 0 | 0 |
| artifact_integrity | 15 | 0 | 0 |

Hard failures fail structural validation. Any review finding keeps the scheme in review; only high-confidence schemes with an empty review queue are semantically verified and publishable.

## Confidence

| Label | Schemes |
|---|---|
| blocked | 1 |
| high | 2 |
| medium | 12 |

- Structurally valid schemes: **14/250**

- Semantically verified / publishable schemes: **0/250**

## Review queue (machine-readable)

Total review entries: **92**

Statement-reference integrity: **0 invalid of 61 statement-level findings**

| Issue | Entries |
|---|---|
| eligibility_statements_unrepresented | 61 |
| threshold_in_boolean_name | 16 |
| non_eligibility_in_tree | 9 |
| duration_unit_mismatch | 2 |
| semantic_incompatible | 2 |
| duplicate_verbatim_conditions | 1 |
| threshold_not_in_evidence | 1 |

Statement-level findings include stable source ids, exact source text and section/index. Scheme-level findings are explicitly marked and do not fabricate a statement reference. Review proposals are not claims of correctness.

## Exception dispositions (scope 251_265_v2)

| Disposition | Count |
|---|---|

| Check | Dispositions |
|---|---|

## Engine correctness

- Engine eligibility cases: **396/396 pass**

- MET / NOT_MET / UNKNOWN, boundary, alternative-pathway, contradictory and empty-profile cases are part of the generated engine suite.

## Tests

- Test results are recorded in the final task report.

- Systemic regression tests: `tests/test_pipeline_hardening.py`; scheme-repair regression tests: `tests/test_scope250_repairs.py`.


## Remaining review items

- 92 machine review entries across this batch; see the review queue table and BATCH_EXTRACTION_AUDIT.md.

- Deterministic-source schemes are source-grounded but review-required; no scheme in this batch is promoted to the trusted catalogue by this audit.
