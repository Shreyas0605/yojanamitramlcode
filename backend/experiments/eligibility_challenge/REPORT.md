# YojanaMitra Eligibility Extraction Challenge — Results

Generated 2026-12-01T21:11:47.010739+00:00

All 20 synthetic conditions were encoded with the repository's real requirement dicts and logic-tree schema and evaluated with its real matching functions (`evaluate_requirement` → `evaluate_tree`), question generation (`questionnaire.build`) and `Snapshot`/`Fact` model. No database, AI provider or production configuration was used.

## Totals

- Conditions processed: **20**
- Individual requirements extracted: **63** (61 mandatory, 2 soft)
- Standard attributes used: **23** (`aadhaar_bank_linked`, `age`, `annual_family_income`, `annual_income`, `disability_percentage`, `education_level`, `has_bank_account`, `has_disability_certificate`, `has_vending_certificate`, `is_artisan`, `is_disaster_affected`, `is_government_employee`, `is_pensioner`, `is_shg_member`, `is_street_vendor`, `is_tenant_farmer`, `is_widow`, `is_woman_entrepreneur`, `land_size_acres`, `owns_agricultural_land`, `social_category`, `state`, `years_in_state`)
- New custom attributes declared: **33**
- Nested logic groups below the root: **16**
- Exception clauses preserved: **14** requirements across the conditions
- Soft (display-only) requirements: **2**
- Acquirable requirements (obtainable rather than innate): **4**
- Exclusion requirements (negated / must-not facts): **6**
- Test profiles evaluated: **96**
- Questions generated: **33** over 31 distinct attributes
- Evaluations correct: **96**, wrong: **0**
- Profiles whose correct answer is `possible` (unknown information): **23**; evaluations that actually returned `possible`: **23**
- Questions per distinct attribute: **31**

## Isolation and repository changes

Added files only, under `experiments/eligibility_challenge/`:

- `conditions.py` — the 20 encoded conditions, dynamic attribute definitions and test profiles
- `run_challenge.py` — runner and validators
- `results.json` — full machine-readable results (requirements, logic trees, per-profile statuses)
- `REPORT.md` — this report

Unchanged: no production database record, no scheme row, no AI provider configuration, no existing source file. Dynamic attributes are added to the in-process `REGISTRY` only; the process exits without persisting them. Re-running the script reproduces these results and deleting the folder reverts the experiment.

Facts collected from the applicant in this experiment are exactly the question attributes listed per condition. The architecture's dynamic-attribute loader marks definitions `inferable=True` (`ymcore/attributes.py::attr_from_definition`), so the schema carries no per-attribute 'must not be inferred' flag; facts such as criminal convictions, ownership percentages and pension amounts are nevertheless only ever collected by direct questions here. No inference module was invoked.

## Validation

- PASS — No mandatory requirement silently dropped
- PASS — No exception converted into a mandatory requirement
- PASS — No OR converted into AND
- PASS — No AND converted into OR
- PASS — Negations / exclusions retain their meaning
- PASS — Unknown information never yields eligibility
- PASS — Every dynamic attribute declared and registered
- PASS — Every question corresponds to a missing requirement
- PASS — No requirement enforced twice
- PASS — Final evaluation agrees with the intended test cases

## Per-condition detail

| # | Condition | Reqs | Mandatory | Standard attrs | New attrs | Nested groups | Exceptions | Soft | Profiles | Failures |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Age band with a widow exception | 4 | 4 | 2 | 0 | 2 | 2 | 0 | 7 | 0 |
| 2 | Income ceiling raised for Scheduled Tribes | 4 | 4 | 2 | 0 | 2 | 2 | 0 | 5 | 0 |
| 3 | State domicile duration with a disaster exception | 3 | 3 | 3 | 0 | 1 | 1 | 0 | 5 | 0 |
| 4 | Woman ownership of the business | 3 | 3 | 1 | 2 | 1 | 0 | 0 | 5 | 0 |
| 5 | Certificate or experience route | 3 | 3 | 0 | 3 | 0 | 0 | 0 | 5 | 0 |
| 6 | Government employee exclusion with a dependent exception | 2 | 2 | 1 | 1 | 0 | 1 | 0 | 4 | 0 |
| 7 | Micro-enterprise size and turnover | 3 | 3 | 0 | 3 | 0 | 0 | 0 | 5 | 0 |
| 8 | Double-benefit exclusion with a component exception | 2 | 2 | 0 | 2 | 0 | 1 | 0 | 4 | 0 |
| 9 | SHG membership route or district recommendation | 3 | 3 | 1 | 2 | 1 | 0 | 0 | 4 | 0 |
| 10 | Aadhaar-linked bank account with a pending-linking waiver | 3 | 3 | 2 | 1 | 1 | 1 | 0 | 5 | 0 |
| 11 | Pension exclusion with a small disability-pension exception | 5 | 5 | 2 | 2 | 2 | 2 | 0 | 5 | 0 |
| 12 | Owned land band or registered tenancy | 6 | 6 | 3 | 2 | 2 | 0 | 0 | 5 | 0 |
| 13 | Class 10 or an equivalent skill-programme route | 2 | 2 | 1 | 1 | 0 | 1 | 0 | 4 | 0 |
| 14 | Employer social-security exclusion with a low-income exception | 2 | 2 | 1 | 1 | 0 | 1 | 0 | 4 | 0 |
| 15 | Artisan community and craft experience | 3 | 2 | 1 | 2 | 0 | 0 | 1 | 5 | 0 |
| 16 | Financial-fraud conviction exclusion; pending cases are not decisive | 2 | 1 | 0 | 2 | 0 | 0 | 1 | 5 | 0 |
| 17 | First-time business owner with closure exceptions | 2 | 2 | 0 | 2 | 0 | 1 | 0 | 4 | 0 |
| 18 | Permanent or temporary disability certificate | 4 | 4 | 2 | 2 | 2 | 0 | 0 | 5 | 0 |
| 19 | Street vendor certificate or survey record | 3 | 3 | 2 | 1 | 1 | 0 | 0 | 4 | 0 |
| 20 | District, qualification and default amount with a restructuring carve-out | 4 | 4 | 0 | 4 | 1 | 1 | 0 | 6 | 0 |

## Evaluation matrix

### 1. Age band with a widow exception

> The applicant must be between 21 and 45 years of age, but applicants who are widows may apply up to 50 years of age.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c01_base_ok` | eligible | eligible | yes | — |
| `c01_widow_exception` | eligible | eligible | yes | — |
| `c01_widow_too_old` | ineligible | ineligible | yes | blocked: R2; R4 |
| `c01_non_widow_48` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c01_unknown_widow` | possible | possible | yes | unknown: is_widow |
| `c01_too_young` | ineligible | ineligible | yes | blocked: R1 |
| `c01_conflicting_age` | possible | possible | yes | unknown: age, age, is_widow, age |

Question attributes generated: `marital_status`

### 2. Income ceiling raised for Scheduled Tribes

> The applicant must belong to an economically weaker household with annual family income below ₹2.5 lakh, unless the applicant belongs to a notified Scheduled Tribe category, in which case the income ceiling is ₹3 lakh.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c02_general_ok` | eligible | eligible | yes | — |
| `c02_st_raised` | eligible | eligible | yes | — |
| `c02_st_over` | ineligible | ineligible | yes | blocked: R1; R2; R4 |
| `c02_general_over` | ineligible | ineligible | yes | blocked: R1; R3 |
| `c02_unknown_category` | possible | possible | yes | unknown: social_category, social_category |

Question attributes generated: `social_category`

### 3. State domicile duration with a disaster exception

> The applicant must be a resident of Karnataka for at least five continuous years, except applicants displaced by officially recognised natural disasters.

- Assumption: 'Officially recognised' is a procedural determination; the registry's is_disaster_affected fact is the only available proxy.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c03_domicile_ok` | eligible | eligible | yes | — |
| `c03_disaster_exception` | eligible | eligible | yes | — |
| `c03_wrong_state` | ineligible | ineligible | yes | blocked: R1 |
| `c03_short_duration` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c03_unknown_duration` | possible | possible | yes | unknown: years_in_state, is_disaster_affected |

Question attributes generated: `is_disaster_affected`, `years_in_state`

### 4. Woman ownership of the business

> The applicant must be a woman entrepreneur who owns at least 51% of the business, or a business jointly owned by women where women collectively hold at least 60% ownership.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c04_sole_owner` | eligible | eligible | yes | — |
| `c04_joint_owner` | eligible | eligible | yes | — |
| `c04_too_little` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c04_not_woman` | ineligible | ineligible | yes | blocked: R1 |
| `c04_unknown_share` | possible | possible | yes | unknown: x_business_ownership_percentage, x_women_collective_ownership_percentage |

Question attributes generated: `x_business_ownership_percentage`, `x_women_collective_ownership_percentage`

### 5. Certificate or experience route

> Applicants must possess either an ITI certificate, a recognised vocational training certificate, or at least two years of documented experience in the relevant trade.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c05_iti` | eligible | eligible | yes | — |
| `c05_vocational` | eligible | eligible | yes | — |
| `c05_experience` | eligible | eligible | yes | — |
| `c05_none` | ineligible | ineligible | yes | blocked: R1; R2; R3 |
| `c05_unknown` | possible | possible | yes | unknown: x_has_iti_certificate, x_trade_experience_years |

Question attributes generated: `x_has_iti_certificate`, `x_trade_experience_years`

### 6. Government employee exclusion with a dependent exception

> The applicant must not be a permanent government employee, except a government employee whose application is submitted for an eligible dependent family member.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c06_not_govt` | eligible | eligible | yes | — |
| `c06_dependent_exception` | eligible | eligible | yes | — |
| `c06_govt` | ineligible | ineligible | yes | blocked: R1; R2 |
| `c06_unknown_employee` | possible | possible | yes | unknown: is_government_employee |

Question attributes generated: `is_government_employee`

### 7. Micro-enterprise size and turnover

> The applicant must operate a non-farm micro-enterprise with fewer than 10 workers and an annual turnover below ₹40 lakh.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c07_ok` | eligible | eligible | yes | — |
| `c07_too_many_workers` | ineligible | ineligible | yes | blocked: R2 |
| `c07_turnover` | ineligible | ineligible | yes | blocked: R3 |
| `c07_farm` | ineligible | ineligible | yes | blocked: R1 |
| `c07_unknown_turnover` | possible | possible | yes | unknown: x_annual_turnover |

Question attributes generated: `x_annual_turnover`

### 8. Double-benefit exclusion with a component exception

> Applicants who have already received the same benefit under another central government scheme are ineligible, unless the previous benefit was for a different component of the proposed project.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c08_never_received` | eligible | eligible | yes | — |
| `c08_different_component` | eligible | eligible | yes | — |
| `c08_same_benefit` | ineligible | ineligible | yes | blocked: R1; R2 |
| `c08_unknown_component` | possible | possible | yes | unknown: x_previous_benefit_component_differs |

Question attributes generated: `x_previous_benefit_component_differs`

### 9. SHG membership route or district recommendation

> The applicant must be a member of a registered Self-Help Group for at least six months, or have a recommendation from a recognised district-level livelihood mission.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c09_shg_six_months` | eligible | eligible | yes | — |
| `c09_recommendation` | eligible | eligible | yes | — |
| `c09_shg_too_short` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c09_unknown_membership` | possible | possible | yes | unknown: is_shg_member, x_shg_membership_months |

Question attributes generated: `is_shg_member`, `x_shg_membership_months`

### 10. Aadhaar-linked bank account with a pending-linking waiver

> The applicant must have a valid bank account linked to Aadhaar, but this requirement may be temporarily waived for applicants whose Aadhaar-bank linking request is officially pending.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c10_linked` | eligible | eligible | yes | — |
| `c10_pending_waiver` | eligible | eligible | yes | — |
| `c10_not_linked` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c10_no_account` | ineligible | ineligible | yes | blocked: R1 |
| `c10_unknown_linking` | possible | possible | yes | unknown: aadhaar_bank_linked, x_aadhaar_bank_linking_pending |

Question attributes generated: `aadhaar_bank_linked`, `x_aadhaar_bank_linking_pending`

### 11. Pension exclusion with a small disability-pension exception

> The applicant must be between 18 and 60 years old and must not already receive a pension from another government social-security programme, except a disability pension below ₹1,000 per month.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c11_ok` | eligible | eligible | yes | — |
| `c11_small_disability_pension` | eligible | eligible | yes | — |
| `c11_large_disability_pension` | ineligible | ineligible | yes | blocked: R3; R5 |
| `c11_too_old` | ineligible | ineligible | yes | blocked: R2 |
| `c11_unknown_pension_type` | possible | possible | yes | unknown: x_pension_is_disability_pension, x_pension_monthly_amount |

Question attributes generated: `x_pension_is_disability_pension`, `x_pension_monthly_amount`

### 12. Owned land band or registered tenancy

> The applicant must own agricultural land between 0.5 and 5 acres, or be a registered tenant farmer cultivating at least 1 acre under a valid lease agreement.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c12_owner_ok` | eligible | eligible | yes | — |
| `c12_tenant_ok` | eligible | eligible | yes | — |
| `c12_too_much_land` | ineligible | ineligible | yes | blocked: R3; R4 |
| `c12_too_little_land` | ineligible | ineligible | yes | blocked: R2; R4 |
| `c12_unknown_tenancy` | possible | possible | yes | unknown: is_tenant_farmer, x_tenant_cultivated_acres, x_tenant_has_valid_lease |

Question attributes generated: `is_farmer`, `x_tenant_cultivated_acres`, `x_tenant_has_valid_lease`

### 13. Class 10 or an equivalent skill-programme route

> The applicant must have completed Class 10, unless the applicant has successfully completed an officially recognised skill-development programme that accepts candidates without Class 10 education.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c13_class10` | eligible | eligible | yes | — |
| `c13_skill_route` | eligible | eligible | yes | — |
| `c13_primary_only` | ineligible | ineligible | yes | blocked: R1; R2 |
| `c13_unknown_education` | possible | possible | yes | unknown: education_level |

Question attributes generated: `education_level`

### 14. Employer social-security exclusion with a low-income exception

> The applicant must not be covered by statutory social-security benefits through their employer, unless their monthly income is below ₹15,000 and the scheme explicitly permits such applicants.

- Assumption: 'The scheme explicitly permits such applicants' is a scheme-level property, not applicant data. It is fixed to true for this synthetic scheme and recorded here rather than turned into a question.
- Assumption: The ₹15,000 monthly threshold is modelled on the annual_income attribute as ₹1,80,000 per year; no monthly-income attribute exists.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c14_uncovered` | eligible | eligible | yes | — |
| `c14_low_income_exception` | eligible | eligible | yes | — |
| `c14_covered_higher_income` | ineligible | ineligible | yes | blocked: R1; R2 |
| `c14_unknown_coverage` | possible | possible | yes | unknown: x_covered_by_employer_social_security |

Question attributes generated: `x_covered_by_employer_social_security`

### 15. Artisan community and craft experience

> The applicant must belong to a recognised artisan community and demonstrate at least one year of experience in a traditional craft, either independently or through a registered family enterprise.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c15_artisan_ok` | eligible | eligible | yes | — |
| `c15_one_year_boundary` | eligible | eligible | yes | — |
| `c15_not_artisan` | ineligible | ineligible | yes | blocked: R1 |
| `c15_unknown_experience` | possible | possible | yes | unknown: x_traditional_craft_experience_years |
| `c15_soft_absent` | eligible | eligible | yes | — |

Question attributes generated: `x_traditional_craft_experience_years`

### 16. Financial-fraud conviction exclusion; pending cases are not decisive

> The applicant must not have been convicted of financial fraud during the preceding five years; pending criminal cases alone must not automatically result in rejection.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c16_clean` | eligible | eligible | yes | — |
| `c16_pending_case_only` | eligible | eligible | yes | — |
| `c16_convicted` | ineligible | ineligible | yes | blocked: R1 |
| `c16_unknown_conviction` | possible | possible | yes | unknown: x_convicted_financial_fraud_last_5_years |
| `c16_stale_conviction` | possible | possible | yes | unknown: x_convicted_financial_fraud_last_5_years |

Question attributes generated: `x_convicted_financial_fraud_last_5_years`

### 17. First-time business owner with closure exceptions

> The applicant must be a first-time business owner, except applicants whose previous enterprise was officially closed due to a natural disaster or government acquisition.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c17_first_time` | eligible | eligible | yes | — |
| `c17_closure_exception` | eligible | eligible | yes | — |
| `c17_second_business` | ineligible | ineligible | yes | blocked: R1; R2 |
| `c17_unknown_closure` | possible | possible | yes | unknown: x_previous_enterprise_closed_by_disaster_or_acquisition |

Question attributes generated: `x_previous_enterprise_closed_by_disaster_or_acquisition`

### 18. Permanent or temporary disability certificate

> The applicant must have a disability certificate showing at least 40% disability, or possess a temporary disability certificate issued by an authorised medical board that remains valid on the application date.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c18_40_percent` | eligible | eligible | yes | — |
| `c18_temporary_valid` | eligible | eligible | yes | — |
| `c18_below_40` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c18_temporary_expired` | ineligible | ineligible | yes | blocked: R1; R4 |
| `c18_unknown_percentage` | possible | possible | yes | unknown: disability_percentage |

Question attributes generated: `is_disabled`

### 19. Street vendor certificate or survey record

> The applicant must be either a registered street vendor with a valid certificate of vending, or an applicant whose vending survey record is available in the relevant urban local body's official database.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c19_certificate` | eligible | eligible | yes | — |
| `c19_survey_record` | eligible | eligible | yes | — |
| `c19_neither` | ineligible | ineligible | yes | blocked: R2; R3 |
| `c19_unknown_survey` | possible | possible | yes | unknown: is_street_vendor, x_vending_survey_record_in_ulb_database |

Question attributes generated: `is_street_vendor`, `x_vending_survey_record_in_ulb_database`

### 20. District, qualification and default amount with a restructuring carve-out

> The applicant must satisfy all three conditions: residence in the eligible district, possession of the required professional qualification, and absence of an existing loan default exceeding ₹50,000. However, applicants with a restructured loan account that is currently regular must not be treated as defaulters.

| Profile | Expected | Got | Match | Decisive fact(s) |
|---|---|---|---|---|
| `c20_all_ok` | eligible | eligible | yes | — |
| `c20_restructured_regular` | eligible | eligible | yes | — |
| `c20_default_too_high` | ineligible | ineligible | yes | blocked: R3; R4 |
| `c20_wrong_district` | ineligible | ineligible | yes | blocked: R1 |
| `c20_unknown_default` | possible | possible | yes | unknown: x_loan_default_amount, x_loan_restructured_and_currently_regular |
| `c20_missing_qualification` | possible | possible | yes | unknown: x_has_required_professional_qualification |

Question attributes generated: `x_has_required_professional_qualification`, `x_loan_default_amount`, `x_loan_restructured_and_currently_regular`

## Failures

None.
