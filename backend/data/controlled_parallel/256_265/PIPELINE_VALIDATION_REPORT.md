# Pipeline Validation Report — Scope 256_265_parallel

Generated: 2026-12-03T09:39:08.644913+00:00  

This report is generated from the live models, the 8-layer validator, the exception dispositions and the engine validation. It is not hand-maintained.

## Scope and accounting

- Schemes: **10**; catalogue order preserved: **True**
- Eligibility requirements: **96**; procedural/moved: **3**; traceability-linked: **99**
- Accounting check (eligibility + procedural = linked): **True**

## Layer status

| Layer | pass | warn | fail |
|---|---|---|---|
| source_integrity | 2 | 8 | 0 |
| requirement_integrity | 5 | 5 | 0 |
| attribute_integrity | 4 | 5 | 1 |
| logic_integrity | 10 | 0 | 0 |
| evidence_integrity | 10 | 0 | 0 |
| questionnaire_integrity | 10 | 0 | 0 |
| engine_integrity | 10 | 0 | 0 |
| artifact_integrity | 10 | 0 | 0 |

Hard failures fail structural validation. Any review finding keeps the scheme in review; only high-confidence schemes with an empty review queue are semantically verified and publishable.

## Confidence

| Label | Schemes |
|---|---|
| blocked | 1 |
| high | 2 |
| medium | 7 |

- Structurally valid schemes: **9/250**

- Semantically verified / publishable schemes: **0/250**

## Review queue (machine-readable)

Total review entries: **60**

Statement-reference integrity: **0 invalid of 37 statement-level findings**

| Issue | Entries |
|---|---|
| eligibility_statements_unrepresented | 37 |
| threshold_in_boolean_name | 11 |
| non_eligibility_in_tree | 5 |
| duplicate_verbatim_conditions | 2 |
| semantic_incompatible | 2 |
| duration_unit_mismatch | 1 |
| exclusion_framed_evidence | 1 |
| threshold_not_in_evidence | 1 |

Statement-level findings include stable source ids, exact source text and section/index. Scheme-level findings are explicitly marked and do not fabricate a statement reference. Review proposals are not claims of correctness.

## Exception dispositions (scope 256_265_parallel)

| Disposition | Count |
|---|---|

| Check | Dispositions |
|---|---|

## Engine correctness

- Engine eligibility cases: **279/279 pass**

- MET / NOT_MET / UNKNOWN, boundary, alternative-pathway, contradictory and empty-profile cases are part of the generated engine suite.

## Tests

- Test results are recorded in the final task report.

- Systemic regression tests: `tests/test_pipeline_hardening.py`; scheme-repair regression tests: `tests/test_scope250_repairs.py`.


## Remaining review items

- 60 machine review entries across this batch; see the review queue table and BATCH_EXTRACTION_AUDIT.md.

- Deterministic-source schemes are source-grounded but review-required; no scheme in this batch is promoted to the trusted catalogue by this audit.
