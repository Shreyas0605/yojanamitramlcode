# Extraction report: pilot4

Version 1.0.0. Schemes: 40; status {'needs_review': 35, 'completed': 5}.

| Measure | Value |
|---|---|
| Conditions | 342 {'inclusion': 267, 'exclusion': 62, 'priority': 5, 'exception': 8} |
| Attribute status | {'existing_standard': 71, 'existing_custom': 92, 'proposed': 175, 'unresolved': 4} |
| Evidence verified in source | 98.8% |
| Statements classified | 100.0% of 2265 |
| Condition statements cited by a condition | 95.5% |
| Unresolved items | 208 |
| Independent reviews / with issues | 40 / 29 |
| Custom attribute proposals (deduplicated, all pending review) | 162 |
| Cost | $0.00 total; per scheme 3.1 calls, 16034 input + 4612 output tokens, 52 s of model time |

## Most frequent quality flags

* 65× #: added by the gap review (independent reviewer found a requirement); its place in the lo
* 14× #: value encoded in attribute name # (use a general attribute + value)
* 13× # (inclusion) is not placed in the logic tree
* 11× #: added by the gap review (labelled as a condition but uncited); its place in the logic t
* 7× # (exception) is not placed in the logic tree
* 4× #: evidence not_found
* 4× # (exclusion) is not placed in the logic tree
* 3× # custom attribute proposal(s) not used by any condition were dropped
* 3× #: exclusion is not under # (would make the excluded group a requirement)
* 2× logic reference # does not exist
* 2× independent reviewer sees no requirement in # (cited by the extraction)
* 2× #: value(s) # not allowed for occupation
* 1× #: attribute # is not in the registry
* 1× gap review (independent reviewer found a requirement) failed: nvidia failed after # attemp
* 1× #: new attribute new:is_phd_or_pdf_scholar_in_advanced_stage has no proposal
* 1× #: new attribute new:is_affiliated_with_eligible_institution has no proposal
* 1× #: new attribute new:x_has_it_skills has no proposal
* 1× #: evidence found in #, not in the cited # (corrected)

## Most-used proposed custom attributes

* `new:applicant_type` (enum): The category of the applicant (e.g., business entity, individual, society). (2 schemes)
* `new:age_limit_waived_for_disabled` (boolean): Indicates whether the applicant is a disabled citizen for whom the normal age limit does not apply. (1 schemes)
* `new:already_receiving_specified_schemes_assistance` (boolean): Whether the child is already receiving assistance under Scholarship, Unemployment Allowance, or Handicapped Pension Schemes of Social Justice & Empowerment Department, Haryana. (1 schemes)
* `new:annual_event_capacity_count` (integer): Number of events or programmes the organization has capacity to conduct in a year. (1 schemes)
* `new:annual_premium_inr_per_head` (integer): The annual premium amount in Indian Rupees that an affected fisherman must pay per head under the scheme. (1 schemes)
* `new:applicant_is_investor_or_entrepreneur` (boolean): Whether the applicant is an investor or entrepreneur establishing a Way Side Amenity project under the scheme. (1 schemes)
* `new:application_recommended_and_routed_through_eligible_cultural_body` (boolean): Whether the application is recommended by the Cultural Department/Wing of Central/State Government/UT Administration, a Zonal Cultural Center, a National Academy, or a body of similar stature, and routed through that organization only. (1 schemes)
* `new:application_within_150_days_of_accident` (boolean): Whether the application is submitted within 150 days from the date of the accident. (1 schemes)
* `new:application_within_one_year_from_commencement` (integer): Whether the capital subsidy application is submitted within one year from the date of commencement of operation. (1 schemes)
* `new:applies_at_officer_level` (boolean): Whether the scheme or position is at the officer level in the armed forces. (1 schemes)
* `new:attack_by_excluded_creature` (boolean): Whether the attack was by a snake, monitor lizard, or other poisonous creature, which is excluded from the scheme. (1 schemes)
* `new:availed_scheme_once_during_employment_period` (boolean): Whether the applicant has availed this scheme only once during their employment period. (1 schemes)
* `new:availing_50_percent_power_subsidy` (boolean): Whether the applicant is availing the existing 50% power subsidy scheme (1 schemes)
* `new:belongs_to_dnt_community` (boolean): Applicant belongs to a Denotified, Nomadic, or Semi-Nomadic (DNT) community as recognised by the Government of Madhya Pradesh. (1 schemes)
* `new:beneficiary_alive` (boolean): Indicates whether the beneficiary is deceased or alive. (1 schemes)
* `new:beneficiary_contribution_percent` (integer): The percentage of the project cost that the beneficiary must contribute under the scheme. (1 schemes)
* `new:beneficiary_type` (enum): Whether the applicant is a female worker or the wife of a male worker under the maternity scheme. (1 schemes)
* `new:bill_has_beneficiary_name` (boolean): Whether the purchase bill includes the name of the beneficiary. (1 schemes)
* `new:bill_has_cycle_chassis_number` (boolean): Whether the purchase bill includes the cycle chassis number. (1 schemes)
* `new:bill_has_incomplete_details` (boolean): Whether the purchase bill has incomplete details, which disqualifies the applicant from assistance. (1 schemes)
* `new:bill_has_shopkeeper_gst_number` (boolean): Whether the purchase bill includes the shopkeeper's GST number. (1 schemes)
* `new:canvassing_engaged_in` (boolean): Whether the applicant organization has engaged in canvassing in any form. (1 schemes)
* `new:capital_expenditure_inr` (integer): The amount of capital expenditure incurred by the applicant for the project, as approved by the department. (1 schemes)
* `new:citizen_of_puducherry` (boolean): Whether the applicant is a citizen of Puducherry as required by the scheme. (1 schemes)
* `new:claim_is_for_family_member_death_or_accident` (boolean): Whether the benefit claim concerns the death or accident of a family member rather than the death of the registered worker. (1 schemes)
