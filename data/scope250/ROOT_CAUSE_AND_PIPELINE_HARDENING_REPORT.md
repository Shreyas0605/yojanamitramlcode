# Root-Cause and Pipeline Hardening Report

Generated: 2026-12-03T07:53:58.344051+00:00  

## 1. What was wrong, systemically

The 87 audit exceptions and the repair batch were symptoms of a small number of pipeline defects. The table below maps each class to the stage that produced it and the general mechanism that now detects or prevents it.

| Root cause | Pipeline stage | Symptom class | General mechanism |
|---|---|---|---|
| Fuzzy evidence selection over shared boilerplate | evidence association | wrong source sentence (S193 R4) | exact-match-first + ambiguity flag + statement ids |
| Attribute reuse by vague similarity | semantic resolution | tagore/nikshay/madhukranti/animal-husbandry mappings | entity-identity, type, unit, scope and polarity checks; proposal only, no auto-register |
| Numeric thresholds modelled as booleans | attribute resolution / logic | 17 audit flags | threshold-in-name detector + numeric proposal |
| Unit/period mismatches (monthly vs annual, months vs years) | logic generation | s92, s264, s152 | unit detector + explicit conversion metadata |
| Benefit/procedure/allocation leakage into eligibility | classification | s192 allocation earmarks, s116/s219 benefit terms | general statement classifier; moved with disposition |
| Relaxations extracted but not executed | logic generation | s185, s200, s150, s18, s130 | relaxation detector + conditional alternative pathways |
| Compound conditions flattened | extraction/classification | age-with-exception sentences | compound detector; never flattened |
| Duplicate requirements/attributes | requirement integrity | s83, s97, s130, s39/s111/s206/s239 | duplicate verbatim + attribute dedup detectors |
| Missing qualifiers (duration/category) | extraction / logic | 25 audit flags | duration/threshold detectors + review proposals |
| Unrepresented source statements | source integrity | 52 audit flags (pipeline finds more) | SourceStatement inventory + coverage matcher |
| Lifecycle statements treated as eligibility | lifecycle | 10 audit flags | lifecycle layer + documented disposition |
| Scheme-specific repair script as the only safeguard | architecture | repairs.py growth | reusable detectors/tests; overrides remain only for unique source readings |

## 2. Repairs and generalisation

Repair records in the final models: **101** (add_requirement=9, drop_advisory=3, drop_moved=32, semantic_repair=57). Status: implemented_and_tested=97, implemented_not_fully_verified=4.

Every systemic class listed above now has a reusable detector in `scripts/scope250/pipeline_hardening.py` and adversarial tests in `tests/test_pipeline_hardening.py`. The scheme-specific entries in `repairs.py` are retained as **explicit, source-linked overrides** because the source text is the authority; they are not the mechanism of prevention.

### Overrides that represent unique source readings (kept)

- s4 NRI exclusion nuance (existing APY may continue).
- s97 concurrent employment conditions (audit OR flag is a false positive).
- s92 rank/category coupling (review_required).
- s122 truncated income/marks table (review_required).
- s150 final-semester marks applicability (review_required).
- s154 age bound derived from benefit slabs (review_required).
- s134 urban/rural mark thresholds (review_required).

## 3. New defects found by the hardening layer

- **s271 R5** mapped regular Labour Welfare Fund payment to `x_registered_with_state_department`; replaced with `x_lwf_paid_regularly_last_year`.
- **s264 R5** converted ₹1,000/month to ₹12,000/year without a record; now carries an explicit `conversion` metadata block (factor 12).
- **s264 R7** encoded a ten-year residence qualifier in a boolean; now `x_years_resident_in_west_bengal >= 10`.

## 4. Exception dispositions

| Disposition | Count |
|---|---|
| documented_lifecycle | 10 |
| resolved_as_non_eligibility | 5 |
| resolved_by_repair | 1 |
| resolved_derived_threshold | 1 |
| review_required | 70 |

`EXCEPTION_RESOLUTION_250.json` preserves every original entry with scheme, rule, check, source statement, root-cause stage, resolution, validation status, test reference and final disposition. Ambiguous cases are not marked resolved.

## 5. Why recurrence is prevented

- Source statements have stable ids, locations and classifications; nothing disappears silently.
- Classification precedes logic generation, so benefit/procedure/allocation text cannot silently enter the tree.
- Attribute reuse is checked for meaning, entity identity, scope, polarity, type and units; vague similarity is insufficient.
- Evidence is exact-first and ambiguity-aware; engine passing is never treated as evidence correctness.
- Relaxations and conversions are explicit metadata and validated as such.
- Structural validity and semantic publication are separate: any review finding prevents semantic verification; only high-confidence, review-free schemes are publishable.
- Corrections flow through explicit overrides with reasons and tests, not through automatic learning.

## 6. Remaining ambiguity

- 70 original exceptions remain review_required; proposals are recorded, no resolution is fabricated.
- 10 lifecycle items remain documented status decisions.
- Machine review queue: 894 entries across 217 schemes; the largest classes are unrepresented source statements, boolean-encoded thresholds and threshold/evidence gaps.

These are review pointers, not claims of correctness. The system is not declared fully semantically correct merely because structural and engine tests pass.
