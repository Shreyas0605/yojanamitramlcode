# Pipeline Validation Report — Scope 251_265_fix4

Generated: 2026-12-03T17:46:19.224408+00:00  

This report is generated from the live models, the 8-layer validator, the exception dispositions and the engine validation. It is not hand-maintained.

## Scope and accounting

- Schemes: **15**; catalogue order preserved: **True**
- Eligibility requirements: **105**; procedural/moved: **3**; traceability-linked: **108**
- Accounting check (eligibility + procedural = linked): **True**

## Layer status

| Layer | pass | warn | fail |
|---|---|---|---|
| source_integrity | 2 | 13 | 0 |
| requirement_integrity | 11 | 4 | 0 |
| attribute_integrity | 9 | 6 | 0 |
| logic_integrity | 15 | 0 | 0 |
| evidence_integrity | 15 | 0 | 0 |
| questionnaire_integrity | 15 | 0 | 0 |
| engine_integrity | 15 | 0 | 0 |
| artifact_integrity | 15 | 0 | 0 |

Hard failures fail structural validation. Any review finding keeps the scheme in review; only high-confidence schemes with an empty review queue are semantically verified and publishable.

## Confidence

| Label | Schemes |
|---|---|
| high | 2 |
| medium | 13 |

- Structurally valid schemes: **15/250**

- Semantically verified / publishable schemes: **0/250**

## Review queue (machine-readable)

Total review entries: **88**

Statement-reference integrity: **0 invalid of 61 statement-level findings**

| Issue | Entries |
|---|---|
| eligibility_statements_unrepresented | 61 |
| threshold_in_boolean_name | 15 |
| non_eligibility_in_tree | 9 |
| duration_unit_mismatch | 2 |
| threshold_not_in_evidence | 1 |

Statement-level findings include stable source ids, exact source text and section/index. Scheme-level findings are explicitly marked and do not fabricate a statement reference. Review proposals are not claims of correctness.

## Exception dispositions (scope 251_265_fix4)

| Disposition | Count |
|---|---|

| Check | Dispositions |
|---|---|

## Engine correctness

- Engine eligibility cases: **388/388 pass**

- MET / NOT_MET / UNKNOWN, boundary, alternative-pathway, contradictory and empty-profile cases are part of the generated engine suite.

## Tests

- Test results are recorded in the final task report.

- Systemic regression tests: `tests/test_pipeline_hardening.py`; scheme-repair regression tests: `tests/test_scope250_repairs.py`.


## Remaining review items

- 88 machine review entries across this batch; see the review queue table and BATCH_EXTRACTION_AUDIT.md.

- Deterministic-source schemes are source-grounded but review-required; no scheme in this batch is promoted to the trusted catalogue by this audit.
