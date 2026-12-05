# Codex Independent Hardening Audit — Scope 250

**Date:** 2026-12-03  |  **Scope:** first 250 schemes in catalogue order  |  **Production/push/deploy:** none

## Executive result

The prior artifacts had a real eligibility logic defect and an over-permissive semantic publication label. Both were corrected at reusable pipeline stages and regenerated. The full repository suite and scope acceptance checks pass. This is not a claim that all 250 schemes are semantically validated: the current gate marks only 34/250 semantically verified/publishable, while 216 schemes have review items and two are structurally blocked.

## Independent baseline verification

Using the pre-change backup at `backups/pre_codex_independent_audit_20261203/`, I verified the baseline totals: 250 schemes; 1,519 eligibility requirements; 64 procedural requirements; 1,583 traceability links; 87 exception records. The previous final artifact labeled **250/250 publishable** despite **194 medium-confidence schemes** and **423 review queue entries**. It also resolved 27 exceptions as non-eligibility. This mismatch meant “publishable” overstated what was verified.

After regeneration: **248 structurally valid**, **34 semantically verified/publishable**, **192 medium**, **56 high**, **2 blocked**, **896 review entries across 216 schemes**. All 87 exception records remain accounted for: 70 review-required, 5 resolved as non-eligibility, 1 derived-threshold resolution, 1 repair resolution, 10 documented lifecycle decisions. Structural validity is not described as semantic correctness.

## Scheme 271: source-to-engine trace

**Scheme:** Full Medical Checkup Assistance Scheme- Gujarat Labour Welfare Board (catalogue position 246 of 250; scheme ID 271). The stored government-source eligibility text says: “The male Shram Yogis above 45 years of age and female Shram Yogis above 35 years of age working in the organized sector will be eligible to avail of the benefits under the scheme.” The same record says Labour Welfare Fund payments must have been regular for the last year. The stored record is available in `rules_250.json`; the MyScheme index can be consulted at https://www.myscheme.gov.in/schemes/sfmcas-glwb (the JS-rendered detail page; the indexed MyScheme listing matches the stored wording).

- R1 is `age > 45`, `applies_when gender == male`.
- R2 is `age > 35`, `applies_when gender == female`.
- “Above” is represented by strict `gt`; ages 45 and 35 do not qualify for their respective branch.
- Shared requirements R3–R5 remain ANDed with the applicable age branch.
- Gender is the registered standard profile field. If it is absent, the matching engine returns `possible` pending that fact; it does not guess eligibility.

**Root cause:** merely adding `applies_when` did not repair the original OR-of-AND tree. Since the engine treats NA as neutral inside AND, the other-gender branch could pass based on shared predicates when the applicant failed their own age limit. The generic tree normalizer now factors only a safe, simple pattern with identical shared requirements into `all(any(gender-specific ages), shared requirements)`. It is not a Scheme-271-only `repairs.py` patch.

| Gender | Age | Expected engine result | Actual engine result |
|---|---:|---|---|
| Male | 40 | ineligible | ineligible |
| Male | 45 | ineligible | ineligible |
| Male | 46 | eligible | eligible |
| Female | 35 | ineligible | ineligible |
| Female | 36 | eligible | eligible |
| Unknown | 40 | possible/requires review | possible/requires review |
| Unknown | 50 | possible/requires review | possible/requires review |

The matrix test constructs a real `Snapshot` and `Entry` and calls `ymcore.pipeline.evaluate_entry`; this is not a JSON-only assertion. Test: `tests/test_scope250_repairs.py::test_gender_conditioned_age_rules_use_full_matching_engine`.

## Review-queue source references

The regenerated queue contains **665 statement-level findings**; all **665/665** resolve to an inventory row with stable ID, exact text, nonempty string value, and matching section/index. The programmatic global integrity result is valid with **0 invalid references**. Review queue entries for aggregate findings that cannot resolve to a statement remain extraction-level instead of fabricating source text from an integer count.

This proves reference integrity, not complete semantic correctness. For statement-level “unrepresented” items, construction starts from the actual inventory row and records the classifier’s proposed category. The proposed classification/attribute still needs human source review; automated reference checks cannot prove that a proposal is semantically right or that no source sentence was omitted before it entered the available catalogue text.

## Broader architecture audit

- **Source inventory:** stable IDs are generated as scheme + section + sentence index; exact sentence text is preserved with section/index. Current input inventory is limited to text fields in the catalogue. The splitter does not preserve page, table-cell, footnote, annexure, or OCR provenance; completeness at document level is therefore not proven.
- **Classification and compound rules:** classification and compound detection are keyword/cue heuristics. They flag likely eligibility, exclusion, lifecycle, procedure, benefit, conjunction, OR, numeric and exception cues; they do not establish semantic intent by themselves. Review findings remain necessary for ambiguous/unrepresented text.
- **Attribute and evidence matching:** the pipeline has type/unit/scope/polarity checks and exact-first evidence matching. Fragment/fuzzy matches can be ambiguous; ambiguity is surfaced for review. A matched quote is not itself proof that the rule’s operator, threshold, exception, or applicant scope is correct.
- **Logic and unknown data:** final engine suite covers the generated rule models, including the added gender case. This establishes behavior for those modeled predicates, not source truth for every scheme. Inferred conditionals are limited to atomic gender-scoped age phrases; ambiguous compound phrases are not auto-inferred.
- **Questionnaire:** Scheme 271 uses the existing standard gender profile attribute; with unknown gender the matching engine keeps the result unresolved. This task did not browser-test every questionnaire presentation or locale. More generally, questionnaire integrity checks cannot prove that every special source condition is correctly asked and mapped.
- **Exceptions:** heuristic/non-eligibility classifications no longer auto-close unrepresented statements. Resolved dispositions are restricted and all other items stay review_required. The 70 remaining original exceptions still need human resolution.
- **Publication gate:** structural status, confidence, semantic verification and publishable status are separate. Only high-confidence schemes with structural pass and an empty review queue are semantically verified/publishable. The strict gate reduces the current count to 34; that count is not a guarantee of independent source verification.

## Confirmed root-cause fixes

1. **Gender-conditioned age + NA/OR interaction:** safely factor equivalent gender-specific age alternatives at logic generation; record the transformation in the generated correction log; exercise complete engine behavior.
2. **Fabricated/malformed review references:** validate ID, inventory membership, exact text type/content, and location; emit actual statement-level rows or explicitly downgrade unresolved aggregates to extraction-level.
3. **False semantic publication:** define semantic verification/publication as high confidence + structural pass + no unresolved queue items; enforce final-artifact integrity checks.
4. **Heuristic exception auto-closure:** retain ambiguous source statements as review-required rather than resolving them from a keyword/default classification.

## Validation actually run

- `py -3.10 -X utf8 -m pytest tests/test_pipeline_hardening.py tests/test_scope250_repairs.py -q` — **81 passed**.
- `py -3.10 -X utf8 scripts/scope250/verify.py` — **31/31 scope acceptance checks passed**; 250 schemes, 1,519 requirements, 1,583/1,583 traceability links.
- `py -3.10 -X utf8 scripts/scope250/final_logic_review.py` — exit 0; **16/16 final integrity invariants passed**.
- Generated engine cases — **5,765/5,765** pass in `validation_250.json`.
- `py -3.10 -X utf8 -m pytest tests/ -q` — **169 passed, 0 failed, 334 warnings in 888.91s (14:48)**. Warnings are primarily SQLAlchemy legacy API deprecations and Python 3.10/google client support notices.

## Files and safety

Changed pipeline/test/docs files: `scripts/scope250/build_validation.py`, `scripts/scope250/pipeline_hardening.py`, `scripts/scope250/final_logic_review.py`, `tests/test_pipeline_hardening.py`, `tests/test_scope250_repairs.py`, and `docs/SCHEME_PIPELINE_GUIDE.md`. Regenerated scope-250 rule, validation, traceability, exception, review, and report artifacts are under `data/scope250/`. Pre-change copies are under `data/scope250/backups/pre_codex_independent_audit_20261203/` with a manifest.

No production code or database was changed for this audit. Nothing was pushed or deployed. Pre-existing unrelated working-tree changes were left untouched.

## Remaining ambiguities

- 70 original exception items remain review-required; 896 generated review entries remain across 216 schemes.
- The sentence inventory is not a PDF/table/OCR completeness check, and keyword classification/overlap matching is not semantic entailment.
- 34 schemes pass the current high-confidence/no-review publication gate; the other 216 are not declared semantically ready. Human review against authoritative source documents remains necessary.
- The current acceptance and engine case totals demonstrate consistency of generated artifacts and engine behavior, not correctness of every upstream extraction.
