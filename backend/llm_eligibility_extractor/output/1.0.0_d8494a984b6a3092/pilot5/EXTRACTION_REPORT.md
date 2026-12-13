# Extraction report: pilot5

Version 1.0.0. Schemes: 40; status {'completed': 4, 'needs_review': 36}.

| Measure | Value |
|---|---|
| Conditions | 310 {'inclusion': 258, 'exclusion': 41, 'exception': 9, 'priority': 2} |
| Attribute status | {'proposed': 134, 'existing_standard': 74, 'existing_custom': 90, 'unresolved': 12} |
| Evidence verified in source | 97.4% |
| Statements classified | 100.0% of 2265 |
| Condition statements cited by a condition | 94.3% |
| Unresolved items | 201 |
| Independent reviews / with issues | 39 / 28 |
| Custom attribute proposals (deduplicated, all pending review) | 123 |
| Cost | $0.00 total; per scheme 4.1 calls, 18935 input + 4198 output tokens, 42 s of model time |

## Most frequent quality flags

* 41× #: added by the gap review (independent reviewer found a requirement)
* 13× #: added by the gap review (labelled as a condition but uncited)
* 13× #: value encoded in attribute name # (use a general attribute + value)
* 8× # (exception) is not placed in the logic tree
* 8× #: evidence not_found
* 7× logic reference # does not exist
* 6× # (inclusion) is not placed in the logic tree
* 3× # custom attribute proposal(s) not used by any condition were dropped
* 2× # (exclusion) is not placed in the logic tree
* 1× gap review (labelled as a condition but uncited) failed: nvidia failed after # attempts: T
* 1× gap review (independent reviewer found a requirement) failed: nvidia failed after # attemp
* 1× independent review could not be completed
* 1× independent reviewer sees no requirement in # (cited by the extraction)
* 1× #: new attribute new:x_has_registered_land_record_before_accident has no proposal
* 1× #: new attribute new:x_death_or_disability_due_to_accident has no proposal
* 1× #: new attribute new:x_is_legal_heir_or_relative_of_deceased has no proposal
* 1× #: new attribute new:x_has_valid_permanent_driving_license has no proposal
* 1× #: new attribute new:death_excluded_cause has no proposal
* 1× #: new attribute new:deceased_worker_died_due_to_accident has no proposal
* 1× #: attribute # is not in the registry
* 1× #: new attribute new:daughter_unmarried has no proposal
* 1× #: new attribute new:is_wild_animal_attack_victim has no proposal
* 1× #: new attribute new:has_proof_of_wild_animal_attack has no proposal
* 1× #: new attribute new:attack_by_excluded_creature has no proposal
* 1× #: new attribute new:is_legal_heir_or_relative_of_deceased has no proposal

## Most-used proposed custom attributes

* `new:applicant_type` (enum): The type of entity applying for the scheme (e.g. individual, institution, organisation). (3 schemes)
* `new:annual_event_capacity_count` (integer): Number of events or programmes the organization has capacity to conduct in a year. (1 schemes)
* `new:applicant_category_stand_up_india` (boolean): Applicant is an SC/ST individual or a woman entrepreneur. (1 schemes)
* `new:applicant_is_investor_or_entrepreneur` (boolean): Whether the applicant is an investor or entrepreneur establishing a Way Side Amenity project. (1 schemes)
* `new:applicant_is_nominee_dependant_or_legal_heir_of_deceased_registered_worker` (boolean): Whether the applicant is the nominee, dependant, or legal heir of a deceased registered building or other construction worker. (1 schemes)
* `new:application_recommended_and_routed_through_specified_body` (boolean): Whether the application is recommended by a Cultural Department/Wing, Zonal Cultural Center, National Academy, or body of similar stature and routed through that organization. (1 schemes)
* `new:application_within_months_after_final_exam` (integer): Maximum number of months after final exam completion within which the candidate must apply. (1 schemes)
* `new:application_within_one_year_from_child_birth` (boolean): Whether the application is submitted within one year from the date of birth of the child. (1 schemes)
* `new:application_within_one_year_from_commencement` (boolean): Whether the capital subsidy application is submitted within one year from the date of commencement of operation. (1 schemes)
* `new:applies_at_officer_level` (boolean): Whether the applicant is applying at the officer level (as opposed to soldier/jawan level). (1 schemes)
* `new:auditor_iso_certified` (boolean): Whether the safety audit is conducted by auditors from a recognized ISO-certified agency. (1 schemes)
* `new:availed_fee_waiver_admission_2023_24_btech_integrated_law` (boolean): Whether the applicant has previously received a fee waiver during the 2023-24 admission cycle for B.Tech or Five-Year Integrated Law Programs. (1 schemes)
* `new:availed_shramyogi_cycle_subsidy_during_employment_period` (boolean): Whether the applicant has already availed the Shramyogi Cycle Subsidy scheme at any time during their employment period. (1 schemes)
* `new:availing_50_percent_power_subsidy` (boolean): Applicant is currently availing the existing 50% power subsidy scheme. (1 schemes)
* `new:bill_details_complete` (boolean): Whether the purchase bill contains all required details (beneficiary name, shopkeeper GST number, cycle chassis number, chassis size) without omissions. (1 schemes)
* `new:bill_has_beneficiary_name` (boolean): Whether the purchase bill includes the name of the beneficiary. (1 schemes)
* `new:bill_has_cycle_chassis_number` (boolean): Whether the purchase bill includes the cycle chassis number. (1 schemes)
* `new:bill_has_shopkeeper_gst_number` (boolean): Whether the purchase bill includes the shopkeeper's GST number. (1 schemes)
* `new:canvassing_engaged_in` (boolean): Whether the applicant organization has engaged in canvassing in any form. (1 schemes)
* `new:capital_expenditure` (integer): The amount of capital expenditure incurred by the applicant as approved by the department. (1 schemes)
* `new:cause_of_death` (enum): The cause of death of the registered unorganized worker. (1 schemes)
* `new:civil_surgeon_disability_certificate` (boolean): Whether the applicant holds a medical certificate issued by the Civil Surgeon certifying a listed disability. (1 schemes)
* `new:claim_is_for_family_member_death_or_accident` (boolean): Whether the benefit claim is for the death or accident of a family member rather than the death of the registered worker. (1 schemes)
* `new:collateral_required_threshold_individual` (integer): The loan amount above which an individual beneficiary must provide collateral security in the shape of land/property or an acceptable guarantee. (1 schemes)
* `new:collateral_required_threshold_shg_fpo` (integer): The loan amount above which an SHG or FPO beneficiary must provide collateral security in the shape of land/property or an acceptable guarantee. (1 schemes)
