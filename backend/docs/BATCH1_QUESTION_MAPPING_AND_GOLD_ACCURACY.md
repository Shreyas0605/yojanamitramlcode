# Batch 1 Question Mapping and Gold-Condition Status

Generated from the current Batch 1 deliverables on 12 December 2026.

## Scope

Batch 1 is the Karnataka-focused working set:

- 1,115 schemes total.
- 801 Karnataka-specific schemes.
- 314 central schemes applicable to Karnataka.
- Batch 2 (`batch2_v2`, 3,296 schemes) is deliberately isolated and is not
  loaded by the application.

## Authoritative files

| File | Purpose |
|---|---|
| `deliverables/conditions_final_corrected.json` | Corrected, source-linked rule trees and section membership. |
| `deliverables/question_mappings_batch1.json` | Per-requirement question wording, canonical attribute, input type, options, operator/value, section, and gate flag. |
| `deliverables/question_mappings_batch1.json.attributes.json` | Definitions for the mapped custom attributes, including labels, questions, types, and options. |
| `ymcore/deepseek_archive.py` | Loads Batch 1 rules and mapping metadata; Batch 2 is not referenced. |
| `ymcore/questionnaire.py` | Builds runtime questions from the mapped attributes and saved profile snapshot. |
| `ymcore/pipeline.py` | Evaluates the corrected rule tree and supplies only unresolved relevant requirements to the questionnaire. |

## How mapping works

1. A corrected requirement has a stable requirement ID such as `R3`.
2. The mapping file joins that ID to a canonical attribute, for example
   `x_parental_guardian_operating_for_minors_below_18`.
3. The mapping supplies natural wording and the input contract, for example
   `bool` with Yes/No options or `int` with a numeric input.
4. Dynamic attributes from the companion dictionary are registered in the
   runtime registry without replacing database-defined attributes.
5. The matcher first checks the saved profile. Known facts are not asked again.
6. Unknown, user-answerable attributes are converted to questions.
7. AND/OR/NOT logic and applicability branches remain controlled by the
   corrected condition tree, not by question wording.
8. Documents and application-process rows stay outside the eligibility gate and
   are shown as checklist/instruction data rather than eligibility questions.

## Mapping reconciliation evidence

The current files were compared by scheme ID and requirement ID:

- Conditions schemes: 1,115.
- Mapping schemes: 1,115.
- Missing mapping schemes: 0.
- Extra mapping schemes: 0.
- Corrected requirements: 27,149 (27,147 mapped rows plus two preserved
  conditional document rows retained from the baseline so no mandatory source
  requirement disappears during deduplication).
- Mapping rows: 27,147; the two retained document rows are not user questions.
- Requirement-ID mismatches: 0.
- Distinct mapped attributes: 20,123.
- Gate rows: 9,057.
- Model-written questions: 18,298.
- Profile-derived questions: 77.
- Definition-derived questions: 222.
- Template questions: 1,526.

## Example mappings

```text
R1 -> is_citizen
Question: Are you a citizen of India?
Input: boolean Yes/No

R3 -> x_parental_guardian_operating_for_minors_below_18
Question: Will a parent or guardian operate this account on your behalf because you are below 18 years of age?
Input: boolean Yes/No

R9 -> x_one_pmjdy_account_per_household_for_overdraft
Question: How many PMJDY accounts does your household currently hold?
Input: integer
```

## Gold-condition quality status

“Gold” here means the corrected package is the authoritative runtime package
with structural validation and source traceability. It does **not** mean that
all semantic judgments are proven perfect.

Batch 1 evidence:

- 27,149 corrected requirements.
- Every requirement has condition text, evidence, section, operator, and rule metadata.
- 1,115/1,115 schemes are present in the corrected package.
- 1,527 exclusions are represented in the validation report.
- 1,455 rules were restored or repaired during the semantic pass.
- 182 schemes remain marked for human review.
- 182 eligibility-rule lines remain uncovered in the line-coverage report
  (`4,773/4,955` gate lines covered).
- Two infrastructure-style records have no requirements and must not be treated
  as automatic open eligibility.

Therefore the package is structurally usable and traceable, but the 182 review
schemes remain conservative/review-required. No claim of 100% semantic accuracy
is made for them.

## Runtime safety rules

- A review-required scheme cannot become decisively eligible solely because the
  user answered all currently available questions.
- Known mandatory failures may produce an ineligible result.
- Unmapped or ambiguous conditions remain unresolved/review-required.
- Organization, household, project, document, benefit, and process conditions
  are not silently converted into personal profile questions.
- Batch 2 files are not imported, merged, or used by the Batch 1 runtime.

## Validation performed

- Batch 1 mapping reconciliation: passed with zero missing/extra schemes and
  zero requirement-ID mismatches for the mapped rows.
- Mapping/runtime regression tests: 10 passed.
- Corrected-package validator: 1,115/1,115 schemes, 27,149 requirements,
  zero hard failures and zero soft warnings.
- Full test suite: 1,363 passed, 338 warnings, zero failures.

## Interpretation

The mapping layer improves question quality and input typing, while the corrected
rule tree remains the authority for eligibility. It is a presentation and
attribute-resolution layer, not a replacement for source evidence, logic trees,
or human review.
