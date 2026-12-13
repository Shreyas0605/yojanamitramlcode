# Extraction report: pilot_claude

Version 1.0.0. Schemes: 40; status {'needs_review': 38, 'completed': 2}.

| Measure | Value |
|---|---|
| Conditions | 393 {'inclusion': 323, 'exclusion': 52, 'exception': 13, 'priority': 5} |
| Attribute status | {'existing_standard': 113, 'existing_custom': 86, 'proposed': 194} |
| Evidence verified in source | 100.0% |
| Statements classified | 100.0% of 2265 |
| Condition statements cited by a condition | 99.0% |
| Unresolved items | 289 |
| Independent reviews / with issues | 40 / 37 |
| Custom attribute proposals (deduplicated, all pending review) | 155 |
| Cost | $0.00 total; per scheme 4.2 calls, 19339 input + 4446 output tokens, 0 s of model time |

## Most frequent quality flags

* 2× #: added by the gap review (independent reviewer found a requirement)
* 1× independent reviewer sees no requirement in # (cited by the extraction)
* 1× #: value(s) # not allowed for x_is_business_entity_type
* 1× #: value encoded in attribute name # (use a general attribute + value)

## Most-used proposed custom attributes

* `new:current_course_level` (enum): The level of the programme the person is currently enrolled in (e.g. school, certificate, diploma, undergraduate degree, postgraduate degree, MPhil, PhD). (3 schemes)
* `new:institution_empowered_to_award_degrees` (boolean): Whether the institution where the person studies has legal power to award its own degrees. (2 schemes)
* `new:institution_has_valid_naac_accreditation` (boolean): Whether the university/institution where the person studies holds a currently valid accreditation from the National Assessment and Accreditation Council (NAAC). (2 schemes)
* `new:academic_discipline` (enum): The broad academic discipline or domain of the person's study, teaching or research (e.g. social sciences, natural sciences, engineering, humanities). (1 schemes)
* `new:academic_role` (enum): The person's role in an academic or research institution, distinguishing regular (permanent) faculty from contractual/guest faculty and from research scholars and post-doctoral fellows. (1 schemes)
* `new:accident_type` (enum): Kind of accident that caused the death or injury, e.g. vehicular or other. (1 schemes)
* `new:annual_cultural_expenditure` (number): Amount in rupees the organisation spent on cultural activities in a year. (1 schemes)
* `new:annual_event_capacity` (integer): Number of events or programmes the organisation has the capacity to conduct in a year. (1 schemes)
* `new:artisan_craft` (enum): The craft or trade practised by the artisan (e.g. leather work, pottery, carpentry, weaving, coir, smithy). (1 schemes)
* `new:artisan_craft_sector` (enum): The craft or trade sector in which the artisan works (e.g. handloom, handicraft, khadi, coir, leather, pottery). (1 schemes)
* `new:auditor_agency_iso_certified` (boolean): The (safety) audit for which assistance is claimed was conducted by auditors from a recognized ISO-certified agency. (1 schemes)
* `new:availed_fee_waiver_at_admission` (boolean): Whether the student received (availed) a fee waiver at the time of admission to the current programme. (1 schemes)
* `new:availing_benefit_under_other_scheme` (boolean): Whether the person is currently receiving benefits under any other government scheme (other than the scheme being applied for). (1 schemes)
* `new:availing_power_subsidy_scheme` (boolean): Whether the person is currently availing the existing (50%) electricity power subsidy scheme for power loom units. (1 schemes)
* `new:bicycle_frame_size` (number): Size of the bicycle's chassis (frame) in inches. (1 schemes)
* `new:bocw_board_state` (enum): The State/UT whose Building and Other Construction Workers Welfare Board the worker is registered with. (1 schemes)
* `new:bocw_welfare_board` (enum): The State or Union Territory Building and Other Construction Workers Welfare Board with which the person is registered as a construction worker beneficiary; 'none' if not registered with any board. (1 schemes)
* `new:borrower_type` (enum): In whose name the loan was availed: an individual borrower directly, or a group such as a weaver group, SHG or joint liability group. (1 schemes)
* `new:business_activity_type` (enum): The kind of economic activity the unit carries out (e.g. manufacturing, processing, trading, services). (1 schemes)
* `new:capital_investment` (number): Amount of fixed capital investment / capital expenditure incurred on the project, in rupees, as approved by the department. (1 schemes)
* `new:cause_of_death` (enum): Category of the cause of a person's death. (1 schemes)
* `new:claim_event` (enum): The event (and the person it happened to) for which death/disability assistance is claimed, e.g. death or permanent disability of the registered worker, or death or accident of a family member. (1 schemes)
* `new:collateral_property_state` (enum): The State or Union Territory in which the immovable property offered as collateral security for a loan is situated. (1 schemes)
* `new:collateral_property_type` (enum): The kind of immovable property offered as collateral security for a loan. (1 schemes)
* `new:collateral_value_percent_of_loan` (number): The assessed value of the security (immovable property) offered as collateral, expressed as a percentage of the loan amount sanctioned. (1 schemes)
