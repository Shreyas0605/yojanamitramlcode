# Pipeline Validation Report — Scope 250

Generated: 2026-12-03T07:53:58.342049+00:00  

This report is generated from the live models, the 8-layer validator, the exception dispositions and the engine validation. It is not hand-maintained.

## Scope and accounting

- Schemes: **250**; catalogue order preserved: **True**
- Eligibility requirements: **1519**; procedural/moved: **64**; traceability-linked: **1583**
- Accounting check (eligibility + procedural = linked): **True**

## Layer status

| Layer | pass | warn | fail |
|---|---|---|---|
| source_integrity | 56 | 194 | 0 |
| requirement_integrity | 208 | 42 | 0 |
| attribute_integrity | 153 | 96 | 1 |
| logic_integrity | 250 | 0 | 0 |
| evidence_integrity | 248 | 2 | 0 |
| questionnaire_integrity | 250 | 0 | 0 |
| engine_integrity | 250 | 0 | 0 |
| artifact_integrity | 250 | 0 | 0 |

Hard failures fail structural validation. Any review finding keeps the scheme in review; only high-confidence schemes with an empty review queue are semantically verified and publishable.

## Confidence

| Label | Schemes |
|---|---|
| blocked | 1 |
| high | 55 |
| medium | 194 |

- Structurally valid schemes: **249/250**

- Semantically verified / publishable schemes: **33/250**

## Review queue (machine-readable)

Total review entries: **894**

Statement-reference integrity: **0 invalid of 665 statement-level findings**

| Issue | Entries |
|---|---|
| eligibility_statements_unrepresented | 665 |
| threshold_in_boolean_name | 102 |
| non_eligibility_in_tree | 59 |
| threshold_not_in_evidence | 37 |
| exclusion_framed_evidence | 14 |
| relaxation_not_modelled | 6 |
| duplicate_verbatim_conditions | 4 |
| evidence_section_level | 2 |
| duration_unit_mismatch | 2 |
| scope_mismatch | 1 |
| semantic_incompatible | 1 |
| gender_condition_scope_review | 1 |

Statement-level findings include stable source ids, exact source text and section/index. Scheme-level findings are explicitly marked and do not fabricate a statement reference. Review proposals are not claims of correctness.

## Exception dispositions (scope 250)

| Disposition | Count |
|---|---|
| documented_lifecycle | 10 |
| resolved_as_non_eligibility | 5 |
| resolved_by_repair | 1 |
| resolved_derived_threshold | 1 |
| review_required | 70 |

| Check | Dispositions |
|---|---|
| claim_exclusion_not_modelled | resolved_as_non_eligibility=3 |
| duration_qualifier_missing | review_required=1 |
| scheme_not_active | documented_lifecycle=10 |
| threshold_in_boolean_name | resolved_by_repair=1; review_required=16 |
| threshold_not_in_evidence | resolved_derived_threshold=1; review_required=3 |
| unrepresented_eligibility | resolved_as_non_eligibility=2; review_required=50 |

## Engine correctness

- Engine eligibility cases: **5765/5765 pass**

- MET / NOT_MET / UNKNOWN, boundary, alternative-pathway, contradictory and empty-profile cases are part of the generated engine suite.

## Tests

- Full pytest suite: **154 passed, 0 failed**

- Scope-250 acceptance: **31/31 checks passed**

- Systemic regression tests: `tests/test_pipeline_hardening.py`; scheme-repair regression tests: `tests/test_scope250_repairs.py`.


## Remaining review items

- 70 original exceptions remain review_required with proposals (no fabricated resolution).

- 10 lifecycle dispositions remain as documented status decisions.

- Curated ambiguities: s92 (rank/category coupling), s97 (concurrent employment), s122 (truncated income table), s134 (urban/rural mark thresholds), s150 (final-semester marks), s154 (age bound from benefit slabs).
