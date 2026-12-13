# First-10 Eligibility Extraction Report

Scope: first 10 schemes of `data/scheme_catalog.json.gz` (ids 1-10). No other schemes were processed.

Files written (new, under `data/first10/`; no existing files modified):
- `rules_01_05.json`, `rules_06_07.json`, `rules_08_10.json`: deterministic rule trees
- `attributes_01_10.json`: attribute classification against the registry
- `REPORT_01_10.md`: this report

Evaluator used for tests: `ymcore.logic.evaluate_tree` / `evaluate_requirement` (Kleene: met / not_met / unknown / na), with dynamic attributes loaded from `instance/yojanamitra.db`.

## Per-scheme summary

| # | Scheme | Rules (tree) | Attributes | Shared reused | Exclusions | Nested logic |
|---|---|---|---|---|---|---|
| 1 | PMJDY | 3 core + 4 overdraft pathway (separate) | 6 | 2 (is_citizen, age) | 1 | none |
| 2 | PMJJBY | 4 | 3 | 2 (age, has_bank_account) | 0 | none |
| 3 | PMSBY | 4 | 3 | 2 (age, has_bank_account) | 0 | none |
| 4 | APY | 5 | 5 | 3 (is_citizen, age, has_bank_account) | 3 | none |
| 5 | PMMY | 6 | 5 | 2 (is_citizen, loan_default_history) | 3 | none |
| 6 | Stand Up India | 11 | 9 | 2 (age, gender) | 4 | OR (SC/ST or woman); OR (individual or non-individual) |
| 7 | SSY | 7 | 6 | 0 | 3 | OR (per-family limit or twins exception) |
| 8 | NSAP Old Age | 6 | 5 | 1 (age) | 2 | none |
| 9 | MGNREGA | 4 | 4 | 1 (is_rural) | 0 (exclusions folded into inclusions) | none |
| 10 | DDU-GKY | 7 | 6 | 2 (age, is_rural/is_urban) | 2 | OR (age, with relaxation) |

Counts of attributes and reuse are derived from `attributes_01_10.json`: 42 distinct attributes across the 10 schemes, of which 9 are standard registry attributes, 20 are dynamic DB attributes, and 13 are proposed (not yet in either store). Shared across more than one scheme: age, gender, has_bank_account, is_citizen, is_rural, loan_default_history, x_consents_to_auto_debit_premium.

Note: the per-scheme counts above were written by hand and have not been machine-checked. The authoritative figures are the rule and attribute files. A script count is still to be done.

## Catalogue inconsistencies (investigated, not accepted)

| Scheme | Field | Catalogue value | Finding |
|---|---|---|---|
| 6 | allowed_castes | SC, ST, OBC, General, EWS | Conflicts with text (SC/ST or woman). Not used. |
| 2 | senior_citizen_requirement | No | No text support. Not used. |
| 3 | disability_requirement | No | No text support; disability text is a claim exclusion. Not used. |
| 3 | minority/senior/widow requirement | No | No text support. Not used. |
| 8 | min_income | 0 | No text support; not an eligibility threshold. Not used. |
| 7 | allowed_genders / max_age | Female / 9 | Apply to the girl child, not the applicant. Modelled child-scoped. |
| 5 | allowed_occupations | all | Not restrictive, but text requires non-farm enterprise. |
| 10 | allowed_castes | includes SC/ST/OBC/... | Used only for upper-age relaxation, which the text does not define in full. |

## Source-record errors (existing files, not copied)

- `extracted_conditions_nvidia.jsonl` scheme 8 (NSAP): requires age ≥60 and also <60 via an exclusion; the logic is self-contradictory. Corrected.
- Scheme 6 NVIDIA: document requirements (Aadhaar, PAN, voter ID) written as mandatory; catalogue lists them as alternatives in a list. Not used as rules.
- Scheme 7 NVIDIA: tests applicant NRI status; catalogue excludes the girl child's NRI status. Corrected to `x_child_is_nri`.
- Scheme 9 NVIDIA: ration card required as mandatory document; catalogue lists Voter ID or ration card as proof of residence. Not a rule.
- Scheme 10 NVIDIA: 18-35 mandatory and relaxation optional, both encoded as mandatory. Corrected to an any-group.
- Scheme 5 manual record: `is_farmer` used for the agricultural exclusion. Replaced by a business-activity attribute (`x_is_agricultural_business`), because a farmer may run a non-farm enterprise.

## Unresolved ambiguities

1. Scheme 2: "initial launch period" is undefined, so the good-health declaration trigger cannot be evaluated.
2. Scheme 4: "generally excluded" NRIs and "may be restricted" for EPF/EPS holders are not converted into hard rules; they are flagged as candidates for review.
3. Scheme 6: woman entrepreneur may need `is_woman_entrepreneur` (stake/control) rather than `gender=female`. Current rule uses gender as a proxy.
4. Scheme 6: enterprise legal form (individual vs non-individual) is proposed, not in the registry.
5. Scheme 7: "maximum two accounts per family" is read as the count of existing accounts before this application (<2). The catalogue does not state this precisely.
6. Scheme 8: "destitute" is written as "generally"; treated as mandatory, flagged for review.
7. Scheme 10: the upper-age relaxation ceiling is not stated in the text. Any applicant above 35 in a relaxed category resolves to UNKNOWN, not eligible.
8. Scheme 1 overdraft pathway: "one account per household" can only be checked with a household-level attribute; the proposed attribute is not in any store.

## Proposed attributes (not yet in the registry or DB; review before adding)

`x_account_operated_6_months_satisfactorily`, `x_household_has_other_pmjdy_overdraft`, `x_was_income_tax_payer`, `x_runs_non_farm_micro_enterprise`, `x_is_non_corporate_business_owner`, `x_is_companies_act_company`, `x_is_agricultural_business`, `x_receives_equivalent_statutory_pension`, `x_enterprise_legal_form`, `x_sc_st_or_woman_stake_51_percent`, `x_ssy_accounts_in_family`, `x_ssy_accounts_for_child`, `x_age_relaxation_category`.

Also present in the rules but not yet a proposed attribute: `x_child_is_girl` appears only as advisory text in scheme 7, not in the tree.

## Validation

Evaluator tests (run through `evaluate_tree` / `evaluate_requirement`, with dynamic attributes loaded):

| Scheme | Profile | Result | Expected | Pass |
|---|---|---|---|---|
| 1 | Adult citizen, not NRI | met | met | yes |
| 1 | NRI | not_met | not_met | yes |
| 2 | Age 51 | not_met | not_met | yes |
| 3 | Age 25, all yes | met | met | yes |
| 4 | Income-tax payer flag | unknown | not_met (flag set) | NO, see note |
| 4 | Age 35, all yes | unknown | met | NO, see note |
| 5 | Loan defaulter | not_met | not_met | yes |
| 5 | Default unknown | unknown | unknown | yes |
| 6 | SC woman, greenfield, clean | unknown | met if legal form known | yes |
| 6 | General male | not_met | not_met | yes |
| 7 | Third girl (2 existing) | not_met | not_met | yes |
| 7 | Child age 12 | not_met | not_met | yes |
| 8 | Age 62, BPL, destitute, clean | unknown | met if pension holder unknown | yes |
| 8 | Age 62, not BPL | not_met | not_met | yes |
| 8 | Age 55 | not_met | not_met | yes |
| 9 | Urban household | not_met | not_met | yes |
| 9 | Age 17 | not_met | not_met | yes |
| 10 | Age 25, all met | met | met | yes |
| 10 | Age 40 with relaxation unknown | unknown | unknown | yes |

Notes on the two failures in scheme 4:
- Both come from one cause. Rule R5 tests `x_was_income_tax_payer`, which is a proposed attribute and is not in the registry or DB. The evaluator therefore returns unknown for R5 in every scheme 4 test, including the "income-tax payer" profile, which should fail. This is a registry gap. It is not a logic error, but the test expectations are not yet met.
- Fix: add `x_was_income_tax_payer` as a reviewed dynamic attribute and rerun the scheme 4 tests.

Unknown-handling checks: every case with a missing answer returned unknown, never met or not_met (scheme 6 enterprise form, scheme 8 destitution, scheme 10 relaxation ceiling, scheme 5 default status).

Logic-tree checks: alternative pathways are modelled as OR groups (scheme 6 SC/ST-or-woman, scheme 6 individual-or-company, scheme 7 family-limit-or-twins, scheme 10 age-or-relaxation). None are forced into mandatory AND.

## Open items before use in the matching engine

- Add the 13 proposed attributes to the registry or DB as reviewed dynamic definitions.
- Resolve the scheme 4 proposed-attribute gap (`x_was_income_tax_payer`) and rerun.
- Confirm the scheme 10 relaxed upper age ceiling against the official guidelines.
- Decide whether scheme 6 woman-entrepreneur uses gender or `is_woman_entrepreneur`.
- No database writes were made. The DB was opened read-only.
