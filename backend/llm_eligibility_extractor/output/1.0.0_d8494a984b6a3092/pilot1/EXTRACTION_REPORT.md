# Extraction report: pilot1

Version 1.0.0. Schemes: 60; status {'completed': 19, 'failed': 35, 'needs_review': 6}.

| Measure | Value |
|---|---|
| Conditions | 107 {'inclusion': 93, 'exclusion': 14} |
| Attribute status | {'existing_standard': 34, 'existing_custom': 52, 'proposed': 21} |
| Evidence verified in source | 100.0% |
| Statements classified | 24.6% of 3250 |
| Condition statements cited by a condition | 96.9% |
| Unresolved items | 63 |
| Independent reviews / with issues | 9 / 1 |
| Custom attribute proposals (deduplicated, all pending review) | 21 |
| Cost | $0.00 total; per scheme 1.9 calls, 11871 input + 26479 output tokens, 261 s of model time |

## Most frequent quality flags

* 34× schema validation failed after repair
* 1× independent review: # high/medium issue(s)
* 1× provider failure

## Most-used proposed custom attributes

* `new:already_availed_state_incentive_scheme` (boolean): Whether the unit has been registered, issued eligibility certificates, and had incentives sanctioned and disbursed under the respective State Incentive Scheme. (1 schemes)
* `new:course_level_or_type` (enum): Whether the course is undergraduate first year, higher class, or professional course. (1 schemes)
* `new:employed_in_operation_of_commercial_vehicles` (boolean): Whether the person is employed in operating commercial vehicles such as cars, taxis, luxury taxis, light commercial vehicles, vans, auto-rickshaws, tempos, lorries, trucks, or buses. (1 schemes)
* `new:enterprise_registered_with_appropriate_authority` (boolean): Whether the enterprise (MSME) is registered with the appropriate government authority, such as Udyog Aadhaar or EM Part-II. (1 schemes)
* `new:holds_date_of_commencement_certificate_directorate_textiles` (boolean): Whether the unit holds a Date of Commencement Certificate issued by the Director of Textiles. (1 schemes)
* `new:holds_eligibility_certificate_directorate_textiles` (boolean): Whether the unit holds an Eligibility Certificate issued by the Director of Textiles on satisfaction of arrangement. (1 schemes)
* `new:holds_registration_certificate_directorate_textiles` (boolean): Whether the unit holds a Registration Certificate issued by the Director of Textiles. (1 schemes)
* `new:holds_state_scheme_eligibility_certificate_no_claim` (boolean): Whether the unit has been registered and issued eligibility certificates under the respective State Incentive Scheme but no claim and sanction of incentive has been made. (1 schemes)
* `new:institution_is_government_or_recognized` (boolean): Whether the educational institution is government-run or recognized by an appropriate authority. (1 schemes)
* `new:institution_state` (enum): The state or union territory where the educational institution is located. (1 schemes)
* `new:investment_focused_on_safety_enhancement` (boolean): Whether the investment in new plant, machinery and equipment is focused towards enhancing safety (eligible for subsidy under the scheme). (1 schemes)
* `new:is_eligible_implementing_organisation` (boolean): Whether the organisation is an eligible implementing organisation under the scheme, such as an industry association, textile company, export council, or related eligible organization. (1 schemes)
* `new:is_enrolled_or_admitted` (boolean): Whether the applicant is currently enrolled in or has been admitted to a course of study. (1 schemes)
* `new:is_regular_student` (boolean): Whether the applicant is a regular student (as opposed to private, distance, or correspondence mode). (1 schemes)
* `new:item_of_manufacture_on_restrictive_list` (boolean): Whether the item of manufacture falls in the restrictive list notified by the State Government (disqualifying if true). (1 schemes)
* `new:mandatory_institution_fees_paid` (boolean): Whether the mandatory fees, including prescribed tuition and examination fees, at the applicant's institution are paid. (1 schemes)
* `new:production_start_date` (date): The date on which the unit commenced production. (1 schemes)
* `new:registered_with_andhra_pradesh_bocwwb` (boolean): Whether the applicant holds active registration as a construction worker with the Andhra Pradesh Building and Other Construction Workers Welfare Board. (1 schemes)
* `new:safety_audit_conducted_by_recognized_iso_certified_agency` (boolean): Whether the safety audit is performed by auditors from an agency recognized and ISO-certified. (1 schemes)
* `new:unit_in_commercial_production` (boolean): Whether the industrial unit is in commercial production (as distinct from regular production at disbursement or being a closed unit). (1 schemes)
* `new:unit_in_textile_manufacturing_or_processing` (boolean): Whether the unit is engaged in the manufacturing and processing of textiles, apparel and technical textiles products. (1 schemes)
