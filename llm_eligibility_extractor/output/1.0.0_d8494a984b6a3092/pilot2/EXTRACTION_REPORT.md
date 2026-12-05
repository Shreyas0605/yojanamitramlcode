# Extraction report: pilot2

Version 1.0.0. Schemes: 60; status {'needs_review': 40, 'completed': 19, 'failed': 1}.

| Measure | Value |
|---|---|
| Conditions | 386 {'inclusion': 293, 'exclusion': 87, 'exception': 4, 'priority': 2} |
| Attribute status | {'proposed': 188, 'existing_standard': 76, 'existing_custom': 119, 'unresolved': 3} |
| Evidence verified in source | 97.4% |
| Statements classified | 98.7% of 3250 |
| Condition statements cited by a condition | 95.8% |
| Unresolved items | 101 |
| Independent reviews / with issues | 39 / 0 |
| Custom attribute proposals (deduplicated, all pending review) | 183 |
| Cost | $0.00 total; per scheme 2.0 calls, 10649 input + 3231 output tokens, 29 s of model time |

## Most frequent quality flags

* 29× #: added by the gap review; its place in the logic tree was set automatically
* 10× # node # has # children
* 10× #: evidence not_found
* 3× # custom attribute proposal(s) not used by any condition were dropped
* 3× # (exception) is not placed in the logic tree
* 3× # (exclusion) is not placed in the logic tree
* 2× #: attribute # is not in the registry
* 2× # (inclusion) is not placed in the logic tree
* 1× #: operator greater_than_or_equal on yes/no attribute x_production_started_on_or_after_#_#
* 1× #: new attribute new:x_is_new_small_medium_manufacturing_enterprise_backward_block has no 
* 1× independent review could not be completed
* 1× #: operator greater_than_or_equal on yes/no attribute x_bride_age_at_least_#
* 1× #: operator greater_than_or_equal on yes/no attribute x_groom_age_at_least_#
* 1× provider failure
* 1× logic reference # does not exist
* 1× #: exclusion is not under # (would make the excluded group a requirement)

## Most-used proposed custom attributes

* `new:accepts_no_extra_remuneration_beyond_office_hours` (boolean): Applicant accepts that no extra remuneration shall be allowed for working beyond office hours or on Saturdays, Sundays or Gazetted Holidays. (1 schemes)
* `new:accepts_no_leave_entitlement` (boolean): Applicant accepts that they shall not be entitled to any kind of leave during the internship. (1 schemes)
* `new:age_of_exit_and_start_of_pension` (integer): The age at which a subscriber exits the Atal Pension Yojana scheme and starts receiving the guaranteed minimum pension. (1 schemes)
* `new:alive_family_members_below_18` (boolean): Indicates whether all alive family members are below the age of 18 years, affecting disbursement timing (1 schemes)
* `new:already_receiving_scholarship_unemployment_allowance_or_handicapped_pension` (boolean): The child is already receiving assistance under the Scholarship, Unemployment Allowance, or Handicapped Pension Schemes implemented by the Social Justice & Empowerment Department, Haryana. (1 schemes)
* `new:annual_income_less_than_minimum_wages_prescribed_income` (number): Income of parents, close relatives or the applicant's own income from all sources is less than the income prescribed under the Minimum Wages. (1 schemes)
* `new:appeared_final_exam_or_completed_grad_pg_waiting_admission_job` (boolean): Applicant has appeared in final exam or just completed Graduation/PG and is waiting for admission to higher studies or job. (1 schemes)
* `new:applicant_is_business_entity` (boolean): Whether the applicant is a business entity as opposed to an individual or other non-business applicant type. (1 schemes)
* `new:applicant_is_sc_st_or_woman_entrepreneur` (boolean): Applicant is an individual belonging to Scheduled Caste or Scheduled Tribe, or is a woman entrepreneur. (1 schemes)
* `new:application_within_150_days` (boolean): Whether the application is submitted in the office of the concerned District Agriculture Officer within 150 days of the accident. (1 schemes)
* `new:application_within_3_years_of_marriage` (boolean): Whether the incentive application is submitted within 3 years from the date of marriage. (1 schemes)
* `new:applying_at_officer_level` (boolean): The applicant is applying at the officer level rather than the soldier (jawan) level. (1 schemes)
* `new:availed_fee_waiver_admission_2023_24_btech_integrated_law` (boolean): Whether the applicant previously received a fee waiver during the 2023-24 admission cycle for B.Tech or Five-Year Integrated Law Programs. (1 schemes)
* `new:availed_scheme_once_during_employment_period` (boolean): Applicant has not previously availed this scheme during their employment period. (1 schemes)
* `new:availing_other_tuition_fee_reimbursement_benefit` (boolean): Whether the ward is availing any other benefit of reimbursement of tuition fees. (1 schemes)
* `new:belongs_to_dnt_community` (boolean): Applicant belongs to a Denotified, Nomadic, or Semi-Nomadic (DNT) community as recognised by the scheme. (1 schemes)
* `new:bicycle_has_valid_purchase_bill` (boolean): The bicycle possesses a valid bill of purchase. (1 schemes)
* `new:bill_has_incomplete_details` (boolean): Purchase bill lacks required details such as beneficiary name, GST number, or chassis number. (1 schemes)
* `new:bill_has_required_details_and_chassis_at_least_22_inches` (boolean): Purchase bill includes beneficiary name, shopkeeper GST number, cycle chassis number, and chassis size not less than 22 inches. (1 schemes)
* `new:canvassing_disqualification` (boolean): The applicant organization engages in canvassing in any form. (1 schemes)
* `new:child_of_worker_in_gujarat_factory_or_institution` (boolean): The applicant is a child of a worker who is employed in a factory or institution located in Gujarat state. (1 schemes)
* `new:co_authored_paper_first_author_priority` (boolean): Whether the applicant is the first author of a co-authored paper, which gives priority in selection. (1 schemes)
* `new:completed_or_appeared_first_year_2nd_semester_pg_or_pursuing_research_phd` (boolean): Applicant is a graduate student who has completed/appeared in term-end exams of 1st year/2nd semester of post-graduate programme or is pursuing research/PhD. (1 schemes)
* `new:complies_with_way_side_amenities_policy_2016` (boolean): Unit is established and operated in accordance with the definitions and standards laid out in the Department's Way Side Amenities Policy 2016. (1 schemes)
* `new:contribution_period_from_joining_to_60` (boolean): Whether the subscriber contributes the prescribed contribution amount from the age of joining APY till the age of 60 years. (1 schemes)
