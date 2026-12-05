# Source-to-Extraction Traceability — First 250 Schemes

Generated: 2026-12-03T05:33:20.655054+00:00  

Every atomic rule is linked to the exact source statement it was extracted from. One source statement can produce several atomic rules; they share the same Source ID. The `Logical Role` column records AND/OR membership, negation, conditionality, and procedural status; the full logic tree for each scheme is printed above its table.

Scheme-level statements: **1324**; rules linked: **1583**; coverage **100%**.

Legend: `standard` = one of the 73 profile fields; `existing registry` = engine attribute already defined; `existing custom` = reused dynamic attribute; `new custom` = created for this scope, pending registration; `verbatim question` = subjective/procedural fact asked directly.

## 1. Pradhan Mantri Jan Dhan Yojana (PMJDY) (scheme_id 1)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a citizen of India. | R1 | Applicant is a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Any individual aged 10 years and above is eligible to open a PMJDY account. | R2 | Applicant is aged 10 years or above | `age` → profile field `age` | inclusion |
| S3 | Non-residents of India (NRIs) are not eligible to open a PMJDY account. | R3 | Applicant is not a Non-Resident Indian | `x_is_non_resident_indian` (existing custom attribute) | exclusion (negated/NOT) |

## 2. Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY) (scheme_id 2)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be aged between 18 years (completed) and 50 years (less than 51 years) at the time of initial enrollment. | R1 | Applicant is at least 18 years old at enrolment | `age` → profile field `age` | inclusion |
| S1 | The applicant must be aged between 18 years (completed) and 50 years (less than 51 years) at the time of initial enrollment. | R2 | Applicant is 50 years or younger at enrolment (less than 51) | `age` → profile field `age` | inclusion |
| S2 | The individual must hold a Savings Bank Account or Post Office Account with a participating bank/financial institution. | R3 | Holds a savings bank or post office account with a participating institution | `has_bank_account` → profile field `bank_account_available` | inclusion |
| S3 | Consent for enrollment and mandatory annual auto-debit of the premium must be provided to the bank. | R4 | Consent given for enrolment and annual auto-debit of premium | `x_consents_to_auto_debit_premium` (existing custom attribute) | inclusion |

## 3. Pradhan Mantri Suraksha Bima Yojana (PMSBY) (scheme_id 3)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Age Criteria: Applicants must be between 18 years and 70 years of age. | R1 | Applicant is at least 18 years old | `age` → profile field `age` | inclusion |
| S1 | Age Criteria: Applicants must be between 18 years and 70 years of age. | R2 | Applicant is 70 years old or younger | `age` → profile field `age` | inclusion |
| S2 | Bank Account Requirement: Must hold a Savings Bank Account (including Jan Dhan accounts) with a participating bank. | R3 | Holds a savings bank account (Jan Dhan qualifies) with a participating bank | `has_bank_account` → profile field `bank_account_available` | inclusion |
| S3 | Consent for Auto-Debit: The applicant must give a one-time consent to the bank to auto-debit the premium amount (₹20) annually from their savings account by May 31st of the renewal year. | R4 | One-time consent to annual auto-debit of ₹20 premium | `x_consents_to_auto_debit_premium` (existing custom attribute) | inclusion |

## 4. Atal Pension Yojana (APY) (scheme_id 4)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R_NRI"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Citizenship: Must be an Indian citizen. | R1 | Applicant is an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Age Requirement: Must be between 18 years and 40 years of age. | R2 | Applicant is at least 18 years old | `age` → profile field `age` | inclusion |
| S2 | Age Requirement: Must be between 18 years and 40 years of age. | R3 | Applicant is 40 years old or younger at entry | `age` → profile field `age` | inclusion |
| S3 | Bank Account: Must hold a valid savings bank account or post office savings account. | R4 | Holds a valid savings bank or post office savings account | `has_bank_account` → profile field `bank_account_available` | inclusion |
| S4 | Income Tax Payers (Effective October 1, 2022): Any individual who is or has been an income-tax payer (meaning they are assessed for income tax under the Income Tax Act, 1961) is ineligible to join APY. | R5 | Applicant is not, and has not been, an income-tax payer | `x_was_income_tax_payer` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Non-Residents: Non-Resident Indians (NRIs) are generally excluded, though they can maintain an existing APY if they become an NRI after enrolment, subject to specific regulatory guidelines. | R_NRI | Non-Resident Indians are excluded (existing enrollees may continue subject to regulatory guidelines) | `x_is_non_resident_indian` (existing custom attribute) | exclusion (negated/NOT) |

## 5. Pradhan Mantri Mudra Yojana (PMMY) (scheme_id 5)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Any Indian Citizen who is engaged in an income-generating activity and has a business plan for a non-farm sector micro/small enterprise, such as manufacturing, processing, trading, or service sector. | R1 | Applicant is an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S1 | Any Indian Citizen who is engaged in an income-generating activity and has a business plan for a non-farm sector micro/small enterprise, such as manufacturing, processing, trading, or service sector. | R2 | Engaged in or planning a non-farm income-generating micro/small enterprise (manufacturing, processing, trading or services) | `x_runs_non_farm_micro_enterprise` (existing custom attribute) | inclusion |
| S2 | The applicant must be a proprietor, partner, or owner of a Non-Corporate Small Business Segment (NCSBS) unit. | R3 | Applicant is a proprietor, partner or owner of a Non-Corporate Small Business Segment unit | `x_is_non_corporate_business_owner` (existing custom attribute) | inclusion |
| S3 | The applicant or the business must not be a defaulter on any previous loan from any bank or financial institution. | R5 | Not a defaulter on any previous loan from a bank or financial institution | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S4 | Large corporate entities or businesses registered under the Companies Act. | R4 | Not a large corporate entity or a company under the Companies Act | `x_is_companies_act_company` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Businesses engaged purely in agricultural activities (e.g., crop cultivation, horticulture). | R6 | Business is not purely agricultural | `x_is_agricultural_business` (existing custom attribute) | exclusion (negated/NOT) |

## 6. Stand Up India Scheme (scheme_id 6)

Source method: `manual_review` · Logic: `{"op": "all", "items": [{"op": "any", "items": ["R1", "R2", "R3"], "label": "SC or ST or woman entrepreneur"}, "R4", "R5", "R6", {"op": "any", "items": ["R7", {"op": "all", "items": ["R8", "R9"], "label": "non-individual enterprise: 51% shareholding AND controlling stake"}], "label": "individual or non-individual enterprise"}, "R10", "R11", "R12", "R13"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must be an SC/ST individual or a Woman entrepreneur. | R1 | Applicant belongs to the Scheduled Caste (SC) category | `social_category` → profile field `caste` | inclusion; alternative pathway: SC or ST or woman entrepreneur |
| S1 | Applicant must be an SC/ST individual or a Woman entrepreneur. | R2 | Applicant belongs to the Scheduled Tribe (ST) category | `social_category` → profile field `caste` | inclusion; alternative pathway: SC or ST or woman entrepreneur |
| S1 | Applicant must be an SC/ST individual or a Woman entrepreneur. | R3 | Applicant is a woman entrepreneur | `is_woman_entrepreneur` (existing registry attribute) | inclusion; alternative pathway: SC or ST or woman entrepreneur |
| S2 | Applicant must be 18 years of age or above. | R4 | Applicant is at least 18 years old | `age` → profile field `age` | inclusion |
| S3 | The loan is available only for greenfield projects. In this context, greenfield means the beneficiary’s first-time venture. | R5 | Project is a greenfield (first-time) venture | `x_is_first_time_venture` (existing custom attribute) | inclusion |
| S4 | The enterprise must be in the Manufacturing, Trading, or Services sector. | R6 | Enterprise is in the manufacturing, trading or services sector | `x_enterprise_sector` (existing custom attribute) | inclusion |
| S5 | In case of non-individual enterprises (e.g., Company, Partnership Firm), 51% of the shareholding and controlling stake must be held by either SC/ST and/or Woman entrepreneur. | R7 | Enterprise is an individual enterprise (not a company, partnership firm or other non-individual entity) | `x_is_individual_enterprise` (existing custom attribute) | inclusion; alternative pathway: individual or non-individual enterprise |
| S5 | In case of non-individual enterprises (e.g., Company, Partnership Firm), 51% of the shareholding and controlling stake must be held by either SC/ST and/or Woman entrepreneur. | R8 | Non-individual enterprise: SC/ST and/or woman entrepreneur(s) hold at least 51% of the shareholding | `x_eligible_shareholding_percentage` (existing custom attribute) | inclusion; alternative pathway: individual or non-individual enterprise |
| S5 | In case of non-individual enterprises (e.g., Company, Partnership Firm), 51% of the shareholding and controlling stake must be held by either SC/ST and/or Woman entrepreneur. | R9 | Non-individual enterprise: controlling stake is held by SC/ST and/or woman entrepreneur(s) | `x_sc_st_or_woman_controlling_stake` (existing custom attribute) | inclusion; alternative pathway: individual or non-individual enterprise |
| S6 | The borrower should not be a defaulter to any bank or financial institution. | R10 | Applicant is not a defaulter to any bank or financial institution | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S7 | Projects intended for refinancing existing loans or restructuring previous debts. | R11 | Project is not for refinancing existing loans or restructuring previous debts | `x_project_is_refinancing_or_restructuring` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | Projects related to 'Brownfield' investments (expansion or modernization of an existing unit), as the scheme targets greenfield (new) ventures. | R12 | Project is not a brownfield investment | `x_project_is_brownfield_investment` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | Loans solely for personal consumption, education, or other non-business related purposes. | R13 | Loan is not solely for personal consumption, education or other non-business purposes | `x_loan_solely_for_personal_consumption_education_or_non_business` (existing custom attribute) | exclusion (negated/NOT) |

## 7. Sukanya Samriddhi Yojana (scheme_id 7)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6"], "label": "per-family account limit or twins/triplets exception"}, "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Beneficiary: The account must be opened in the name of a girl child who is a citizen and resident of India. | R1 | Girl child is a citizen of India | `x_child_is_citizen_of_india` (existing custom attribute) | inclusion |
| S1 | Beneficiary: The account must be opened in the name of a girl child who is a citizen and resident of India. | R2 | Girl child is a resident of India | `x_child_is_resident_of_india` (existing custom attribute) | inclusion |
| S2 | Age Restriction: The account must be opened before the girl child attains the age of 10 years. | R3 | Girl child is below 10 years of age at application | `x_child_below_10_years` (existing custom attribute) | inclusion |
| S3 | Account Limit: Only one account is permitted per girl child. | R7 | Only one SSY account per girl child | `x_ssy_accounts_for_child` (existing custom attribute) | exclusion |
| S4 | Family Limit: A maximum of two SSY accounts are permitted per family (i.e., for two girl children). | R5 | Family has fewer than two existing SSY accounts before this application | `x_ssy_accounts_in_family` (existing custom attribute) | exclusion; alternative pathway: per-family account limit or twins/triplets exception |
| S5 | Exception for Multiples: The limit of two accounts is waived in case of the birth of twins/triplets as the first birth, or if a girl is born first and subsequently twins are born. | R6 | Twins/triplets exception applies | `x_twins_triplets_exception_applies` (existing custom attribute) | inclusion; alternative pathway: per-family account limit or twins/triplets exception |
| S6 | Non-Residents: Non-Resident Indian (NRI) girl children are not eligible. | R4 | Girl child is not an NRI | `x_child_is_nri` (existing custom attribute) | exclusion (negated/NOT) |

## 8. National Social Assistance Programme (NSAP) - Old Age Pension (scheme_id 8)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Age Criterion: The applicant must be 60 years of age or above. | R1 | Applicant is 60 years or older | `age` → profile field `age` | inclusion |
| S2 | Poverty Criterion (BPL): The applicant must belong to a household Below the Poverty Line (BPL) according to the criteria prescribed by the Government of India, or equivalent state-defined poverty criteria where applicable. | R2 | Applicant belongs to a BPL household | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | Destitution Status: The applicant should generally be defined as destitute or lacking stable means of subsistence and family support. | R3 | Applicant is destitute or lacks stable means of subsistence and family support | `x_is_destitute` (existing custom attribute) | inclusion |
| S4 | Citizenship: The applicant must be a resident of the specific State/Union Territory where the application is being made. | R4 | Applicant is a resident of the State/UT where applying | `x_resident_of_application_state` (existing custom attribute) | inclusion |
| S5 | Existing Pension Holders: Beneficiaries receiving an equivalent or substantial amount of pension under any other statutory scheme (e.g., retired government employees receiving government pensions). | R5 | Applicant does not receive an equivalent or substantial pension under another statutory scheme | `x_receives_equivalent_statutory_pension` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Institutionalized Individuals: Persons residing in government-run institutions, rehabilitation centers, or old age homes where care is fully subsidized by the government. | R6 | Applicant does not live in a government-run institution with fully subsidised care | `x_in_government_institution` (existing custom attribute) | exclusion (negated/NOT) |

## 9. Mahatma Gandhi National Rural Employment Guarantee Act (MGNREGA) (scheme_id 9)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Must be a resident of a rural area (defined by the relevant State). | R1 | Applicant resides in a rural area | `is_rural` (existing registry attribute) | inclusion |
| S2 | Must be 18 years of age or above at the time of application. | R2 | Applicant is 18 years or older | `age` → profile field `age` | inclusion |
| S3 | Must belong to a household living in the local Gram Panchayat area. | R3 | Applicant's household lives in the local Gram Panchayat area | `x_household_lives_in_local_gram_panchayat_area` (existing custom attribute) | inclusion |
| S4 | Must volunteer to do unskilled manual labour. | R4 | Applicant volunteers to do unskilled manual labour | `x_volunteers_to_do_unskilled_manual_labour` (existing custom attribute) | inclusion |

## 10. Deen Dayal Upadhyaya Grameen Kaushalya Yojana (DDU-GKY) (scheme_id 10)

Source method: `first10_curated` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"], "label": "age, with relaxation for women, PVTG, SC/ST and PwD"}, "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a rural youth of India. | R1 | Applicant is a rural youth | `is_rural` (existing registry attribute) | inclusion |
| S2 | Age of the applicant must be between 18 and 35 years. | R2 | Applicant is aged 18 to 35 | `age` → profile field `age` | inclusion; alternative pathway: age, with relaxation for women, PVTG, SC/ST and PwD |
| S3 | The applicant must belong to a household defined as Below Poverty Line (BPL) as per central or state guidelines, or be a member of a household covered under the Socio-Economic and Caste Census (SECC) or other criteria defined by the Ministry of Rural Development (MoRD). | R4 | Household is BPL, SECC-covered or MoRD-defined poor | `x_bpl_or_secc_or_mord_criteria_household` (existing custom attribute) | inclusion |
| S4 | The upper age limit may be relaxed for women and candidates belonging to PVTGs, SC/ST, and Persons with Disabilities (PwD). | R3 | Applicant is 18 or older and qualifies for upper-age relaxation (woman, PVTG, SC/ST or PwD) | `x_age_relaxation_category` (existing custom attribute) | inclusion; alternative pathway: age, with relaxation for women, PVTG, SC/ST and PwD |
| S5 | Individuals residing in urban areas or urban slums are not eligible, as the scheme focuses exclusively on the rural poor. | R5 | Applicant does not live in an urban area or urban slum | `is_urban` (existing registry attribute) | exclusion (negated/NOT) |
| S6 | Youth who have already received similar comprehensive, placement-linked skill training under DDU-GKY or other MoRD schemes (to prevent duplication of benefits). | R6 | Applicant has not already received DDU-GKY or MoRD placement-linked training | `x_received_ddugky_or_mord_training` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Candidates who fail to meet the minimum educational qualification prescribed for the specific sector/course they wish to enroll in (e.g., some IT/technical courses require 10th or 12th pass). | R7 | Meets minimum education for the chosen sector or course | `x_meets_min_education_for_course` (existing custom attribute) | inclusion |

## 11. Pradhan Mantri Kaushal Vikas Yojana (PMKVY) (scheme_id 11)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Citizenship: Must be an Indian national. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Age Criteria: Generally targets individuals aged 15 to 45 years, though the primary focus remains on the working-age population (18-35). | R2 | Applicant must be aged 15 to 45 years | `age` → profile field `age` | inclusion |
| S3 | Most courses require a minimum qualification level (e.g., 8th, 10th, or 12th standard pass or dropout). | R3 | Applicant must meet the minimum education level for the chosen job role | `x_meets_min_education_for_course` (existing custom attribute) | inclusion |
| S4 | Duplication of Training: Individuals who have previously completed and received certification under PMKVY for the exact same job role/Qualification Pack are typically excluded from enrolling again in the same course under the STT component. | R5 | Applicant must not have previously completed PMKVY certification for the same job role | `x_previously_completed_pmkvy_same_job_role` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Full-Time Students: Candidates who are currently enrolled as full-time regular students in formal education institutions (schools, colleges) are generally excluded from the Short Term Training component, unless the specific scheme guidelines permit academic linkage. | R4 | Applicant must not be a full-time regular student | `is_student` (existing registry attribute) | exclusion (negated/NOT) |
| S6 | Registration on Skill India Digital (SID) Portal: The candidate must first register on the official Skill India Digital portal to create a unique candidate ID and express interest in skill training. | R6 | Applicant must register on the Skill India Digital portal | `x_registered_on_skill_india_digital` (existing custom attribute) | inclusion |

## 12. Ujjwala Yojana 2.0 (scheme_id 12)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must be an adult woman (aged 18 years or above). | R1 | Applicant must be an adult woman aged 18 years or above | `age` → profile field `age` | inclusion |
| S2 | Applicant must belong to a Below Poverty Line (BPL) household as per the Government of India criteria. | R2 | Applicant must belong to a Below Poverty Line household | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | The applicant's household should not possess an existing LPG connection in the name of any family member. | R4 | Household must not possess an existing LPG connection in any family member's name | `x_has_existing_lpg_connection` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | Must fall under one of the specific priority categories: SC/ST households, Pradhan Mantri Awas Yojana (PMAY) (Gramin), Antyodaya Anna Yojana (AAY), Most Backward Classes (MBC), Tea and Ex-Tea Garden Tribes, Forest Dwellers, or residents of Islands/River Islands. | R3 | Applicant must fall under one of the specified priority categories | `social_category` → profile field `caste` | inclusion |
| S5 | Non-Indian citizens. | R5 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |

## 13. Swachh Bharat Mission (Gramin) (scheme_id 13)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a permanent resident of a rural area (Gramin) as defined by the concerned State/UT government. | R1 | Applicant must be a permanent resident of a rural area (Gramin) as defined by the concerned State/UT government | `x_is_permanent_resident_of_rural_area_gramin_as_defined_by_state_ut_government` (existing custom attribute) | inclusion |
| S2 | The household must not possess an existing functional or safe sanitation facility (latrine). | R2 | Household must not have an existing functional or safe latrine | `x_has_existing_functional_or_safe_latrine` (existing custom attribute) | exclusion (negated/NOT) |
| S3 | The household must commit to the construction and compulsory usage of the IHHL being funded. | R3 | Household must commit to construct and compulsorily use the IHHL | verbatim question (`__condition__`) | inclusion |
| S4 | While the mission is universal, preference and monitoring are often prioritized based on the baseline survey data (e.g., households listed as needing sanitation facilities). | V1 | While the mission is universal, preference and monitoring are often prioritized based on the baseline survey data (e.g., households listed as needing sanitation facilities). | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S5 | The benefit is provided per household unit, not per individual. | R4 | Benefit is provided per household unit, not per individual | `x_benefit_provided_per_household_unit_not_per_individual` (existing custom attribute) | benefit_description |
| S6 | Households residing within areas demarcated as Urban Local Bodies (ULBs) or municipalities (these are covered under Swachh Bharat Mission - Urban). | R5 | Household must not reside in an Urban Local Body or municipality | `is_urban` (existing registry attribute) | exclusion (negated/NOT) |
| S7 | Households that have previously received financial assistance for latrine construction under SBM-G, or any earlier Central/State sanitation schemes (e.g., Nirmal Bharat Abhiyan). | R6 | Household must not have previously received latrine construction assistance under SBM-G or earlier sanitation schemes | `x_household_previously_received_latrine_assistance_under_sbm_or_earlier_sanitation_schemes` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | Institutions, schools, Anganwadis, or community facilities (which are funded through separate, specific components of the scheme). | R7 | Applicant must not be an institution, school, Anganwadi, or community facility | `x_is_institution_school_anganwadi_or_community_facility` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | Applicants who fail to complete the construction of the latrine within the stipulated time frame provided by the local authority. | R8 | Applicant must complete construction of the latrine within the stipulated time frame provided by the local authority | `x_completes_latrine_construction_within_stipulated_time_frame_provided_by_local_authority` (existing custom attribute) | inclusion |
| S10 | Households that do not provide valid bank details for Direct Benefit Transfer (DBT). | R9 | Household must provide valid bank details for DBT | `x_has_valid_bank_details_for_dbt` (existing custom attribute) | inclusion |

## 14. Jal Jeevan Mission (scheme_id 14)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The primary target beneficiaries are all rural households across India that currently lack a Functional Household Tap Connection (FHTC). | R1 | Applicant must live in a rural household | `is_rural` (existing registry attribute) | inclusion |
| S1 | The primary target beneficiaries are all rural households across India that currently lack a Functional Household Tap Connection (FHTC). | R2 | Household must lack a Functional Household Tap Connection | `x_has_functional_household_tap_connection` (existing custom attribute) | inclusion |
| S2 | Households located within statutory urban limits or notified census towns, as these areas are covered under separate urban water supply missions (e.g., AMRUT 2.0). | R3 | Household must not be in statutory urban limits or notified census towns | `is_urban` (existing registry attribute) | exclusion (negated/NOT) |
| S3 | Commercial or industrial establishments (except where specific provisions for public/community use are integrated). | R5 | Household must not be a commercial or industrial establishment | `x_is_commercial_or_industrial_establishment` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | Households that already possess a functional and reliable tap water connection supplied by existing public infrastructure. | R4 | Household must not already have a functional and reliable tap water connection | `x_has_functional_household_tap_connection` (existing custom attribute) | exclusion (negated/NOT) |

## 15. Pradhan Mantri Fasal Bima Yojana (PMFBY) (scheme_id 15)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R6", "V1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All farmers (including loanee and non-loanee) growing notified crops in a notified area are eligible. | R1 | Applicant must be a farmer growing notified crops in a notified area | `is_farmer` → profile field `is_farmer` | inclusion |
| S1 | All farmers (including loanee and non-loanee) growing notified crops in a notified area are eligible. | R2 | Applicant must grow notified crops in a notified area | `x_crop_and_area_notified_for_current_season` (existing custom attribute) | inclusion |
| S2 | Compulsory enrollment for loanee farmers has been made voluntary since Kharif 2020. | V1 | Compulsory enrollment for loanee farmers has been made voluntary since Kharif 2020. | verbatim question (`__condition__`) | inclusion |
| S3 | Farmers must have an insurable interest in the notified crop (owner cultivators, tenant farmers, and sharecroppers). | R3 | Applicant must have insurable interest in the notified crop as owner cultivator, tenant farmer, or sharecropper | verbatim question (`__condition__`) | inclusion |
| S4 | The area insured must match the area specified in the land records and the sowing declaration. | R4 | Insured area must match land records and sowing declaration area | `x_insured_area_matches_land_records_and_sowing_declaration` (existing custom attribute) | inclusion |
| S5 | Farmers must apply before the stipulated cut-off date set by the respective State Government for the season. | R6 | Applicant must apply before the State Government cut-off date for the season | `x_applied_before_state_cutoff_date_for_season` (existing custom attribute) | inclusion |

## 16. Kisan Credit Card (KCC) (scheme_id 16)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "V1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Individual farmers, including owner cultivators, tenant farmers, oral lessees, and sharecroppers. | R1 | Applicant must be an individual farmer (owner cultivator, tenant farmer, oral lessee, or sharecropper) | `is_farmer` → profile field `is_farmer` | inclusion |
| S2 | Joint Liability Groups (JLGs) and Self Help Groups (SHGs) of farmers, including tenant farmers and sharecroppers. | R2 | Applicant must be a Joint Liability Group or Self Help Group of farmers | `x_is_joint_liability_group_or_shg_of_farmers` (existing custom attribute) | inclusion |
| S3 | Farmers involved in allied agricultural activities, such as Animal Husbandry (dairy, poultry, goat rearing, piggery) and Fisheries (inland, marine, fish farming, aquaculture). | R3 | Applicant must be a farmer involved in allied agricultural activities | `x_involved_in_allied_agricultural_activities` (existing custom attribute) | inclusion |
| S4 | The minimum age of the applicant is generally 18 years. | R4 | Applicant must be at least 18 years old | `age` → profile field `age` | inclusion |
| S5 | For applicants above 60 years of age, a co-borrower/legal heir may be required to secure the loan. | V1 | For applicants above 60 years of age, a co-borrower/legal heir may be required to secure the loan. | verbatim question (`__condition__`) | inclusion |
| S6 | Individuals or entities not directly engaged in agriculture or allied farming activities. | R5 | Applicant must be directly engaged in agriculture or allied farming activities | `x_directly_engaged_in_agriculture_or_allied_farming` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Applicants who have previously defaulted on any loan with a bank or financial institution, resulting in an adverse credit history (poor CIBIL score). | R6 | Applicant must not have previously defaulted on any loan with a bank or financial institution | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S8 | Land parcels used exclusively for commercial non-agricultural purposes or construction. | R7 | Applicant must not own land parcels used exclusively for commercial non-agricultural purposes or construction | `x_owns_land_used_exclusively_for_commercial_non_agricultural_purposes_or_construction` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | Applicants where the required documentation (especially clear land ownership proof or lease agreements) cannot be provided or verified. | R8 | Applicant must be able to provide and verify required documentation | `x_can_provide_and_verify_required_documentation` (existing custom attribute) | inclusion |

## 17. Soil Health Card Scheme (scheme_id 17)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All farmers, irrespective of the size of their land holding (including small, marginal, and large farmers), who own or cultivate agricultural land. | R1 | Applicant must be a farmer who owns or cultivates agricultural land | `is_farmer` → profile field `is_farmer` | inclusion |
| S1 | All farmers, irrespective of the size of their land holding (including small, marginal, and large farmers), who own or cultivate agricultural land. | R2 | Applicant must own or cultivate agricultural land | `x_owns_or_cultivates_agricultural_land` (existing custom attribute) | inclusion |
| S2 | The scheme covers all operational farm holdings across the implementing State/Union Territory. | R3 | Applicant's land must be an operational farm holding in the implementing State/Union Territory | `x_land_is_operational_farm_holding` (existing custom attribute) | inclusion |
| S3 | Farmers must be willing to cooperate with the designated government personnel or agencies during the soil sample collection process. | R4 | Applicant must be willing to cooperate with designated government personnel or agencies during soil sample collection | verbatim question (`__condition__`) | inclusion |
| S4 | Land parcels that are utilized strictly for non-agricultural purposes (e.g., residential, commercial, industrial use). | R5 | Land must not be used strictly for non-agricultural purposes | `x_land_used_strictly_for_non_agricultural_purposes` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Farmers who have already been issued a valid Soil Health Card within the current two-year cycle for the specific land parcel, unless the ownership or cultivation rights have officially changed. | R6 | Applicant must not hold a valid Soil Health Card for the land parcel within the current two-year cycle unless ownership or cultivation rights have officially changed | verbatim question (`__condition__`) | exclusion (negated/NOT) |
| S6 | Areas designated as wasteland or uncultivated fallow land where no crop cultivation is currently intended. | R7 | Land must not be wasteland or uncultivated fallow land where no crop cultivation is currently intended | verbatim question (`__condition__`) | exclusion (negated/NOT) |

## 18. National Means-cum-Merit Scholarship (scheme_id 18)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R4_RELAX"]}, "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The student must be studying in Class VIII at the time of appearing for the NMMS selection examination. | R1 | Applicant must be studying in Class VIII | `x_studying_in_class_i_to_viii` (existing custom attribute) | inclusion |
| S2 | Must be a regular student of a Government, Government-Aided, or Local Body school. | R2 | Applicant must be a regular student of a Government, Government-Aided, or Local Body school | `institution_type` → profile field `institution_type` | inclusion |
| S3 | The student's total annual parental income from all sources must not exceed ₹3,50,000 (Three Lakh Fifty Thousand Rupees). | R3 | Annual parental income must not exceed ₹3,50,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | Must have secured at least 55% marks (or equivalent grade) in the Class VII annual examination (5% relaxation for SC/ST students). | R4 | Applicant must have secured at least 55% marks in Class VII annual examination | `exam_percentage` (existing registry attribute) | inclusion |
| S4 | Must have secured at least 55% marks (or equivalent grade) in the Class VII annual examination (5% relaxation for SC/ST students). | R4_RELAX | SC/ST applicants must have secured at least 50% marks in Class VII (5% relaxation) | `exam_percentage` (existing registry attribute) | inclusion; conditional on social_category in ['sc', 'st'] |
| S5 | Must successfully qualify in the State Level National Means-cum-Merit Scholarship Examination (NMMS Exam), comprising the Mental Ability Test (MAT) and Scholastic Aptitude Test (SAT). | R5 | Applicant must qualify in the State Level NMMS Examination | `x_qualified_nmms_state_exam` (existing custom attribute) | inclusion |
| S6 | Students studying in Private Unaided Schools, including those recognized by the government. | R6 | Applicant must not study in a Private Unaided School | `institution_type` → profile field `institution_type` | exclusion (negated/NOT) |
| S7 | Students enrolled in Kendriya Vidyalayas (KVS) or Jawahar Navodaya Vidyalayas (JNVs). | R7 | Applicant must not be enrolled in Kendriya Vidyalayas or Jawahar Navodaya Vidyalayas | `x_enrolled_in_kendriya_or_navodaya_vidyalaya` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | Students studying in residential schools run by the State Government institutions where boarding, lodging, and education are provided free of cost. | R8 | Applicant must not study in a residential school with free boarding, lodging, and education | `x_studies_in_qualifying_free_residential_school` (existing custom attribute) | exclusion (negated/NOT) |

## 19. Post Matric Scholarship for SC Students (scheme_id 19)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must belong to the Scheduled Caste (SC) category. | R1 | Applicant must belong to the Scheduled Caste category | `social_category` → profile field `caste` | inclusion |
| S2 | The student must be a permanent resident (domicile) of the State/Union Territory that implements the scheme. | R2 | Applicant must be a permanent resident of the implementing State/UT | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The student must be pursuing post-matriculation courses, including Class XI, XII, graduate, postgraduate, diploma, professional, and technical courses (excluding vocational training courses below the degree level). | R3 | Applicant must be pursuing post-matriculation courses | `x_is_post_matric_or_secondary_student` (existing custom attribute) | inclusion |
| S3 | The student must be pursuing post-matriculation courses, including Class XI, XII, graduate, postgraduate, diploma, professional, and technical courses (excluding vocational training courses below the degree level). | R4 | Applicant must not be pursuing vocational training below degree level | `x_is_pursuing_vocational_training_below_degree` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | The annual income of the student's parents/guardian from all sources must not exceed the ceiling prescribed by the Central Government (currently set at ₹2.5 Lakh per annum). | R5 | Annual family income must not exceed ₹2.5 lakh per annum | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | The applicant must have cleared the previous qualifying examination. | R6 | Applicant must have cleared the previous qualifying examination | `education_status` → profile field `education_status` | inclusion |
| S6 | Students who have received the scholarship for a particular stage of study (e.g., MA) are not eligible to receive it again for the same stage, even if the subject is different. | R7 | Applicant must not have received scholarship for same stage of study before | `x_availed_incentive_for_same_course_before` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Students pursuing private sector courses or vocational training that are not officially recognized by the concerned State/Central regulatory bodies. | R8 | Applicant must not pursue unrecognized private sector courses or vocational training | `x_studied_at_government_recognized_institute` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | Students whose parents/guardians are employed in Central/State Government jobs and whose combined income exceeds the prescribed limit. | R9 | Applicant's parents must not be government employees with combined income above limit | `govt_employee_in_family` → profile field `govt_employee_in_family` | exclusion (negated/NOT) |
| S9 | Students who are already receiving any other scholarship (Central or State) that provides maintenance allowance concurrently for the same purpose or course. | R10 | Applicant must not be receiving another scholarship with maintenance allowance for same purpose | `x_receiving_other_fellowship_or_benefit` (existing custom attribute) | exclusion (negated/NOT) |

## 20. Pre Matric Scholarship for OBC Students (scheme_id 20)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R14"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Scholarship for OBC students studying in class I to X. | R1 | Applicant must be an OBC student studying in classes I to X | `social_category` → profile field `caste` | inclusion |
| S1 | Scholarship for OBC students studying in class I to X. | R2 | Applicant must be studying in classes I to X | `x_studying_in_class_i_to_x` (existing custom attribute) | inclusion |
| S2 | The student must be a citizen of India and belong to the Other Backward Classes (OBC) category as notified by the Central or State Government. | R3 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The student must be a citizen of India and belong to the Other Backward Classes (OBC) category as notified by the Central or State Government. | R4 | Applicant must belong to the OBC category as notified by the Central or State Government | `social_category` → profile field `caste` | inclusion |
| S3 | The student must be studying in a government or private school recognized by the Central/State Government or Union Territory Administration, covering classes I to X. | R5 | Applicant must be studying in a recognized government or private school | `x_studying_in_recognized_government_or_private_school` (existing custom attribute) | inclusion |
| S4 | The annual income of the student's parents/guardian from all sources must not exceed the prescribed limit (typically Rs. 2.5 Lakh per annum). | R6 | Annual family income must be at most Rs 250000 per year | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | The scholarship is available for only one student in a family, although exceptions might be made for girl children. | R7 | Only one student per family may receive the scholarship | `x_another_family_member_receives_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | The student must maintain satisfactory attendance and conduct throughout the academic year. | R8 | Must maintain satisfactory attendance and conduct throughout the academic year | verbatim question (`__condition__`) | inclusion |
| S7 | Students whose annual family income exceeds the ceiling specified by the government (usually Rs. 2.5 Lakh). | R9 | Annual family income must not exceed Rs 250000 per year | `annual_family_income` → profile field `annual_family_income` | exclusion |
| S8 | Students who are studying in unrecognised educational institutions. | R10 | Applicant must not be studying in an unrecognised educational institution | `x_studying_in_unrecognised_institution` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | Students who are already receiving any other scholarship, stipend, or financial assistance under any other Central or State Government scheme specifically designed for the same purpose. | R11 | Must not be receiving any other scholarship, stipend, or financial assistance for the same purpose | `x_receiving_other_scholarship_for_same_purpose` (existing custom attribute) | exclusion (negated/NOT) |
| S10 | Students who are repeating the same class for which they have previously received the scholarship. | R12 | Must not be repeating a class for which scholarship was already received | `x_repeating_class_for_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S11 | Students belonging to SC, ST, or Minority communities (as they are covered under separate dedicated scholarship schemes). | R14 | Applicant must not be a religious minority | `is_minority` → profile field `is_minority` | exclusion (negated/NOT) |
| S11 | Students belonging to SC, ST, or Minority communities (as they are covered under separate dedicated scholarship schemes). | R13 | Applicant must not belong to SC, ST, or Minority communities | verbatim question (`__condition__`) | duplicate_information |
| S11 | Students belonging to SC, ST, or Minority communities (as they are covered under separate dedicated scholarship schemes). | V1 | Students belonging to SC, ST, or Minority communities (as they are covered under separate dedicated scholarship schemes). | verbatim question (`__condition__`) | duplicate_information |

## 21. Ayushman Bharat Digital Mission (scheme_id 21)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme infrastructure is generally accessible to all residents and citizens of India. | R1 | Applicant must be a resident or citizen of India | `x_is_resident_or_citizen_of_india` (existing custom attribute) | inclusion |
| S2 | Any individual wishing to create an Ayushman Bharat Health Account (ABHA) ID must possess a valid form of identification. | R2 | Must possess a valid form of identification | `x_has_valid_form_of_identification` (existing custom attribute) | inclusion |
| S3 | Eligibility requires a valid Aadhaar number (preferred method) or a mobile phone number linked to other forms of government identification (e.g., Driving License or PAN Card) for registration. | R3 | Must have a valid Aadhaar number or a mobile number linked to other government identification | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S4 | Individuals who opt out of creating an ABHA ID or those who do not consent to share their medical records digitally are excluded from the digital linkage aspect of the mission. | R4 | Must not opt out of creating an ABHA ID and must consent to share medical records digitally | verbatim question (`__condition__`) | exclusion (negated/NOT) |

## 22. Pradhan Mantri Matru Vandana Yojana (scheme_id 22)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Pregnant Women and Lactating Mothers (First Child). | R1 | Applicant must be pregnant or a lactating mother | `x_is_pregnant_or_lactating` (existing custom attribute) | inclusion |
| S1 | Pregnant Women and Lactating Mothers (First Child). | R2 | Benefit is for the first child only | `x_first_child` (existing custom attribute) | inclusion |

## 23. Poshan Abhiyaan (scheme_id 23)

Source method: `db_ok` · Logic: `{"op": "all", "items": [{"op": "any", "items": ["R1", "R2", "R3"]}, "R5", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | ["Children in the age group of 0-6 years.", "Pregnant Women and Lactating Mothers (PW&LM).", "Adolescent Girls in the age group of 14-18 years in Aspirational Districts.", "Must be registered at the nearest Anganwadi Centre.", "Must have an Aadhaar card (for tracking)."] | R1 | Child age between 0 and 6 years | `x_child_age_0_to_6_years` (existing custom attribute) | inclusion |
| S1 | ["Children in the age group of 0-6 years.", "Pregnant Women and Lactating Mothers (PW&LM).", "Adolescent Girls in the age group of 14-18 years in Aspirational Districts.", "Must be registered at the nearest Anganwadi Centre.", "Must have an Aadhaar card (for tracking)."] | R2 | Applicant is pregnant or a lactating mother | `x_is_pregnant_or_lactating` (existing custom attribute) | inclusion |
| S1 | ["Children in the age group of 0-6 years.", "Pregnant Women and Lactating Mothers (PW&LM).", "Adolescent Girls in the age group of 14-18 years in Aspirational Districts.", "Must be registered at the nearest Anganwadi Centre.", "Must have an Aadhaar card (for tracking)."] | R3 | Adolescent girl aged 14-18 years residing in an Aspirational District | `x_adolescent_girl_age_14_to_18_in_aspirational_district` (existing custom attribute) | inclusion |
| S1 | ["Children in the age group of 0-6 years.", "Pregnant Women and Lactating Mothers (PW&LM).", "Adolescent Girls in the age group of 14-18 years in Aspirational Districts.", "Must be registered at the nearest Anganwadi Centre.", "Must have an Aadhaar card (for tracking)."] | R5 | Has an Aadhaar card | `has_aadhaar` → profile field `aadhaar_available` | inclusion |
| S1 | ["Children in the age group of 0-6 years.", "Pregnant Women and Lactating Mothers (PW&LM).", "Adolescent Girls in the age group of 14-18 years in Aspirational Districts.", "Must be registered at the nearest Anganwadi Centre.", "Must have an Aadhaar card (for tracking)."] | R4 | Registered at the nearest Anganwadi Centre | verbatim question (`__condition__`) | duplicate_information |
| S2 | ["Families above the poverty line (in some specific sub-schemes).", "Beneficiaries already receiving similar supplementary nutrition from other central schemes."] | R7 | Must not already receive similar supplementary nutrition from other central schemes | `x_receives_similar_supplementary_nutrition_from_other_central_schemes` (existing custom attribute) | exclusion (negated/NOT) |
| S2 | ["Families above the poverty line (in some specific sub-schemes).", "Beneficiaries already receiving similar supplementary nutrition from other central schemes."] | R6 | Family must not be above the poverty line in specific sub-schemes | verbatim question (`__condition__`) | duplicate_information |

## 24. AMRUT Mission (scheme_id 25)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Citizens in notified AMRUT cities. | R1 | Applicant must be an Indian citizen residing in a notified AMRUT city | `is_citizen` (existing registry attribute) | inclusion |
| S1 | Citizens in notified AMRUT cities. | R2 | Applicant must reside in a notified AMRUT city | `x_resides_in_notified_amrut_city` (existing custom attribute) | inclusion |

## 25. PM SVANidhi (scheme_id 26)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Street vendors in urban areas. | R1 | Applicant must be a street vendor operating in an urban area | `is_street_vendor` (existing registry attribute) | inclusion |
| S1 | Street vendors in urban areas. | R2 | Applicant must reside in an urban area | `residence_area` → profile field `residence` | inclusion |

## 26. FAME India Scheme (scheme_id 29)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Buyers of electric vehicles. | R1 | Applicant must be a buyer of an electric vehicle | `x_is_buyer_of_electric_vehicle` (existing custom attribute) | inclusion |

## 27. Khelo India (scheme_id 30)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Talented sports persons. | R1 | Applicant must be a talented sports person | verbatim question (`__condition__`) | inclusion |
| S1 | Talented sports persons. | R2 | Applicant must be a talented sports person | verbatim question (`__condition__`) | inclusion |

## 28. Beti Bachao Beti Padhao (scheme_id 32)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Girl child and society. | R1 | Applicant must be a girl child | `gender` → profile field `gender` | inclusion |
| S1 | Girl child and society. | R2 | Applicant must be a child | `x_is_child` (existing custom attribute) | inclusion |

## 29. One Rank One Pension (OROP) (scheme_id 33)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Retired Defence Personnel. | R1 | Applicant must be a retired defence personnel | `x_is_retired_defence_personnel` (existing custom attribute) | inclusion |

## 30. Agnipath Scheme (scheme_id 34)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Recruitment scheme for Indian youth to serve in the Armed Forces. | R2 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Youth aged 17.5 to 21 years. | R1 | Applicant must be aged between 17.5 and 21 years | `age` → profile field `age` | inclusion |

## 31. PM Vishwakarma Yojana (scheme_id 35)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Artisans in 18 traditional trades. | R1 | Applicant must be an artisan in one of 18 traditional trades | `x_is_artisan_in_18_traditional_trades` (existing custom attribute) | inclusion |

## 32. Lakhpati Didi (scheme_id 36)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Women in Self Help Groups. | R1 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S1 | Women in Self Help Groups. | R2 | Applicant must be a member of a Self Help Group | `is_shg_member` (existing registry attribute) | inclusion |

## 33. PM POSHAN (scheme_id 37)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | School children (Class I-VIII). | R1 | Applicant must be a school child studying in Class I to VIII | `x_studying_in_class_i_to_viii` (existing custom attribute) | inclusion |

## 34. Samagra Shiksha Abhiyan (scheme_id 38)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Pre-school to Class 12. | R1 | Applicant must be studying from pre-school to Class 12 | `education_level` → profile field `education` | inclusion |

## 35. Rashtriya Vayoshri Yojana (scheme_id 39)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Scheme for providing physical aids and assisted-living devices for Senior Citizens belonging to BPL category. | V1 | Scheme for providing physical aids and assisted-living devices for Senior Citizens belonging to BPL category. | verbatim question (`__condition__`) | scheme_description |
| S2 | Senior Citizens (60+), BPL. | R1 | Applicant must be a senior citizen aged 60 years or above | `age` → profile field `age` | inclusion |
| S2 | Senior Citizens (60+), BPL. | R2 | Applicant must belong to BPL category | `is_bpl` → profile field `is_bpl` | inclusion |

## 36. Accessible India Campaign (scheme_id 40)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Sugamya Bharat Abhiyan for achieving universal accessibility for Persons with Disabilities. | R1 | Applicant must be a person with disabilities | `is_disabled` → profile field `is_disabled` | inclusion |
| S1 | Sugamya Bharat Abhiyan for achieving universal accessibility for Persons with Disabilities. | U1 | Persons with Disabilities. | verbatim question (`__condition__`) | duplicate_information |

## 37. DDRS Scheme (scheme_id 41)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Persons with Disabilities. | R1 | Applicant must be a person with disability | `is_disabled` → profile field `is_disabled` | inclusion |

## 38. Scholarships for Students with Disabilities (scheme_id 42)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Must be a student. | R1 | Applicant must be currently enrolled in a course. | verbatim question (`__condition__`) | inclusion |
| S2 | Pursuing Class 11th to Master's Degree. | R2 | Applicant must be currently enrolled in Class 11th to Master's Degree. | `x_pursuing_class_11_to_master_s_degree` (existing custom attribute) | inclusion |
| S3 | Disability percentage 40% or above. | R3 | Applicant must have certified disability percentage of 40% or above. | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S4 | Family income < ₹2.5 Lakh/year. | R4 | Annual family income must be less than ₹250000 per year. | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | Not for more than two students from a family. | R5 | Applicant's family must not have more than two students receiving this scholarship. | `x_more_than_two_students_from_family_receiving_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Cannot hold any other scholarship. | R6 | Applicant must not be receiving any other scholarship. | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | False info leads to recovery with 15% interest. | R8 | Applicant must not provide false information. | `x_provided_false_information` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | No scholarship for repeat year. | R7 | Applicant must not be repeating a year. | `x_repeating_a_year` (existing custom attribute) | exclusion (negated/NOT) |

## 39. Karnataka Gruha Jyothi Scheme (scheme_id 43)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "V1", "V2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Free electricity up to 200 units for households in Karnataka. | V1 | Free electricity up to 200 units for households in Karnataka. | verbatim question (`__condition__`) | inclusion |
| S2 | Residents of Karnataka. | R1 | Applicant must be a resident of Karnataka | `state` → profile field `state` | inclusion |
| S3 | Zero electricity bill for up to 200 units usage. | V2 | Zero electricity bill for up to 200 units usage. | verbatim question (`__condition__`) | inclusion |

## 40. Karnataka Gruha Lakshmi Scheme (scheme_id 44)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Woman head of family in Karnataka (APL/BPL/Antyodaya). | R1 | Applicant must be a woman head of family | `gender` → profile field `gender` | inclusion |
| S1 | Woman head of family in Karnataka (APL/BPL/Antyodaya). | R2 | Applicant must be head of family | `is_head_of_family` → profile field `is_head_of_family` | inclusion |
| S1 | Woman head of family in Karnataka (APL/BPL/Antyodaya). | R3 | Applicant must reside in Karnataka | `state` → profile field `state` | inclusion |
| S1 | Woman head of family in Karnataka (APL/BPL/Antyodaya). | R4 | Family must hold an APL, BPL or Antyodaya ration card | `ration_card_type` → profile field `ration_card_type` | inclusion |

## 41. Karnataka Shakti Scheme (scheme_id 45)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Women residents of Karnataka. | R1 | Applicant must be a woman resident of Karnataka | `gender` → profile field `gender` | inclusion |
| S1 | Women residents of Karnataka. | R2 | Applicant must be a resident of Karnataka | `state` → profile field `state` | inclusion |

## 42. Karnataka Anna Bhagya Scheme (scheme_id 46)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | BPL/Antyodaya card holders in Karnataka. | R1 | Applicant must be a BPL or Antyodaya card holder residing in Karnataka | `is_bpl` → profile field `is_bpl` | inclusion |
| S1 | BPL/Antyodaya card holders in Karnataka. | R2 | Applicant must reside in Karnataka | `state` → profile field `state` | inclusion |

## 43. Karnataka Yuva Nidhi Scheme (scheme_id 47)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Unemployed graduates/diploma holders of 2022-23 in Karnataka. | R2 | Applicant must reside in Karnataka | `state` → profile field `state` | inclusion |
| S1 | Unemployed graduates/diploma holders of 2022-23 in Karnataka. | R1 | Applicant must be an unemployed graduate or diploma holder of 2022-23 residing in Karnataka | verbatim question (`__condition__`) | duplicate_information |

## 44. Delhi Ladli Scheme (scheme_id 48)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Girl child born in Delhi, family income < ₹1 Lakh. | R2 | Applicant must be born in Delhi | `x_born_in_delhi` (existing custom attribute) | inclusion |
| S1 | Girl child born in Delhi, family income < ₹1 Lakh. | R3 | Annual family income must be less than ₹1,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S1 | Girl child born in Delhi, family income < ₹1 Lakh. | R1 | Applicant must be a girl child born in Delhi | verbatim question (`__condition__`) | duplicate_information |

## 45. Delhi Jai Bhim Mukhyamantri Pratibha Vikas Yojana (scheme_id 49)

Source method: `manual_review` · Logic: `{"op": "all", "items": [{"op": "any", "items": ["R1", "R2"], "label": "SC/ST/OBC category or EWS"}, "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | SC/ST/OBC/EWS students in Delhi. | R1 | Applicant belongs to the Scheduled Caste, Scheduled Tribe or Other Backward Class category | `social_category` → profile field `caste` | inclusion; alternative pathway: SC/ST/OBC category or EWS |
| S1 | SC/ST/OBC/EWS students in Delhi. | R2 | Applicant belongs to the Economically Weaker Section (EWS) | `is_ews` → profile field `ews_status` | inclusion; alternative pathway: SC/ST/OBC category or EWS |
| S1 | SC/ST/OBC/EWS students in Delhi. | R3 | Applicant is a student | `is_student` (existing registry attribute) | inclusion |
| S1 | SC/ST/OBC/EWS students in Delhi. | R4 | Applicant is a resident of Delhi | `state` → profile field `state` | inclusion |

## 46. Maharashtra Jyotirao Phule Shetkari Karjmukti Yojana (scheme_id 50)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Farmers in Maharashtra. | R1 | Applicant must be a farmer and a resident of Maharashtra | `is_farmer` → profile field `is_farmer` | inclusion |
| S1 | Farmers in Maharashtra. | R2 | Applicant must be a resident of Maharashtra | `state` → profile field `state` | inclusion |

## 47. Maharashtra Shiv Bhojan Thali (scheme_id 51)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All citizens in Maharashtra. | R1 | Applicant must be an Indian citizen residing in Maharashtra | `is_citizen` (existing registry attribute) | inclusion |
| S1 | All citizens in Maharashtra. | R2 | Applicant must reside in Maharashtra | `state` → profile field `state` | inclusion |

## 48. UP Kanya Sumangala Yojana (scheme_id 52)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Girl child in Uttar Pradesh. | R1 | Applicant must be a girl child residing in Uttar Pradesh | `x_has_girl_child_in_uttar_pradesh` (existing custom attribute) | inclusion |

## 49. UP Abhyudaya Yojana (scheme_id 53)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Students in Uttar Pradesh. | R1 | Applicant must be a student studying in Uttar Pradesh | `x_studying_in_uttar_pradesh` (existing custom attribute) | inclusion |

## 50. Gujarat Vahli Dikri Yojana (scheme_id 54)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Financial assistance to families with girl children. | R1 | Family must have at least one girl child | `x_has_girl_child` (existing custom attribute) | inclusion |
| S2 | EWS families in Gujarat. | R2 | Family must be EWS and reside in Gujarat | `is_ews` → profile field `ews_status` | inclusion |
| S2 | EWS families in Gujarat. | R3 | Family must reside in Gujarat | `state` → profile field `state` | inclusion |

## 51. Tamil Nadu Moovalur Ramamirtham Ammaiyar Higher Education Assurance Scheme (scheme_id 55)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Girl students from govt schools in Tamil Nadu. | R1 | Applicant must be a girl student from a government school in Tamil Nadu | `gender` → profile field `gender` | inclusion |
| S1 | Girl students from govt schools in Tamil Nadu. | R2 | Applicant must be a student | `is_student` (existing registry attribute) | inclusion |
| S1 | Girl students from govt schools in Tamil Nadu. | R3 | Applicant must study in a government school | `institution_type` → profile field `institution_type` | inclusion |
| S1 | Girl students from govt schools in Tamil Nadu. | R4 | Applicant must be a resident of Tamil Nadu | `state` → profile field `state` | inclusion |

## 52. Tamil Nadu Naan Mudhalvan Scheme (scheme_id 56)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Students in Tamil Nadu. | R1 | Applicant must be a student residing in Tamil Nadu | `state` → profile field `state` | inclusion |
| S1 | Students in Tamil Nadu. | R2 | Applicant must be a student | `is_student` (existing registry attribute) | inclusion |

## 53. Detailed Test Scholarship Scheme (scheme_id 58)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Students with Disabilities | R1 | Applicant must be a student with disability | `is_disabled` → profile field `is_disabled` | inclusion |
| S2 | Must be a student. | R2 | Applicant must be currently enrolled as a student | `x_is_currently_enrolled_as_student` (existing custom attribute) | inclusion |
| S3 | Pursuing Class 11th to Master's Degree. | R3 | Applicant must be currently enrolled in Class 11th to Master's Degree | `x_pursuing_class_11_to_master_s_degree` (existing custom attribute) | inclusion |
| S4 | Disability percentage 40% or above. | R4 | Certified disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S5 | Family income < ₹2.5 Lakh/year. | R5 | Annual family income must be less than ₹250000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S6 | Not for more than two students from a family. | R6 | No more than two students from the family must be receiving this scholarship | `x_more_than_two_students_from_family_receiving_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Cannot hold any other scholarship. | R7 | Applicant must not be receiving any other scholarship | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | False info leads to recovery with 15% interest. | R9 | Applicant must not provide false information | `x_provided_false_information` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | No scholarship for repeat year. | R8 | Applicant must not be repeating a year | `x_repeating_a_year` (existing custom attribute) | exclusion (negated/NOT) |

## 54. Financial Assistance To Non-School Going Disabled Children Scheme (scheme_id 79)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", {"op": "any", "items": ["R6", "R7", "R8", "R9", "R10"]}, "R11", "R12", "R13", "U2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme “Financial Assistance To Non-School Going Disabled Children Scheme” was launched by the Department of Social Justice and Empowerment, Government of Haryana during the years 2008-09. | U2 | 2. Child is not able to attend formal education, training, etc. due to this disability. | verbatim question (`__condition__`) | inclusion |
| S2 | Under this scheme, financial assistance is provided to the mentally retarded and multiple disabled children who are in the age group of 0-18 years and not able to attend formal education, training, etc. due to their disability. | R1 | Applicant must be a disabled child aged between 0 and 18 years | `age` → profile field `age` | inclusion |
| S2 | Under this scheme, financial assistance is provided to the mentally retarded and multiple disabled children who are in the age group of 0-18 years and not able to attend formal education, training, etc. due to their disability. | R2 | Child must not be able to attend formal education or training due to disability | `x_not_able_to_attend_formal_education_due_to_disability` (existing custom attribute) | inclusion |
| S2 | Under this scheme, financial assistance is provided to the mentally retarded and multiple disabled children who are in the age group of 0-18 years and not able to attend formal education, training, etc. due to their disability. | U1 | 1. A person having a physical disability in the age group between 0-18 years. | verbatim question (`__condition__`) | duplicate_information |
| S3 | Domicile of Haryana state and should be residing in Haryana State for the last three years at the time of submission of application. | R3 | Applicant must be domiciled in Haryana and residing there for the last three years | `state` → profile field `state` | inclusion |
| S3 | Domicile of Haryana state and should be residing in Haryana State for the last three years at the time of submission of application. | R4 | Applicant must be a permanent resident (domicile) of Haryana | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | Domicile of Haryana state and should be residing in Haryana State for the last three years at the time of submission of application. | R5 | Applicant must have resided in Haryana for at least three years | `years_in_state` (existing registry attribute) | inclusion |
| S4 | Mental Retardation with I.Q. not exceeding 50 or a percentage of disability is 70% and above. | R6 | Mental retardation with IQ not exceeding 50 or disability percentage of 70% or more | verbatim question (`__condition__`) | inclusion |
| S5 | Persons with cerebral palsy. | R7 | Applicant must have cerebral palsy | `x_has_cerebral_palsy` (existing custom attribute) | inclusion |
| S6 | Persons with Autism. | R8 | Applicant must have autism | `x_has_autism` (existing custom attribute) | inclusion |
| S7 | Multiple disabilities with a total permanent disability of 70% or more disabilities as defined in clause (i) of Section 2 of the Persons with Disabilities, Protection of Rights and Full Participation) Act, 1995 (1 of 1996). | R9 | Multiple disabilities with total permanent disability of 70% or more | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S8 | Case of orthopedic disability with permanent disability of 100% which are further clarified as under:- a. | R10 | Orthopedic disability with permanent disability of 100% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S9 | The applicant’s close relatives and parents are not in a financial position to support him/her and the income of his/her parents, close relatives or his/her own income from all sources is less than the income as prescribed under the Minimum Wages. | R11 | Family income must be less than the income prescribed under the Minimum Wages | verbatim question (`__condition__`) | inclusion |
| S10 | He/She will have to submit proof of income verified by the competent authority. | R12 | Must submit income proof verified by the competent authority | `has_income_certificate` → profile field `income_certificate_available` | inclusion |
| S11 | The assistance would not be given to such children who are already receiving assistance under the Scholarship, Unemployment Allowance, and Handicapped Pension Schemes being implemented by the Social Justice & Empowerment Department, Haryana. | R13 | Must not already receive assistance under Scholarship, Unemployment Allowance, or Handicapped Pension Schemes | verbatim question (`__condition__`) | exclusion |

## 55. Financial Assistance To Destitute Children Scheme (scheme_id 80)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6", "R7", "R8"]}, "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | This is a state scheme under which parents/guardians of children up to the age of 21 years who are deprived of parental support or care by reason of death, continued absence from the home of father for the last 2 years, or father/mother has been sentenced to imprisonment for a period not less than one year or physical or mental incapacity of a parent, are paid financial assistance subject to the maximum for two children of one family as per eligibility criteria laid down in the scheme. | R6 | Child must be deprived of parental support due to father's continued absence from home for the last 2 years | `x_child_deprived_due_to_fathers_absence_2_years` (existing custom attribute) | inclusion |
| S1 | This is a state scheme under which parents/guardians of children up to the age of 21 years who are deprived of parental support or care by reason of death, continued absence from the home of father for the last 2 years, or father/mother has been sentenced to imprisonment for a period not less than one year or physical or mental incapacity of a parent, are paid financial assistance subject to the maximum for two children of one family as per eligibility criteria laid down in the scheme. | R7 | Child must be deprived of parental support because a parent has been sentenced to imprisonment for at least one year | `x_child_deprived_due_to_parent_imprisonment_1_year` (existing custom attribute) | inclusion |
| S1 | This is a state scheme under which parents/guardians of children up to the age of 21 years who are deprived of parental support or care by reason of death, continued absence from the home of father for the last 2 years, or father/mother has been sentenced to imprisonment for a period not less than one year or physical or mental incapacity of a parent, are paid financial assistance subject to the maximum for two children of one family as per eligibility criteria laid down in the scheme. | R8 | Child must be deprived of parental support due to physical or mental incapacity of a parent | `x_child_deprived_due_to_parent_incapacity` (existing custom attribute) | inclusion |
| S2 | Domicile of Haryana and residing in Haryana State. | R1 | Applicant must be a permanent resident (domicile) of Haryana and reside in Haryana | `state` → profile field `state` | inclusion |
| S2 | Domicile of Haryana and residing in Haryana State. | R2 | Applicant must hold domicile of Haryana | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | A child under twenty-one years of age. | R3 | Child must be under 21 years of age | `x_child_under_21_years` (existing custom attribute) | inclusion |
| S4 | Income of parents/guardians from all sources should not exceed ₹2, 00,000/- per annum. | R4 | Parents'/guardians' annual income from all sources must not exceed ₹200,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | Children have been deprived of parental support or care for the following reasons: | R5 | Child must be deprived of parental support or care due to death of a parent | `x_child_deprived_due_to_death_of_parent` (existing custom attribute) | inclusion |
| S6 | In case the guardian or any parent of the child is employed by any Government or by any Local/Statutory Body or any organization substantially financed by any Government or Local/Statutory Body or who is drawing pension or family pension therefrom will not be eligible under the scheme. | R9 | No parent or guardian must be a government/local/statutory body employee, employee of a substantially financed organization, or drawing pension/family pension | `x_parent_or_guardian_employed_by_government_or_pensioner` (existing custom attribute) | exclusion (negated/NOT) |

## 56. Rajiv Gandhi Swavlamban Rojgar Yojna (scheme_id 81)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R6", "GEO_SCHEME"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | “Rajiv Gandhi Swavlamban Rozgar Yojna” has been designed, developed, and promoted by the Delhi Khadi & Village Industries Board, with the help of the Government of NCT of Delhi, to provide employment opportunities to the unemployed youths, artisans, trained professionals, skilled technocrats and entrepreneurs by promotion/expansion of permissible industries, professions, tertiary and service sector in the NCT of Delhi. | GEO_SCHEME | Applicant must live in Delhi | `state` → profile field `state` | inclusion |
| S2 | Applicant shall furnish a surety/security of one Govt. Servant. | R5 | Applicant must furnish surety/security of one government servant | verbatim question (`__condition__`) | post_enrolment_or_procedural |
| S3 | In residential / non-confirming areas loans for only those professional/industrial activities will be provided which are permitted under the Master Plan of Delhi for those areas. | R6 | Activity must be permitted under the Master Plan of Delhi for residential/non-conforming areas | `x_activity_permitted_under_master_plan_delhi` (existing custom attribute) | inclusion |
| S4 | Small-Scale Industrial units with a total investment in plant, machinery, and equipment, not exceeding the ceiling prescribed for small-scale units by the Central Government from time to time and must be located within the N. C. T. of Delhi, are also eligible for financial aid/ loan. | R1 | Small-scale industrial unit must be located within the NCT of Delhi | verbatim question (`__condition__`) | inclusion |
| S5 | Any one of the following can avail loan under the scheme: - School/College dropouts - Individual entrepreneur - Trade Professionals - Artisan - Passed out candidates from any technical/professional institute recognized by the Government and its authorized undertaking bodies, without further training. - Small-Scale Industrial units with a total investment in plant, machinery, and equipment, not exceeding the ceiling prescribed for small-scale units by the Central Government from time to time and must be located within the N. | R2 | Applicant must be one of: school/college dropout, individual entrepreneur, trade professional, artisan, or passed out candidate from a recognized technical/professional institute | verbatim question (`__condition__`) | inclusion |
| S6 | The age of the applicant should be between 18 years to 50 years. | R3 | Applicant age must be between 18 and 50 years | `age` → profile field `age` | inclusion |
| S7 | The loan shall not be sanctioned to such parties who have already been advanced any loan for the same or similar purpose by the Government or any Government controlled financial institutions and has not been repaid in full with interest or has been mis-utilized and/or misapplied. | R4 | Applicant must not have an unrepaid or misused government loan for the same or similar purpose | `x_has_unrepaid_or_misused_government_loan_same_purpose` (existing custom attribute) | exclusion (negated/NOT) |

## 57. Scheme For Study In Abroad (scheme_id 82)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | For this, the student will have to prepare for SAT (Scholastic Aptitude Test) by taking admission in class 11 in any school located in Jaipur. | R5 | Applicant must take admission in class 11 in a school located in Jaipur | `x_admission_in_jaipur_school` (existing custom attribute) | inclusion |
| S2 | The applicant girl should be among the first three girls at the state level studying in class 10th government school of Board of Secondary Education, Rajasthan. | R1 | Applicant must be a girl student | `gender` → profile field `gender` | inclusion |
| S2 | The applicant girl should be among the first three girls at the state level studying in class 10th government school of Board of Secondary Education, Rajasthan. | R2 | Applicant must be among the first three girls at state level | `x_top_three_girls_state_level` (existing custom attribute) | inclusion |
| S2 | The applicant girl should be among the first three girls at the state level studying in class 10th government school of Board of Secondary Education, Rajasthan. | R3 | Applicant must be studying in class 10th in a government school | `x_studying_in_class_10_government_school` (existing custom attribute) | inclusion |
| S2 | The applicant girl should be among the first three girls at the state level studying in class 10th government school of Board of Secondary Education, Rajasthan. | R4 | Applicant must be from Board of Secondary Education, Rajasthan | `state` → profile field `state` | inclusion |

## 58. Chief Minister Ekal Nari Samman Pension Yojana (scheme_id 83)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4"]}, "R5", {"op": "any", "items": ["R6", "R7"]}, "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | The applicant's age should be 18 years or more. | R2 | Applicant age must be at least 18 years | `age` → profile field `age` | inclusion |
| S3 | A native of the Rajasthan state. | R3 | Applicant must be a native (domicile) of Rajasthan | `state` → profile field `state` | inclusion |
| S3 | A native of the Rajasthan state. | R4 | Applicant must be a permanent resident (domicile) of Rajasthan | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S4 | A widow/abandoned/divorced woman who does not have any source of regular income of her own for subsistence. | R5 | Applicant must be a widow, abandoned or divorced woman | `marital_status` → profile field `marital_status` | inclusion |
| S4 | A widow/abandoned/divorced woman who does not have any source of regular income of her own for subsistence. | R6 | Applicant must not have any source of regular income of her own for subsistence | `x_has_regular_income_of_own_for_subsistence` (existing custom attribute) | inclusion (negated/NOT) |
| S5 | Annual income from all sources should be less than Rs. 48,000/-. | R7 | Applicant's annual income from all sources must be less than Rs 48,000 per year | verbatim question (`__condition__`) | inclusion |
| S6 | If the applicant himself or his son is serving in Central Government/Other State Government/State Government/State Undertaking or is a pensioner of Central Government/Other State Government/State Government/State Undertaking, then he/she is not eligible to receive a pension under these rules. | R8 | Applicant must not be serving in Central Government, Other State Government, State Government or State Undertaking | verbatim question (`__condition__`) | exclusion |
| S6 | If the applicant himself or his son is serving in Central Government/Other State Government/State Government/State Undertaking or is a pensioner of Central Government/Other State Government/State Government/State Undertaking, then he/she is not eligible to receive a pension under these rules. | R9 | Applicant's son must not be serving in Central Government, Other State Government, State Government or State Undertaking | verbatim question (`__condition__`) | duplicate_information |
| S6 | If the applicant himself or his son is serving in Central Government/Other State Government/State Government/State Undertaking or is a pensioner of Central Government/Other State Government/State Government/State Undertaking, then he/she is not eligible to receive a pension under these rules. | R10 | Applicant must not be a pensioner of Central Government, Other State Government, State Government or State Undertaking | verbatim question (`__condition__`) | duplicate_information |
| S6 | If the applicant himself or his son is serving in Central Government/Other State Government/State Government/State Undertaking or is a pensioner of Central Government/Other State Government/State Government/State Undertaking, then he/she is not eligible to receive a pension under these rules. | R11 | Applicant's son must not be a pensioner of Central Government, Other State Government, State Government or State Undertaking | verbatim question (`__condition__`) | duplicate_information |

## 59. Persons With Disabilities Scheme In Colleges: Higher Education For Persons With Special Needs (scheme_id 84)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The college applying for a grant for any one of the components of the scheme should have enrolled disabled persons, including persons with visual impairment, hearing impairment, locomotor disability, etc., in various courses of the institute. | R1 | College must have enrolled disabled persons in various courses | `x_college_has_enrolled_disabled_persons` (existing custom attribute) | inclusion |
| S2 | Institutions applying for the scheme should have been approved by the [UGC under Sections 2(f) and 12](https://www.ugc.gov.in/recogcollege.aspx::text=%20Apart%20from%20inclusion%20of,funds%20from%20the%20Central%20Government.) B. | R2 | Institution must be UGC approved under Sections 2(f) and 12(B) | `x_institution_ugc_approved_sections_2f_12b` (existing custom attribute) | inclusion |
| S3 | The college should have constituted an expert committee involving faculty members, experts in the field and differently-abled persons themselves. | R3 | College must have constituted an expert committee involving faculty members, experts in the field and differently-abled persons themselves | `x_college_has_constituted_expert_committee` (existing custom attribute) | inclusion |
| S4 | The committee should meet at least once a year to review the activities related to the concerned scheme(s). | R4 | Expert committee must meet at least once a year | `x_expert_committee_meets_at_least_once_a_year` (existing custom attribute) | procedural_administrative |
| S5 | Application for specific projects should be sent in the prescribed [Proforma For financial assistance under the scheme to assist for college to facilitate higher Education for Person (HEPSN) Scheme ](https://www.ugc.gov.in/pdfnews/1112642Person-with-Disability-guidelines.pdf)on Page number 6 along with the College Development proposal. | R5 | Application must be sent in the prescribed proforma along with the College Development proposal | verbatim question (`__condition__`) | inclusion |

## 60. Aapki Beti Hamari Beti (scheme_id 85)

Source method: `db_ok` · Logic: `{"op": "any", "items": [{"op": "all", "items": ["R1", "R2", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"]}, {"op": "all", "items": ["R3", "R4", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"]}, {"op": "all", "items": ["R5", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"]}, {"op": "all", "items": ["R6", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"]}, {"op": "all", "items": ["R7", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"]}, {"op": "all", "items": ["R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme “Aapki Beti Hamari Beti” was launched by the Department of Women and Child Development, Government of Haryana on 24th August 2015. | U1 | 1. In cases, twin/multiple girls born on or after 22nd January 2015, will receive a one-time grant per girl child in any family satisfying the eligibility conditions. | verbatim question (`__condition__`) | scheme_description |
| S2 | The scheme shall be implemented in both rural and urban areas of the state, covering 1st girl child born in families belonging to Schedule Caste, and all Below Poverty Line (BPL), and 2nd/twin/multiple girls born on or after 22nd January 2015 in any family in the State of Haryana satisfying the eligibility criteria. | R6 | Applicant is a twin or multiple girl child born on or after 22 January 2015 | `x_is_twin_or_multiple_girl_born_on_or_after_2015_01_22` (existing custom attribute) | inclusion |
| S3 | All Scheduled Caste families whose first girl child is born on or after 22nd January 2015 shall be eligible to receive a one-time grant. | R1 | Applicant is the first girl child of a Scheduled Caste family born on or after 22 January 2015 | `social_category` → profile field `caste` | inclusion |
| S3 | All Scheduled Caste families whose first girl child is born on or after 22nd January 2015 shall be eligible to receive a one-time grant. | R2 | Applicant is the first girl child born on or after 22 January 2015 | `x_is_first_girl_child_born_on_or_after_2015_01_22` (existing custom attribute) | inclusion |
| S3 | All Scheduled Caste families whose first girl child is born on or after 22nd January 2015 shall be eligible to receive a one-time grant. | R4 | Applicant is the first girl child born on or after 22 January 2015 | `x_is_first_girl_child_born_on_or_after_2015_01_22` (existing custom attribute) | inclusion |
| S4 | All Below Poverty Line (BPL) families whose first girl child is born on or after 22nd January 2015 shall be eligible to receive a one-time grant. | R3 | Applicant is the first girl child of a BPL family born on or after 22 January 2015 | `is_bpl` → profile field `is_bpl` | inclusion |
| S5 | All families whose second girl child is born on or after 22nd January 2015, will receive a one-time grant irrespective of their caste, creed, religion, income, and number of sons. | R5 | Applicant is the second girl child born on or after 22 January 2015 | `x_is_second_girl_child_born_on_or_after_2015_01_22` (existing custom attribute) | inclusion |
| S6 | All families whose second girl child is born on or before 21st January 2015, will receive a one-time grant per girl child per annum for five years irrespective of their caste, creed, religion, income, and number of sons. | R7 | Applicant is the second girl child born on or before 21 January 2015 | `x_is_second_girl_child_born_on_or_before_2015_01_21` (existing custom attribute) | inclusion |
| S7 | In cases, when twin/multiple girls are born on or before 21st January 2015 will receive a one-time grant per girl child per annum for five years irrespective of their caste, creed, religion, income, and number of sons in any family of the State of Haryana satisfying the eligibility conditions. | R8 | Applicant is a twin or multiple girl child born on or before 21 January 2015 | `x_is_twin_or_multiple_girl_born_on_or_before_2015_01_21` (existing custom attribute) | inclusion |
| S8 | All parents resident of Haryana or having a Haryana domicile and at least one of the parents along with the girl child should be residing in Haryana. | R9 | Parents are residents of Haryana or have Haryana domicile | `x_parents_are_resident_of_haryana_or_have_haryana_domicile` (existing custom attribute) | inclusion |
| S8 | All parents resident of Haryana or having a Haryana domicile and at least one of the parents along with the girl child should be residing in Haryana. | R10 | At least one parent and the girl child reside in Haryana | `x_at_least_one_parent_and_girl_child_reside_in_haryana` (existing custom attribute) | inclusion |
| S9 | The pregnant women should be registered at the nearest Anganwadi Centre or with the Health Department. | R11 | Pregnant woman is registered at an Anganwadi Centre or with the Health Department | `x_pregnant_woman_registered_at_anganwadi_or_health_department` (existing custom attribute) | inclusion |
| S10 | The birth of all girl children shall be registered. | R12 | Birth of the girl child is registered | `x_birth_of_girl_child_is_registered` (existing custom attribute) | inclusion |
| S11 | The girl child shall have an Aadhaar number. | R13 | Girl child has an Aadhaar number | `has_aadhaar` → profile field `aadhaar_available` | inclusion |
| S12 | However, at the time of enrolment, the Aadhaar number of the parents is also accepted. | R14 | Aadhaar number of parents is accepted at enrolment | `x_parent_aadhaar_accepted_at_enrolment` (existing custom attribute) | inclusion |
| S13 | The parents should ensure proper and timely immunization of the girl children and immunization records (as per age of the girl children) should be attached with the application form. | R15 | Parents ensure proper and timely immunization and attach immunization records | `x_parents_ensure_immunization_and_attach_records` (existing custom attribute) | inclusion |
| S14 | Beneficiaries should be enrolled in Anganwadi Centre as per their age. | R16 | Beneficiary is enrolled in Anganwadi Centre as per age | `x_enrolled_in_anganwadi_as_per_age` (existing custom attribute) | inclusion |
| S15 | Change of address: It shall be obligatory for the parents/guardian of the girl children to intimate any change of address to the Women and Child Development Project Officer/ District Programme Officer and Civil Surgeon concerned. | R17 | Parents or guardian must intimate any change of address to the concerned authorities | `x_intimate_change_of_address_to_authorities` (existing custom attribute) | inclusion |
| S16 | In order to obtain the maturity value of the investment in the Membership Certificate at the time of applying the beneficiary girl must be: - 18 years of age | R18 | Beneficiary girl is at least 18 years of age to encash the Membership Certificate | `age` → profile field `age` | inclusion |
| S16 | In order to obtain the maturity value of the investment in the Membership Certificate at the time of applying the beneficiary girl must be: - 18 years of age | R19 | Beneficiary girl is unmarried to encash the Membership Certificate | `marital_status` → profile field `marital_status` | inclusion |
| S17 | The beneficiary would not be eligible for the benefit under the scheme in case she gets married before the age of 18 years. | R20 | Applicant must not be married before the age of 18 years | `x_married_before_18_years` (existing custom attribute) | exclusion (negated/NOT) |

## 61. Legal Aid To Scheduled Castes And Vimukat Jatis Scheme (scheme_id 86)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | Execution of agreement by a member of Scheduled Castes (& Vimukat Jatis) to whom legal aid is granted in all cases in which legal aid is granted to any person under these rules an agreement in writing shall be taken from such person that any sum recovered by such person from the other party as compensation, damages or costs shall be paid by him to Government reimbursement of the costs incurred by it and only the balance if any remaining after that shall be retained by such person. | R5 | Applicant must execute a written agreement to remit recovered sums to Government | verbatim question (`__condition__`) | inclusion |
| S3 | The applicant should be a permanent resident of Haryana State. | R2 | Applicant must be a permanent resident (domicile) of Haryana | `state` → profile field `state` | inclusion |
| S3 | The applicant should be a permanent resident of Haryana State. | R3 | Applicant must hold domicile of Haryana | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S4 | The applicant should belong to the Scheduled Caste or Vimukat Jatis of Haryana State to avail of the benefits of the scheme. | R4 | Applicant must belong to Scheduled Caste or Vimukat Jatis of Haryana | `x_is_scheduled_caste_or_vimukat_jatis_of_haryana` (existing custom attribute) | inclusion |

## 62. Incentive To Owners Of Artificial Insemination Born Female Calf Through Pure Breeding In Indigenous Cow (scheme_id 87)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Gujarat State. | R1 | Applicant must be a permanent resident (domicile) of Gujarat | `state` → profile field `state` | inclusion |
| S1 | The applicant should be a permanent resident of Gujarat State. | R2 | Applicant must hold domicile of Gujarat | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be the owner of a female calf born through artificial insemination by pure breeding in indigenous cows. | R3 | Applicant must own a female calf born through AI by pure breeding in indigenous cows | `x_owns_ai_born_female_calf_indigenous_cow` (existing custom attribute) | inclusion |
| S3 | The age of the calf should not be more than 11 months as of the date of the online application. | R4 | Calf age must be at most 11 months on the online application date | `x_calf_age_months_on_application_date` (existing custom attribute) | inclusion |
| S4 | The benefit of this scheme is eligible once per year for a maximum of one calf per beneficiary. | R5 | Applicant must not have received benefit for more than one calf in a year | `x_received_benefit_for_more_than_one_calf_in_a_year` (existing custom attribute) | exclusion (negated/NOT) |

## 63. Shop Construction/Shop Operation Scheme For Rehabilitation Of PwDs (scheme_id 88)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | Certificate of minimum 40% disability (Certificate issued by Chief Medical Officer, Doctor of Community Health Centre/Primary Health Centre will only be valid). | R2 | Must have certified disability of at least 40 percent | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S2 | Certificate of minimum 40% disability (Certificate issued by Chief Medical Officer, Doctor of Community Health Centre/Primary Health Centre will only be valid). | R3 | Disability certificate must be issued by Chief Medical Officer, Doctor of Community Health Centre or Primary Health Centre | `x_disability_certificate_issued_by_cmo_chc_phc` (existing custom attribute) | inclusion |
| S3 | Persons with Disabilities of all categories who are citizens of Uttar Pradesh. | R4 | Must be a citizen of Uttar Pradesh | `state` → profile field `state` | inclusion |
| S4 | The age of the Applicant should not be less than 18 years and should be less than 60 years. | R5 | Age must be at least 18 years and less than 60 years | `age` → profile field `age` | inclusion |
| S5 | Persons with Disabilities who are not convicted in any criminal or financial matters and no government money/amount should be payable against them 1. | R6 | Must not be convicted in any criminal or financial matters | `x_convicted_in_criminal_or_financial_matters` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Persons with Disabilities who are not convicted in any criminal or financial matters and no government money/amount should be payable against them 1. | R7 | No government money or amount must be payable against the applicant | `x_government_money_payable_against_applicant` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Persons with Disabilities should own 110 sq. ft. of land for shop construction or should be able to buy/take the land of the said area from their resources. | R8 | Must own 110 sq ft of land for shop construction or be able to buy/take that land from own resources | `x_own_or_can_acquire_110_sq_ft_land_for_shop` (existing custom attribute) | inclusion |
| S7 | The tenant should be given a tenure lease for a period of 5 years by the Persons with Disabilities for the operation of the shop available to them (Rent and working capital) 1. | R9 | Tenant must be given a tenure lease of 5 years for shop operation | `x_tenant_given_5_year_tenure_lease_for_shop_operation` (existing custom attribute) | inclusion |
| S8 | Persons with disabilities whose annual income does not exceed twice the income limit prescribed by the government from time to time to the poverty line. | R10 | Annual income must not exceed twice the government-prescribed poverty line income limit | `x_annual_income_not_exceed_twice_poverty_line_limit` (existing custom attribute) | inclusion |

## 64. Subsidy Scheme On Establishment Of - 25 Kadaknath/R.I.R. Birds Unit To Scheduled Tribes (scheme_id 89)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The benefits of this scheme will only be given to the adult of Scheduled Tribe people of the society of Gujarat State. | R1 | Applicant must be an adult | `age` → profile field `age` | inclusion |
| S1 | The benefits of this scheme will only be given to the adult of Scheduled Tribe people of the society of Gujarat State. | R2 | Applicant must belong to a Scheduled Tribe | `social_category` → profile field `caste` | inclusion |
| S1 | The benefits of this scheme will only be given to the adult of Scheduled Tribe people of the society of Gujarat State. | R3 | Applicant must reside in Gujarat | `state` → profile field `state` | inclusion |
| S2 | The beneficiary will have to provide income proof and a caste certificate along with application. | R4 | Applicant must provide income proof and a caste certificate with the application | `x_has_income_proof_and_caste_certificate` (existing custom attribute) | inclusion |
| S3 | Females and beneficiaries below poverty line will be given priority. | R6 | Females and BPL beneficiaries are given priority | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S4 | The beneficiary should have taken poultry-keeping training. | R5 | Applicant must have taken poultry-keeping training | `x_has_taken_poultry_keeping_training` (existing custom attribute) | inclusion |

## 65. Gatidhara Scheme (scheme_id 90)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6"]}, "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Families with a monthly income of ₹25000/- or less would qualify for financial support under the scheme. | R1 | Annual family income must be at most ₹300000 | verbatim question (`__condition__`) | inclusion |
| S2 | The applicant should be a permanent resident of West Bengal. | R2 | Applicant must be a permanent resident of West Bengal | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a permanent resident of West Bengal. | R3 | Applicant must be a permanent resident of West Bengal | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The applicant should be enrolled in the Employment Bank of Labour Department, GOWB. | R4 | Applicant must be enrolled in the Employment Bank of Labour Department, GOWB | `x_enrolled_in_employment_bank_labour_department_gowb` (existing custom attribute) | inclusion |
| S4 | The age of the applicant should be between 25 years to 45 years (Relaxation 5 years for SC/ST & 3 years for OBC). | R5 | Applicant age must be between 25 and 45 years | `age` → profile field `age` | inclusion; conditional on social_category eq ['sc', 'st', 'obc'] |
| S4 | The age of the applicant should be between 25 years to 45 years (Relaxation 5 years for SC/ST & 3 years for OBC). | R6 | Applicant age must be between 20 and 50 years for SC/ST | `age` → profile field `age` | inclusion; conditional on social_category eq ['sc', 'st'] |
| S4 | The age of the applicant should be between 25 years to 45 years (Relaxation 5 years for SC/ST & 3 years for OBC). | R7 | Applicant age must be between 22 and 48 years for OBC | verbatim question (`__condition__`) | duplicate_information |
| S5 | The family income of the applicant should be less than ₹25000/- per month. | R8 | Annual family income must be less than ₹300000 | verbatim question (`__condition__`) | inclusion |
| S6 | More than one member of the same family is not eligible. | R9 | No other family member must already be selected under the scheme | `x_another_family_member_already_selected_under_scheme` (existing custom attribute) | exclusion (negated/NOT) |

## 66. Bihar Student Credit Card Scheme (scheme_id 91)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a resident of Bihar state and should be at least 25 years. | R1 | Applicant must be a resident of Bihar state | `state` → profile field `state` | inclusion |
| S1 | The applicant must be a resident of Bihar state and should be at least 25 years. | R2 | Applicant must be at least 25 years old | `age` → profile field `age` | inclusion |
| S2 | The applicant must have passed the class 12th. | R3 | Applicant must have passed class 12th | `education_level` → profile field `education` | inclusion |
| S3 | The applicant must get admission to a course in an authorized institute. | R4 | Applicant must get admission to a course in an authorized institute | `is_student` (existing registry attribute) | inclusion |
| S4 | The applicant must complete the entire course. | R5 | Applicant must complete the entire course | `x_successfully_completed_course_and_assessment` (existing custom attribute) | inclusion |

## 67. Pratyasha Scheme- West Bengal (scheme_id 92)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3", "R4"]}, "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Any Police personnel in the ranks of Deputy Superintendent(Non-WBPS)/ Assistant Commissioner, Inspector, Sub-Inspector/ Sergeant, Assistant Sub-Inspector, Constable, and equivalent ranks of West Bengal Police and Kolkata Police can apply independently for dwelling units under this project as per their entitlement as mentioned below: | R1 | Applicant must be police personnel in specified ranks of West Bengal Police or Kolkata Police | `x_is_police_personnel_wb_or_kolkata` (existing custom attribute) | inclusion |
| S2 | a)	Police personnel in the ranks of Deputy Superintendent(Non-WBPS)/ Assistant Commissioner, Inspector or Sub-Inspector/ Sergeant and equivalent ranks of West Bengal Police and Kolkata Police whose total pay (Basic Pay + Grade Pay) is ₹ 18,000/- (Rupees eighteen thousand) or more can apply for “A” category of dwelling units having flat area (approximate) 1123 sq. ft. per unit. | R2 | Total pay must be ₹18,000 or more for A category dwelling units | `x_monthly_total_pay` (existing custom attribute) | inclusion |
| S3 | b)	Police personnel in the ranks of Inspector/ Sub-Inspector/ Sergeant or Assistant Sub-Inspector, Constable, and equivalent ranks of West Bengal Police and Kolkata Police whose total pay (Basic Pay + Grade Pay) is ₹15,000/- (Rupees fifteen thousand) or more can apply for “B” category of dwelling units having flat area (approximate) 926 sq. ft. per unit. | R3 | Total pay must be ₹15,000 or more for B category dwelling units | `x_monthly_total_pay` (existing custom attribute) | inclusion |
| S4 | c)	Police personnel in the ranks of Assistant Sub-Inspector, Constable and equivalent ranks of West Bengal Police and Kolkata Police whose total pay (Basic Pay + Grade Pay) is ₹ 8,840/- (Rupees eight thousand eight hundred forty) or more can apply for “C” category of dwelling units having flat area (approximate) 794 sq. ft. per unit. | R4 | Total pay must be ₹8,840 or more for C category dwelling units | `x_monthly_total_pay` (existing custom attribute) | inclusion |
| S5 | One Police personnel in the above-noted ranks will be eligible to submit only one application for this Scheme (No other family member may apply separately). | R5 | Applicant must submit only one application | `x_one_application_per_person` (existing custom attribute) | inclusion |
| S6 | In the case of a joint application, only a member of the immediate family (spouse, parents, and children) is eligible to be the second applicant. | R6 | Joint application second applicant must be immediate family member | `x_second_applicant_is_immediate_family` (existing custom attribute) | inclusion |

## 68. Shaikshanik Chatravriti Yojana (scheme_id 93)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must be a permanent resident of Madhya Pradesh. | R1 | Applicant must be a permanent resident of Madhya Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The parents of the applicant must be working in a factory or institution established in Madhya Pradesh under the Labor Welfare Fund Act 1982. | R2 | Parents must work in a factory or institution under MP Labor Welfare Fund Act 1982 | `x_parent_works_in_mp_lwf_institution` (existing custom attribute) | inclusion |
| S3 | Only 2 children in a family are eligible to get the benefit of this scheme. | R3 | No more than 2 children in a family can benefit | `x_num_beneficiary_children` (existing custom attribute) | inclusion |
| S4 | Children of officers and employees in managerial capacities working in institutions cannot be benefited from this regime. | R4 | Applicant must not be a child of an officer or managerial employee | `x_parent_is_officer_or_managerial` (existing custom attribute) | exclusion (negated/NOT) |

## 69. National Award For Senior Citizens (vayoshreshtha Samman): Iconic Mother (scheme_id 94)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", {"op": "any", "items": ["R11", "R12", "R13", "R14", "R15", "R16"]}, "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | U1 | [{"value": "individual", "label": "Individual"}] | verbatim question (`__condition__`) | inclusion |
| S2 | The applicant should be a woman. | R1 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S3 | The applicant should be of the age of sixty years or above. | R2 | Applicant must be at least 60 years old | `age` → profile field `age` | inclusion |
| S4 | The applicant should have brought up their children in the face of great odds and supported them In being high achievers. | R3 | Applicant must have brought up children in the face of great odds and supported them in being high achievers | verbatim question (`__condition__`) | inclusion |
| S5 | The applicant should have demonstrated unwavering devotion and inculcation of good values and ethics In children In highly testing circumstances. | R4 | Applicant must have demonstrated unwavering devotion and inculcation of good values and ethics in children in highly testing circumstances | verbatim question (`__condition__`) | inclusion |
| S6 | The children should have made remarkable achievements in society because of the dedication, vision and hard work of the applicant. | R5 | Applicant's children must have made remarkable achievements in society because of the applicant's dedication, vision and hard work | verbatim question (`__condition__`) | inclusion |
| S7 | The applicant should have fought for the protection, promotion and empowerment of a girl child. | R6 | Applicant must have fought for the protection, promotion and empowerment of a girl child | verbatim question (`__condition__`) | inclusion |
| S8 | The contribution of the applicant applicant should have commanded wide recognition from society. | R7 | Applicant's contribution must have commanded wide recognition from society | verbatim question (`__condition__`) | inclusion |
| S9 | The Ministries or Departments of the Government of India and their autonomous organizations. | R11 | Nominator must be a Ministry or Department of the Government of India or its autonomous organization | `x_nominator_is_central_ministry_department_or_autonomous_organization` (existing custom attribute) | inclusion |
| S10 | The State Governments or Union Territory Administrations. | R12 | Nominator must be a State Government or Union Territory Administration | `x_nominator_is_state_government_or_ut_administration` (existing custom attribute) | inclusion |
| S11 | Past recipients of Padma Awards, VayoshresthaSamman and other National Awards in both individual and institutional categories. | R13 | Nominator must be a past recipient of Padma Awards, VayoshresthaSamman or other National Awards | `x_nominator_is_past_recipient_of_padma_vayoshrestha_or_national_award` (existing custom attribute) | inclusion |
| S12 | Members of the National Council of Senior Citizens (NCSrC). | R14 | Nominator must be a member of the National Council of Senior Citizens (NCSrC) | `x_nominator_is_member_of_national_council_of_senior_citizens` (existing custom attribute) | inclusion |
| S13 | Renowned Apex Chambers like the Federation of Indian Chambers of Commerce and Industry (FICCI), Confederation of Indian Industry (CII), Associated Chamber of Commerce and Industry (ASSOCHAM), National Association of Software and Service Companies, PHD Chamber of Commerce and Industry etc. | R15 | Nominator must be a renowned apex chamber such as FICCI, CII, ASSOCHAM, NASSCOM or PHD Chamber of Commerce and Industry | `x_nominator_is_renowned_apex_chamber` (existing custom attribute) | inclusion |
| S14 | Any other category of persons or institutions authorized by the Ministry from time to time. | R16 | Nominator must be any other category of persons or institutions authorized by the Ministry from time to time | `x_nominator_is_authorized_by_ministry_from_time_to_time` (existing custom attribute) | inclusion |
| S15 | Note 1: The awards are open to all Indian Institutions, Organizations and Individuals without any distinction or discrimination on grounds of religion, race, sex, caste or creed. | R8 | Applicant must be an Indian institution, organization or individual | `is_citizen` (existing registry attribute) | inclusion |
| S16 | Note 2: It would be necessary that the nominee is recommended in writing by someone authorized to recommend the nominations. | R9 | Nominee must be recommended in writing by an authorized person | verbatim question (`__condition__`) | inclusion |
| S17 | Note 3: The Self-nominations for the Awards shall not be considered. | R10 | Applicant must not self-nominate | verbatim question (`__condition__`) | exclusion |

## 70. Scheme For Subsidy On Interest For Establishment Of 1 To 20 Milch Animal Farm (scheme_id 95)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Gujarat State. | R1 | Applicant must be a permanent resident of Gujarat | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | Only one member of the family should be the beneficiary of the scheme. | R2 | Only one member of the family should be the beneficiary | `x_one_person_per_family` (existing custom attribute) | inclusion |
| S3 | The benefit of this scheme will be available to all the farmers of Gujarat State. | R3 | Applicant must be a farmer of Gujarat State | `is_farmer` → profile field `is_farmer` | inclusion |
| S4 | The applicant will be eligible for assistance only if he has obtained a loan for setting up the unit in the current financial year 2023-24 through a nationalized bank or a financial institution approved by the Reserve Bank of India. | R4 | Applicant must have obtained a bank loan in FY 2023-24 | `x_has_bank_loan_for_milch_farm_in_fy_2023_24` (existing custom attribute) | inclusion |
| S5 | Note 01: The land should be owned by a member of the family or a beneficiary of the scheme. | R5 | Land must be owned by a family member or beneficiary | `x_family_owns_land_for_unit` (existing custom attribute) | inclusion |

## 71. National Award For Senior Citizens (Vayoshreshtha Samman): Lifetime Achievement (scheme_id 96)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The award shall be given to senior citizens, preferably above seventy years, who have made significant contributions to society, especially to the elderly. | R1 | Applicant must be a senior citizen who has made significant contributions to society, especially to the elderly | verbatim question (`__condition__`) | inclusion |
| S2 | The upliftment and betterment of the lives of the elderly in society. | R2 | Applicant must contribute to upliftment and betterment of the lives of the elderly in society | verbatim question (`__condition__`) | inclusion |
| S3 | Outstanding achievement in the field of education or research or publication and work performance etc. | R3 | Applicant must have outstanding achievement in education or research or publication and work performance etc. | verbatim question (`__condition__`) | inclusion |
| S4 | Provide pioneering or innovative programmes and services in the social welfare sector. | R4 | Applicant must provide pioneering or innovative programmes and services in the social welfare sector | verbatim question (`__condition__`) | inclusion |
| S5 | Recognised as a role model for exemplary contribution to the community and society at large. | R5 | Applicant must be recognised as a role model for exemplary contribution to the community and society at large | verbatim question (`__condition__`) | inclusion |
| S6 | Should be of the age of seventy years or above. | R6 | Applicant must be at least seventy years old | `age` → profile field `age` | inclusion |
| S7 | NOTE 2: It would be necessary that the nominee is recommended in writing by someone authorized to recommend the nominations. | R7 | Nominee must be recommended in writing by an authorized person | verbatim question (`__condition__`) | inclusion |
| S8 | NOTE 3: The Self-nominations for the Awards shall not be considered. | R8 | Applicant must not self-nominate | verbatim question (`__condition__`) | exclusion |

## 72. Biotechnology Career Advancement And Re-orientation (BioCARe) Programme For Women Scientists (scheme_id 97)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", {"op": "any", "items": ["R7", "R8"]}, "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R21", "R22", "R23", "R24", "R25", "R26", "R27", "R28", "R29", "R30", "R31", "R32", "V_AREAS"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Accordingly, applications are invited from Indian female scientists to apply to the program. | R1 | Applicant must be an Indian female scientist | `gender` → profile field `gender` | inclusion |
| S1 | Accordingly, applications are invited from Indian female scientists to apply to the program. | R2 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Eligible Areas for Financial Support 1. Animal and Marine Biotechnology or allied areas. 2. Bioengineering and Biomaterials or allied areas. 3. Medical Biotechnology or allied areas. 4. Environmental Biotechnology and Bioenergy or allied areas. 5. Plant and Agriculture Biotechnology or allied areas. | V_AREAS | Proposed research must fall within one of the BioCARe eligible areas | `x_research_area_within_eligible_areas` (existing custom attribute) | inclusion |
| S3 | Eligible Areas for Financial Support 1. | U1 | 1. Candidates who are registered in Ph.D. and receiving any fellowships are not eligible to apply | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U3 | 1. Applicants with an MSc degree or those pursuing a PhD/ MTech/ MPharma/ MVSc/ MD/ MDS/equivalent are not eligible to apply. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U4 | 1. The applicant must have been successfully awarded Ph.D./ MTech/ MPharma/ MVSc/ MD/ MDS/equivalent degree before applying. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U5 | 1. The applicants currently availing of any postdoctoral or contractual fellowship have to resign from the same before accepting the project under BioCARe program. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U6 | 1. The applicant cannot hold another Fellowship/Grant/Award that provides them salary/stipend/emoluments/personal support concurrently with BioCARe project. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U7 | 1. The applicants holding or had availed any funding under Women specific scheme of DST or any other funding agency are also not eligible to apply. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U8 | 1. The candidates are required to spend 100% of their research time on the BioCARe project. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U9 | 1. In case the applicant joins any regular employment during the tenure of the BioCARe project, then she will not receive any fellowship or honorarium from the BioCARe project. | verbatim question (`__condition__`) | extraction_artifact |
| S3 | Eligible Areas for Financial Support 1. | U10 | 1. It will be mandatory for the applicant to get a Co-PI nominated from the Institute/Organisation where she intends to join and work as a regular employee. | verbatim question (`__condition__`) | extraction_artifact |
| S4 | Eligible Areas for Financial Support 1. Animal and Marine Biotechnology or allied areas. | V1 | Eligible Areas for Financial Support 1. Animal and Marine Biotechnology or allied areas. | verbatim question (`__condition__`) | extraction_artifact |
| S5 | 2. Bioengineering and Biomaterials or allied areas. | V2 | 2. Bioengineering and Biomaterials or allied areas. | verbatim question (`__condition__`) | extraction_artifact |
| S6 | 3. Medical Biotechnology or allied areas. | V3 | 3. Medical Biotechnology or allied areas. | verbatim question (`__condition__`) | extraction_artifact |
| S7 | 4. Environmental Biotechnology and Bioenergy or allied areas. | V4 | 4. Environmental Biotechnology and Bioenergy or allied areas. | verbatim question (`__condition__`) | extraction_artifact |
| S8 | 5. Plant and Agriculture Biotechnology or allied areas. | V5 | 5. Plant and Agriculture Biotechnology or allied areas. | verbatim question (`__condition__`) | extraction_artifact |
| S9 | Employment: a) Candidates in regular or permanent employment are not eligible to apply for BioCARe. b) Women scientists who are working in any temporary positions in research or academics may apply for the scheme but they have to leave their earlier assignment if a project is approved for them under BioCARe program. c) Candidates who have already received any extramural funding as Principal Investigator for research from any Govt. | R3 | Applicant must not be in regular or permanent employment | `x_is_in_regular_or_permanent_employment` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | Employment: a) Candidates in regular or permanent employment are not eligible to apply for BioCARe. b) Women scientists who are working in any temporary positions in research or academics may apply for the scheme but they have to leave their earlier assignment if a project is approved for them under BioCARe program. c) Candidates who have already received any extramural funding as Principal Investigator for research from any Govt. | R4 | Applicant must leave any temporary position in research or academics if a project is approved | `x_will_leave_temporary_position_if_project_approved` (existing custom attribute) | inclusion |
| S10 | Candidates who have already received any extramural funding as Principal Investigator for research from any Govt. Funding Agency/Government-supported funding agency is not eligible to apply under this program as it should be their first sanctioned and independent project for research. | R5 | Applicant must not have received extramural funding as Principal Investigator from any government or government-supported funding agency | `x_has_received_extramural_funding_as_principal_investigator` (existing custom attribute) | exclusion (negated/NOT) |
| S11 | Age: The woman scientist should be upto/below 55 years, as of the last date of the submission of the application. | R6 | Applicant age must be at most 55 years as of the last date of application submission | verbatim question (`__condition__`) | inclusion |
| S12 | Educational Qualification: a) Category-I: Women Scientists who have completed a Ph.D. in any discipline of Life Sciences or allied areas/interdisciplinary sciences/MD/MDS/ M.V.Sc. | R7 | Applicant must have completed a Ph.D. in Life Sciences or allied/interdisciplinary areas, or MD/MDS/M.V.Sc. | `x_completed_phd_life_sciences_or_md_mds_mvsc` (existing custom attribute) | inclusion |
| S13 | b) Category-II: Women Scientists who have completed M.Tech in Biotechnology or in allied areas/MPharma/ -Degree holders NOTE: Candidates who are registered in Ph.D. and receiving any fellowships are not eligible to apply. | R8 | Applicant must have completed M.Tech in Biotechnology or allied areas, or MPharma/equivalent degree | `x_completed_mtech_biotechnology_or_mpharma_equivalent` (existing custom attribute) | inclusion |
| S13 | b) Category-II: Women Scientists who have completed M.Tech in Biotechnology or in allied areas/MPharma/ -Degree holders NOTE: Candidates who are registered in Ph.D. and receiving any fellowships are not eligible to apply. | R9 | Applicant must not be registered in Ph.D. and receiving any fellowships | `x_registered_in_phd_and_receiving_fellowship` (existing custom attribute) | exclusion (negated/NOT) |
| S13 | b) Category-II: Women Scientists who have completed M.Tech in Biotechnology or in allied areas/MPharma/ -Degree holders NOTE: Candidates who are registered in Ph.D. and receiving any fellowships are not eligible to apply. | R20 | Applicant must not be registered in Ph.D. and receiving any fellowships | `x_registered_in_phd_and_receiving_fellowship` (existing custom attribute) | duplicate_information |
| S14 | She/he should be a permanent employee at the Host Institute and should not be a spouse or relative of the applicant. | R10 | Mentor must be a permanent employee at the Host Institute | `x_mentor_permanent_employee_at_host_institute` (existing custom attribute) | inclusion |
| S14 | She/he should be a permanent employee at the Host Institute and should not be a spouse or relative of the applicant. | R11 | Mentor must not be a spouse or relative of the applicant | `x_mentor_is_spouse_or_relative_of_applicant` (existing custom attribute) | exclusion (negated/NOT) |
| S15 | He/She will be the person in whose laboratory & under whose supervision the applicant intends to carry out the project under the BioCARe program. | R12 | Mentor must be the person in whose laboratory and under whose supervision the applicant intends to carry out the project | `x_mentor_is_supervisor_in_whose_laboratory_applicant_carries_out_project` (existing custom attribute) | inclusion |
| S16 | The proposal submitted under the BioCARe scheme should be the applicant’s initiative and should not be an extension of the Mentor’s research. | R13 | Proposal must be the applicant's initiative and not an extension of the Mentor's research | `x_proposal_applicants_initiative_not_mentor_extension` (existing custom attribute) | inclusion |
| S17 | The proposed research is expected to complement and benefit from the Mentor’s research interests and expertise. | R14 | Proposed research must complement and benefit from the Mentor's research interests and expertise | `x_proposed_research_complements_and_benefits_from_mentor_research_interests_and_expertise` (existing custom attribute) | inclusion |
| S18 | The Mentor must have at least 5 years of service remaining. | R15 | Mentor must have at least 5 years of service remaining | `x_mentor_years_of_service_remaining` (existing custom attribute) | inclusion |
| S19 | The Mentor must guarantee the applicant access to laboratory space and resources required for the project, and provide relevant scientific guidance and career advice for the tenure of the project. | R16 | Mentor must guarantee access to laboratory space and resources and provide scientific guidance and career advice | `x_mentor_guarantees_lab_access_and_guidance` (existing custom attribute) | inclusion |
| S20 | The Mentor must have at least three ongoing and/or four successfully completed extramural research projects in the last five years, funded by government/government-supported agencies as PI. | R17 | Mentor must have at least three ongoing and/or four successfully completed extramural research projects in the last five years as PI | `x_mentor_extramural_projects_last_five_years` (existing custom attribute) | inclusion |
| S21 | An applicant can submit his application for a research grant from a government-supported/government funded (such as central universities, state universities, autonomous institutions, Private Universities/Institutes etc.) or an Indian “non-profit” Institution. | R18 | Applicant must apply from a government-supported/government-funded institution or an Indian non-profit institution | `x_institution_government_funded_or_indian_non_profit` (existing custom attribute) | inclusion |
| S22 | The Institution will be required to adhere to the guidelines & conditions outlined by the Department of Biotechnology (DBT), Government of India. | R19 | Institution must adhere to DBT guidelines and conditions | `x_institution_adheres_to_dbt_guidelines_and_conditions` (existing custom attribute) | inclusion |
| S23 | Applicants cannot use this program to pursue their Ph.D./higher studies. | R21 | Applicant must not use the program to pursue Ph.D./higher studies | `x_using_program_for_phd_or_higher_studies` (existing custom attribute) | exclusion (negated/NOT) |
| S23 | Applicants cannot use this program to pursue their Ph.D./higher studies. | U2 | Applicants cannot use this program to pursue their Ph.D./higher studies. | verbatim question (`__condition__`) | duplicate_information |
| S24 | Applicants with an MSc degree or those pursuing a PhD/ MTech/ MPharma/ MVSc/ MD/ MDS/equivalent are not eligible to apply. | R22 | Applicant must not have an MSc degree or be pursuing a PhD/MTech/MPharma/MVSc/MD/MDS/equivalent | `x_has_msc_or_pursuing_phd_mtech_mpharma_mvsc_md_mds_equivalent` (existing custom attribute) | exclusion (negated/NOT) |
| S25 | The applicant must have been successfully awarded Ph.D./ MTech/ MPharma/ MVSc/ MD/ MDS/equivalent degree before applying. | R23 | Applicant must have been successfully awarded Ph.D./MTech/MPharma/MVSc/MD/MDS/equivalent degree before applying | `x_awarded_phd_mtech_mpharma_mvsc_md_mds_equivalent_before_applying` (existing custom attribute) | inclusion |
| S26 | The applicants currently availing of any postdoctoral or contractual fellowship have to resign from the same before accepting the project under BioCARe program. | R24 | Applicant must resign from any postdoctoral or contractual fellowship before accepting the project | `x_resign_from_postdoctoral_or_contractual_fellowship_before_accepting` (existing custom attribute) | inclusion |
| S27 | The applicant cannot hold another Fellowship/Grant/Award that provides them salary/stipend/emoluments/personal support concurrently with BioCARe project. | R25 | Applicant must not hold another Fellowship/Grant/Award providing salary/stipend/emoluments/personal support concurrently | `x_holds_another_fellowship_grant_award_concurrently` (existing custom attribute) | exclusion (negated/NOT) |
| S28 | The applicants holding or had availed any funding under Women specific scheme of DST or any other funding agency are also not eligible to apply. | R26 | Applicant must not hold or have availed funding under Women specific scheme of DST or any other funding agency | `x_held_or_availed_funding_under_women_specific_scheme` (existing custom attribute) | exclusion (negated/NOT) |
| S29 | The candidates are required to spend 100% of their research time on the BioCARe project. | R27 | Applicant must spend 100% of research time on the BioCARe project | `x_spend_100_percent_research_time_on_biocare_project` (existing custom attribute) | inclusion |
| S30 | The research time should be corroborated by the Host Institution at the time of submission of annual technical and financial reports. | R28 | Host Institution must corroborate research time at submission of annual technical and financial reports | verbatim question (`__condition__`) | inclusion |
| S31 | In case the applicant joins any regular employment during the tenure of the BioCARe project, then she will not receive any fellowship or honorarium from the BioCARe project. | R29 | Applicant must not join regular employment during the tenure of the BioCARe project | `x_join_regular_employment_during_biocare_tenure` (existing custom attribute) | exclusion (negated/NOT) |
| S32 | It will be mandatory for the applicant to get a Co-PI nominated from the Institute/Organisation where she intends to join and work as a regular employee. | R30 | Applicant must get a Co-PI nominated from the Institute/Organisation where she intends to join and work as a regular employee | `x_get_co_pi_nominated_from_institute` (existing custom attribute) | inclusion |
| S33 | The applicants must indicate the number of years of experience post-qualifying degree (i.e. PhD/MTech/MVSc/MD/MDS/MPharma) in the application form and will be required to provide documents along with the application. | R31 | Applicant must indicate years of experience post-qualifying degree in the application form and provide documents | `x_indicate_years_of_experience_post_qualifying_degree` (existing custom attribute) | inclusion |
| S34 | The candidates are required to clearly indicate any non-research career break and submit evidence along with the application form. | R32 | Applicant must indicate any non-research career break and submit evidence | `x_indicate_non_research_career_break_and_submit_evidence` (existing custom attribute) | inclusion |

## 73. Chief Minister Divyangjan Empowerment Scheme (Sambal) (scheme_id 98)

Source method: `db_ok` · Logic: `{"op": "any", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The age limit will be 18-60 years for self-employment loans and more than 5 years for artificial limbs and equipment. | R1 | Applicant age must be between 18 and 60 years for self-employment loans | `age` → profile field `age` | inclusion |
| S1 | The age limit will be 18-60 years for self-employment loans and more than 5 years for artificial limbs and equipment. | R2 | Applicant age must be more than 5 years for artificial limbs and equipment | `x_age_more_than_5_years_for_artificial_limbs_and_equipment` (existing custom attribute) | inclusion |
| S2 | In very special cases, a grant will be payable in all cases covered by multiple disabilities and judgments and there will be no restriction on the limit of income, age etc. | R3 | In very special cases covered by multiple disabilities and judgments, there is no restriction on income, age etc. | verbatim question (`__condition__`) | inclusion |
| S3 | The age limit of the student for the special school will be 6-18 years. | R4 | Student age must be between 6 and 18 years for the special school | `x_student_age_between_6_and_18_years_for_special_school` (existing custom attribute) | inclusion |
| S4 | For shelter home (Ashiyana / Saket), the minimum age limit of the beneficiary (male/female) will be 18 years. | R5 | Beneficiary age must be at least 18 years for shelter home (Ashiyana / Saket) | `x_beneficiary_age_at_least_18_years_for_shelter_home` (existing custom attribute) | inclusion |

## 74. Uttam Pashu Puraskar Yojana (scheme_id 99)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The beneficiary should be a permanent resident of Himachal Pradesh. | R1 | Applicant must be a permanent resident (domicile) of Himachal Pradesh | `state` → profile field `state` | inclusion |
| S1 | The beneficiary should be a permanent resident of Himachal Pradesh. | R2 | Applicant must be a permanent resident (domicile) of Himachal Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The beneficiary/livestock owner of Cattle/Buffaloes giving 15 liters or more milk per day is eligible to apply under the scheme. | R3 | Applicant must own cattle/buffaloes yielding 15 liters or more milk per day | `x_owns_cattle_or_buffalo_yielding_15_liters_or_more_milk_per_day` (existing custom attribute) | inclusion |

## 75. Community Canning & Training On Fruit Preservation (scheme_id 100)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The office of the Deputy Director of Agriculture (Fruit Preservation) Assam runs under the scheme of Community Canning and Training in fruit preservation with a view to disseminate to the people specially the women section about the | R2 | Applicant must reside in Assam | `state` → profile field `state` | inclusion |
| S2 | To impart training on home scale preservation of fruits and vegetables for 1 days, 3 days and 6 days to the ladies, housewives through various organization like Mahila samity, SHG, College girls etc. specially in rural areas (Dairly processing comes under 1 day training). - To train personals to start small scale cottage industries in fruits and vegetables for self employment. | R1 | Applicant must be female | `gender` → profile field `gender` | inclusion |
| S2 | To impart training on home scale preservation of fruits and vegetables for 1 days, 3 days and 6 days to the ladies, housewives through various organization like Mahila samity, SHG, College girls etc. specially in rural areas (Dairly processing comes under 1 day training). - To train personals to start small scale cottage industries in fruits and vegetables for self employment. | R3 | Applicant must live in a rural area | `is_rural` (existing registry attribute) | inclusion |
| S2 | To impart training on home scale preservation of fruits and vegetables for 1 days, 3 days and 6 days to the ladies, housewives through various organization like Mahila samity, SHG, College girls etc. specially in rural areas (Dairly processing comes under 1 day training). - To train personals to start small scale cottage industries in fruits and vegetables for self employment. | R4 | Applicant must be a lady, housewife, or college girl | `occupation` → profile field `occupation` | inclusion |

## 76. Madilu Kit (scheme_id 101)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R_COMMERCIAL"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Individuals residing in rural areas are eligible to participate. | R1 | Applicant must reside in a rural area | `is_rural` (existing registry attribute) | inclusion |
| S2 | Participants should have a willingness to learn and engage in skill development activities. | R3 | Applicant must be willing to learn and engage in skill development | `x_willing_to_learn_skills` (existing custom attribute) | inclusion |
| S3 | Participants should demonstrate an interest in entrepreneurship and improving their livelihoods | R4 | Applicant must be interested in entrepreneurship and improving livelihoods | `x_interested_in_entrepreneurship` (existing custom attribute) | inclusion |
| S4 | Urban areas are not eligible for participation in the Madilu Programme. | R2 | Applicant must not reside in an urban area | `is_urban` (existing registry attribute) | exclusion (negated/NOT) |
| S5 | Large-scale commercial enterprises are excluded from the scope of the program. | R_COMMERCIAL | Large-scale commercial enterprises are excluded from the programme | `x_is_large_scale_commercial_enterprise` (existing custom attribute) | exclusion (negated/NOT) |

## 77. Pratibha Kiran Scholarship (scheme_id 102)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant of the scheme should be a permanent resident of Madhya Pradesh. | R1 | Applicant must be a permanent resident of Madhya Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant can be a resident of the urban area of MP state. | R2 | Applicant must reside in an urban area of Madhya Pradesh | `is_urban` (existing registry attribute) | inclusion |
| S3 | The candidate of the scheme should have passed class 12th with 60% or more then. | R3 | Applicant must have passed class 12th with 60% or more marks | `education_level` → profile field `education` | inclusion |
| S4 | The candidate who wants to apply for the scheme should belong below the poverty line. | R4 | Applicant must belong to a below poverty line family | `is_bpl` → profile field `is_bpl` | inclusion |
| S5 | Financial assistance under the scheme will only be provided to BPL girl students. | R5 | Applicant must be a girl student | `gender` → profile field `gender` | inclusion |

## 78. Residential School For Blinds (scheme_id 103)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | This is a 100% State Sponsored Scheme, and only the permanent residents of the state of Jammu & Kashmir can apply for this scheme. | R1 | Applicant must be a permanent resident (domicile) of Jammu & Kashmir | `state` → profile field `state` | inclusion |
| S1 | This is a 100% State Sponsored Scheme, and only the permanent residents of the state of Jammu & Kashmir can apply for this scheme. | R2 | Applicant must hold domicile of Jammu & Kashmir | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a citizen of India. | R3 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S3 | The applicant should be a domicile / permanent resident of the state of Jammu & Kashmir. | R4 | Applicant must be a permanent resident (domicile) of Jammu & Kashmir | `state` → profile field `state` | inclusion |
| S3 | The applicant should be a domicile / permanent resident of the state of Jammu & Kashmir. | R5 | Applicant must hold domicile of Jammu & Kashmir | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S4 | The applicant should be a Person with Disability (PwD) (total/partial absence of sight). | R6 | Applicant must have total or partial absence of sight | `x_has_total_or_partial_absence_of_sight` (existing custom attribute) | inclusion |
| S5 | The age of the applicant should be between 6 to 21 years. | R7 | Applicant age must be between 6 and 21 years | `age` → profile field `age` | inclusion |
| S6 | The inmates are retained in the institution till graduation or till attaining 25 years of age, whichever is earlier. | R8 | Applicant must be retained till graduation or till attaining 25 years of age, whichever is earlier | `x_retained_till_graduation_or_25_years_whichever_is_earlier` (existing custom attribute) | inclusion |

## 79. Chief Minister’s Free Cancer Chemotherapy Scheme (scheme_id 104)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Regular State Government Employees and their dependents are eligible for the scheme. | R1 | Applicant must be a regular State Government employee or a dependent of one | `x_is_regular_state_government_employee_or_dependent` (existing custom attribute) | inclusion |

## 80. Saraswati Cycle Yojana (scheme_id 105)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Objective - Providing transportation facilities to the girl students of class 9th studying in government schools and aided non-government schools - Encouraging girl child education. | R6 | Applicant must be a girl student studying in class 9th in a government school or aided non-government school | `x_studying_in_class_9_government_or_aided_school` (existing custom attribute) | inclusion |
| S1 | Objective - Providing transportation facilities to the girl students of class 9th studying in government schools and aided non-government schools - Encouraging girl child education. | R7 | Applicant must be female | `gender` → profile field `gender` | inclusion |
| S2 | The following categories of citizens are eligible for the Chhattisgarh Saraswati Cycle Scheme: – 1. Should be a native of Chhattisgarh state only. | R1 | Applicant must be a native (domicile) of Chhattisgarh state | `state` → profile field `state` | inclusion |
| S2 | The following categories of citizens are eligible for the Chhattisgarh Saraswati Cycle Scheme: – 1. Should be a native of Chhattisgarh state only. | R2 | Applicant must be a permanent resident (domicile) of Chhattisgarh state | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The following categories of citizens are eligible for the Chhattisgarh Saraswati Cycle Scheme: – 1. | R3 | Applicant must be below Poverty Line (BPL) | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | The following categories of citizens are eligible for the Chhattisgarh Saraswati Cycle Scheme: – 1. | R4 | Applicant must belong to SC or ST social category | `social_category` → profile field `caste` | inclusion |
| S3 | The following categories of citizens are eligible for the Chhattisgarh Saraswati Cycle Scheme: – 1. | R5 | Applicant must be studying in class 9th | `x_studying_in_class_9` (existing custom attribute) | inclusion |

## 81. Medical Assistance (APB&OCWWB) (scheme_id 106)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The state government has proposed and implemented this scheme through the APB&OCWWB for providing medical assistance to registered workers who are hospitalized for five or more than five days due to accident or disease. | R5 | Applicant must be hospitalized for five or more days due to accident or disease | `x_hospitalized_five_or_more_days` (existing custom attribute) | inclusion |
| S2 | The applicant should be a permanent resident of Arunachal Pradesh. | R1 | Applicant must be a permanent resident of Arunachal Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The applicant must be employed in the Building and Other Construction works. | R2 | Applicant must be employed in Building and Other Construction works | `is_construction_worker` (existing registry attribute) | inclusion |
| S4 | The applicant should be registered with Labour Welfare Board (APB&OCWWB). | R3 | Applicant must be registered with APB&OCWWB | `x_registered_with_ap_bocw_board` (existing custom attribute) | inclusion |
| S5 | The applicant’s membership must be active at the time of application. | R4 | Applicant's membership must be active at time of application | `x_bocw_membership_active` (existing custom attribute) | inclusion |

## 82. Interest Subvention Scheme For Housing Loan For Regular State Government Employee Under APUN GHAR (scheme_id 107)

Source method: `jsonl_nvidia` · Logic: `{"op": "all", "items": ["R2", "R4", "R5", "R6", "R7", "R11", "GEO_SCHEME"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Apun Ghar is a new home loan scheme for Assam Government employees as per announcement made in the Budget Speech,2016-2017 under which home loans will be provided to the state Government employees at subsidized interest rates to purchase/construct a new house/flat, purchase of an existing/old house/flat or takeover of Home Loans from other Banks only. | GEO_SCHEME | Applicant must live in Assam | `state` → profile field `state` | inclusion |
| S2 | Permanent Employees of State Government of Assam with at least 5 years residual service will be eligible for the scheme once in his/her service tenure. | R2 | Applicant must have at least 5 years residual service | `x_years_residual_service` (existing custom attribute) | inclusion |
| S2 | Permanent Employees of State Government of Assam with at least 5 years residual service will be eligible for the scheme once in his/her service tenure. | R1 | Applicant must be a permanent employee of the State Government of Assam | verbatim question (`__condition__`) | duplicate_information |
| S2 | Permanent Employees of State Government of Assam with at least 5 years residual service will be eligible for the scheme once in his/her service tenure. | R3 | Applicant must not have already availed the scheme once in service tenure | verbatim question (`__condition__`) | duplicate_information |
| S3 | Minimum 21 years and at least 5 years residual service to be eligible for the loan and maximum of 70 years for employees with pensionable service and maximum of 60 year for non-Pensionable service 1. | R4 | Applicant must be at least 21 years old | verbatim question (`__condition__`) | inclusion |
| S3 | Minimum 21 years and at least 5 years residual service to be eligible for the loan and maximum of 70 years for employees with pensionable service and maximum of 60 year for non-Pensionable service 1. | R5 | Applicant with pensionable service must be at most 70 years old | verbatim question (`__condition__`) | inclusion |
| S3 | Minimum 21 years and at least 5 years residual service to be eligible for the loan and maximum of 70 years for employees with pensionable service and maximum of 60 year for non-Pensionable service 1. | R6 | Applicant with non-pensionable service must be at most 60 years old | verbatim question (`__condition__`) | inclusion |
| S4 | The benefits of interest subvention will be available to the eligible employees who apply for housing loan within 2 (two) years from the date of issuance of the Government Office Memorandum/Notification | R7 | Applicant must apply for housing loan within 2 years from the date of issuance of the Government Office Memorandum/Notification | verbatim question (`__condition__`) | inclusion |
| S5 | Employees not having salary account with SBI or having salary account for less than 1 Year should submit a ‘No Dues’ certificate from his existing/previous Banker. | R8 | Applicant without an SBI salary account or with one less than 1 year old must submit a No Dues certificate from existing/previous banker | verbatim question (`__condition__`) | procedural_requirement |
| S6 | Close relatives can avail the Loan jointly if all are government employees of Assam. | R9 | All close relatives availing the loan jointly must be government employees of Assam | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S7 | Those who already benefited under Apun Ghar scheme are not eligible. | R11 | Applicant must not have already benefited under Apun Ghar scheme | verbatim question (`__condition__`) | exclusion (negated/NOT) |
| S8 | Purchase of an ancestral plot of land from any close relative like Parents/Spouse/Siblings/Children is not covered by the scheme under any circumstances. | R10 | Applicant must not purchase an ancestral plot of land from a close relative | verbatim question (`__condition__`) | benefit_restriction |

## 83. Exposure Visits To The Assam Legislative Assembly (scheme_id 108)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R5", "R6", "R7", "R8", "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The educational institutions may be identified, to the extent necessary, with input by the respective DCs/Inspectors of Schools, and the students will be selected by the respective Headmasters/Principals. | R7 | Institution identification and student selection are done with input from DCs/Inspectors of Schools and by Headmasters/Principals | verbatim question (`__condition__`) | inclusion |
| S2 | The students may preferably be from related subjects such as Political Science, Economics, etc. within the Arts/Humanities streams in colleges/higher secondary schools and social sciences in secondary schools. | U1 | The students may preferably be from related subjects such as Political Science, Economics, etc. within the Arts/Humanities streams in colleges/higher secondary schools and social sciences in secondary | verbatim question (`__condition__`) | inclusion |
| S3 | The groups of students would have both girls and boys (if the selected institution is co-educational). | R4 | Group includes both girls and boys if institution is co-educational | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S4 | Each group will be accompanied and guided by one male and one female teacher to be deputed by the respective Headmasters/Principals. | R8 | Group is accompanied and guided by one male and one female teacher deputed by Headmasters/Principals | verbatim question (`__condition__`) | inclusion |
| S5 | Educational Institutions: High/Higher Secondary Schools and colleges within Assam are considered for participation. | R1 | Institution must be a High/Higher Secondary School or college within Assam | `x_institution_is_high_higher_secondary_school_or_college_in_assam` (existing custom attribute) | inclusion |
| S6 | Subjects/Streams: Students from related subjects such as Political Science, Economics, etc., within the Arts/Humanities streams in colleges/higher secondary schools, and social sciences in secondary schools are preferred. | R2 | Student is from a preferred subject or stream | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S7 | Selection: Students showing good academic performance and enthusiastic participation in extracurricular activities like debating competitions, student activities, mock parliament, etc., may be selected. | R3 | Student shows good academic performance and enthusiastic participation in extracurricular activities | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S8 | Batch Size: The total number of students in one batch should not exceed 50. | R5 | Batch size must not exceed 50 students | `x_batch_size_not_exceeding_50_students` (existing custom attribute) | inclusion |
| S9 | Voluntary Participation: Student participation in the visit is voluntary, and only willing students should be selected. | R6 | Student is willing to participate voluntarily | verbatim question (`__condition__`) | inclusion |

## 84. Cash Award (APB&OCWWB) (scheme_id 109)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The worker should be a permanent resident of Arunachal Pradesh. | R1 | Applicant must be a permanent resident of Arunachal Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The worker must be employed in the Building and Other Construction works. | R2 | Applicant must be employed in Building and Other Construction works | `is_construction_worker` (existing registry attribute) | inclusion |
| S3 | The worker should be registered with Labour Welfare Board (APB&OCWWB). | R3 | Applicant must be registered with APB&OCWWB | `x_registered_with_ap_bocw_board` (existing custom attribute) | inclusion |
| S4 | The worker’s membership must be active. | R4 | Applicant's APB&OCWWB membership must be active | `x_bocw_membership_active` (existing custom attribute) | inclusion |
| S5 | Children for whom the award is applied must have passed the class X and XII Board or equivalent examinations. | R5 | Child must have passed Class X and XII Board or equivalent examinations | `x_child_passed_class_x_and_xii_board` (existing custom attribute) | inclusion |
| S6 | Children (one son and one daughter) of the registered worker with a membership, who secure the highest marks in their District in Metric examination. | R6 | Child must secure highest marks in District in Metric examination | `x_child_secured_highest_marks_in_district_metric` (existing custom attribute) | inclusion |

## 85. Transgender Pension Scheme (scheme_id 110)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The Transgender Pension Scheme is a welfare initiative launched by the Government of Himachal Pradesh for the upliftment and support of transgender persons. | R5 | Applicant must be a transgender person | `gender` → profile field `gender` | inclusion |
| S2 | The applicant must be a resident of Himachal Pradesh. | R1 | Applicant must be a resident of Himachal Pradesh | `state` → profile field `state` | inclusion |
| S3 | The applicant must be above 18 years of age. | R2 | Applicant must be above 18 years of age | `age` → profile field `age` | inclusion |
| S4 | The applicant must belong to the BPL category. | R3 | Applicant must belong to the BPL category | `is_bpl` → profile field `is_bpl` | inclusion |
| S5 | The applicant must have a transgender identity certificate issued by the District Magistrate or Sub-Divisional Magistrate. | R4 | Applicant must have a transgender identity certificate issued by the District Magistrate or Sub-Divisional Magistrate | `x_has_transgender_certificate_issued_by_dm_or_sdm` (existing custom attribute) | inclusion |

## 86. Pathani Samanta Mathematics Talent (Class - 11 To 12) (scheme_id 111)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11", "GEO_SCHEME"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The Government of Odisha in School & Mass Education Department is awarding the “Pathani Samanta Mathematics Talent Scholarship (PSMTS)” out of the State budget to provide financial assistance to the meritorious Higher Secondary School Students of Odisha having proficiency in Mathematics studying in Odia medium Government/Aided/Recognized Institutions. | GEO_SCHEME | Applicant must live in Odisha | `state` → profile field `state` | inclusion |
| S2 | The scholarship is awarded to students pursuing their studies in Class XI and XII in Higher Secondary Schools affiliated with the Council of Higher Secondary Education, Odisha. | U1 | The scholarship is awarded to students pursuing their studies in Class XI and XII in Higher Secondary Schools affiliated with the Council of Higher Secondary Education, Odisha. | verbatim question (`__condition__`) | duplicate_information |
| S3 | Online authentication/invalidation of student records by the Principal/Head of concerned Higher Secondary Schools/Institutions. | V2 | Online authentication/invalidation of student records by the Principal/Head of concerned Higher Secondary Schools/Institutions. | verbatim question (`__condition__`) | inclusion |
| S4 | Final Merit/Selection list of 1000 students will be drawn in terms of aggregate marks plus the marks secured in Mathematics in HSC Exam provided by BSE (O). | V3 | Final Merit/Selection list of 1000 students will be drawn in terms of aggregate marks plus the marks secured in Mathematics in HSC Exam provided by BSE (O). | verbatim question (`__condition__`) | inclusion |
| S5 | In case of a tie, the candidate's position shall be determined by the mark secured in S.C.P. | V4 | In case of a tie, the candidate's position shall be determined by the mark secured in S.C.P. | verbatim question (`__condition__`) | inclusion |
| S6 | The scholarship would be sanctioned subject to fulfillment of the prescribed eligibility criteria by the students and validation/authentication by the Principals of the concerned Higher Secondary Schools/ Institutions in online mode only. | V5 | The scholarship would be sanctioned subject to fulfillment of the prescribed eligibility criteria by the students and validation/authentication by the Principals of the concerned Higher Secondary Scho | verbatim question (`__condition__`) | inclusion |
| S7 | Scholarship awarded to any student under the “Pathani Samanta Mathematics Talent Scholarship” is renewable if the awardee qualifies for promotion to a higher class (Class XII), which will be authenticated online by the concerned Higher Secondary School/Institution. | V6 | Scholarship awarded to any student under the “Pathani Samanta Mathematics Talent Scholarship” is renewable if the awardee qualifies for promotion to a higher class (Class XII), which will be authentic | verbatim question (`__condition__`) | inclusion |
| S8 | For scholarship renewal, the names of selected students in the previous selection year will be listed in the Principal's login ID. | V7 | For scholarship renewal, the names of selected students in the previous selection year will be listed in the Principal's login ID. | verbatim question (`__condition__`) | inclusion |
| S9 | Only students continuing in the concerned academic year have to be authenticated online by the Principal. | V8 | Only students continuing in the concerned academic year have to be authenticated online by the Principal. | verbatim question (`__condition__`) | inclusion |
| S10 | If any student is found to have dropped out/not been promoted, then the Higher Secondary School shall not validate their record. | V9 | If any student is found to have dropped out/not been promoted, then the Higher Secondary School shall not validate their record. | verbatim question (`__condition__`) | inclusion |
| S11 | The student pursuing his/her studies in Class XI and XII in Higher Secondary Schools affiliated to Council of Higher Secondary Education, Odisha. | R1 | Applicant must be studying in Class XI or XII in a Higher Secondary School affiliated to the Council of Higher Secondary Education, Odisha | `x_studying_in_class_xi_or_xii_in_odisha_higher_secondary_school` (existing custom attribute) | inclusion |
| S12 | The students have proficiency in Mathematics. | R2 | Applicant must have proficiency in Mathematics | verbatim question (`__condition__`) | inclusion |
| S13 | The candidate must belong to the General, SC, ST, OBC/SEBC & EBC categories. | R3 | Applicant must belong to General, SC, ST, OBC/SEBC or EBC category | verbatim question (`__condition__`) | inclusion |
| S14 | The scheme is applicable to students reading in Odia Medium Higher Secondary Schools affiliated to CHSE(O). | R4 | Applicant must be reading in Odia Medium in a Higher Secondary School affiliated to CHSE(O) | `x_studying_in_odia_medium_in_chse_affiliated_school` (existing custom attribute) | inclusion |
| S15 | There shall be no income criteria for the award of this scholarship. | V1 | There shall be no income criteria for the award of this scholarship. | verbatim question (`__condition__`) | inclusion |
| S16 | Click the Registration link at the portal, only eligible students (Top-2064 HSC passed-out students) can apply for the scholarship. | V10 | only eligible students (Top-2064 HSC passed-out students) can apply for the scholarship. | verbatim question (`__condition__`) | inclusion |
| S17 | The Awardees need to open a joint Bank Account in the name of the student and one of her/his parents. | V11 | The Awardees need to open a joint Bank Account in the name of the student and one of her/his parents. | verbatim question (`__condition__`) | inclusion |

## 87. Direct Lending Scheme (scheme_id 112)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | In order to be eligible, the applicant should be from the Scheduled Caste category, and the age should be between 18 to 55 years. | R3 | Applicant age must be between 18 and 55 years | `age` → profile field `age` | inclusion |
| S2 | In order to be eligible, the applicant should be from the Scheduled Caste category, and the age should be between 18 to 55 years. | U1 | 1. The applicant should be a domicile / permanent resident of the state of Punjab. | verbatim question (`__condition__`) | duplicate_information |
| S2 | In order to be eligible, the applicant should be from the Scheduled Caste category, and the age should be between 18 to 55 years. | U2 | 1. The age of the applicant should be between 18 to 55 years. | verbatim question (`__condition__`) | duplicate_information |
| S3 | This is a 100% State Sponsored Scheme, and only the permanent residents of the state of Punjab can apply for this scheme. | R4 | Applicant must be a permanent resident (domicile) of Punjab | `state` → profile field `state` | inclusion |
| S3 | This is a 100% State Sponsored Scheme, and only the permanent residents of the state of Punjab can apply for this scheme. | R5 | Applicant must hold domicile of Punjab | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S4 | The applicant should be a citizen of India. | R6 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S5 | The applicant should be from Below Poverty Line (BPL). | R7 | Applicant must be Below Poverty Line (BPL) | `is_bpl` → profile field `is_bpl` | inclusion |
| S6 | The applicant should be from the Scheduled Caste category OR the applicant should be a Person with Disability (PwD) | R2 | Applicant must belong to the Scheduled Caste category or be a person with disability | verbatim question (`__condition__`) | inclusion |
| S7 | (At the time of considering the loan case of the applicant) The annual family income of the applicant (from all sources) should be less than or equal to ₹ 1,00,000/- (In case the applicant is unemployed, and intends to start his/her own business, his/her family income may not be taken into consideration). | R8 | Annual family income must be at most ₹ 1,00,000 per year | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S7 | (At the time of considering the loan case of the applicant) The annual family income of the applicant (from all sources) should be less than or equal to ₹ 1,00,000/- (In case the applicant is unemployed, and intends to start his/her own business, his/her family income may not be taken into consideration). | R9 | Family income condition does not apply if applicant is unemployed and intends to start own business | verbatim question (`__condition__`) | duplicate_information |
| S8 | The applicant should not already be availing the benefits of the scheme. | R10 | Applicant must not already be availing benefits of the scheme | `x_already_availing_benefits_of_scheme` (existing custom attribute) | exclusion (negated/NOT) |

## 88. State Post-metric Scholarship For Disabled (scheme_id 113)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R1 | Applicant must be an Indian citizen and a permanent resident of Maharashtra | `is_citizen` (existing registry attribute) | inclusion |
| S1 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R2 | Applicant must be a permanent resident of Maharashtra | `state` → profile field `state` | inclusion |
| S1 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R3 | Applicant must be a permanent resident of Maharashtra | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a citizen of India. | R4 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S3 | The applicant should be a domicile / permanent resident of the state of Maharashtra. | R5 | Applicant must be a domicile or permanent resident of Maharashtra | `state` → profile field `state` | inclusion |
| S3 | The applicant should be a domicile / permanent resident of the state of Maharashtra. | R6 | Applicant must be a domicile or permanent resident of Maharashtra | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S4 | The applicant should be a student admitted/enrolled in a school recognized by the Govt. of Maharashtra. | R7 | Applicant must be admitted or enrolled in a school recognized by the Government of Maharashtra | `x_enrolled_in_state_selected_school` (existing custom attribute) | inclusion |
| S5 | The applicant should be a Person with Disability (Visually Handicapped, Low Vision, Hearing Impaired, Orthopedically Handicapped, etc). | R8 | Applicant must be a person with disability | `is_disabled` → profile field `is_disabled` | inclusion |
| S6 | The percentage of the disability should be 40% or above. | R9 | Certified disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S7 | The applicant should have passed class 10th. | R10 | Applicant must have passed class 10th | `education_level` → profile field `education` | inclusion |
| S8 | The applicant should not have failed in the last qualifying examination. | R11 | Applicant must not have failed in the last qualifying examination | `x_has_failed_in_last_qualifying_examination` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | The applicant should be pursuing a post-metric qualification, i.e. Higher Secondary School (Class 11th, Class 12th), or a Technical/Professional Degree in Medical, Engineering, etc. | R12 | Applicant must be pursuing a post-metric qualification | `x_pursuing_post_metric_qualification` (existing custom attribute) | inclusion |

## 89. Industrial Skill Development Allowance To The New Employees Employed In Industries In H.p (scheme_id 114)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | 1. Employment Exchange Registration: Eligible individuals should be registered with the Employment Exchanges in Himachal Pradesh. | U1 | 1. Employment Exchange Registration: Eligible individuals should be registered with the Employment Exchanges in Himachal Pradesh. | verbatim question (`__condition__`) | inclusion |
| S2 | Age: The scheme is open to individuals between the ages of 18 and below 36 years. | R1 | Age must be at least 18 years and below 36 years | `age` → profile field `age` | inclusion |
| S3 | Residence: The scheme is specifically designed for residents of Himachal Pradesh. | R4 | Must be a resident of Himachal Pradesh | `state` → profile field `state` | inclusion |
| S4 | Applicants must be permanent residents of the state to be eligible for the scheme. | R5 | Must be a permanent resident (domicile) of Himachal Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S5 | Therefore, applicants should be currently unemployed and seeking employment to be eligible for participation. | R7 | Must be currently unemployed and seeking employment | `employment_status` → profile field `employment_status` | inclusion |
| S6 | Individuals above the age of 36: The scheme sets the age limit for beneficiaries from 18 to below 36 years. | R2 | Age must be at least 18 years and below 36 years | `age` → profile field `age` | inclusion |
| S7 | Those who possess higher educational qualifications, such as a bachelor's degree or above, are excluded from the scheme. | R3 | Must not possess a bachelor's degree or above | `x_has_bachelors_degree_or_above` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | Individuals not registered with Employment Exchanges: To be eligible for the scheme, individuals must be registered with the Employment Exchanges in Himachal Pradesh. | R6 | Must be registered with the Employment Exchanges in Himachal Pradesh | `x_registered_with_employment_exchanges_in_himachal_pradesh` (existing custom attribute) | inclusion |
| S9 | Therefore, individuals who are already engaged in regular employment or self-employment are generally excluded from availing the benefits of the scheme. | R8 | Must not be engaged in regular employment or self-employment | `x_engaged_in_regular_employment_or_self_employment` (existing custom attribute) | exclusion (negated/NOT) |

## 90. Merit Awards (scheme_id 115)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | In this scheme, awards are given to the students with disability who rank 1st, 2nd, and 3rd among disabled students in the Secondary School Certificate (S.S.C.) and Higher Secondary Certificate (H.S.C.) in their respective divisional boards of education. | R2 | Must be a student with disability ranked 1st, 2nd, or 3rd among disabled students in SSC or HSC in their divisional board | `x_ranked_among_top_three_disabled_students` (existing custom attribute) | inclusion |
| S3 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R3 | Must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S3 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R4 | Must be a permanent resident (domicile) of Maharashtra | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R5 | State of residence must be Maharashtra | `state` → profile field `state` | inclusion |
| S4 | The applicant should be a Person with Disability (Visually Handicapped, Low Vision, Hearing Impaired, Orthopedically Handicapped, etc). | R6 | Must be a person with disability | `is_disabled` → profile field `is_disabled` | inclusion |
| S5 | The applicant should have ranked 1st, 2nd, and 3rd among disabled students in the Secondary School Certificate (S.S.C.) and Higher Secondary Certificate (H.S.C.) in their respective divisional boards of education. | R7 | Must have ranked 1st, 2nd, or 3rd among disabled students in SSC or HSC in their divisional board | `x_ranked_among_top_three_disabled_students` (existing custom attribute) | inclusion |

## 91. LIDCOM Gattai Stall Scheme (scheme_id 116)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme provides a 100% subsidy for the erection of a Tin Stall of Size 4’ x 5’ x 6.5’ costing ₹16,367/- per stall and ₹500/- incidental charges. | U1 | 1. The applicant should be a permanent resident of Maharashtra State. | verbatim question (`__condition__`) | benefit_description |
| S2 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R2 | Applicant must be a permanent resident (domicile) of Maharashtra | `state` → profile field `state` | inclusion |
| S2 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R3 | Applicant must hold domicile of Maharashtra | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The applicant should be a citizen of India. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S4 | The applicant should be a Roadside Cobbler identified by the Gram Panchayat. | R4 | Applicant must be a Roadside Cobbler identified by the Gram Panchayat | `x_is_roadside_cobbler_identified_by_gram_panchayat` (existing custom attribute) | inclusion |
| S5 | The applicant should be in the 18 to 50 years age group. | R5 | Applicant age must be between 18 and 50 years | `age` → profile field `age` | inclusion |
| S6 | The applicant should be from Charmakar Community only (Dhor, Chambhar, Holar, Mochi, etc.). | R6 | Applicant must belong to Charmakar Community (Dhor, Chambhar, Holar, Mochi, etc.) | `x_is_charmakar_community` (existing custom attribute) | inclusion |
| S7 | The annual income of the family of the applicant should be less than or equal to ₹1,00,000/-. | R7 | Annual family income must be at most ₹1,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S8 | The applicant should have knowledge of the business for which he has applied for the loan. | R8 | Applicant must have knowledge of the business applied for | verbatim question (`__condition__`) | inclusion |

## 92. Opening And Running Junior Colleges For VJNT Students Run By Voluntary Agencies (scheme_id 117)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Students should be residents of Maharashtra. | R1 | Student must be a resident of Maharashtra | `state` → profile field `state` | inclusion |
| S2 | Students should belong to VJNT Category. | R2 | Student must belong to VJNT category | `social_category` → profile field `caste` | inclusion |
| S3 | Voluntary Agency should have running Secondary Ashram School. | R3 | Voluntary agency must run a secondary ashram school | `x_runs_secondary_ashram_school` (existing custom attribute) | inclusion |
| S4 | The result of Secondary School should not below than 60%. | R4 | Secondary school result must be at least 60% | `x_school_result_percentage` (existing custom attribute) | inclusion |
| S5 | Voluntary Agencies should be economically sound to run Junior Colleges. | R5 | Voluntary agency must be economically sound | `x_is_economically_sound` (existing custom attribute) | inclusion |
| S6 | Building, Water supply, Electricity etc. facilities should be available. | R6 | Building, water supply and electricity must be available | `x_has_building_water_electricity` (existing custom attribute) | inclusion |
| S7 | Most of Population should be VJNT nearby School place. | R7 | Most nearby population must be VJNT | `x_majority_population_vjnt` (existing custom attribute) | inclusion |
| S8 | There should not be more Junior Colleges around the Ashram School. | R8 | No more junior colleges around the ashram school | `x_no_excess_junior_colleges_nearby` (existing custom attribute) | inclusion |
| S9 | There should not be any dispute / Court matter against the Voluntary Agency. | R9 | No dispute or court matter against voluntary agency | `x_has_dispute_or_court_matter` (existing custom attribute) | exclusion (negated/NOT) |

## 93. Unemployment Allowance Scheme (scheme_id 118)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme aims to provide: 1. | U1 | 1. She/he should not be self-employed. | verbatim question (`__condition__`) | exclusion (negated/NOT) |
| S2 | She/he should be unemployed (should not be employed in Govt. sector nor in PSU or in private sector nor self employed) and should be a Bonafide Himachali. | R1 | Applicant must not be employed in government sector, PSU, private sector, or self-employed | `x_is_employed_in_govt_psu_private_or_self_employed` (existing custom attribute) | exclusion (negated/NOT) |
| S2 | She/he should be unemployed (should not be employed in Govt. sector nor in PSU or in private sector nor self employed) and should be a Bonafide Himachali. | R2 | Applicant must be a Bonafide Himachali (domicile of Himachal Pradesh) | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | should have passed minimum 10+2 from any Board/University/Institution recognized by H.P. Govt. | R3 | Applicant must have passed minimum 10+2 (higher secondary) from a board/university/institution recognized by H.P. Government | `education_level` → profile field `education` | inclusion |
| S4 | She/he should be registered with any Employment Exchange in Himachal Pradesh as on the date of application since 1 year. | R4 | Applicant must be registered with an Employment Exchange in Himachal Pradesh for at least 1 year as on the date of application | `x_registered_with_employment_exchange_in_himachal_pradesh_for_at_least_1_year` (existing custom attribute) | inclusion |
| S5 | Her/his annual family income for the Financial Year immediately preceding date of application, from all sources including that of spouse should be less than ₹2 Lakh. | R5 | Annual family income for the financial year immediately preceding the date of application must be less than ₹2,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S6 | She/he should be above 20 years and below 35 years of age, as on the date of application. | R6 | Applicant age must be above 20 years and below 35 years as on the date of application | verbatim question (`__condition__`) | inclusion |
| S7 | She/he should not be a dismissed Govt. employee. | R7 | Applicant must not be a dismissed government employee | `x_is_dismissed_state_central_government_psu_local_body_or_quasi_government_employee` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | She/he should not be convicted of any offence resulting in imprisonment for a period of 48 hours or more. | R8 | Applicant must not have been convicted of any offence resulting in imprisonment for 48 hours or more | `x_convicted_of_offence_imprisonment_48_hours_or_more` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | She/he should not be a regular student pursuing any course. | R9 | Applicant must not be a regular student pursuing any course | `x_is_regular_student_pursuing_any_course` (existing custom attribute) | exclusion (negated/NOT) |
| S10 | She/he should not be availing Skill Development Allowance. | R10 | Applicant must not be availing Skill Development Allowance | `x_availing_skill_development_allowance` (existing custom attribute) | exclusion (negated/NOT) |
| S11 | State/Central Government employees and also those of the Public Sector Undertakings, Local Bodies and Quasi-Government Institutions who have been dismissed from service and persons who have been imprisoned for 48 hours or more. | R11 | Applicant must not be a dismissed State/Central Government, PSU, Local Body, or Quasi-Government employee or a person imprisoned for 48 hours or more | verbatim question (`__condition__`) | exclusion |
| S11 | State/Central Government employees and also those of the Public Sector Undertakings, Local Bodies and Quasi-Government Institutions who have been dismissed from service and persons who have been imprisoned for 48 hours or more. | R12 | Applicant must not be a person imprisoned for 48 hours or more | verbatim question (`__condition__`) | exclusion |
| S12 | A person who had any income of his own or whose family income from all sources was ₹2 lakh (Rs. Two Lakh) or more during the year immediately preceding the date of application and also the period for which Unemployment Allowance is claimed | R13 | Applicant must not have had any own income during the year immediately preceding the date of application and also the period for which Unemployment Allowance is claimed | `x_had_any_own_income_preceding_year` (existing custom attribute) | exclusion (negated/NOT) |
| S12 | A person who had any income of his own or whose family income from all sources was ₹2 lakh (Rs. Two Lakh) or more during the year immediately preceding the date of application and also the period for which Unemployment Allowance is claimed | R14 | Applicant must not have had any own income during the period for which Unemployment Allowance is claimed | `x_had_any_own_income_during_allowance_period` (existing custom attribute) | exclusion (negated/NOT) |
| S12 | A person who had any income of his own or whose family income from all sources was ₹2 lakh (Rs. Two Lakh) or more during the year immediately preceding the date of application and also the period for which Unemployment Allowance is claimed | R15 | Applicant must not have family income of ₹2 lakh or more during the year immediately preceding the date of application | `annual_family_income` → profile field `annual_family_income` | exclusion |
| S13 | A person who is not a Bonafide Himachali. | R16 | Applicant must be a Bonafide Himachali | `is_domicile_of_state` (existing registry attribute) | exclusion |
| S14 | A person who is below 20 years and above the age of 35 years. | R17 | Applicant age must be above 20 years and below 35 years | `age` → profile field `age` | exclusion |

## 94. Mukhyamantri Yuba Yogayog Yojana-Special (scheme_id 119)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must belong to Tripura and be registered in a Tripura Ration Card. | R1 | Applicant must belong to Tripura | `state` → profile field `state` | inclusion |
| S1 | The applicant must belong to Tripura and be registered in a Tripura Ration Card. | R2 | Applicant must be registered in a Tripura Ration Card | `has_ration_card` → profile field `ration_card_available` | inclusion |
| S2 | The applicant must have pursued a final year undergraduate degree course during the academic year 2022-23. | R3 | Applicant must have pursued a final year undergraduate degree course during AY 2022-23 | `x_applies_in_first_year_of_study` (existing custom attribute) | inclusion |
| S3 | The course must have been from a Government College/Institute/University in Tripura. | R4 | Course must be from a Government College/Institute/University in Tripura | `institution_type` → profile field `institution_type` | inclusion |
| S4 | The phone must be purchased on or after July 1, 2022. | R5 | Phone must be purchased on or after July 1, 2022 | `x_phone_purchased_after_july_1_2022` (existing custom attribute) | inclusion |
| S5 | The phone must be purchased in the name of the applicant or their parents. | R6 | Phone must be purchased in the name of the applicant or their parents | `x_phone_in_applicant_or_parent_name` (existing custom attribute) | inclusion |
| S6 | The applicant must have passed the previous academic year or semester before the final year. | R7 | Applicant must have passed the previous academic year or semester before the final year | `x_passed_previous_year_before_final_year` (existing custom attribute) | inclusion |

## 95. The Scheme Of State Award For Disabled (scheme_id 120)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R2 | Applicant must be a permanent resident (domicile) of Maharashtra | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S1 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R3 | Applicant's state of residence must be Maharashtra | `state` → profile field `state` | inclusion |
| S1 | Only citizens who are permanent residents of the state of Maharashtra are eligible to apply for this scheme. | R1 | Applicant must be an Indian citizen | verbatim question (`__condition__`) | duplicate_information |
| S2 | The applicant should be an Employee or an Employer or a Placement Agency. | R4 | Applicant must be an Employee, an Employer, or a Placement Agency | `x_is_employee_employer_or_placement_agency` (existing custom attribute) | inclusion |
| S3 | The applicant should be a Person with Disability (Visually Impaired, Hearing Impaired, Orthopedically Handicapped, etc). | R5 | Applicant must be a person with disability | `is_disabled` → profile field `is_disabled` | inclusion |
| S4 | The percentage of disability should be 40% and above. | R6 | Certified disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S5 | The applicant should be a citizen of India. | R7 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S6 | The applicant should be a permanent resident of the state of Maharashtra. | R8 | Applicant must be a permanent resident (domicile) of Maharashtra | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S6 | The applicant should be a permanent resident of the state of Maharashtra. | R9 | Applicant's state of residence must be Maharashtra | `state` → profile field `state` | inclusion |

## 96. Post-Matric Scholarship To VJNT Students - Maharashtra (scheme_id 121)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15", "R18", "R21"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The parent's/Guardian's annual income should be less than or equal to ₹1.50 Lac. | R1 | Parent's/Guardian's annual income must be at most ₹1,50,000 per year | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S2 | Applicants should belong to the VJNT category. | R2 | Applicant must belong to the VJNT social category | `social_category` → profile field `caste` | inclusion |
| S3 | Applicants must be residents of Maharashtra. | R3 | Applicant must be a resident of Maharashtra | `state` → profile field `state` | inclusion |
| S4 | Applicants must be pursuing the education course approved by the government from the class Post-Matric. | R4 | Applicant must be currently enrolled in a post-matric education course | `x_currently_enrolled_in_post_matric_course` (existing custom attribute) | inclusion |
| S5 | Applicant should come through CAP round for only professional courses. | R10 | Applicant must come through CAP round for professional courses | `x_comes_through_cap_round_for_professional_course` (existing custom attribute) | inclusion |
| S6 | Only two children (i) any number of girl applicants allowed. ii) Boys applicant maximum 2 of the same parent) of the same parents will be eligible for the Scholarship. | R5 | No more than two boys from the same parents may receive the scholarship | `x_two_boys_from_same_parents_already_receive_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | 75 % attendance is mandatory for the current year. | R6 | Applicant must have at least 75 percent attendance for the current year | `x_attendance_at_least_75_percent_current_year` (existing custom attribute) | inclusion |
| S8 | The applicant will be eligible for a scholarship if he/she changes the course Non – Professional to Professional but he will not be eligible if he/she changes the course from Professional to Non – Professional. | R11 | Applicant must not change course from Professional to Non-Professional | `x_changes_course_from_professional_to_non_professional` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | If, the applicant completed B.A and B.Ed. course and later after taking admission for M.A., for M.A. course he/she will not be allowed for scholarship/freeship. | R12 | Applicant must not take M.A. after completing B.A and B.Ed | `x_takes_ma_after_ba_and_bed` (existing custom attribute) | exclusion (negated/NOT) |
| S10 | Applicant studying in particular professional/Non-Professional course and availing benefits of scholarship/freeship for that academic course and if he/she wants to change his existing Professional / Non-Professional course in between academic years he/she will not be eligible for freeship/scholarship for further course. | R13 | Applicant must not change course between academic years while availing benefits | `x_changes_course_between_academic_years_while_availing_benefits` (existing custom attribute) | exclusion (negated/NOT) |
| S11 | Renewal Policy: - Applicants have to pass the previous year's examination. | R14 | Applicant must have passed the previous year's examination | `x_passed_previous_year_examination` (existing custom attribute) | inclusion |
| S12 | In the case of VJNT, if the applicant fails for a year then the applicant is not paid any reimbursement for that particular year. | R15 | Applicant must not fail for a year to receive reimbursement for that year | `x_fails_for_a_year` (existing custom attribute) | exclusion (negated/NOT) |
| S13 | For Group A – If an applicant pursuing the Group-A course fails in the examination for the 1st time the award may be renewed. | R16 | Group A first failure may be renewed | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S14 | For second & sub sequent failure in any class, the Applicant shall bear his / her own expenses until he/she secures promotion to the next higher class. | R17 | Second and subsequent failure requires self-funding until promotion | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S15 | For Group B,C,D,E - he/she has to secure promotion to a higher class (For second & subsequent failure in any class the applicant shall bear his / her own expenses until he/she secures promotion to the next higher class.) | R18 | Group B,C,D,E applicant must secure promotion to a higher class | `x_secures_promotion_to_higher_class` (existing custom attribute) | inclusion |
| S16 | If due to any medical condition or due to any unforeseeable event the Applicant cannot appear in the annual examination, the headmaster of the college can approve or certify that if the Applicant would have appeared in the annual examination, he would have been able to pass the examination. | R19 | Headmaster may certify pass if applicant cannot appear due to medical condition or unforeseeable event | verbatim question (`__condition__`) | exclusion (negated/NOT); not in eligibility tree |
| S17 | This will be only allowed if the head of the institution is satisfied by the submission of medical proof or any other required sufficient proof that the Applicant presents to the college. | R20 | Head of institution must be satisfied by medical proof or sufficient proof | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S18 | Students engaged in full-time employment are not eligible. | R7 | Applicant must not be engaged in full-time employment | `x_engaged_in_full_time_employment` (existing custom attribute) | exclusion (negated/NOT) |
| S19 | Repeaters are not eligible for the scholarship for that standard. | R8 | Applicant must not be a repeater for that standard | `x_is_repeater_for_that_standard` (existing custom attribute) | exclusion (negated/NOT) |
| S20 | After passing they are eligible for higher standards. | R21 | Applicant is eligible for higher standards after passing | `x_eligible_for_higher_standards_after_passing` (existing custom attribute) | inclusion |
| S21 | No scholarship will be paid to the students under this scheme from the date he/she accepts another Scholarship/stipend. | R9 | Applicant must not accept another scholarship or stipend | `x_accepts_another_scholarship_or_stipend` (existing custom attribute) | exclusion (negated/NOT) |

## 97. Merit Cum Means Linked Financial Assistance Scheme (scheme_id 122)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R_NFS", "R5", "R6"]}, {"op": "any", "items": ["R_MARKS", "R_MARKS_RELAX"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | (1) The student should have been enrolled on an undergraduate programme in any of the Delhi State Public Universities or colleges/ institutes affiliated with Delhi State Public Universities. | R1 | Applicant must be enrolled in an undergraduate programme | `x_enrolled_in_recognized_higher_education` (existing custom attribute) | inclusion |
| S1 | (1) The student should have been enrolled on an undergraduate programme in any of the Delhi State Public Universities or colleges/ institutes affiliated with Delhi State Public Universities. | R2 | Applicant must be enrolled in a Delhi State Public University or affiliated college | `x_affiliated_with_eligible_institution` (existing custom attribute) | inclusion |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R5 | Applicant family income must be up to Rs. 2.50 Lakh per annum | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R6 | Applicant family income must be above Rs. 2.50 Lakh and not exceeding Rs. 6 Lakh per annum | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R_NFS | Category 1: beneficiary under the National Food Security Scheme holding its card | `x_has_national_food_security_card` (existing custom attribute) | inclusion |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R_MARKS | Applicant must have at least 60% qualifying aggregate marks | `exam_percentage` (existing registry attribute) | inclusion |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R_MARKS_RELAX | SC/ST/woman applicants need 55% qualifying aggregate marks (5% relaxation) | `exam_percentage` (existing registry attribute) | inclusion; conditional on x_is_sc_st_or_woman is_true None |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R3 | Applicant must meet income or economic category criteria | `x_is_sc_st_or_woman` (existing custom attribute) | inclusion; not in eligibility tree |
| S2 | (2) The student should fulfil the income/ economic and academic performance criteria as specified for each category mentioned below Eligibility (Gross Annual Family Income of Student from all Sources)Qualifying Aggregate Percentage (Marks in All Subjects)Percentage of Financial AssistanceCategory 1: Beneficiary under National Food Security Scheme &amp;amp; possess the Card issued under the Scheme60%100%Category 2: Not covered under category 1 but whose family income is up to Rs.2.50 Lakh p.a.60%50%Category 3: Family income above Rs.2.50 Lakh p.a.but not exceeding Rs.6 Lakh p.a60%25% A relaxation of 5% in the qualifying aggregate percentage of marks will be allowed to SC/ST Category students. | R4 | Applicant must be a beneficiary under National Food Security Scheme and possess the card | verbatim question (`__unverified__`) | duplicate_information |

## 98. Delhi Arogya Kosh (scheme_id 123)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | The Governing Body of Delhi Arogya Kosh in its 13th meeting held on 28.02.2017 resolved that financial assistance shall be provided for Ultrasound, Doppler Studies, Mammography, EEG, EMG, TMT & ECHO from both non-NABH & NABH ACCREDITED DGEHS EMPANELLED STANDALONE DIAGNOSTIC centres to any eligible patient who is a bonafide resident of Delhi, identified on the basis of Voter ID card; Aadhaar Card; Passport; Driving License; Ration Card; Extract from the electoral roll and Birth Certificate along with identity proof of either parent (for children below five years of age), undergoing treatment in any of the 25 Hospitals owned by Government of National Capital Territory of Delhi (GNCTD) or in any of the 23 polyclinics attached to these hospitals or in any of the 05 hospitals run under autonomous mode by GNCTD | R2 | Patient must be a bonafide resident of Delhi | `state` → profile field `state` | inclusion |
| S2 | The Governing Body of Delhi Arogya Kosh in its 13th meeting held on 28.02.2017 resolved that financial assistance shall be provided for Ultrasound, Doppler Studies, Mammography, EEG, EMG, TMT & ECHO from both non-NABH & NABH ACCREDITED DGEHS EMPANELLED STANDALONE DIAGNOSTIC centres to any eligible patient who is a bonafide resident of Delhi, identified on the basis of Voter ID card; Aadhaar Card; Passport; Driving License; Ration Card; Extract from the electoral roll and Birth Certificate along with identity proof of either parent (for children below five years of age), undergoing treatment in any of the 25 Hospitals owned by Government of National Capital Territory of Delhi (GNCTD) or in any of the 23 polyclinics attached to these hospitals or in any of the 05 hospitals run under autonomous mode by GNCTD | R3 | Patient must be identified by Voter ID card, Aadhaar Card, Passport, Driving License or Ration Card | `x_has_valid_identity_proof` (existing custom attribute) | inclusion |
| S2 | The Governing Body of Delhi Arogya Kosh in its 13th meeting held on 28.02.2017 resolved that financial assistance shall be provided for Ultrasound, Doppler Studies, Mammography, EEG, EMG, TMT & ECHO from both non-NABH & NABH ACCREDITED DGEHS EMPANELLED STANDALONE DIAGNOSTIC centres to any eligible patient who is a bonafide resident of Delhi, identified on the basis of Voter ID card; Aadhaar Card; Passport; Driving License; Ration Card; Extract from the electoral roll and Birth Certificate along with identity proof of either parent (for children below five years of age), undergoing treatment in any of the 25 Hospitals owned by Government of National Capital Territory of Delhi (GNCTD) or in any of the 23 polyclinics attached to these hospitals or in any of the 05 hospitals run under autonomous mode by GNCTD | R4 | Children below five years must have electoral roll extract, birth certificate and either parent's identity proof | `x_child_below_5_years_electoral_roll_birth_certificate_parent_id_proof` (existing custom attribute) | inclusion |
| S2 | The Governing Body of Delhi Arogya Kosh in its 13th meeting held on 28.02.2017 resolved that financial assistance shall be provided for Ultrasound, Doppler Studies, Mammography, EEG, EMG, TMT & ECHO from both non-NABH & NABH ACCREDITED DGEHS EMPANELLED STANDALONE DIAGNOSTIC centres to any eligible patient who is a bonafide resident of Delhi, identified on the basis of Voter ID card; Aadhaar Card; Passport; Driving License; Ration Card; Extract from the electoral roll and Birth Certificate along with identity proof of either parent (for children below five years of age), undergoing treatment in any of the 25 Hospitals owned by Government of National Capital Territory of Delhi (GNCTD) or in any of the 23 polyclinics attached to these hospitals or in any of the 05 hospitals run under autonomous mode by GNCTD | R5 | Patient must be undergoing treatment in a GNCTD hospital, attached polyclinic or autonomous-mode hospital | `x_undergoing_treatment_in_gnctd_hospital_or_polyclinic` (existing custom attribute) | inclusion |
| S3 | Patients with annual family income up to Rs 3 lacs are eligible. | R6 | Annual family income must be at most Rs 300,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | The patient should be a bonafide resident of Delhi for the last 3 years ( prior to the date of submission of the application). | R7 | Patient must be a bonafide resident of Delhi for the last 3 years before application submission | `years_in_state` (existing registry attribute) | inclusion |
| S5 | The patient requiring treatment for any illness/ treatment/ intervention in a Government Hospital run by Delhi Govt. /Central Govt. /AIIMS /Autonomous Institutes of the State Govt. /Local Bodies. | R8 | Patient must require treatment in a Government Hospital run by Delhi Government, Central Government, AIIMS, Autonomous Institutes of State Government or Local Bodies | `x_treatment_in_eligible_government_hospital` (existing custom attribute) | inclusion |

## 99. Chief Minister’s Health Insurance Scheme - Nagaland (scheme_id 124)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", {"op": "all", "items": ["R4", "R5", "R6", "R7"]}]}, "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Eligibility The Chief Minister Health Insurance Scheme is available to all permanent and indigenous residents of Nagaland. | R1 | Applicant must be a permanent resident of Nagaland | `state` → profile field `state` | inclusion |
| S1 | Eligibility The Chief Minister Health Insurance Scheme is available to all permanent and indigenous residents of Nagaland. | R2 | Applicant must be a domicile of Nagaland | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a government employee, pensioner, or dependent family member. | R3 | Applicant must be a government employee, pensioner, or dependent family member | `x_is_government_employee_pensioner_or_dependent` (existing custom attribute) | inclusion |
| S3 | The applicant should possess valid supporting documents such as the PIMS Code, PPO book, Aadhaar card, and certificates for dependents. | U1 | - The applicant should possess valid supporting documents such as the PIMS Code, PPO book, Aadhaar card, and certificates for dependents. | verbatim question (`__condition__`) | inclusion |
| S4 | The applicant should be an Indigenous Inhabitant or Permanent Resident of Nagaland not covered under AB PM-JAY. | R4 | Applicant must be an Indigenous Inhabitant or Permanent Resident of Nagaland not covered under AB PM-JAY | `x_covered_under_ab_pm_jay` (existing custom attribute) | inclusion (negated/NOT) |
| S5 | The applicant should possess an Indigenous Inhabitant Certificate (IIC) or Permanent Resident Certificate (PRC) issued after 2016, along with an Aadhaar card and valid mobile number. | R5 | Applicant must possess an IIC or PRC issued after 2016 | `x_has_iic_or_prc_issued_after_2016` (existing custom attribute) | inclusion |
| S5 | The applicant should possess an Indigenous Inhabitant Certificate (IIC) or Permanent Resident Certificate (PRC) issued after 2016, along with an Aadhaar card and valid mobile number. | R6 | Applicant must have an Aadhaar card | `has_aadhaar` → profile field `aadhaar_available` | inclusion |
| S5 | The applicant should possess an Indigenous Inhabitant Certificate (IIC) or Permanent Resident Certificate (PRC) issued after 2016, along with an Aadhaar card and valid mobile number. | R7 | Applicant must have a valid mobile number | `x_has_valid_mobile_number` (existing custom attribute) | inclusion |

## 100. Mukhya Mantri Krishi Sa Sajuli Yozana - Assam (scheme_id 125)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The beneficiary should be a resident farmer of Assam. | R1 | Applicant must be a resident farmer of Assam | `state` → profile field `state` | inclusion |
| S2 | Only small and marginal farmers are eligible for the benefit under the scheme. | R2 | Applicant must be a small or marginal farmer | `is_farmer` → profile field `is_farmer` | inclusion |
| S3 | The beneficiary should be more than 21 years old. | R3 | Applicant must be more than 21 years old | `age` → profile field `age` | inclusion |
| S4 | He or she should be involved in cultivation for at least three consecutive years. | R4 | Applicant must be involved in cultivation for at least three consecutive years | `x_engaged_in_cultivation_3_years` (existing custom attribute) | inclusion |
| S5 | All Kisan Credit Card (KCC) holders are eligible to apply under the scheme. | R5 | Applicant must hold a Kisan Credit Card | `x_has_kisan_credit_card` (existing custom attribute) | inclusion |
| S6 | The applicant Beneficiary should have a live bank account. | R6 | Applicant must have a live bank account | `has_bank_account` → profile field `bank_account_available` | inclusion |
| S7 | Only one farmer per family shall be eligible for the benefit under the scheme. | R7 | Only one farmer per family shall be eligible | `x_one_person_per_family` (existing custom attribute) | inclusion |
| S8 | Tenant farmers or sharecroppers with a minimum cultivation area of 1 Acre / 3 Bighas may also be considered under the scheme. | R8 | Tenant farmers/sharecroppers must cultivate at least 1 acre | `land_size_acres` → profile field `land_owned_acres` | inclusion |

## 101. Higher Education And Skill Development Guarantee Scheme (scheme_id 126)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}, "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Students who wish to pursue a diploma or degree or specified skill development courses in Delhi and have done their Class-X and Class–XII from Delhi are eligible under this Scheme. | R1 | Applicant must be a student pursuing diploma, degree, or specified skill development course | `is_student` (existing registry attribute) | inclusion |
| S1 | Students who wish to pursue a diploma or degree or specified skill development courses in Delhi and have done their Class-X and Class–XII from Delhi are eligible under this Scheme. | R2 | Applicant must have done Class-X and Class-XII from Delhi | `x_schooling_in_delhi` (existing custom attribute) | inclusion |
| S2 | Students who are children of employees of Govt. of NCT of Delhi or Officials/government servants who are posted with the Govt..of NCT of Delhi are also eligible under this scheme. | R3 | Applicant must be child of Govt of NCT of Delhi employee or posted official | `x_parent_is_delhi_government_employee` (existing custom attribute) | inclusion |
| S3 | The student should have secured admission to a higher education course or specified Skill development courses (diploma or degree including bachelor, Master and Doctoral Degrees) in recognized institutions in Delhi through the Entrance Test/ Merit Based Selection process after completion of the Secondary Examination/Senior Secondary Examination/required qualifying examination. | R4 | Applicant must have secured admission through Entrance Test or Merit Based Selection | `x_admission_through_entrance_or_merit` (existing custom attribute) | inclusion |
| S3 | The student should have secured admission to a higher education course or specified Skill development courses (diploma or degree including bachelor, Master and Doctoral Degrees) in recognized institutions in Delhi through the Entrance Test/ Merit Based Selection process after completion of the Secondary Examination/Senior Secondary Examination/required qualifying examination. | R5 | Applicant must be admitted to a recognized institution in Delhi | `x_admitted_to_recognized_delhi_institution` (existing custom attribute) | inclusion |

## 102. Chief Ministergi Artistesinggi Tengbang (CMAT): Support For Purchase Of Instruments / Equipment (scheme_id 127)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident/domicile of the state of Manipur. | R1 | Applicant must be a resident/domicile of Manipur | `state` → profile field `state` | inclusion |
| S1 | The applicant should be a resident/domicile of the state of Manipur. | R2 | Applicant must be a permanent resident (domicile) of Manipur | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a Student at one of the following institutes: Government Dance College, Shree Shree Bal Mukunda Dev Music College, Imphal Art College, Manipur University of Culture, Jawaharlal Nehru Manipur Dance Academy, and Manipur University (Dance, Music, and Fine Art Department). | R3 | Applicant must be a student at one of the listed Manipur institutes | `x_is_student_at_listed_manipur_institute` (existing custom attribute) | inclusion |
| S3 | The applicant should be pursuing a course in one of the art forms. | R4 | Applicant must be pursuing a course in one of the art forms | `x_is_pursuing_course_in_an_art_form` (existing custom attribute) | inclusion |
| S4 | The applicant should be below 30 years of age (age to be reckoned on 1st April). | R5 | Applicant must be below 30 years of age | `age` → profile field `age` | inclusion |
| S5 | The annual income of the parents, as well as the applicant, should be less than ₹ 1,00,000/-. | R6 | Parents' annual income and applicant's annual income must each be less than ₹ 1,00,000 | `x_parents_and_applicant_annual_income_less_than_100000` (existing custom attribute) | inclusion |
| S6 | The applicant may avail of the benefit of this scheme twice during his studentship with a gap of one year. | R7 | Applicant may avail benefit at most twice during studentship with a gap of one year | `x_benefit_availed_at_most_twice_with_one_year_gap` (existing custom attribute) | inclusion |

## 103. Sikkim Grant Of Award To Transgender (scheme_id 128)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident of the state of Sikkim. | R1 | Applicant must be a resident of Sikkim | `state` → profile field `state` | inclusion |
| S2 | The applicant should be transgender. | R2 | Applicant must be transgender | `gender` → profile field `gender` | inclusion |
| S3 | The applicant should be from Below Poverty Line (BPL) family. | R3 | Applicant must be from a BPL family | `is_bpl` → profile field `is_bpl` | inclusion |
| S4 | The applicant should not be a recipient of salary/pension/family pension from the Central Government / other State Governments. | R4 | Applicant must not receive salary or pension from government | `is_pensioner` → profile field `is_pensioner` | exclusion (negated/NOT) |
| S5 | The applicant should have opened the Bank Account under “Pradhan Mantri Jan Dhan Yojana”. | R5 | Applicant must have a Pradhan Mantri Jan Dhan Yojana bank account | `has_bank_account` → profile field `bank_account_available` | inclusion |

## 104. Indira Gandhi National Old Age Pension Scheme - Sikkim (scheme_id 129)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident of the state of Sikkim. | R1 | Applicant must be a resident of Sikkim | `state` → profile field `state` | inclusion |
| S2 | The applicant should be from Below Poverty Line (BPL) family. | R2 | Applicant must belong to a BPL family | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | The applicant should have attained the age of 60 years and above. | R3 | Applicant must be at least 60 years old | `age` → profile field `age` | inclusion |
| S4 | The applicant should not have any source of income. | R4 | Applicant must not have any source of income | verbatim question (`__condition__`) | exclusion (negated/NOT) |
| S5 | The applicant should not be a recipient of salary/pension/family pension from Central Government / other State Governments. | R5 | Applicant must not receive salary/pension/family pension from Central Government or other State Governments | verbatim question (`__condition__`) | exclusion |
| S6 | The applicant should have opened the Bank Account under “Pradhan Mantri Jan Dhan Yojana”. | R6 | Applicant must have opened a Pradhan Mantri Jan Dhan Yojana bank account | `x_has_pmjdy_bank_account` (existing custom attribute) | inclusion |
| S7 | Note 01: In case both the husband & wife are old age persons and are eligible for Indira Gandhi National Old Age Pension Scheme (IGNOAPS), only one member of the family shall be awarded the pension. | R7 | Only one member of an eligible husband-wife couple must receive the pension | `x_both_husband_and_wife_receive_ig_noaps_pension` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | In case of death of the pensioner, such pension shall be transferred to his/her spouse, if alive on surrender of the passbook, provided he/she has attained the age of 60 (sixty) years of age or more. | V1 | In case of death of the pensioner, such pension shall be transferred to his/her spouse, if alive on surrender of the passbook, provided he/she has attained the age of 60 (sixty) years of age or more. | verbatim question (`__condition__`) | post_enrolment_or_procedural |
| S9 | Note 02: Each beneficiary of the Pensions should submit "Life Certificate" in the prescribed format in the month of November every year failing which it will be presumed that the beneficiary is either died or migrated outside the State of Sikkim and the payment of pension shall be stopped forthwith without further notice. | V2 | Each beneficiary of the Pensions should submit "Life Certificate" in the prescribed format in the month of November every year failing which it will be presumed that the beneficiary is either died or | verbatim question (`__condition__`) | post_enrolment_or_procedural |
| S10 | Any person receiving a pension from the Central/State Government or Local/ Statutory Body or from any organization substantially financed by the Central/State Government or Local/ Statutory Body will not be eligible to apply for this scheme. | R8 | Applicant must not receive a pension from Central/State Government, Local/Statutory Body, or substantially financed organization | `x_receives_pension_central_state_local_statutory_substantially_financed_org` (existing custom attribute) | exclusion (negated/NOT) |

## 105. Kanyashree Prakalpa (scheme_id 130)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R11"]}, {"op": "any", "items": ["R5", "R6"]}, "R7", "R8", "R9", "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident of West Bengal. | R1 | Applicant must be a resident of West Bengal | `state` → profile field `state` | inclusion |
| S2 | The applicant should be enrolled and regularly attending an educational institution. | R2 | Applicant must be enrolled and regularly attending an educational institution | `x_enrolled_and_regularly_attending_an_educational_institution` (existing custom attribute) | inclusion |
| S3 | The applicant should be unmarried. | R3 | Applicant must be unmarried | `marital_status` → profile field `marital_status` | inclusion |
| S4 | The applicant should be from a family where the total income is not more than ₹1,20,000/- per year. | R4 | Annual family income must be at most ₹1,20,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | The applicant for the Annual Scholarship (K1) should be between the ages of 13 and 18 years. | R5 | Age for Annual Scholarship (K1) must be between 13 and 18 years | `age` → profile field `age` | inclusion |
| S6 | The applicant for the One-Time Grant (K2) should be between the ages of 18 and 19 years. | R6 | Age for One-Time Grant (K2) must be between 18 and 19 years | `age` → profile field `age` | inclusion |
| S7 | The applicant should have a bank account opened in their own name, and the name on the application form must match the name on the bank account. | R7 | Applicant must have a bank account in their own name | `has_bank_account` → profile field `bank_account_available` | inclusion |
| S8 | The educational institution that the applicant is studying in must be registered in West Bengal and recognized by the government. | R8 | Educational institution must be registered in West Bengal and government-recognized | `x_institution_registered_in_west_bengal_and_government_recognized` (existing custom attribute) | inclusion |
| S9 | Girls enrolled in Sports Institutes may apply for the One-Time Grant; however, they cannot apply for the Annual Scholarship. | R10 | Sports Institute students are eligible only for the One-Time Grant, not the Annual Scholarship | `x_sports_institute_student_eligible_only_for_one_time_grant` (existing custom attribute) | inclusion |
| S10 | Relaxations: Girls who are specially-abled (with a disability of 40% or more), or are living in a Home registered under the Juvenile Justice Act, 2000, or have lost both parents, may apply for Kanyashree even if their family's income is more than ₹1,20,000/- per year. | R11 | Income limit does not apply if disabled (40%+), in a JJ Act Home, or orphan | `x_kanyashree_income_relaxation_eligible` (existing custom attribute) | inclusion |
| S11 | In Class VIII or above in a school, madrassah, or equivalent open school course. - In a college or an equivalent open university course. - A Vocational Training Centre, Technical Training Centre, or Industrial Training Centre. - Girls enrolled in Sports Institutes may apply for the One-Time Grant; however, they cannot apply for the Annual Scholarship. | R9 | Applicant must be studying in an eligible institution type | `x_studying_in_eligible_institution_type` (existing custom attribute) | inclusion |
| S12 | You must have a bank account in your name when applying for the Scheme. | R12 | Applicant must have a bank account in their own name when applying | `has_bank_account` → profile field `bank_account_available` | duplicate_information |

## 106. Aponar Apon Ghar (scheme_id 131)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicants must be permanent residents of Assam state. | R1 | Applicant must be a permanent resident of Assam | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicants must avail the housing loan from any Scheduled Commercial Bank, Regional Rural Banks, Assam Cooperative Apex bank within the state. | R2 | Applicant must avail housing loan from specified banks in Assam | `x_loan_from_specified_banks_in_assam` (existing custom attribute) | inclusion |
| S3 | The total family income of the applicant (from all sources) must not exceed ₹ 20,00,000. | R3 | Total annual family income must not exceed ₹20,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | The housing loan must be of more than ₹ 5,00,000 and sanctioned by bank on or after 1st April 2019. | R4 | Housing loan must be more than ₹5,00,000 | `x_loan_amount` (existing custom attribute) | inclusion |
| S4 | The housing loan must be of more than ₹ 5,00,000 and sanctioned by bank on or after 1st April 2019. | R5 | Loan must be sanctioned on or after 1st April 2019 | `x_loan_sanction_date` (existing custom attribute) | inclusion |
| S5 | The loan accounts must not be under NPA (Non Performing Assets) status. | R6 | Loan account must not be under NPA status | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S6 | This must be the first home by the composite family. | R7 | This must be the first home by the composite family | `x_first_home_by_composite_family` (existing custom attribute) | inclusion |
| S7 | Those who already benefited under the Apon Ghar scheme are not eligible. | R8 | Applicant must not have already benefited under Apon Ghar scheme | `x_availed_apon_ghar_benefit_previously` (existing custom attribute) | exclusion (negated/NOT) |

## 107. Biju Yuva Sashaktikaran Yojana (scheme_id 132)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | In this scheme, ₹ 30,000/- per student is transferred directly to the bank accounts of 15,000 meritorious +2 students through Direct Benefit Transfer (DBT) for the purchase of laptop. | R3 | Applicant must be a meritorious +2 student | `is_student` (existing registry attribute) | inclusion |
| S2 | The applicant should be a resident/domicile of the state of Odisha. | R1 | Applicant must be a resident or domicile of Odisha | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The application should be a +2 Passout from the Council of Higher Secondary Education, Odisha. | R2 | Applicant must be a +2 passout from CHSE Odisha or clear Upshastri Exam from Shree Jagannath Sanskrit University | `x_passed_plus2_or_upshastri_from_eligible_board` (existing custom attribute) | inclusion |

## 108. Chikitsa Pratipoorti Yojana (scheme_id 133)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a domicile in the state of Jharkhand. | R1 | Applicant must be a domicile of Jharkhand | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a Worker registered with the 'Jharkhand Building and Other Construction Worker Welfare Board (JBOCWW Board)'. | R2 | Applicant must be registered with JBOCWW Board | `x_registered_with_state_department` (existing custom attribute) | inclusion |
| S3 | The applicant should be 18 years or above in age. | R3 | Applicant must be 18 years or above | `age` → profile field `age` | inclusion |
| S4 | The applicant should be engaged in construction work such as masons, carpenters, electricians, porters, painters, etc. | R4 | Applicant must be engaged in construction work | `is_construction_worker` (existing registry attribute) | inclusion |
| S5 | The applicant should be suffering from one of the following serious illnesses: Cancer, heart disease (including surgery), kidney disease (including surgery), incurable mental disease (including surgery), AIDS, total hip replacement, spinal surgery, major vascular disease, bone marrow transplant, liver transplant, hepatoma, advanced cirrhosis of the liver, retinal detachment, proliferative diabetic retinopathy, reflux disease, reflux disease. | R5 | Applicant must suffer from a listed serious illness | `x_has_listed_serious_illness` (existing custom attribute) | inclusion |

## 109. Dr. Ambedkar Medhavi Chattar Sansodhit Yojna (scheme_id 134)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6", "R7", "R8", "R9", "R10"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The Haryana government has prepared a scheme to provide scholarship to the meritorious students of Scheduled Castes, Backward Classes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jaati and Tapriwas Jaati of classes 11th to postgraduate level. | R1 | Applicant must be a student of Haryana | `state` → profile field `state` | inclusion |
| S2 | Under this scheme an incentive from 8000 to 12000 per annum is provided to the meritorious students of classes from class 11th to post graduate level. | R3 | Applicant must be studying from class 11th to postgraduate level | `education_level` → profile field `education` | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R2 | Applicant must belong to SC, BC, Nomadic, DNT, Semi-Nomadic, Vimukt Jaati, Tapriwas Jaati, or other social classes | `social_category` → profile field `caste` | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R4 | Applicant must be a student | `is_student` (existing registry attribute) | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R5 | SC/BC/Nomadic/DNT/Semi-Nomadic/Vimukt Jaati/Tapriwas Jaati matric students must meet urban 70% or rural 60% marks | `x_matric_marks_threshold` (existing custom attribute) | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R6 | SC/BC/Nomadic/DNT/Semi-Nomadic/Vimukt Jaati/Tapriwas Jaati 10+2 students must meet urban 75% or rural 70% marks | `x_10_plus_2_marks_threshold` (existing custom attribute) | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R7 | SC/BC/Nomadic/DNT/Semi-Nomadic/Vimukt Jaati/Tapriwas Jaati graduation students must meet urban 65% or rural 60% marks | `x_graduation_marks_threshold` (existing custom attribute) | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R8 | BC Block A matric students must meet urban 70% or rural 60% marks | `x_matric_marks_threshold` (existing custom attribute) | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R9 | BC Block B matric students must meet urban 80% or rural 75% marks | `x_bc_block_b_matric_marks_threshold` (existing custom attribute) | inclusion |
| S3 | For Students of Backward Classes, Scheduled Castes, Nomadic, DNTs, Semi-Nomadic, Vimukt Jati, and Tapriwas Jaati - matric-(Urban 70%) (Rural 60%).,10+2-(Urban 75%) (Rural 70%) , Graduation-Urban 65%) (Rural 60%)- For Students of Backward Classes Block ‘A’ -Metric-(Urban 70%) (Rural 60%)- For Students of Backward Classes Block ‘B’- Metric-(Urban 80%) (Rural 75%)- For Meritorious students of other social classes to be given scholarship at par with Students of Backward Classes Block ‘B’ - Metric-(Urban 80%) (Rural 75%) | R10 | Meritorious students of other social classes must meet urban 80% or rural 75% marks | `x_other_social_classes_marks_threshold` (existing custom attribute) | inclusion |

## 110. Aamar Dukan On Wheels (scheme_id 135)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be educated unemployed youth. | R3 | Applicant must be educated unemployed youth | `x_is_farmer_youth_or_self_employed_seeker` (existing custom attribute) | inclusion |
| S2 | The applicant should be a permanent resident of Assam. | R2 | Applicant must be a permanent resident of Assam | `state` → profile field `state` | inclusion |
| S3 | He should attain the age of 18 years and above. | R1 | Applicant must be at least 18 years old | `age` → profile field `age` | inclusion |
| S4 | His name should be registered in the Employment Exchange. | R4 | Applicant must be registered in the Employment Exchange | `x_registered_with_employment_exchange` (existing custom attribute) | inclusion |
| S5 | The minimum educational qualification will be HSLC or equivalent. | R5 | Applicant must have minimum HSLC or equivalent education | `education_level` → profile field `education` | inclusion |

## 111. Assam Abhinandan Education Loan Subsidy Scheme (scheme_id 136)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant student should be a permanent resident of Assam. | R1 | Applicant must be a permanent resident of Assam | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The Education Loan should have been availed from any Scheduled Commercial Bank or Regional Rural Bank within the state recognized by the Reserve Bank of India. | R2 | Education loan must be from a Scheduled Commercial Bank or Regional Rural Bank within Assam recognized by RBI | `x_has_loan_from_scheduled_bank_nbfc_or_sfc` (existing custom attribute) | inclusion |
| S3 | The education loan should be a minimum of ₹ 1,00,000. | R3 | Education loan must be at least ₹ 1,00,000 | `x_loan_amount` (existing custom attribute) | inclusion |

## 112. Mukhyamantri Mahila Utkarsh Yojana (scheme_id 137)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a woman who is a permanent resident of Gujarat. | R1 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S1 | The applicant should be a woman who is a permanent resident of Gujarat. | R2 | Applicant must be a permanent resident of Gujarat | `state` → profile field `state` | inclusion |
| S2 | The applicant should be 18 years of age or above. | R3 | Applicant must be 18 years of age or above | `age` → profile field `age` | inclusion |
| S3 | The applicant should have passed at least the 8th standard. | R4 | Applicant must have passed at least the 8th standard | `education_level` → profile field `education` | inclusion |
| S4 | The applicant should have a valid Aadhaar card. | R5 | Applicant must have a valid Aadhaar card | `has_aadhaar` → profile field `aadhaar_available` | inclusion |
| S5 | Government employees are not allowed to apply to the scheme. | R6 | Applicant must not be a government employee | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |

## 113. Krishak Bakri Palan Yojna (scheme_id 138)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Farmers belonging to all categories like general/SC/ST/BPL/Women and Landless persons of Himachal Pradesh are eligible. | R1 | Applicant must be a farmer or landless person of Himachal Pradesh | `state` → profile field `state` | inclusion |
| S2 | Training/awareness in skills of goat husbandry is mandatory for all applicants. | R2 | Applicant must complete goat husbandry training | `x_completed_goat_husbandry_training` (existing custom attribute) | inclusion |
| S3 | Families where no member is in Government job. | R3 | No family member may hold a government job | `govt_employee_in_family` → profile field `govt_employee_in_family` | exclusion (negated/NOT) |
| S4 | Persons with annual income not exceeding 2 lakh per annum. | R4 | Annual income must not exceed ₹200,000 | `annual_income` → profile field `income` | inclusion |
| S5 | Persons/farmers who have built their own goat sheds or built under MGNREGA. | R5 | Applicant must have built own goat shed or one built under MGNREGA | `x_has_own_or_mgnrega_goat_shed` (existing custom attribute) | inclusion |

## 114. Old Age Samman Allowance (scheme_id 139)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be 60 years or above in age. | R1 | Applicant must be 60 years or above | `age` → profile field `age` | inclusion |
| S2 | The applicant should be domiciled in and a resident of Haryana. | R2 | Applicant must be domiciled in and resident of Haryana | `state` → profile field `state` | inclusion |
| S3 | The income of the applicant, from all sources, including that of their spouse, should not exceed ₹3,00,000/- per annum. | R3 | Annual income including spouse must not exceed ₹3,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | Notwithstanding the above, any person receiving a pension from any Government or Local/ Statutory Body or any organization substantially financed by any Government or Local/ Statutory Body will not be eligible to receive allowance under the scheme. "Pension” wherever occurring in any Government notification concerning Social Security Benefits means and includes, income received or accrued from accumulated earnings, including schemes: Provident Funds, or Annuities from any source including Commercial Banks, Financial Institutions or Insurance. | R4 | Applicant must not receive a pension from government or substantially financed body | `is_pensioner` → profile field `is_pensioner` | exclusion (negated/NOT) |

## 115. Skilled Youth Startup Scheme (scheme_id 140)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must possess a Certificate of Identification (COI) or Sikkim Subject Certificate / Residential Certificate (for urban areas). | R1 | Applicant must be a Sikkim resident with COI, Sikkim Subject, or Residential Certificate | `x_has_sikkim_residence_certificate` (existing custom attribute) | inclusion |
| S2 | Applicant must be unemployed and have completed at least Class V from a recognized school. | R2 | Applicant must be unemployed | `is_unemployed` (existing registry attribute) | inclusion |
| S2 | Applicant must be unemployed and have completed at least Class V from a recognized school. | R3 | Applicant must have completed at least Class V from a recognized school | `x_completed_class_v_or_above` (existing custom attribute) | inclusion |
| S3 | For technical, manufacturing, or service-based projects, the applicant should have a valid certificate from a recognized technical institute. | R11 | Technical, manufacturing, or service projects require a valid technical institute certificate | `x_has_valid_technical_institute_certificate` (existing custom attribute) | inclusion |
| S4 | Applicant must be between 18 to 45 years of age at the time of application. | R4 | Applicant must be between 18 and 45 years old | `age` → profile field `age` | inclusion |
| S5 | Only one member per family is eligible to apply under the scheme. | R5 | Only one member per family is eligible | `x_one_person_per_family` (existing custom attribute) | inclusion |
| S6 | Applicant&39;s family income must not exceed ₹8 lakhs per annum. - For married applicants: family includes self, spouse, and children. - For unmarried applicants: family includes parents and unmarried siblings. | R6 | Family income must not exceed ₹8 lakhs per annum | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S7 | If the applicant is a child of a Government employee, only children of Group ‘C’ or ‘D’ employees are eligible. | R7 | Children of Government employees are eligible only if parent is Group C or D | `x_parent_is_govt_employee_group_c_or_d` (existing custom attribute) | inclusion |
| S8 | Applicant must not be a defaulter with any nationalized bank, financial institution, or co-operative bank. | R8 | Applicant must not be a bank defaulter | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S9 | Applicant must not have availed subsidy under CMSS or PMEGP schemes earlier. | R9 | Applicant must not have availed subsidy under CMSS or PMEGP earlier | `x_has_availed_cmss_or_pmegp_subsidy` (existing custom attribute) | exclusion (negated/NOT) |
| S10 | Applicant must possess a valid trade license for the proposed business or project. | R10 | Applicant must possess a valid trade license for the proposed business | `x_has_valid_trade_license` (existing custom attribute) | inclusion |

## 116. Shrama Shakthi Scheme (scheme_id 141)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | District Manager of KMDC in the concerned district - Member Secretary The following are the eligibility criteria for this scheme: - The age limit of the applicant should be between 18 and 55 years. | R1 | Applicant must be between 18 and 55 years old | `age` → profile field `age` | inclusion |
| S2 | The applicant must be a permanent resident of the State. | R2 | Applicant must be a permanent resident of the State | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | Applicants must belong to State Religious Minority Community. | R3 | Applicant must belong to State Religious Minority Community | `is_minority` → profile field `is_minority` | inclusion |
| S4 | An applicant or his/her family members should not have availed benefits under any other scheme (Excluding the Arivu Scheme) of the KMDCL in the last 5 years. | R5 | Applicant or family must not have availed KMDCL benefits in last 5 years (excluding Arivu Scheme) | `x_availed_govt_subsidy_same_purpose` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | No member of the applicant's family should be an employee of the State/Central/ Government Public Sector Units. | R6 | No family member must be a government or PSU employee | `govt_employee_in_family` → profile field `govt_employee_in_family` | exclusion (negated/NOT) |
| S6 | The applicant shall not be a loan defaulter in KMDC. | R7 | Applicant must not be a loan defaulter in KMDC | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S7 | Family income from all sources should be within Rs. 3.50 lakh per annum. | R4 | Annual family income must be within ₹3.50 lakh per annum | `annual_family_income` → profile field `annual_family_income` | inclusion |

## 117. Scholarship For Cadets Of Sainik School Imphal (scheme_id 142)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Scholarship will be admissible to Mizo students permanently residing in the state of Mizoram studying at Sainik School, Imphal. | R1 | Applicant must be a Mizo student permanently residing in Mizoram | `state` → profile field `state` | inclusion |
| S1 | Scholarship will be admissible to Mizo students permanently residing in the state of Mizoram studying at Sainik School, Imphal. | R2 | Applicant must be studying at Sainik School, Imphal | `x_studying_at_sainik_school_imphal` (existing custom attribute) | inclusion |
| S2 | Student should not be covered under any other Scholarship scheme. | R3 | Applicant must not be covered under any other scholarship scheme | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S3 | If after the award of the scholarship the cadet is found medically unfit in any way which according to the appropriate medical authority, renders him unfit for his entry into the NDA, the scholarship awarded shall be discontinued from the date the cadet is declared unfit | R4 | Applicant must not be medically unfit for NDA entry | `x_medically_unfit_for_nda_entry` (existing custom attribute) | exclusion (negated/NOT) |

## 118. Modular Employable Skills (scheme_id 143)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The Department of Technical Education, Vocational and Industrial Training, Government of Himachal Pradesh introduced a scheme to meet the demand for specific skills a PPP model was initiated between Government and Industry to promote skills development programme under the name Skill Development Initiative. | R4 | Applicant must be a resident of Himachal Pradesh | `state` → profile field `state` | inclusion |
| S2 | It is aimed at improving the employability of the Indian workforce by providing vocational training. | R3 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S3 | The objective of the scheme are:- 1. to provide vocational training to school leavers, existing workers, ITI graduates, etc. to improve their employability by optimally utilizing the infrastructure available in Govt., private institutions and the Industry. | R1 | Applicant must be a school leaver, existing worker, ITI graduate, or less educated/out-of-school youth/unemployed individual | `x_is_farmer_youth_or_self_employed_seeker` (existing custom attribute) | inclusion |
| S4 | Courses would also be available for persons having completed 5th standard. | R2 | Applicant must have completed at least 5th standard | `education_level` → profile field `education` | inclusion |

## 119. Udyogini Scheme (scheme_id 144)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R4", "R5", "R6", "R7", {"op": "any", "items": ["R2", "R3"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a woman. | R1 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S2 | The family income of the applicant should be less than ₹ 1,50,000/- for women belonging to general and special categories. | R2 | Annual family income must be less than ₹ 1,50,000 for general and special category women | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S3 | No limit on family income for widowed or disabled women. | R3 | No family income limit for widowed or disabled women | `x_no_family_income_limit_for_widow_or_disabled` (existing custom attribute) | inclusion |
| S4 | The age of the applicant should be between 18 to 55 years for all categories. | R4 | Applicant age must be between 18 and 55 years | `age` → profile field `age` | inclusion |
| S5 | The applicant should be a permanent resident of Karnataka. | R5 | Applicant must be a permanent resident (domicile) of Karnataka | `state` → profile field `state` | inclusion |
| S5 | The applicant should be a permanent resident of Karnataka. | R6 | Applicant must hold domicile of Karnataka | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S6 | The applicant should not have defaulted on any past loan with any financial institution. | R7 | Applicant must not have defaulted on any past loan with any financial institution | `x_has_defaulted_on_past_loan_with_any_financial_institution` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Preference must be given to the extremely poor, destitute, widow, and physically challenged. | R8 | Preference given to extremely poor, destitute, widow, or physically challenged applicants | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S8 | In addition, preference may be given to candidates who have undergone prior skill development training or vocational training conducted by any KSWDC or any other department. | R9 | Preference given to applicants with prior skill development or vocational training by KSWDC or any other department | verbatim question (`__condition__`) | inclusion; not in eligibility tree |
| S9 | About 10% of the allocated target has been earmarked to benefit applicants of members of World Bank-assisted Swashakthi or Stree Shakthi groups. | R10 | 10% target earmarked for members of World Bank-assisted Swashakthi or Stree Shakthi groups | verbatim question (`__condition__`) | inclusion; not in eligibility tree |

## 120. Pradhan Mantri Dakshta Aur Kushalta Sampann Hitgrahi (PM-DAKSH) (scheme_id 145)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R6", "R7", "R8", {"op": "any", "items": ["R4", "R5"], "label": "OBC/EWS income limit or SC/DNT/Safai Mitra no-income-limit"}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must be an Indian national with valid proof of nationality. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Applicant must be aged between 18 and 45 years. | R2 | Applicant age between 18 and 45 years | `age` → profile field `age` | inclusion |
| S3 | Applicant must belong to one of the following groups: 1. Scheduled Castes (SC); 1. Other Backward Classes (OBC); 1. Economically Weaker Sections (EWS); 1. Denotified & Nomadic Tribes (DNT0, or 1. Safai Mitras (including Waste Pickers). | R3 | Applicant must belong to SC, OBC, EWS, DNT, or Safai Mitras | `x_belongs_to_target_group` (existing custom attribute) | inclusion |
| S4 | Safai Mitras (including Waste Pickers). - Applicant from OBC or EWS must have an annual family income below ₹3,00,000/- . | R4 | OBC/EWS applicant annual family income below Rs 3,00,000 | verbatim question (`__condition__`) | inclusion; alternative pathway: OBC/EWS income limit or SC/DNT/Safai Mitra no-income-limit |
| S5 | Applicant from SC, DNT, or Safai Mitras (including Waste Pickers) has no income limit. | R5 | SC/DNT/Safai Mitras have no income limit | verbatim question (`__condition__`) | inclusion; alternative pathway: OBC/EWS income limit or SC/DNT/Safai Mitra no-income-limit |
| S6 | Applicant must possess a valid Aadhaar card (exemption for the candidates of such States which have not implemented Aadhaar completely). | R6 | Applicant must have valid Aadhaar card | `has_aadhaar` → profile field `aadhaar_available` | inclusion |
| S7 | Applicant must have an Aadhaar-linked bank account. | R7 | Applicant must have Aadhaar-linked bank account | `aadhaar_bank_linked` → profile field `aadhaar_linked_bank` | inclusion |
| S8 | Applicant must register on the Skill India Digital Hub (SIDH). | R8 | Applicant must register on Skill India Digital Hub | `x_registered_on_sidh` (existing custom attribute) | inclusion |

## 121. Post Matric Scholarship Scheme For The Students Belonging To Scheduled Tribe For Studies In India (scheme_id 146)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Scholarship under the Scheme will be available to ST students for studies in India and will be directly transferred to the account of students. | R5 | Applicant must be studying in India | `state` → profile field `state` | inclusion |
| S2 | The scholarships are open to nationals of India. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S3 | These scholarships will be given for the study of all recognized post-matriculation post-secondary courses pursued in recognized institutions. | R6 | Course must be a recognized post-matric course in a recognized institution | `x_studied_at_government_recognized_institute` (existing custom attribute) | inclusion |
| S4 | Only those candidates who belong to Scheduled Tribes so specified in relation to the State/Union Territory to which the applicant actually belongs (i.e. permanently settled) and who have passed the Matriculation or Higher Secondary or any higher examination of a recognized University or Board of Secondary Education, will be eligible. | R2 | Applicant must belong to a Scheduled Tribe | `social_category` → profile field `caste` | inclusion |
| S4 | Only those candidates who belong to Scheduled Tribes so specified in relation to the State/Union Territory to which the applicant actually belongs (i.e. permanently settled) and who have passed the Matriculation or Higher Secondary or any higher examination of a recognized University or Board of Secondary Education, will be eligible. | R3 | Applicant must be permanently settled in the State/UT of the ST | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S4 | Only those candidates who belong to Scheduled Tribes so specified in relation to the State/Union Territory to which the applicant actually belongs (i.e. permanently settled) and who have passed the Matriculation or Higher Secondary or any higher examination of a recognized University or Board of Secondary Education, will be eligible. | R4 | Applicant must have passed Matriculation or higher | `education_level` → profile field `education` | inclusion |
| S5 | Students studying in Class XI of Higher Secondary Schools which have a continuous school course of 12th class will not be eligible. | R7 | Class XI students in continuous 12th-class school courses are not eligible | `x_studying_in_class_i_to_viii` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | A scholarship holder under this scheme will not hold any other scholarship/stipend. | R8 | Applicant must not hold any other scholarship or stipend | `x_receiving_other_fellowship_or_benefit` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Income Criteria: Scholarships will be paid to the students whose parents/guardians’ income from all sources does not exceed ₹ 2,00,000/- per annum. | R9 | Parents/guardians' annual income must not exceed ₹2,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |

## 122. Kalpana Chawla Chatravriti Yojana (scheme_id 147)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a resident of Himachal Pradesh. | R1 | Applicant must be a resident of Himachal Pradesh | `state` → profile field `state` | inclusion |
| S2 | The applicant must be a girl. | R2 | Applicant must be a girl | `gender` → profile field `gender` | inclusion |
| S3 | The applicant must be a regular student of 10+2, academic, professional or technical course in Science/Arts/Commerce stream. | R3 | Applicant must be a regular student in Science, Arts or Commerce stream | `x_commerce_arts_science_stream` (existing custom attribute) | inclusion |
| S4 | The institution where the applicant is admitted must be a Government / Government Aided / Private School affiliated with the Himachal Pradesh Board of School Education. | R4 | Institution must be Government, Government Aided or HP Board affiliated private school | `x_studying_in_government_aided_or_recognized_institute` (existing custom attribute) | inclusion |
| S5 | The scholarship is available for higher education courses, including undergraduate, postgraduate, and professional courses. | R5 | Course must be undergraduate, postgraduate or professional | `x_pursuing_eligible_course` (existing custom attribute) | inclusion |

## 123. Internship Programme By The Ministry Of External Affairs (scheme_id 148)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}, "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The internship shall generally be open to Indian citizens with a minimum educational qualification of a graduate degree from a recognized university at the time of applying. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S1 | The internship shall generally be open to Indian citizens with a minimum educational qualification of a graduate degree from a recognized university at the time of applying. | R2 | Applicant must hold a graduate degree from a recognized university | `education_level` → profile field `education` | inclusion |
| S2 | The internship shall also be open to student who is presently in the final year of their graduation, where an internship is a mandatory part of the final year curriculum. | R3 | Applicant must be in final year of graduation with internship mandatory in curriculum | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |
| S3 | The age of the candidate should not exceed 25 years as on 31 December of the year of internship. | R4 | Applicant age must not exceed 25 years as on 31 December of internship year | `age` → profile field `age` | inclusion |

## 124. Pre-Matric Scholarship (scheme_id 149)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Native and studying in Uttar Pradesh. | R1 | Applicant must be a native of Uttar Pradesh | `state` → profile field `state` | inclusion |
| S1 | Native and studying in Uttar Pradesh. | R2 | Applicant must be studying in Uttar Pradesh | `x_studying_in_uttar_pradesh` (existing custom attribute) | inclusion |
| S2 | Annual income of the parents/guardians of the students upto Rs. 2 Lakh. | R3 | Parents'/guardians' annual income must be up to Rs 2 lakh | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S3 | Students studying in government schools, aided and recognized educational institutes (provided the availability of the budget). । | R4 | Applicant must study in a government, aided or recognized institute | `x_studying_in_government_aided_or_recognized_institute` (existing custom attribute) | inclusion |

## 125. ICAR Senior Research Fellowship For Post-Graduate Studies In Agricultural Sciences (scheme_id 150)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R3", {"op": "any", "items": ["R1", "R4"]}, {"op": "any", "items": ["R2", "R2_RELAX"]}, "R5", {"op": "any", "items": ["R6", "R7", "R8", "R9"]}, "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | ICAR-SRF (PGS) will be awarded on the basis of merit in the All India Competitive Entrance Examination for - (i) ICAR-SRF (PGS), and | R10 | Applicant must appear for the All India Competitive Entrance Examination | `x_qualified_icar_aieea_entrance_exam` (existing custom attribute) | inclusion |
| S2 | Candidates having completed their Master’s degree program with a minimum of 55% marks or an OGPA of 5.5/10.00 or 2.75/5.00 or 2.20/4.00 or an equivalent OGPA from any recognized University in India and abroad would be eligible. | R1 | Applicant must have completed a Master's degree program | `education_level` → profile field `education` | inclusion |
| S2 | Candidates having completed their Master’s degree program with a minimum of 55% marks or an OGPA of 5.5/10.00 or 2.75/5.00 or 2.20/4.00 or an equivalent OGPA from any recognized University in India and abroad would be eligible. | R2 | Applicant must have minimum 55% marks or equivalent OGPA | `exam_percentage` (existing registry attribute) | inclusion |
| S2 | Candidates having completed their Master’s degree program with a minimum of 55% marks or an OGPA of 5.5/10.00 or 2.75/5.00 or 2.20/4.00 or an equivalent OGPA from any recognized University in India and abroad would be eligible. | R3 | Applicant must be from a recognized university in India or abroad | `x_degree_from_recognized_university` (existing custom attribute) | inclusion |
| S3 | For SC/ST and Physically Handicapped (PH) candidates, the minimum percentage of marks will be relaxed by 5 percent or an equivalent OGPA. | R2_RELAX | SC/ST/PH candidates need a minimum of 50% marks (5% relaxation) | `exam_percentage` (existing registry attribute) | inclusion; conditional on x_scst_ph_age_relaxation_applicable is_true None |
| S4 | Candidates appearing in the final semester would also be eligible provided they complete their postgraduate degree in all respects by the date of examination and produce the complete degree certificate from the Registrar to this effect. | R4 | Final semester candidates must complete degree by examination date | `x_final_semester_completing_degree_by_exam_date` (existing custom attribute) | inclusion |
| S5 | The fellowship would be granted only when the candidate gets eventually admitted and pursues a Ph.D. degree in an Agricultural University(AU) other than the Agricultural University(AU) from where the candidate has completed M.Sc./M.V.Sc./ M.E./M.Tech. degree. | R5 | Applicant must not be admitted to the same AU where Master's was completed | `x_pursuing_phd_at_same_au_as_masters` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | The upper age limit would be 30 years as of the date of the examination. | R6 | Applicant age must not exceed 30 years as of examination date | `age` → profile field `age` | inclusion |
| S7 | For SC/ST & PH categories, the upper age limit will be relaxed by 5 years. | R7 | SC/ST and PH candidates age limit relaxed by 5 years | `age` → profile field `age` | inclusion; conditional on x_scst_ph_age_relaxation_applicable is_true None |
| S8 | For OBC the upper age limit will be relaxed by 3 years. | R8 | OBC candidates age limit relaxed by 3 years | `age` → profile field `age` | inclusion; conditional on social_category in ['obc'] |
| S9 | For in-service candidates of Agricultural Universities (AU), the upper age limit would be 45 years as of the date of examination whereas, the academic performance requirement would remain as stated above. | R9 | In-service AU candidates age limit must not exceed 45 years | `age` → profile field `age` | inclusion; conditional on x_is_inservice_au_candidate is_true None |

## 126. ICAR Junior Research Fellowship For Post-Graduate Studies In Agricultural Sciences (scheme_id 151)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4"]}, "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The minimum age limit shall be 19 years as of the date of the examination. | R1 | Applicant must be at least 19 years old on the examination date | `age` → profile field `age` | inclusion |
| S2 | Only those candidates having passed their Bachelor’s Degree or appearing at the Final Examination of the Bachelor’s Degree in the concerned field, under 10+2+5, 10+2+4 or 10+2+3 (only for basic science subjects) are eligible to apply for admission. | R2 | Applicant must have passed or be appearing in final year of Bachelor's degree | `education_level` → profile field `education` | inclusion |
| S3 | Candidates must have obtained 60% marks or an Overall Grade Point Average (OGPA) of 6.60/10.00 or 3.25/5.00 or 2.6/4.00 for General, OBC, and Under Privileged States(UPS) categories whereas, for SC/ST/Physically Handicapped (PH) categories, the candidates must have obtained 55% marks or an OGPA of 5.5/10.00 or 2.75/5.00 or 2.20/4.00. | R3 | General/OBC/UPS candidates must have 60% marks or OGPA 6.60/10 | `exam_percentage` (existing registry attribute) | inclusion; conditional on social_category eq ['general', 'obc'] |
| S3 | Candidates must have obtained 60% marks or an Overall Grade Point Average (OGPA) of 6.60/10.00 or 3.25/5.00 or 2.6/4.00 for General, OBC, and Under Privileged States(UPS) categories whereas, for SC/ST/Physically Handicapped (PH) categories, the candidates must have obtained 55% marks or an OGPA of 5.5/10.00 or 2.75/5.00 or 2.20/4.00. | R4 | SC/ST/PH candidates must have 55% marks or OGPA 5.5/10 | `exam_percentage` (existing registry attribute) | inclusion; conditional on social_category eq ['sc', 'st'] |
| S4 | For admission in M.V.Sc., candidates must have completed B.V.Sc.&A.H. with internship before the date of registration in the University. | R5 | M.V.Sc. applicants must have completed B.V.Sc.&A.H. with internship | `x_has_completed_bvsc_with_internship` (existing custom attribute) | inclusion; conditional on current_course eq M.V.Sc. |

## 127. Marriage Assistance For Legally Married Transgender Couples (scheme_id 152)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be Transgender. | R1 | Applicant must be transgender | `gender` → profile field `gender` | inclusion |
| S2 | The applicants must possess a Transgender Identity card. | R2 | Applicant must possess a Transgender Identity card | `x_has_transgender_certificate` (existing custom attribute) | inclusion |
| S3 | The applicant should be a resident of Kerala. | R3 | Applicant must be a resident of Kerala | `state` → profile field `state` | inclusion |
| S4 | Transgender couples must apply for financial assistance after 6 months from the date of marriage and not exceeding the 1-year period. | R4 | Apply between 6 months and 1 year after marriage | `x_months_since_marriage` (existing custom attribute) | inclusion |
| S5 | For receiving the aid, one of the partners should belong to the Transgender community. | R5 | At least one partner must belong to the Transgender community | `x_spouse_is_transgender` (existing custom attribute) | inclusion |
| S6 | Those who have already availed of the financial assistance but opted for second marriage after divorce won’t be eligible for further aid. | R6 | Must not have availed aid and remarried after divorce | `x_has_received_scheme_assistance_before` (existing custom attribute) | exclusion (negated/NOT) |

## 128. Distress Relief Fund For The Differently Abled (Medical Treatment) (scheme_id 153)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R5"]}, "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native and resident of Kerala State. | R1 | Applicant must be a native and resident of Kerala State | `state` → profile field `state` | inclusion |
| S1 | The applicant should be a native and resident of Kerala State. | R2 | Applicant must be a permanent resident (domicile) of Kerala State | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The disabled person or who has become handicapped due to an accident is eligible to apply under the scheme for their medical treatment, including surgery. | R3 | Applicant must be a disabled person or have become handicapped due to an accident | `is_disabled` → profile field `is_disabled` | inclusion |
| S3 | Those differently-abled persons whose annual income does not exceed (₹20,000/- in Rural areas and ₹22,375/- in Urban areas) shall be eligible for financial assistance. | R4 | Annual family income must be at most ₹20,000 per year in rural areas | `annual_family_income` → profile field `annual_family_income` | inclusion; conditional on residence_area eq rural |
| S3 | Those differently-abled persons whose annual income does not exceed (₹20,000/- in Rural areas and ₹22,375/- in Urban areas) shall be eligible for financial assistance. | R5 | Annual family income must be at most ₹22,375 per year in urban areas | `annual_family_income` → profile field `annual_family_income` | inclusion; conditional on residence_area eq urban |
| S3 | Those differently-abled persons whose annual income does not exceed (₹20,000/- in Rural areas and ₹22,375/- in Urban areas) shall be eligible for financial assistance. | V1 | Those differently-abled persons whose annual income does not exceed (₹20,000/- in Rural areas and ₹22,375/- in Urban areas) shall be eligible for financial assistance. | verbatim question (`__condition__`) | duplicate_information |
| S4 | Physically handicapped persons shall include the following disabilities/categories: a. Blind b. Deaf and Dumb c. Orthopedically Handicapped d. Mentally Challenged e. | R6 | Applicant must have one of the listed disabilities: Blind, Deaf and Dumb, Orthopedically Handicapped, Mentally Challenged, or the fifth category cut off after e. | verbatim question (`__condition__`) | inclusion |
| S5 | Persons in the Below Poverty Line (BPL) category having 40 % disability or more. | R7 | Applicant must be in the BPL category and have certified disability percentage of 40% or more | verbatim question (`__condition__`) | inclusion |

## 129. Foster Care Scheme (Vatsalaya) (scheme_id 154)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The child is orphaned, surrendered/relinquished, or abandoned. | R2 | Child must be orphaned, surrendered, relinquished, or abandoned | `x_child_orphaned_surrendered_relinquished_or_abandoned` (existing custom attribute) | inclusion |
| S2 | The foster parents should have stable emotional adjustment within the family. | R4 | Foster parents must have stable emotional adjustment within the family | `x_foster_parents_stable_emotional_adjustment` (existing custom attribute) | inclusion |
| S3 | The foster parents should have an income in which they are able to meet the basic needs of the child. | R5 | Foster parents must have income to meet child's basic needs | `x_family_income_adequate_for_child` (existing custom attribute) | inclusion |
| S4 | The Medical Reports of all the members of the family residing on the premises should be obtained to determine their medical fitness, including checks on: Human Immunodeficiency Virus (HIV), Tuberculosis (TB) and Hepatitis B. | R6 | All family members must be medically fit | `x_family_members_medically_fit` (existing custom attribute) | inclusion |
| S5 | The foster parents should have adequate exposure, orientation and capacity in child caring and the capacity to provide good child care. | R7 | Foster parents must have capacity in child caring | `x_foster_parents_child_care_capacity` (existing custom attribute) | inclusion |
| S6 | 1. the foster parents should be physically, mentally and emotionally stable. | R8 | Foster parents must be physically, mentally and emotionally stable | `x_foster_parents_physically_mentally_emotionally_stable` (existing custom attribute) | inclusion |
| S7 | The home of the foster parents should have adequate space and basic facilities. | R9 | Home must have adequate space and basic facilities | `x_home_has_adequate_space_and_basic_facilities` (existing custom attribute) | inclusion |
| S8 | The foster care family should be willing to follow rules laid down including making regular visits to a paediatrician, immunization of the child, 1. and maintenance of the child's health records. | R10 | Foster family must be willing to follow rules including paediatrician visits | `x_willing_to_follow_foster_care_rules` (existing custom attribute) | inclusion |
| S9 | The foster care family should be willing to sign an agreement and to return the child to the Child Welfare Committee if directed by the Committee to do so. | R11 | Foster family must be willing to sign agreement and return child if directed | `x_willing_to_sign_agreement_and_return_child` (existing custom attribute) | inclusion |
| S10 | The foster parents should be willing to attend training or orientation programmes on child care and health, etc. | R12 | Foster parents must be willing to attend training or orientation programmes | `x_willing_to_attend_child_care_training` (existing custom attribute) | inclusion |
| S11 | The foster parents should motivate the child to study and be willing to send the child to regular school or vocational training. | R13 | Foster parents must motivate child to study and send to school or vocational training | `x_willing_to_send_child_to_school_or_training` (existing custom attribute) | inclusion |
| S12 | The children who are Beneficiaries of the Dayanand Social Security Scheme (DSSS) of the Directorate of Social Welfare, Government of Goa, shall not be eligible for Foster Care allowances under this scheme. | R3 | Child must not be a beneficiary of DSSS | `x_child_is_dsss_beneficiary` (existing custom attribute) | exclusion (negated/NOT) |
| S13 | Age Group: 14 to 18 years; Amount: ₹ 2,500/- per month | R1 | Child must be below 18 years old | `x_child_below_18_years` (existing custom attribute) | inclusion |

## 130. Matru Jyothi - Financial Assistance For PwD Mothers (scheme_id 155)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant with the following type of disability will be considered under the scheme: Sl. No.Type of DisabilityPercentage of Disability1Blindness80%2Intellectual disability60%3Cerebral Palsy60%4Locomotor disability80%5Muscular dystrophy50%6Mental Illness60%7Multiple disabilities Combination of Deaf-blind- 1st priority, Combination of intellectual disability- 2nd priority, Other combination- 3rd priority50%8Acid attack victims80%9Autism spectrum disorder50%10Low vision70%11Deaf and Hard of hearing70%12Chronic Neurological condition70%13Leprosy cured person80%14Multiple sclerosis60%15Parkinso | R1 | Applicant must have one of the listed disabilities with the specified percentage | `x_has_listed_disability_with_specified_percentage` (existing custom attribute) | inclusion; not in eligibility tree |
| S2 | The applicant should be a native and resident of Kerala State. | R2 | Applicant must be a native and resident of Kerala State | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a native and resident of Kerala State. | R3 | Applicant must be a permanent resident (domicile) of Kerala State | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The applicant should be a differently abled mother. | R4 | Applicant must be a differently abled mother | `x_is_differently_abled_mother` (existing custom attribute) | inclusion |
| S4 | The differently abled mother who has a child less than two years old is eligible to apply under the scheme. | R5 | Applicant must have a child less than two years old | `x_has_child_less_than_two_years_old` (existing custom attribute) | inclusion |
| S5 | The applicant’s annual family income should not exceed ₹1,00,000/-. | R6 | Annual family income must be at most ₹1,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |

## 131. Allowance To Eunuchs Scheme (scheme_id 156)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident/domicile of Haryana State and has been residing in Haryana State for the last 5 years at the time of submission of the application. | R1 | Applicant must be a permanent resident/domicile of Haryana | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S1 | The applicant should be a permanent resident/domicile of Haryana State and has been residing in Haryana State for the last 5 years at the time of submission of the application. | R2 | Applicant must have resided in Haryana for at least 5 years | `years_in_state` (existing registry attribute) | inclusion |
| S2 | The age of the applicant should not be less than 18 years. | R3 | Applicant must be at least 18 years old | `age` → profile field `age` | inclusion |
| S3 | The applicant must give a certificate from the Civil Surgeon in support of being an Eunuch. | R4 | Applicant must be a eunuch with a Civil Surgeon certificate | `x_is_eunuch` (existing custom attribute) | inclusion |
| S4 | The applicant should not be involved in any unlawful activity. | R5 | Applicant must not be involved in any unlawful activity | `x_involved_in_unlawful_activity` (existing custom attribute) | exclusion (negated/NOT) |

## 132. Grant For Purchase Of Tools (HBOCWWB) (scheme_id 157)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The worker should be registered under Haryana Building and Other Construction Workers Welfare Board (HBOCWWB). | R1 | Applicant must be registered with HBOCWWB | `x_registered_with_hbocwwb_board` (existing custom attribute) | inclusion |
| S2 | The registered worker should have minimum one-year regular membership. | R2 | Applicant must have at least one year of regular membership | `x_has_one_year_regular_membership` (existing custom attribute) | inclusion |
| S3 | To avail of the benefits, a worker has to pay the registration fee and add a work experience of a minimum of 90 days of the preceding year. | R3 | Applicant must have 90 days of work experience in the preceding year | `x_engaged_in_construction_work_90_days_year` (existing custom attribute) | inclusion |

## 133. Internship Scheme Of The Ministry Of Labour & Employment (scheme_id 158)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Declaration of Secrecy Interns will be required to furnish to the Ministry of Labour & Employment a declaration of secrecy before reporting for the internship. | R3 | Applicant must furnish a declaration of secrecy before reporting | `x_furnished_declaration_of_secrecy` (existing custom attribute) | inclusion |
| S2 | The applicant should be pursuing law [in the last two years of degree course] or Law Graduates or students pursuing Post Graduation in Law or Research Scholars in Law or pursuing MBA / MSW / MSc / MA enrolled in a recognized University/Institution within India or abroad. | R1 | Applicant must be pursuing law in last two years, be a law graduate, or be pursuing post-graduation/research in law, or be pursuing MBA/MSW/MSc/MA | `x_pursuing_eligible_course` (existing custom attribute) | inclusion |
| S2 | The applicant should be pursuing law [in the last two years of degree course] or Law Graduates or students pursuing Post Graduation in Law or Research Scholars in Law or pursuing MBA / MSW / MSc / MA enrolled in a recognized University/Institution within India or abroad. | R2 | Applicant must be enrolled in a recognized University/Institution within India or abroad | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |

## 134. Indirect Tax Internship Scheme In Central Board Of Indirect Taxes And Customs (CBIC) (scheme_id 159)

Source method: `db_ok` · Logic: `{"op": "any", "items": [{"op": "all", "items": ["R1", "R3", "R4", "R5"]}, {"op": "all", "items": ["R2", "R4", "R5"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | This is a full-time internship and is to be attended physically and the interns are not expected to pursue any other course/work during the tenure of the internship. | R4 | Applicant must not pursue any other course or work during internship | `x_gainfully_employed_anywhere` (existing custom attribute) | exclusion (negated/NOT) |
| S2 | The internship shall take place in Delhi. | R5 | Applicant must attend internship physically in Delhi | `state` → profile field `state` | inclusion |
| S3 | Law students who are pursuing a 3-year LLB course/5-year integrated LLB course. | R1 | Applicant must be a law student pursuing a 3-year LLB or 5-year integrated LLB course | `x_pursuing_law_degree` (existing custom attribute) | inclusion |
| S4 | Law graduates who have completed a 3-year LLB course/5-year integrated LLB course for not more than two years. | R2 | Applicant must be a law graduate who completed LLB within last two years | `x_has_completed_required_qualifying_education` (existing custom attribute) | inclusion |
| S5 | Students who have appeared in the final year/ semester examination on the cutoff date. | R3 | Applicant must have appeared in final year/semester exam on cutoff date | `x_is_final_year_student` (existing custom attribute) | inclusion |

## 135. National Solar Science Fellowship Programme (scheme_id 160)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be Indian or of Indian origin. | R1 | Applicant must be Indian or of Indian origin | `x_is_person_of_indian_origin` (existing custom attribute) | inclusion |
| S2 | The programme is open to all Scientists working in the field of solar energy sciences, engineering, and technology including those currently employed in the Government of India/ State Government/Public Institutions and those who are not currently associated with any public institution but are working in the area and eager to pursue specific research that is beneficial to the Government of India. | R2 | Applicant must be a scientist working in solar energy sciences, engineering, or technology | `x_engaged_in_solar_energy_research` (existing custom attribute) | inclusion |
| S3 | The applicant should possess a doctorate or equivalent in the field of solar sciences/solar engineering, with an outstanding track record and proven leadership qualities in the area of solar energy research with experience of at least ten years including the period spent while undertaking research work for Ph.D. | R3 | Applicant must hold a doctorate or equivalent in solar sciences/solar engineering | `education_level` → profile field `education` | inclusion |
| S3 | The applicant should possess a doctorate or equivalent in the field of solar sciences/solar engineering, with an outstanding track record and proven leadership qualities in the area of solar energy research with experience of at least ten years including the period spent while undertaking research work for Ph.D. | R4 | Applicant must have at least ten years of experience including Ph.D. research period | `x_years_solar_research_experience` (existing custom attribute) | inclusion |
| S4 | M.Tech. or M.S degree holder with good published work and lab/industry experience will also be considered as a special case provided Fellowship Management Committee feels that the proposal submitted by such candidates is worth considering. | R5 | M.Tech. or M.S. degree holder with good published work and lab/industry experience may be considered as a special case | `x_has_mtech_ms_with_published_work_and_experience` (existing custom attribute) | inclusion; not in eligibility tree |
| S5 | The applicant should have an appropriate background in academics and experience in R&D in the area of solar energy and other related areas that are directly or indirectly involved in solar sciences, engineering, and technology. | R6 | Applicant must have appropriate academic background and R&D experience in solar energy and related areas | `x_has_academic_background_and_rd_experience_in_solar_energy` (existing custom attribute) | inclusion |

## 136. National AIDS Control Organisation (NACO) Internship Programme (scheme_id 161)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme is open to students pursuing undergraduate, postgraduate, M.Phil and PhD courses in various disciplines e.g. | R1 | Applicant must be a student pursuing an eligible course | `is_student` (existing registry attribute) | inclusion |
| S2 | Preventive & Social Medicine, Public Health, Health Management, Statistics, Social Sciences etc (the list is only illustrative and not exhaustive) pursuing graduation or post-graduation courses from a recognized and reputed University, who may apply for the internship programme. | R2 | Applicant must study at a recognized and reputed university | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |
| S3 | Candidates whose internship was terminated or those who discontinued before completing the set duration would not be considered for future batches. | R3 | Applicant must not have had a previous internship terminated | `x_previous_internship_terminated` (existing custom attribute) | exclusion (negated/NOT) |

## 137. Incentive To Girls (scheme_id 162)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Under this scheme, to the all those girls students who are pursuing Senior Secondary, Graduation in Agriculture and Post Graduation in Agriculture, financial support will be provided. | R1 | Applicant must be a girl student | `gender` → profile field `gender` | inclusion |
| S1 | Under this scheme, to the all those girls students who are pursuing Senior Secondary, Graduation in Agriculture and Post Graduation in Agriculture, financial support will be provided. | R3 | Applicant must be studying Senior Secondary, Graduation in Agriculture, or Post Graduation in Agriculture | `x_pursuing_eligible_agriculture_course` (existing custom attribute) | inclusion |
| S2 | The student should be a native of Rajasthan. | R2 | Applicant must be a native of Rajasthan | `state` → profile field `state` | inclusion |
| S3 | Girl Students should not have failed in the last year. | R5 | Applicant must not have failed in the last year | `x_failed_in_last_year` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | The incentive amount is not payable to the girl students who leave school, college, or university in the middle of the class session. | R4 | Applicant must not have left school, college, or university mid-session | `x_left_institution_mid_session` (existing custom attribute) | exclusion (negated/NOT) |

## 138. Persons With Disabilities Scheme In Colleges: Financial Assistance To Visually Challenged Teachers (scheme_id 163)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All the visually challenged teachers who are working in colleges in India, which are included under [Sections 2(f) and 12B of the UGC Act](https://www.ugc.gov.in/recogcollege.aspx::text=%20Apart%20from%20inclusion%20of,funds%20from%20the%20Central%20Government.), are covered under the scheme. | R1 | Applicant must be visually challenged | `x_is_visually_challenged` (existing custom attribute) | inclusion |
| S1 | All the visually challenged teachers who are working in colleges in India, which are included under [Sections 2(f) and 12B of the UGC Act](https://www.ugc.gov.in/recogcollege.aspx::text=%20Apart%20from%20inclusion%20of,funds%20from%20the%20Central%20Government.), are covered under the scheme. | R2 | Applicant must be a permanent teacher | `x_is_permanent_teacher` (existing custom attribute) | inclusion |
| S1 | All the visually challenged teachers who are working in colleges in India, which are included under [Sections 2(f) and 12B of the UGC Act](https://www.ugc.gov.in/recogcollege.aspx::text=%20Apart%20from%20inclusion%20of,funds%20from%20the%20Central%20Government.), are covered under the scheme. | R3 | Applicant's college must be included under Sections 2(f) and 12B of the UGC Act | `x_college_included_under_ugc_sections_2f_12b` (existing custom attribute) | inclusion |
| S1 | All the visually challenged teachers who are working in colleges in India, which are included under [Sections 2(f) and 12B of the UGC Act](https://www.ugc.gov.in/recogcollege.aspx::text=%20Apart%20from%20inclusion%20of,funds%20from%20the%20Central%20Government.), are covered under the scheme. | R4 | Applicant's college must be located in India | `x_college_located_in_india` (existing custom attribute) | inclusion |

## 139. Devnarayan Pre-Matric Scholarship Scheme (scheme_id 164)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Extremely Backward Class Pre-Matric Scholarship Scheme has been implemented on the lines of the pre-matric scholarship scheme being given to Scheduled Caste and Scheduled Tribe students for classes 6th to 10th of very backward classes. | R5 | Applicant must be studying in classes 6 to 10 | `x_pursuing_pre_matric_education` (existing custom attribute) | inclusion |
| S2 | The students should be a native of Rajasthan state. | R1 | Applicant must be a native of Rajasthan state | `state` → profile field `state` | inclusion |
| S3 | Applicant students should belong to the following Other Backward Classes, that must have been issued by Tehsildar or a higher-level revenue officer. | R2 | Applicant must belong to specified OBC categories | `social_category` → profile field `caste` | inclusion |
| S3 | Applicant students should belong to the following Other Backward Classes, that must have been issued by Tehsildar or a higher-level revenue officer. | R3 | Applicant must have caste certificate from Tehsildar or higher revenue officer | `has_caste_certificate` (existing registry attribute) | inclusion |
| S4 | The annual income of the parents/guardian of the applicant from all sources (including the candidate's own income, if any) should be up to Rs.2,00,000 (Rupees two lakh). | R4 | Annual family income must be up to Rs 2,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | An employed student who studies as a full-time student by taking leave without pay during the entire course will be eligible for the scholarship. | R7 | Employed students must study full-time on leave without pay | `x_employed_or_helping_parent_during_studies` (existing custom attribute) | inclusion |
| S6 | Students who are not getting any kind of scholarship or allowance for study from central, state / public sources. | R6 | Applicant must not receive any other scholarship or allowance | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |

## 140. Summer Internship Scheme Of DGFT (scheme_id 165)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "V1", "V2", "V3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Duration The duration of the internship will be for a maximum period of 2 months. | V1 | The duration of the internship will be for a maximum period of 2 months. | verbatim question (`__condition__`) | inclusion |
| S2 | Declaration of Secrecy Interns are required to furnish to this Directorate a declaration of Secrecy before the commencement of the internship. | R7 | Applicant must furnish a declaration of secrecy before internship commencement | `x_furnished_declaration_of_secrecy` (existing custom attribute) | inclusion |
| S3 | The applicant should be an Indian national. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S4 | The applicant should be pursuing their studies from India or abroad. | R2 | Applicant must be currently pursuing studies from India or abroad | `x_currently_pursuing_studies_india_or_abroad` (existing custom attribute) | inclusion |
| S5 | The applicant should have an excellent academic record. | R3 | Applicant must have an excellent academic record | verbatim question (`__condition__`) | inclusion |
| S6 | The applicant should possess a graduation degree in Public Policy/Economics/Finance/Management/Law. | R4 | Applicant must possess a graduation degree in Public Policy, Economics, Finance, Management, or Law | `x_graduation_degree_in_specified_fields` (existing custom attribute) | inclusion |
| S7 | The applicant should have secured at least 60% marks in the graduation degree. | R5 | Applicant must have secured at least 60% marks in graduation degree | `x_graduation_marks_percent` (existing custom attribute) | inclusion |
| S8 | The applicant should have pursued graduation from one of the following institutions - a) National Schools of Law b) Central Universities c) AICTE recognized Financial/Economics Institutions d) Recognized National Management Institutes e) Foreign Universities f) Institutions of excellence | R6 | Applicant must have pursued graduation from specified institution types | `x_graduation_from_specified_institution_types` (existing custom attribute) | inclusion |
| S9 | Logistics Support Necessary logistics support will be provided to the intern taking into account the functional requirements. | V2 | Necessary logistics support will be provided to the intern taking into account the functional requirements. | verbatim question (`__condition__`) | inclusion |
| S10 | Interested students can email their scanned applications in the [prescribed proforma](https://content.dgft.gov.in/Website/dgftprod/b8579059-d633-46b4-a3d9-e1124ccf4b7a/DGFT%20Internship%202023-24%20(2).pdf) along with their CVs to: internship-dgft@gov.in | V3 | Interested students can email their scanned applications in the prescribed proforma | verbatim question (`__condition__`) | inclusion |

## 141. Widow B.Ed Scheme-Rajasthan (scheme_id 166)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The state government of Rajasthan reimburses the course fees for B.Ed. in teacher training institutions for widows or abandoned women who enroll in the program, providing them with much-needed support. | R4 | Applicant must be a widow or abandoned woman | `marital_status` → profile field `marital_status` | inclusion |
| S2 | It is mandatory for the candidate to be of Rajasthan origin. | R1 | Applicant must be of Rajasthan origin | `x_is_of_goan_origin` (existing custom attribute) | inclusion |
| S3 | Only women taking B.Ed training will be made beneficiaries. | R2 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S4 | Applicants must be regular students of the B.Ed training program from any government and recognized private institute in Rajasthan. | R3 | Applicant must be a regular B.Ed student | `x_has_regular_admission` (existing custom attribute) | inclusion |
| S5 | Women who have obtained a B.Ed degree earlier by taking admission in B.Ed course will be ineligible. | R5 | Applicant must not already hold a B.Ed degree | `education_level` → profile field `education` | exclusion (negated/NOT) |
| S6 | 75 percent attendance of women in the concerned institute will be mandatory. | R6 | Applicant must maintain 75 percent attendance | `x_attendance_percent` (existing custom attribute) | inclusion |
| S7 | The female candidate should not be a beneficiary of any other scholarship or equivalent scheme of the Government. | R7 | Applicant must not receive any other scholarship | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |

## 142. Vijayamritham Scheme - Cash Award For Meritorious Children With Disabilities (scheme_id 167)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "GEO_SCHEME"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme “Vijayamritham Scheme - Cash Award for Meritorious Children with Disabilities” was launched by the Department of Social Justice, Government of Kerala. | GEO_SCHEME | Applicant must live in Kerala | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a differently abled student. | R1 | Applicant must be a differently abled student | `is_disabled` → profile field `is_disabled` | inclusion |
| S3 | The applicant should have a 40% disability or more. | R2 | Certified disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S4 | The applicant must complete their studies in the educational institutions within the State of Kerala. | R3 | Studies must be completed in educational institutions within Kerala | `x_studies_completed_in_kerala_institution` (existing custom attribute) | inclusion |
| S5 | The differently abled students who have secured high marks in Degree/ Equivalent courses, Post Graduate & Professional courses are eligible to apply under the scheme. | R4 | Applicant must have secured high marks in Degree/Equivalent, Post Graduate or Professional courses | `x_secured_high_marks_in_degree_pg_or_professional_course` (existing custom attribute) | inclusion |
| S6 | The students who have secured 60% marks for Arts subjects, 80% marks for Science subject and 60 % & above for Post-Graduation & Professional Courses. | R5 | Marks must be at least 60% for Arts, 80% for Science, or 60% and above for Post-Graduation/Professional courses | verbatim question (`__condition__`) | inclusion |
| S7 | The applicants must have passed the courses from Government / Aided Colleges/ Other Affiliated Institutions (Parallel Colleges, Distance Education Centers). | R6 | Course must have been passed from Government/Aided colleges or other affiliated institutions | `x_passed_course_from_government_aided_or_affiliated_institution` (existing custom attribute) | inclusion |
| S8 | The applicants must have passed the examination in the first attempt. | R7 | Examination must have been passed in the first attempt | `x_passed_examination_first_attempt` (existing custom attribute) | inclusion |
| S9 | Note: If two or more students have the same eligibility then priority must be given to a student with a higher disability percentage. | R8 | Tie-break priority goes to the student with a higher disability percentage | verbatim question (`__condition__`) | inclusion; not in eligibility tree |

## 143. Moovalur Ramamirtham Ammaiyar Ninaivu Marriage Assistance Scheme-1 (scheme_id 168)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6"]}, "R7", "GEO_SCHEME"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme is implemented by the Social Welfare Department, Govt. of Tamil Nadu. | GEO_SCHEME | Applicant must live in Tamil Nadu | `state` → profile field `state` | inclusion |
| S2 | This scheme is only applicable for the marriage conducted from 17th May 2011 onwards. | R1 | Marriage must be conducted on or after 17 May 2011 | `x_marriage_on_or_after_17_may_2011` (existing custom attribute) | inclusion |
| S3 | The annual income of the family of the applicant should not exceed ₹72,000/-. | R2 | Annual family income must be at most ₹72,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | The girl should be of the legal marriage age, i.e. 18 years or above. | R3 | Bride must be at least 18 years old | `x_bride_age` (existing custom attribute) | inclusion |
| S5 | The boy should be of the legal marriage age, i.e. 21 years or above. | R4 | Groom must be at least 21 years old | `x_groom_age` (existing custom attribute) | inclusion |
| S6 | The girl should have studied upto 10th Standard. | R5 | Bride must have studied up to 10th Standard | `x_bride_studied_up_to_10th_standard` (existing custom attribute) | inclusion |
| S7 | As a special case, a bride from the Scheduled Tribe community, with a minimum education of 5th Standard, can also avail of this scheme. | R6 | ST bride with at least 5th Standard education is an alternative to the 10th Standard condition | `x_st_bride_min_5th_standard_education` (existing custom attribute) | inclusion |
| S8 | Only one girl from a family is eligible. | R7 | No other girl from the family may already be eligible under the scheme | `x_another_girl_from_family_eligible_under_scheme` (existing custom attribute) | exclusion (negated/NOT) |

## 144. TEC Internship Scheme (scheme_id 169)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4", "R5"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a citizen of India. | R1 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should be studying at a recognized university in India or abroad. | R2 | Applicant must study at a recognized university in India or abroad | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |
| S3 | The applicant should be studying in the 3rd/ 4th year (Final or pre-final year) in Bachelor's Degree course in Electronics/ Communications/ Telecommunication/ Radio/ Information Technology/ Computers / Electrical Engineering or related discipline and secured a minimum of 60% marks. | R3 | Applicant must be in 3rd/4th year Bachelor's in eligible discipline with 60% marks | `x_pursuing_eligible_course` (existing custom attribute) | inclusion |
| S4 | OR The applicant should have completed the Bachelor's Degree course in Electronics/ Communications/ Telecommunication/ Radio/ Information Technology/ Computers/ Electrical Engineering or a related discipline course in the last year with a minimum of 60% marks. | R4 | Applicant must have completed Bachelor's in eligible discipline in last year with 60% marks | `x_has_bachelors_degree_concerned_field_10_plus_2_plus_4` (existing custom attribute) | inclusion |
| S5 | OR The applicant should have completed Post Graduate/Master's Degree courses in Electronics/ Communications/ Telecommunication/ Radio/ Information Technology/ Computers/ Electrical Engineering or related discipline courses in the last year with minimum 60% marks. | R5 | Applicant must have completed Post Graduate/Master's in eligible discipline in last year with 60% marks | `education_level` → profile field `education` | inclusion |

## 145. Financial Assistance to Purchase/Construct New Fishing Craft less than 26 feet for Fishing in Inland Waters of Goa (scheme_id 170)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a traditional fisherman by birth or profession. | R1 | Applicant must be a traditional fisherman by birth or profession | `is_fisherman` (existing registry attribute) | inclusion |
| S2 | The applicant should be a resident of Goa. | R2 | Applicant must be a resident of Goa | `state` → profile field `state` | inclusion |
| S3 | The Fishing Canoe should be registered with the Department of Captain of Ports, Government of Goa. | R3 | Fishing canoe must be registered with Department of Captain of Ports | `x_canoe_registered_with_captain_of_ports` (existing custom attribute) | inclusion |

## 146. Financial Assistance to Purchase Outboard Motor of 2HP to 5 HP for Fitting to the Fishing Canoe (scheme_id 171)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a traditional fisherman by birth or profession. | R1 | Applicant must be a traditional fisherman by birth or profession | `occupation` → profile field `occupation` | inclusion |
| S2 | The applicant should be a resident of Goa. | R2 | Applicant must be a resident of Goa | `state` → profile field `state` | inclusion |
| S3 | The applicant's Fishing Canoe should be registered with the Department of Captain of Ports, Government of Goa. | R3 | Applicant's fishing canoe must be registered with the Department of Captain of Ports, Government of Goa | `x_canoe_registered_with_captain_of_ports` (existing custom attribute) | inclusion |

## 147. Vocational Education and Training Loan Scheme (scheme_id 172)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The person should be from the target group of NSKFDC. | R1 | Applicant must belong to NSKFDC target group | `x_is_nskfdc_target_group` (existing custom attribute) | inclusion |
| S2 | The person should have secured admission in a course run or supported by a Ministry, Department, or Organization of the Government or a company, society, or organization supported by the National Skill Development Corporation or State Skill Missions/State Skill Corporations, preferably leading to a Certificate/Diploma/Degree etc. | R2 | Applicant must have secured admission in an eligible course | `x_has_secured_admission_in_eligible_course` (existing custom attribute) | inclusion |
| S3 | Age Eligibility The candidate should attain a minimum age of 18 years on completion of the course. | R3 | Applicant must be at least 18 years old on course completion | `age` → profile field `age` | inclusion |
| S4 | The upper age limit is up to 50 years. | R4 | Applicant must be at most 50 years old | `age` → profile field `age` | inclusion |

## 148. Swami Vivekananda Merit-cum-Means Scholarship (scheme_id 173)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R6", "R8", "R9", "R10", "R11"]}, "R12", "R5", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme benefits students studying at under Graduate level in Science/Arts/Commerce, Engineering, Medical and Technical / Professional courses, Post Graduate level students pursuing Science/Arts/Commerce & Technical/Management. | R3 | Must be studying in an eligible course at HS, Diploma, UG, PG, or Research level | `x_pursuing_eligible_course` (existing custom attribute) | inclusion |
| S2 | Student must be a domicile of West Bengal. | R1 | Applicant must be a domicile of West Bengal | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | Applicant family annual income must not more than ₹ 2,50,000/-. | R2 | Family annual income must not exceed ₹2,50,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | Minimum 60% marks in the Madhyamik Pariksha exam. | R4 | HS applicants need 60% marks in Madhyamik Pariksha | `exam_percentage` (existing registry attribute) | inclusion |
| S5 | Only students from the West Bengal Board of Secondary Education are eligible. - Diploma Courses: 1. | R5 | HS applicants must be from West Bengal Board of Secondary Education | `x_enrolled_in_state_selected_school` (existing custom attribute) | inclusion |
| S6 | Minimum 60% marks in the qualifying exam (excluding optional subjects). | R6 | Diploma applicants need 60% marks in qualifying exam | `exam_percentage` (existing registry attribute) | inclusion |
| S7 | Courses must be approved by AICTE/PCI/CoA and affiliated to WBSCT&VE&SD. | R7 | Diploma courses must be AICTE/PCI/CoA approved and WBSCT&VE&SD affiliated | `x_studying_in_aicte_approved_degree_diploma` (existing custom attribute) | inclusion |
| S8 | Minimum 60% marks in aggregate in the HS exam conducted by WBCHSE/Madrasha Siksha Parishad. | R8 | UG applicants need 60% aggregate marks in HS exam | `exam_percentage` (existing registry attribute) | inclusion |
| S9 | Minimum 53% marks in the Honours subject at the graduation level. | R9 | PG applicants need 53% marks in Honours subject at graduation | `exam_percentage` (existing registry attribute) | inclusion |
| S10 | Kanyashree scholarship recipients (married/unmarried) pursuing PG in Science, Arts, and Commerce with a minimum 45% in their undergraduate degree are eligible. | R10 | Kanyashree PG recipients need 45% in undergraduate degree | `exam_percentage` (existing registry attribute) | inclusion |
| S11 | Full-time M.Phil. or Ph.D. research scholars registered after April 1, 2017, are eligible (up to a maximum of 2 years for M.Phil. and 4 years for Ph.D.). | R11 | Research scholars must be full-time M.Phil. or Ph.D. registered after April 1, 2017 | `x_pursuing_regular_fulltime_mphil_phd` (existing custom attribute) | inclusion |
| S12 | Financial assistance stops for NET-LS scholars upon their appointment as teachers | R12 | NET-LS scholars lose assistance upon appointment as teachers | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |

## 149. Prime Minister’s Fellowship for Doctoral Research (scheme_id 174)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be Indian. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should be a full-time PhD scholar in any recognized Indian university/institute/research laboratory. | R2 | Applicant must be a full-time PhD scholar | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |
| S3 | The scholar’s PhD registration date should not be more than 14 months from the date of submission of application i.e. the applicant should apply within 14 months of PhD admission/registration whichever date is earlier. | R3 | PhD registration must be within 14 months of application | `x_new_phd_scholar_after_notification` (existing custom attribute) | inclusion |
| S4 | The applicant should have a valid industry partner who should be ready to support the research project financially as well as provide guidance and mentorship. | R4 | Applicant must have a valid industry partner | `x_has_mentor_or_guide` (existing custom attribute) | inclusion |
| S5 | The applicant should not draw any other fellowship after the selection. | R5 | Applicant must not draw any other fellowship after selection | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |

## 150. SERB International Research Experience (scheme_id 175)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R4", "R5"]}, "R3", "R6", {"op": "any", "items": ["R7", "R8"]}, "R9", "R10", "R11"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme is open to Indian nationals only. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Applicant should have a Ph.D. degree in the area of Science and Engineering from recognized institutions in India. | R2 | Applicant must hold a Ph.D. degree in Science and Engineering from a recognized institution in India | `x_has_phd_in_science_or_engineering_from_recognized_indian_institution` (existing custom attribute) | inclusion |
| S3 | The applicant must hold a permanent position in any Indian research and academic institution. | R3 | Applicant must hold a permanent position in an Indian research and academic institution | `x_holds_permanent_position_in_indian_research_or_academic_institution` (existing custom attribute) | inclusion |
| S4 | Applicants having MBBS/MD degrees and Veterinary doctors are also eligible to apply. | R4 | Applicant must hold an MBBS/MD degree or be a Veterinary doctor | `x_has_mbbs_md_degree_or_is_veterinary_doctor` (existing custom attribute) | inclusion |
| S5 | Applicants having a Teachers Associateship for Research Excellence (TARE) award are also eligible to apply. | R5 | Applicant must hold a Teachers Associateship for Research Excellence (TARE) award | `x_has_tare_award` (existing custom attribute) | inclusion |
| S6 | Applicant must submit a letter of support from the overseas host institution along with the application. | R6 | Applicant must submit a letter of support from the overseas host institution | `x_has_letter_of_support_from_overseas_host_institution` (existing custom attribute) | inclusion |
| S7 | The age limit for applying under this scheme shall be 40 years (as of the date of submission of application). | R7 | Applicant age must be less than 40 years | verbatim question (`__condition__`) | inclusion |
| S8 | Age relaxation of 5 years will be given to applicants belonging to SC/ST/OBC/physically challenged and women categories. | R8 | Applicant age must be less than 45 years if belonging to SC/ST/OBC/physically challenged or women categories | verbatim question (`__condition__`) | inclusion |
| S9 | Applicant must submit the endorsement letter duly signed by the head of the organization/ institute where the applicant is employed. | R9 | Applicant must submit an endorsement letter signed by the head of the employing organization/institute | `x_has_endorsement_letter_from_head_of_organization` (existing custom attribute) | inclusion |
| S10 | The candidate should also submit a letter of approval of the research plan from the host. | R10 | Applicant must submit a letter of approval of the research plan from the host | `x_has_letter_of_approval_of_research_plan_from_host` (existing custom attribute) | inclusion |
| S11 | The candidates selected under this programme should commence their research in an overseas institution within one month from the date of the offer letter, and if not, the offer will be automatically withdrawn and no correspondence will be entertained thereafter. | R11 | Selected candidate must commence research in an overseas institution within one month from the date of the offer letter | verbatim question (`__condition__`) | inclusion |

## 151. Grant Of Retention Scholarship to Scheduled Caste Girl Students (scheme_id 176)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R5"]}, "R6", "R7", "V1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Under the scheme, the scholarship is provided to the girl students who belong to the Scheduled Caste Community and studying in I Standard to V Standard in both Government and Government recognized private educational institutions in the Union Territory of Puducherry. | R1 | Applicant must be a Scheduled Caste girl student studying in I Standard to V Standard | `social_category` → profile field `caste` | inclusion |
| S1 | Under the scheme, the scholarship is provided to the girl students who belong to the Scheduled Caste Community and studying in I Standard to V Standard in both Government and Government recognized private educational institutions in the Union Territory of Puducherry. | R2 | Applicant must be a girl student | `gender` → profile field `gender` | inclusion |
| S1 | Under the scheme, the scholarship is provided to the girl students who belong to the Scheduled Caste Community and studying in I Standard to V Standard in both Government and Government recognized private educational institutions in the Union Territory of Puducherry. | R3 | Applicant must be studying in I Standard to V Standard | `x_studying_in_class_1_to_5` (existing custom attribute) | inclusion |
| S2 | All the Scheduled Caste Girls Students of the Union Territory of Puducherry are eligible for the scholarship. | V1 | All the Scheduled Caste Girls Students of the Union Territory of Puducherry are eligible for the scholarship. | verbatim question (`__condition__`) | inclusion |
| S3 | The concession envisaged under the scheme will be granted to Scheduled Caste Girls Students who are native of the Union Territory of Puducherry or are residing in the Union Territory of Puducherry for a continuous period of not less than five years. | R4 | Applicant must be native of Puducherry or residing there for at least 5 years | `state` → profile field `state` | inclusion |
| S3 | The concession envisaged under the scheme will be granted to Scheduled Caste Girls Students who are native of the Union Territory of Puducherry or are residing in the Union Territory of Puducherry for a continuous period of not less than five years. | R5 | Applicant must have resided in Puducherry for at least 5 continuous years if not native | `years_in_state` (existing registry attribute) | inclusion |
| S4 | The concession will be granted to the Scheduled Caste Girls Students studying from I Standard to V Standard either in Government or private recognized educational institutions. | R7 | Applicant must study in a Government or private recognized educational institution | `institution_type` → profile field `institution_type` | inclusion |
| S5 | Annual income of the parent guardian shall not exceed ₹24000/-. | R6 | Parent/guardian annual income must not exceed ₹24,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |

## 152. Award of Adhoc Merit Grant (Special Incentive) to Scheduled Caste Students (scheme_id 177)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All the students belonging to the Scheduled Caste who secured 65% and above marks in the 10th Standard/Matriculation/SSLC Board of Examination shall be eligible for the award. | R1 | Applicant must belong to the Scheduled Caste | `social_category` → profile field `caste` | inclusion |
| S1 | All the students belonging to the Scheduled Caste who secured 65% and above marks in the 10th Standard/Matriculation/SSLC Board of Examination shall be eligible for the award. | R2 | Applicant must have secured 65% or above marks in 10th Standard/Matriculation/SSLC Board Examination | `exam_percentage` (existing registry attribute) | inclusion |
| S2 | The student should be a permanent resident of the Union Territory of Puducherry by virtue of birth or continuous residence in the Union Territory of Puducherry for not less than five years. | R3 | Applicant must be a permanent resident of Puducherry by birth or five years continuous residence | `x_native_of_puducherry_by_birth_or_five_years_residence` (existing custom attribute) | inclusion |
| S3 | The student should pursue his/her higher studies in a recognized university/college/institution. | R4 | Applicant must pursue higher studies in a recognized university/college/institution | `x_is_college_student_at_ugc_recognized_institution` (existing custom attribute) | inclusion |

## 153. Financial Assistance To Purchase Singel Net / Small Rampon Net & Its Accessories (scheme_id 178)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a traditional fisherman by birth or profession. | R1 | Applicant must be a traditional fisherman by birth or profession | `occupation` → profile field `occupation` | inclusion |
| S2 | The applicant should be a resident of Goa. | R2 | Applicant must be a resident of Goa | `state` → profile field `state` | inclusion |
| S3 | The Fishermen should belong to the OBC (Kharvi) Community. | R3 | Applicant must belong to the OBC (Kharvi) Community | `social_category` → profile field `caste` | inclusion |
| S4 | The grandfather/grandmother of the fishermen should be resident(s) of Goa. | R4 | Applicant's grandfather or grandmother must be resident(s) of Goa | `x_grandparent_is_goa_resident` (existing custom attribute) | inclusion |
| S5 | The fishermen shall not possess registered fishing canoes or fishing trawlers. | R5 | Applicant must not possess registered fishing canoes or trawlers | `x_has_registered_fishing_canoe_or_trawler` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Only one household family member can avail of the benefit under this scheme. | R6 | Only one household family member can avail the benefit | `x_one_person_per_family` (existing custom attribute) | inclusion |

## 154. Technology Fellowship and Patent Promotion Scheme (scheme_id 179)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a technology educator in a technical educational institute in Goa. | R1 | Applicant must be a technology educator in a technical educational institute in Goa | `x_is_technology_educator_in_goa_institute` (existing custom attribute) | inclusion |

## 155. Coffee Development Programme in North Eastern Region: Quality Upgradation / Certification: Drying Yards (scheme_id 180)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a tribal grower. | R1 | Applicant must be a tribal grower | `social_category` → profile field `caste` | inclusion |
| S2 | The applicant should not have availed of the benefits during the XII plan. | R2 | Applicant must not have availed benefits during the XII plan | `x_availed_benefits_during_xii_plan` (existing custom attribute) | exclusion (negated/NOT) |

## 156. Abdul Kalam Technology Innovation National Fellowship (scheme_id 181)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Department of Science and Technology (DST) in association with the Indian National Academy of Engineering (INAE) launched a Fellowship in the year 2017, named “Abdul Kalam Technology Innovation National Fellowship” to recognize, encourage, support, and promote translational research in engineering by Indian Nationals working in public funded institutions in the country, so as to transfer fundamental research output in viable technological products/devices/components/processes. | R4 | Applicant must work in a publicly funded institution | `institution_type` → profile field `institution_type` | inclusion |
| S2 | The scheme is applicable to Indian nationals working in India in various capacities of engineering profession in publicly funded institutions. | R1 | Applicant must be an Indian national or an Overseas Citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The scheme is applicable to Indian nationals working in India in various capacities of engineering profession in publicly funded institutions. | R2 | Applicant must work in India | `state` → profile field `state` | inclusion |
| S2 | The scheme is applicable to Indian nationals working in India in various capacities of engineering profession in publicly funded institutions. | R3 | Applicant must work in the engineering profession | `occupation` → profile field `occupation` | inclusion |
| S3 | The applicant should possess adequate professional qualifications and hold at least a bachelor’s degree with a proven outstanding track record in innovation or technology development. | R5 | Applicant must hold at least a bachelor's degree | `education_level` → profile field `education` | inclusion |
| S4 | This applicant should have a minimum of five (5) years of service left in the parent organization as of the date of the award. | R6 | Applicant must have at least five years of service left | `x_years_service_remaining` (existing custom attribute) | inclusion |
| S5 | The applicant should not be holding any other fellowship and in the event of selection, he/she will have to opt for only one of the fellowships. | R7 | Applicant must not hold any other fellowship | `x_holding_any_other_post` (existing custom attribute) | exclusion (negated/NOT) |

## 157. Long Term Fellowship under the Human Resource Development Programme for Health Research (scheme_id 182)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Only Indian citizens working in Indian institutes are eligible. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S1 | Only Indian citizens working in Indian institutes are eligible. | R2 | Applicant must work in an Indian institute | `x_works_in_indian_institute` (existing custom attribute) | inclusion |
| S2 | Having M.D./ M.S./ M.D.S. or MBBS/BDS/ MVSc./ M.Sc./ M.Pharma/ M.Tech or equivalent with Ph.D. in a topic related to health/ medical research. | R3 | Applicant must hold an eligible medical or health research degree | `x_holds_eligible_medical_degree` (existing custom attribute) | inclusion |
| S3 | The faculty should have at least three years of experience in the institute as a regular employee. | R4 | Applicant must be regular faculty with at least three years experience | `x_regular_faculty_three_years_experience` (existing custom attribute) | inclusion |
| S4 | Candidate should be below 45 years of age as of the last date of receipt of application. | R5 | Applicant must be below 45 years of age | `age` → profile field `age` | inclusion |
| S5 | They should not have availed any fellowship of the duration of one month or above duration from any of the agencies of the Government of India/State Government for the same subject of training/research project. | R6 | Applicant must not have availed a government fellowship of one month or more for the same subject | `x_availed_govt_fellowship_same_subject` (existing custom attribute) | exclusion (negated/NOT) |

## 158. Coffee Development Programme in North Eastern Region: Quality Upgradation / Certification: Supply of Baby Pulpers (scheme_id 183)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a tribal grower. | R1 | Applicant must be a tribal grower | `is_tribal` → profile field `is_tribal` | inclusion |
| S2 | The applicant is eligible for only one unit. | R3 | Applicant is eligible for only one unit | `x_one_unit_per_applicant` (existing custom attribute) | inclusion |
| S3 | Those who have availed of benefits during the XII plan are not eligible. | R2 | Applicant must not have availed benefits during the XII plan | `x_availed_benefits_during_xii_plan` (existing custom attribute) | exclusion (negated/NOT) |

## 159. Swatantrata Sainik Samman Pension Scheme (scheme_id 184)

Source method: `db_ok` · Logic: `{"op": "all", "items": [{"op": "any", "items": [{"op": "all", "items": ["R1", "R2"]}, {"op": "all", "items": ["R1", "R3"]}, {"op": "all", "items": ["R1", "R4"]}, {"op": "all", "items": ["R1", "R5"]}, {"op": "all", "items": ["R1", "R6"]}, {"op": "all", "items": ["R1", "R7"]}, {"op": "all", "items": ["R1", "R8"]}, {"op": "all", "items": ["R1", "R9"]}, {"op": "all", "items": ["R10", "R11"]}]}, "R12", "R13"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | In the case of unmarried daughters, pension ceases immediately after they are married or become otherwise independent. | R12 | Unmarried daughters' pension ceases immediately after marriage or becoming independent | `x_unmarried_daughter_married_or_independent` (existing custom attribute) | exclusion (negated/NOT) |
| S2 | In the case of death of a pensioner his/her heirs though otherwise eligible for pension will not automatically succeed to such a pension. They shall have to apply afresh with proof of the pensioner | R13 | Heirs of deceased pensioner must apply afresh with proof; no automatic succession | `x_heir_applying_afresh_with_proof` (existing custom attribute) | inclusion |
| S3 | (a) A person who had suffered a minimum imprisonment of six months in the mainland jails before Independence. 1. However, ex-INA personnel will be eligible for pension if the imprisonment/detention suffered by them was outside India. 1. The minimum period of actual imprisonment for pension eligibility has been reduced to three months, in the case of women and SC/ST freedom fighters from 01.08.1980. Explanation | R1 | Applicant must be a freedom fighter as defined by the scheme | `x_is_freedom_fighter` (existing custom attribute) | inclusion |
| S4 | (a) A person who had suffered a minimum imprisonment of six months in the mainland jails before Independence. | R2 | Minimum imprisonment of six months in mainland jails before Independence | `x_imprisonment_months` (existing custom attribute) | inclusion |
| S5 | However, ex-INA personnel will be eligible for pension if the imprisonment/detention suffered by them was outside India. | R3 | Ex-INA personnel eligible if imprisonment/detention was outside India | `x_ex_ina_personnel_imprisoned_outside_india` (existing custom attribute) | inclusion |
| S6 | The minimum period of actual imprisonment for pension eligibility has been reduced to three months, in the case of women and SC/ST freedom fighters from 01.08.1980. | R4 | Women and SC/ST freedom fighters need minimum three months imprisonment from 01.08.1980 | `x_imprisonment_months` (existing custom attribute) | inclusion |
| S7 | For the purpose of granting Samman pension, the family includes (if the freedom fighter is not alive) mother, father, widower/widow if he/she has not since remarried, and unmarried daughters. | R10 | Eligible dependent: mother, father, widower/widow not remarried, or unmarried daughters | `x_eligible_dependent_of_freedom_fighter` (existing custom attribute) | inclusion |
| S8 | Not more than one eligible dependent can be granted a pension and in the event of availability of more than one dependent the sequence of eligibility will be widow/widower, unmarried daughters, mother and father. | R11 | Only one eligible dependent can be granted pension; priority: widow/widower, unmarried daughters, mother, father | `x_only_one_dependent_pension_priority` (existing custom attribute) | inclusion |
| S9 | (b) A person who remained underground for more than six months provided he was: 1. a proclaimed offender; or 2. one on whom an award for arrest/head was announced; or 3. one for whose detention order was issued but not served. | R5 | Remained underground for more than six months as proclaimed offender or with award for arrest or detention order issued but not served | `x_remained_underground_six_months` (existing custom attribute) | inclusion |
| S10 | (c) A person interned in his home or externed from his district provided the period of internment/externment was six months or more. | R6 | Interned in home or externed from district for six months or more | `x_interned_or_externed_six_months` (existing custom attribute) | inclusion |
| S11 | (d) A person whose property was confiscated or attached and sold due to participation in the freedom struggle. | R7 | Property confiscated or attached and sold due to participation in freedom struggle | `x_property_confiscated_freedom_struggle` (existing custom attribute) | inclusion |
| S12 | (e) A person who became permanently incapacitated during firing or lathi charge. | R8 | Permanently incapacitated during firing or lathi charge | `x_permanently_incapacitated_firing_lathi_charge` (existing custom attribute) | inclusion |
| S13 | (f) A person who lost his job (Central or State Government) and thus means of livelihood for participation in the national movement. | R9 | Lost job in Central or State Government due to participation in national movement | `x_lost_government_job_national_movement` (existing custom attribute) | inclusion |

## 160. ICMR- Post Doctoral Fellowship (scheme_id 185)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R7", "R8", {"op": "any", "items": ["R4", "R5", "R6"]}, "R_GUIDE"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | ICMR-PDF is open to Indian nationals only. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Fresh PhDs/MD/MS within three years of completing their Ph.D./MD/MS degree (awarded) as on the last date of the application and also those who have received their provisional Ph.D./MD/MS degree can apply. | R2 | Applicant must hold a PhD, MD or MS degree | `education_level` → profile field `education` | inclusion |
| S2 | Fresh PhDs/MD/MS within three years of completing their Ph.D./MD/MS degree (awarded) as on the last date of the application and also those who have received their provisional Ph.D./MD/MS degree can apply. | R3 | Degree must have been completed within three years of the last application date | `x_years_since_phd_awarded` (existing custom attribute) | inclusion |
| S3 | The Post-Doctoral proposed research work should be the continuation of the Ph.D. or MD/MS research work. If not, then the application will not be considered. | R7 | Proposed research must continue PhD or MD/MS work | `x_proposed_research_continues_phd_work` (existing custom attribute) | inclusion |
| S4 | The maximum age limit is 32 years, relaxable up to 5 years in case of SC/ST/OBC/PH and women candidates, as on the last date of application. | R4 | Applicant must be 32 years or younger | `age` → profile field `age` | inclusion |
| S4 | The maximum age limit is 32 years, relaxable up to 5 years in case of SC/ST/OBC/PH and women candidates, as on the last date of application. | R5 | Age may be relaxed up to 5 years for SC/ST/OBC/PH and women | `age` → profile field `age` | inclusion; conditional on x_age_relaxation_5y_applicable is_true None |
| S5 | For deserving candidates age can be relaxed maximum up to a maximum of 3 years based on earlier work done, publications, awards, etc. along with the request by the sponsoring Director/Director-in-Charge. | R6 | Age may be relaxed up to 3 years for deserving candidates | `age` → profile field `age` | inclusion; conditional on x_deserving_age_relaxation_candidate is_true None |
| S6 | The PDF Guide should have the minimum designation of Scientist-C grade. | R_GUIDE | PDF Guide must hold at least Scientist-C grade | `x_pdf_guide_scientist_c_or_above` (existing custom attribute) | inclusion |
| S7 | : Applications received without the recommendation of the Director /Officer-in-charge of the sponsoring ICMR institutes/centers will not be considered. | R8 | Application must be routed through a sponsoring ICMR Institute/Centre | `x_application_sponsored_by_institution` (existing custom attribute) | inclusion |

## 161. Safai Karmakar Bahay Rogi Chikitsa Sahayata Yojana (scheme_id 186)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Safai Worker must be registered Unorganized worker of State Social Security Board. | R1 | Applicant must be a registered unorganized worker of the State Social Security Board | `x_registered_with_state_social_security_board` (existing custom attribute) | inclusion |
| S2 | Safai worker must be between 18 to 60 years. | R2 | Applicant must be between 18 and 60 years old | `age` → profile field `age` | inclusion |
| S3 | Family members details must be mentioned in the registration card. | R3 | Family members details must be mentioned in the registration card | `x_family_members_in_registration_card` (existing custom attribute) | inclusion |
| S4 | The benefit of the scheme will be available only up to two children. | R4 | Benefits are available only up to two children | `num_children` (existing registry attribute) | inclusion |
| S5 | If the benefit of the scheme is being received from any other parallel scheme of the State Government, then the benefit of this scheme will not be available. | R5 | Applicant must not receive benefits from any other parallel State Government scheme | `x_receiving_other_parallel_state_scheme_benefit` (existing custom attribute) | exclusion (negated/NOT) |

## 162. OEC Pre-matric Educational Assistance (scheme_id 187)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The students should belong to the [Other Eligible Communities](https://bcdd.kerala.gov.in/wp-content/uploads/2018/11/2-01.pdf) (OEC) & [Other Equivalent Communities](https://bcdd.kerala.gov.in/wp-content/uploads/2018/11/2-02-2.pdf) of Kerala State. | R1 | Applicant must belong to OEC or Other Equivalent Communities of Kerala | verbatim question (`__unverified__`) | inclusion |
| S2 | The students should be studying in Government/Aided/Recognized Un-Aided/C.B.S.E/I.C.S.E Affiliated Schools and Kendriya Vidyalayas in Kerala state. | R3 | Applicant must be studying in an eligible school in Kerala | `x_studying_in_government_aided_or_recognized_institute` (existing custom attribute) | inclusion |
| S3 | The students must be studying in Class 1st to 10th. | R2 | Applicant must be studying in Class 1st to 10th | `x_studying_in_class_i_to_viii` (existing custom attribute) | inclusion |
| S4 | The annual family income should be ₹6,00,000/- for the students who belong to Other Equivalent Communities. | R4 | Annual family income must not exceed ₹6,00,000 for Other Equivalent Communities | `annual_family_income` → profile field `annual_family_income` | inclusion; conditional on social_category eq ['sc', 'st'] |

## 163. Development of Choir Industries (scheme_id 188)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Residence should be a native of Puducherry Union Territory (or) should be a continuous resident for the past three years. | R1 | Applicant must be a native of Puducherry UT or a continuous resident for 3 years | `x_is_puducherry_native_or_3yr_resident` (existing custom attribute) | inclusion |
| S2 | Already trained candidates are not eligible to apply. | R2 | Applicant must not already be trained | `x_has_received_training_before` (existing custom attribute) | exclusion (negated/NOT) |

## 164. Yuva Srujan Puraskar (Navsarjan Chetana Puraskar) (scheme_id 189)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be an individual artist. | R1 | Applicant must be an individual artist | `is_artist` (existing registry attribute) | inclusion |
| S2 | The age of the applicant should be between 25 and 40 years. | R2 | Applicant must be between 25 and 40 years old | `age` → profile field `age` | inclusion |
| S3 | The applicant should have contributed to his/her respective field of art in Goa for a minimum 5 years out of his/her career as a 1. practising artist. | R3 | Applicant must have contributed to art in Goa for at least 5 years | `years_in_state` (existing registry attribute) | inclusion |
| S4 | No award will be presented posthumously under this scheme. | R4 | Applicant must not be deceased | `x_is_deceased` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | No individual artist shall be eligible to avail the benefit of the scheme for a second time. | R5 | Applicant must not have previously received this award | `x_took_scheme_benefit_last_three_years` (existing custom attribute) | exclusion (negated/NOT) |

## 165. Asangathit Karmakaar Silai Machine Sahayata Yojana (scheme_id 190)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The Asangathit Karmakaar Silai Machine Sahayata Yojana (Unorganized Workers Sewing Machine Assistance Scheme) is a government scheme in Chhattisgarh State that provides sewing machines. | R8 | Applicant must be a resident of Chhattisgarh | `state` → profile field `state` | inclusion |
| S2 | Women who work in construction and are registered with the labor board/department. | R1 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S2 | Women who work in construction and are registered with the labor board/department. | R3 | Applicant must be a construction worker registered with the labor board | `is_construction_worker` (existing registry attribute) | inclusion |
| S3 | Women between the ages of 18 and 50 who sew, embroider, or weave (tailor) clothes, are employed by an employer or have their own business, and earn a living for themselves and their families, in any district of the state. | R2 | Applicant must be between 18 and 50 years old | `age` → profile field `age` | inclusion |
| S3 | Women between the ages of 18 and 50 who sew, embroider, or weave (tailor) clothes, are employed by an employer or have their own business, and earn a living for themselves and their families, in any district of the state. | R4 | Applicant must sew, embroider, weave, or tailor clothes for a living | `x_sews_embroiders_weaves_or_tailors` (existing custom attribute) | inclusion |
| S3 | Women between the ages of 18 and 50 who sew, embroider, or weave (tailor) clothes, are employed by an employer or have their own business, and earn a living for themselves and their families, in any district of the state. | R5 | Applicant must be employed by an employer or have own business | `x_employed_or_own_business` (existing custom attribute) | inclusion |
| S4 | Women who have not received a sewing machine or an amount equal to the value of a sewing machine under any other scheme run by the state government. | R6 | Applicant must not have received a sewing machine or equivalent value under any other state government scheme | `x_received_sewing_machine_other_scheme` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Women who have not received benefits under the Chief Minister Cycle Assistance Scheme run by the labor board/department. | R7 | Applicant must not have received benefits under the Chief Minister Cycle Assistance Scheme | `x_received_cm_cycle_assistance` (existing custom attribute) | exclusion (negated/NOT) |

## 166. Nirmaan Shramik Mrtyu Evan Divyaang Sahaayata Yojana (scheme_id 191)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Construction workers between 18 to 60 years of age will be eligible. | R1 | Applicant must be between 18 and 60 years old | `age` → profile field `age` | inclusion |
| S2 | The construction worker should be registered as a beneficiary under Section 12 of the Building and Other Construction Workers (Regulation of Employment and Service Conditions) Act, 1996. | R2 | Applicant must be a registered construction worker | `x_registered_with_mp_bocw_board` (existing custom attribute) | inclusion |
| S3 | Death caused by suicide or consumption of drugs, substances or by committing a crime or death caused by physical violence committed with intent in violation of law and death due to riots, assistance amount was not provided. | R3 | Death must not be caused by suicide, drugs, crime, violence, or riots | `x_death_by_suicide_or_criminal_acts` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | Beneficiaries benefited under the Financial Assistance and Rehabilitation Assistance Scheme for construction workers suffering from silicosis run by the Board will not be eligible for this scheme, because a separate scheme is run for them. | R4 | Applicant must not already receive silicosis scheme benefits | `x_receiving_other_parallel_state_scheme_benefit` (existing custom attribute) | exclusion (negated/NOT) |

## 167. National Food Security Mission NFSM (scheme_id 192)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All farmers can apply for the scheme. | R1 | Applicant must be a farmer | `is_farmer` → profile field `is_farmer` | inclusion |
| S2 | 1)	In accordance with the decision of the GoI regarding implementation of Special Component Plan (SCP) for Scheduled Castes and Tribal SubPlan (TSP) for Scheduled Tribes, 16% of the total allocation for SCP and 8% for TSP will be earmarked. | R3 | Farmer must belong to Scheduled Caste or Scheduled Tribe | `social_category` → profile field `caste` | fund_allocation |
| S3 | 2)	At least 33% allocation of the fund is to be made for small and marginal farmers. | R4 | Farmer must be a small or marginal farmer | `land_size_acres` → profile field `land_owned_acres` | fund_allocation |
| S4 | 3)	At least 30% allocation of the fund is to be made for women farmers. | R5 | Farmer must be a woman | `gender` → profile field `gender` | fund_allocation |
| S5 | 4)	All the farmers are entitled to avail the assistance for various components of the Mission limited to 5 hectares in a season. | R2 | Assistance limited to 5 hectares per season | `land_size_acres` → profile field `land_owned_acres` | inclusion |

## 168. D. D. Kosambi Research Fellowship Scheme (scheme_id 193)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3", "R4"]}, "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Any individual who has completed post-graduation and is upto 35 years of age shall be eligible to undertake research in the junior category. | R1 | Applicant must have completed post-graduation | `education_level` → profile field `education` | inclusion |
| S1 | Any individual who has completed post-graduation and is upto 35 years of age shall be eligible to undertake research in the junior category. | R2 | Applicant must be up to 35 years old for junior category | `age` → profile field `age` | inclusion |
| S2 | Any individual who has completed post-graduation and is above the age of 35 shall be eligible to undertake research in the senior category. | R3 | Applicant must be above 35 years old for senior category | `age` → profile field `age` | inclusion |
| S3 | Any individual who has completed a PhD shall be eligible to undertake research in the post-doctoral category. | R4 | Applicant must have completed PhD for post-doctoral category | `education_level` → profile field `education` | inclusion |
| S4 | The fellowship shall be awarded to any scholar only once in his lifetime under each category. | R5 | Applicant must not have received fellowship in same category before | `x_received_same_category_fellowship_before` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | A fellow will not be eligible for any other fellowship offered by the Department in any other category for a period of 10 years from the date of the submission of his/her project. | R6 | Applicant must not hold another Department fellowship for 10 years | `x_holds_other_department_fellowship_within_10y` (existing custom attribute) | exclusion (negated/NOT) |

## 169. Mukhmantri Sehat Bima Yojana (scheme_id 194)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Residents of Punjab. | R1 | Applicant must be a resident of Punjab | `state` → profile field `state` | inclusion |
| S2 | Applicants should be from the following categories - SECC 2011 data families, - Smart Ration Card holder families, - J-Form holder farmers, - Small traders registered with Excise & Taxation Department, - Small & Marginal Farmers, - Accredited & Yellow Card Journalist and Construction workers registered with Punjab Building & Other Construction Workers Welfare Board. | R2 | Applicant must belong to at least one eligible category | `x_anyone_eligible` (existing custom attribute) | inclusion |

## 170. Cancer Suraksha Scheme (scheme_id 195)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident of Kerala State and scheme is applicable only to patients from Kerala. | R1 | Applicant must be a resident of Kerala | `state` → profile field `state` | inclusion |
| S2 | Cancer patients up to the age of 18 years in the Below Poverty Line (BPL) groups are eligible to be included in this scheme. | R2 | Applicant must be a cancer patient up to 18 years old | `age` → profile field `age` | inclusion |
| S2 | Cancer patients up to the age of 18 years in the Below Poverty Line (BPL) groups are eligible to be included in this scheme. | R3 | Applicant must belong to a Below Poverty Line family | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | To be included in this scheme a confirmed diagnosis of cancer is a must. | R4 | Applicant must have a confirmed diagnosis of cancer | `x_is_cancer_patient` (existing custom attribute) | inclusion |
| S4 | Patients over 18 years old are not eligible to apply under the scheme. | R5 | Applicant must not be over 18 years old | `age` → profile field `age` | exclusion (negated/NOT) |
| S5 | Patients already receiving free treatment in government hospitals are not eligible. | R6 | Applicant must not already receive free treatment in government hospitals | `x_receiving_free_treatment_in_govt_hospital` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Those patients who avail of the pay ward facility and are eligible for medical reimbursement from other sources or have medical insurance are not eligible for this scheme. | R7 | Applicant must not avail pay ward facility or have medical insurance or reimbursement | `x_has_medical_insurance_or_reimbursement` (existing custom attribute) | exclusion (negated/NOT) |

## 171. KSCSTE Post-Doctoral Fellowship Programme (scheme_id 196)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6", "R7"]}, "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant should be a Permanent Resident of Kerala. | R1 | Applicant must be a permanent resident of Kerala | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | Applicant should have scored a minimum of 60% marks for post-graduation. | R2 | Applicant must have at least 60% marks in post-graduation | `exam_percentage` (existing registry attribute) | inclusion |
| S3 | Applicant should have qualified Ph.D. in Science/Engineering subjects. | R3 | Applicant must have qualified Ph.D. in Science or Engineering | `x_has_phd_in_science_or_engineering` (existing custom attribute) | inclusion |
| S4 | Applicant should not be a permanent employee at the time of application for the scheme. | R4 | Applicant must not be a permanent employee at time of application | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |
| S5 | Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). | R5 | Applicant age must be 40 or below | `age` → profile field `age` | inclusion |
| S5 | Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). | R6 | Age limit relaxed to 43 for OBC candidates | `age` → profile field `age` | inclusion; conditional on social_category eq obc |
| S5 | Age limit: 40 years - (relaxed for 3 years for OBC and 5 years for SC/ST candidate). | R7 | Age limit relaxed to 45 for SC/ST candidates | `age` → profile field `age` | inclusion; conditional on social_category eq ['sc', 'st'] |
| S6 | Those who have availed Post-Doctoral Fellowship earlier from KSCSTE or elsewhere are not eligible to apply for KSCSTE Post-Doctoral Fellowship. | R8 | Applicant must not have availed Post-Doctoral Fellowship earlier from KSCSTE or elsewhere | `x_availed_postdoctoral_fellowship_before` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Applicant should have published at least one research paper in a SCI Journal/secured patent. | R9 | Applicant must have at least one SCI Journal paper or secured patent | `x_has_sci_paper_or_patent` (existing custom attribute) | inclusion |

## 172. Ashraya Adhar Scheme (scheme_id 197)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `x_is_individual` (existing custom attribute) | inclusion |
| S2 | "Ashraya Adhar Scheme" is a Loan Scheme by the Goa State Scheduled Tribes Finance and Development Corporation Limited, Department of Tribal Welfare, Government of Goa. | R7 | Applicant must be a resident of Goa | `state` → profile field `state` | inclusion |
| S3 | Any person belonging to Scheduled Tribe Community and having his/her house (which shall also include a mundcarial house) either owned individually or jointly will be eligible for financial assistance under this scheme. | R2 | Applicant must belong to the Scheduled Tribe community | `social_category` → profile field `caste` | inclusion |
| S3 | Any person belonging to Scheduled Tribe Community and having his/her house (which shall also include a mundcarial house) either owned individually or jointly will be eligible for financial assistance under this scheme. | R3 | Applicant must own a house individually or jointly (including a mundcarial house) | `x_owns_house_individually_or_jointly_including_mundcarial_house` (existing custom attribute) | inclusion |
| S4 | In case the house is owned jointly and there are different family units in the same house residing separately, each such unit will be eligible for financial support. | R4 | If the house is jointly owned with separate family units residing separately, each such unit is eligible | `x_jointly_owned_house_with_separate_family_units_residing_separately` (existing custom attribute) | inclusion |
| S5 | The age of the applicant should not be more than 55 years as of the date of the loan application. | R5 | Applicant age must be at most 55 years as of the loan application date | `age` → profile field `age` | inclusion |
| S6 | However, the age of the applicant is relaxed up to 58 years in case the applicant is an employee of the State/ Central Government/ Government Corporation/ Board or aided Institute. | R6 | Applicant age must be at most 58 years if employed by State/Central Government, Government Corporation, Board or aided Institute | `age` → profile field `age` | inclusion; conditional on occupation eq ['government_employee'] |

## 173. Eklavya Prashikshan Yojana - Coaching To Scheduled Tribe Student Studying In Class Xth, XIth & XIIth (scheme_id 198)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The objective of the scheme is to impart coaching to Scheduled Tribes students across Goa studying in classes Xth, XIth (Science), and XIIth (Arts, Science and Commerce). | R3 | Applicant must be studying in Class X, XI Science, or XII Arts/Science/Commerce | `x_is_school_student_class_10_or_12` (existing custom attribute) | inclusion |
| S2 | The student shall belong to Scheduled Tribe (ST) Category. | R1 | Applicant must belong to Scheduled Tribe category | `social_category` → profile field `caste` | inclusion |
| S3 | The Student shall be a regular, full-time student studying in a Government School/ Higher Secondary or in a school that is recognised by the Government of Goa or a Central/State Board of Higher Secondary Education. | R2 | Applicant must be a regular full-time student in an eligible school | `x_regular_in_attendance` (existing custom attribute) | inclusion |
| S4 | In the event of a failure in a particular class and the student has to repeat the class, in such circumstances, the fees shall not be reimbursed for a second year. | R5 | Applicant must not be repeating a class after failure | `x_repeating_class_after_scholarship` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Students pursuing any course through open school or any such mode of schooling shall not be eligible for the benefit under the scheme. | R4 | Applicant must not pursue open school or similar mode | `x_is_distance_education` (existing custom attribute) | exclusion (negated/NOT) |

## 174. Government of Goa State Scholarship to NDA Cadets (scheme_id 199)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}, "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The objective of the scheme is to support NDA cadets from humble financial backgrounds undergoing training at the National Defence Academy, Khadakwasla, Pune. | R5 | Undergoing training at the National Defence Academy, Khadakwasla, Pune | `x_undergoing_training_at_nda_khadakwasla_pune` (existing custom attribute) | inclusion |
| S2 | The cadet should have been born in Goa and/or domiciled in Goa for a period of at least 15 years. | R1 | Cadet born in Goa or domiciled in Goa for at least 15 years | `x_born_in_goa_or_domiciled_in_goa_for_at_least_15_years` (existing custom attribute) | inclusion |
| S2 | The cadet should have been born in Goa and/or domiciled in Goa for a period of at least 15 years. | R1_STATE | Applicant must live in Goa | `state` → profile field `state` | inclusion; not in eligibility tree |
| S3 | The income limit of the cadet’s parents/ guardians shall not exceed ₹ 15,000/- per month (₹ 1,80,000 per annum). | R2 | Parents'/guardians' annual income at most ₹1,80,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | In case the cadet is SC/ST/OBC, the income limit of the cadet’s parents/ guardians shall not exceed ₹ 37,500/- per month (₹ 4,50,000 per annum). | R3 | Parents'/guardians' annual income at most ₹4,50,000 for SC/ST/OBC cadets | `annual_family_income` → profile field `annual_family_income` | inclusion; conditional on social_category in ['sc', 'st', 'obc'] |
| S5 | The cadet should not be receiving financial assistance/scholarship/freeship from any other source. | R4 | Not receiving any other financial assistance/scholarship/freeship | `x_receiving_other_scholarship` (existing custom attribute) | exclusion (negated/NOT) |

## 175. Kerala Biotechnology Re-Entry Fellowship (scheme_id 200)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R6", "R7", "R8", "R9", {"op": "any", "items": ["R3", "R4", "R5"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should possess a Ph.D., M.D., or equivalent degree and at least three years of post-doctoral research experience in premier research laboratories abroad with an outstanding track record of research in biotechnology-related areas as reflected in publications and other recognitions. | R6 | Applicant must possess Ph.D., M.D., or equivalent degree | `x_holds_phd_md_or_equivalent_degree` (existing custom attribute) | inclusion |
| S1 | The applicant should possess a Ph.D., M.D., or equivalent degree and at least three years of post-doctoral research experience in premier research laboratories abroad with an outstanding track record of research in biotechnology-related areas as reflected in publications and other recognitions. | R7 | Applicant must have at least three years post-doctoral research experience abroad | `x_years_postdoc_experience_abroad` (existing custom attribute) | inclusion |
| S1 | The applicant should possess a Ph.D., M.D., or equivalent degree and at least three years of post-doctoral research experience in premier research laboratories abroad with an outstanding track record of research in biotechnology-related areas as reflected in publications and other recognitions. | R8 | Applicant must have an outstanding track record of research in biotechnology | `x_has_proven_research_track_record` (existing custom attribute) | inclusion |
| S2 | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. | R2 | Applicant must be working overseas | `x_is_working_abroad` (existing custom attribute) | inclusion |
| S2 | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. | R3 | Applicant must be below 45 years of age | `age` → profile field `age` | inclusion |
| S2 | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. | R4 | Age limit relaxable by 3 years for OBC | `age` → profile field `age` | inclusion; conditional on social_category in ['obc'] |
| S2 | Only candidates (Indian nationals) working overseas who are below 45 years of age are eligible; relaxable for 3 years for OBC and 5 years for SC/ST/PH candidates. | R5 | Age limit relaxable by 5 years for SC/ST/PH | `age` → profile field `age` | inclusion; conditional on x_age_relaxation_5y_scstph is_true None |
| S3 | The fellowship is tenable at any reputed institution in Kerala. | R9 | Fellowship must be tenable at a reputed institution in Kerala | `x_institution_in_kerala` (existing custom attribute) | inclusion |

## 176. Hiv / Aids Pension Scheme (scheme_id 201)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | He/She must be a resident of UT of Puducherry. | R1 | Applicant must be a resident of Puducherry | `state` → profile field `state` | inclusion |
| S2 | He/She should be a registrant in the ART Centre, IGMC&RI, Puducherry / Link ART Centre JIPMER in respect of Puducherry region, ART Centre, Nagapattinam in respect of Karaikal region, ART Centre, Calicut in respect of Mahe region, ART Centre, Kakinada in respect of Yanam region and taking regular treatment and any other ART/Link ART centres to be established in future in the UT of Puducherry. | R2 | Applicant must be registered at an ART or Link ART centre in Puducherry | `x_registered_at_art_centre` (existing custom attribute) | inclusion |
| S2 | He/She should be a registrant in the ART Centre, IGMC&RI, Puducherry / Link ART Centre JIPMER in respect of Puducherry region, ART Centre, Nagapattinam in respect of Karaikal region, ART Centre, Calicut in respect of Mahe region, ART Centre, Kakinada in respect of Yanam region and taking regular treatment and any other ART/Link ART centres to be established in future in the UT of Puducherry. | R3 | Applicant must be taking regular treatment | `x_taking_regular_treatment` (existing custom attribute) | inclusion |

## 177. Unemployed Youth Employment Generation Programme (scheme_id 202)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4"]}, "R5", "R6", {"op": "any", "items": ["R7", "R8"]}, "R9", {"op": "any", "items": ["R10", "R11"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Tamil Nadu. | R1 | Applicant must be a permanent resident of Tamil Nadu | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a minimum of 18 years of age; and (a) for the General category: maximum of 35 years of age. | R2 | Applicant must be at least 18 years old | `age` → profile field `age` | inclusion |
| S2 | The applicant should be a minimum of 18 years of age; and (a) for the General category: maximum of 35 years of age. | R3 | Applicant must be 35 or younger if General category | `age` → profile field `age` | inclusion; conditional on social_category eq general |
| S3 | (b) for Special category (SC/ ST/MBC/ BC/ Minorities/ Ex-Servicemen/ Differently abled/ Transgender): maximum of 45 years of age. | R4 | Applicant must be 45 or younger if Special category | `age` → profile field `age` | inclusion; conditional on social_category eq ['sc', 'st', 'obc', 'obc_ii', 'nt', 'vjnt', 'dnc'] |
| S4 | The applicant should have passed the 8th standard. | R5 | Applicant must have passed 8th standard | `education_level` → profile field `education` | inclusion |
| S5 | The family income of the applicant should not exceed ₹5 lakhs per annum. | R6 | Family income must not exceed ₹5 lakhs per year | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S6 | The applicant's contribution should be 10% of the project cost for the General category; or 5% for the Special category. | R7 | Applicant must contribute 10% of project cost if General category | `x_willing_to_contribute_10_percent_cost` (existing custom attribute) | inclusion; conditional on social_category eq general |
| S6 | The applicant's contribution should be 10% of the project cost for the General category; or 5% for the Special category. | R8 | Applicant must contribute 5% of project cost if Special category | `x_willing_to_contribute_10_percent_cost` (existing custom attribute) | inclusion; conditional on social_category eq ['sc', 'st', 'obc', 'obc_ii', 'nt', 'vjnt', 'dnc'] |
| S7 | Entrepreneurship Development Programme (EDP) training is mandatory. | R9 | Applicant must complete mandatory EDP training | `x_attending_fisheries_training` (existing custom attribute) | inclusion |
| S8 | Project cost should not be more than ₹15 lakhs for manufacturing, and ₹5 lakhs for Trading / Service projects. | R10 | Project cost must not exceed ₹15 lakhs for manufacturing | `x_is_manufacturing_msme` (existing custom attribute) | inclusion |
| S8 | Project cost should not be more than ₹15 lakhs for manufacturing, and ₹5 lakhs for Trading / Service projects. | R11 | Project cost must not exceed ₹5 lakhs for trading or service | `x_is_service_enterprise` (existing custom attribute) | inclusion |

## 178. Financial Assistance To Ex-Convicts (scheme_id 203)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native and resident of Kerala State. | R1 | Applicant must be a native and resident of Kerala | `state` → profile field `state` | inclusion |
| S2 | The applicant should be Ex-Convict (released from jail from poor economic conditions). | R2 | Applicant must be an ex-convict released from jail | `x_is_ex_convict` (existing custom attribute) | inclusion |
| S3 | The applicant should belong to Below Poverty Line (BPL) category. | R3 | Applicant must belong to Below Poverty Line category | `is_bpl` → profile field `is_bpl` | inclusion |

## 179. Samagr Samajik Suraksha Pension Yojana (scheme_id 204)

Source method: `llm_missing_run` · Logic: `{"op": "any", "items": ["R1", "R3", "R5", "R7", {"op": "all", "items": ["R8", "R9", "R10"]}, "R11"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Destitute-aged people above 60 years. | R1 | Applicant must be a destitute aged person above 60 years | `x_is_destitute_aged_person_above_60_years` (existing custom attribute) | inclusion |
| S2 | Widow (Kalyani) should be above 18 years of age and should not be an income taxpayer. | R3 | Widow must not be an income taxpayer | `is_income_tax_payer` (existing registry attribute) | exclusion (negated/NOT) |
| S2 | Widow (Kalyani) should be above 18 years of age and should not be an income taxpayer. | R2 | Widow must be above 18 years of age | verbatim question (`__condition__`) | duplicate_information |
| S3 | Unmarried women who are above 50 years of age and not an income taxpayer. | R5 | Unmarried woman must not be an income taxpayer | `is_income_tax_payer` (existing registry attribute) | exclusion (negated/NOT) |
| S3 | Unmarried women who are above 50 years of age and not an income taxpayer. | R4 | Unmarried woman must be above 50 years of age | verbatim question (`__condition__`) | duplicate_information |
| S4 | Abandoned women, who are 18 years to 59 years of age and living below the poverty line. | R7 | Abandoned woman must live below the poverty line | `is_bpl` → profile field `is_bpl` | inclusion |
| S4 | Abandoned women, who are 18 years to 59 years of age and living below the poverty line. | R6 | Abandoned woman must be between 18 and 59 years of age | verbatim question (`__condition__`) | duplicate_information |
| S5 | Diable persons who are above 6 to 18 years of age whose disability is 40% or more and not income taxpayers. | R8 | Disabled person must be between 6 and 18 years of age | `x_is_disabled_person_aged_6_to_18_years` (existing custom attribute) | inclusion |
| S5 | Diable persons who are above 6 to 18 years of age whose disability is 40% or more and not income taxpayers. | R9 | Certified disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S5 | Diable persons who are above 6 to 18 years of age whose disability is 40% or more and not income taxpayers. | R10 | Disabled person must not be an income taxpayer | `is_income_tax_payer` (existing registry attribute) | exclusion (negated/NOT) |
| S6 | All inmates living in old age homes whose age is more than 60 years. | R11 | Applicant must be an inmate living in an old age home and be more than 60 years of age | `x_is_inmate_living_in_old_age_home_above_60_years` (existing custom attribute) | inclusion |

## 180. Super 5000 (scheme_id 205)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Children of labor family native of Madhya Pradesh. | R2 | Applicant must be a native of Madhya Pradesh | `state` → profile field `state` | inclusion |
| S2 | Children of registered laborers in the unorganized sector. | R1 | Applicant must be a child of a registered unorganized sector laborer | `x_child_of_registered_construction_worker` (existing custom attribute) | inclusion |
| S3 | Only students who have passed the 10th/12th board examination conducted by the Madhya Pradesh Board of Secondary Education in a government school and included in the top 5000 children in the merit of the entire state. | R3 | Applicant must have passed 10th or 12th board exam | `education_level` → profile field `education` | inclusion |
| S3 | Only students who have passed the 10th/12th board examination conducted by the Madhya Pradesh Board of Secondary Education in a government school and included in the top 5000 children in the merit of the entire state. | R5 | Applicant must be among top 5000 students in state merit | `x_top_three_girls_state_level` (existing custom attribute) | inclusion |
| S4 | It is necessary to be a student of the Government school of Madhya Pradesh. | R4 | Applicant must be studying in a government school of Madhya Pradesh | `x_studying_in_class_10_government_school` (existing custom attribute) | inclusion |
| S5 | The age of the construction worker should be more than 18 years and less than 60 years. | R6 | Parent construction worker must be aged 18 to 60 years | `x_parent_is_registered_sanitation_worker` (existing custom attribute) | inclusion |

## 181. Jeevanam Self-Employment Scheme To Dependents Of Crime Victims (scheme_id 206)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "V1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native and resident of Kerala State. | R1 | Applicant must be a native and resident of Kerala State | `state` → profile field `state` | inclusion |
| S1 | The applicant should be a native and resident of Kerala State. | R2 | Applicant must be a native (domicile) of Kerala State | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant must be either the person who has been seriously injured in a crime or must be a dependent - Wife/Husband/Unmarried son or daughter of the victim of the crime. | R3 | Applicant must be the seriously injured person or a dependent (wife/husband/unmarried son/daughter) of the crime victim | `x_is_seriously_injured_crime_victim_or_dependent` (existing custom attribute) | inclusion |
| S3 | The annual income of the family should not exceed ₹1,00,000/-. | R4 | Annual family income must be at most ₹1,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | The applicant should have applied within 5 years of the crime. | R5 | Application must be made within 5 years of the crime | `x_applied_within_5_years_of_crime` (existing custom attribute) | inclusion |
| S4 | The applicant should have applied within 5 years of the crime. | U1 | The applicant should have applied within 5 years of the crime. | verbatim question (`__condition__`) | duplicate_information |
| S5 | Note: The beneficiary selected for the grant–in–aid is required to execute an agreement with the Department of social justice on a stamp paper of ₹200/- to meet the above criteria. | V1 | The beneficiary selected for the grant–in–aid is required to execute an agreement with the Department of social justice on a stamp paper of ₹200/- to meet the above criteria. | verbatim question (`__condition__`) | inclusion |
| S6 | Note: The applicant should have applied within 5 years of the crime. | U2 | Note: The applicant should have applied within 5 years of the crime. | verbatim question (`__condition__`) | duplicate_information |

## 182. Educational Assistance To Children Of Prisoners (Pursuing Professional Course) (scheme_id 207)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native and resident of Kerala State. | R1 | Applicant must be a native and resident of Kerala State | `state` → profile field `state` | inclusion |
| S1 | The applicant should be a native and resident of Kerala State. | R2 | Applicant must be a permanent resident (domicile) of Kerala State | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicants should belong to Below Poverty Line (BPL) category. | R3 | Applicant must belong to Below Poverty Line (BPL) category | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | The applicant must be the child of a prisoner sentenced to life imprisonment or death sentence. | R4 | Applicant must be the child of a prisoner sentenced to life imprisonment or death sentence | `x_is_child_of_prisoner_sentenced_to_life_or_death` (existing custom attribute) | inclusion |
| S4 | Those applicants who have been admitted to courses through merit basis are eligible for assistance. | R5 | Applicant must have been admitted to a course through merit basis | `x_admitted_to_course_through_merit_basis` (existing custom attribute) | inclusion |
| S5 | Applicant must have secured 70 % or above marks in Higher secondary level exams. | R6 | Applicant must have secured 70% or above marks in Higher secondary level exams | `exam_percentage` (existing registry attribute) | inclusion |
| S6 | Note 01: Educational assistance is being provided for Degree level professional courses in Government/ Aided colleges inside Kerala. | R7 | Applicant must be pursuing a degree-level professional course in a Government or Aided college inside Kerala | `x_pursuing_degree_level_professional_course_in_government_or_aided_college_inside_kerala` (existing custom attribute) | inclusion |
| S7 | Note 02: For courses like MBBS, B.VSc. assistance will be provided only if the children are studying in Government colleges. | R8 | For MBBS or B.VSc courses, applicant must be studying in a Government college | `x_studying_in_government_college_for_mbbs_or_bvsc` (existing custom attribute) | inclusion; conditional on current_course eq ['MBBS', 'B.VSc'] |
| S8 | Note 03: In case both mother and father are convicts and the child is being looked after by a relative who belongs to the Above Poverty Line (APL) category then the application can only be considered based on the inquiry report submitted by the Probation Officer. | R9 | If both parents are convicts and the child is cared for by an APL relative, application must be considered based on the Probation Officer's inquiry report | verbatim question (`__condition__`) | inclusion |

## 183. Award Of Scholarships To Young Artists In Different Cultural Fields (scheme_id 208)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | This scheme seeks to give assistance to young artists of outstanding promise for advanced training within India in the field of Indian Classical Music, Indian Classical Dance, Theatre, Mime, Visual art, Folk, Traditional and Indigenous Arts, and Light Classical Music. | R8 | Applicant's field must be one of the eligible cultural fields | `x_field_is_eligible_cultural_field` (existing custom attribute) | inclusion |
| S2 | Theatre - Any specialized aspect of theatre art, including acting, direction, etc., but excluding playwriting and research. | R9 | Applicant's field must not be playwriting or research | `x_field_is_playwriting_or_research` (existing custom attribute) | exclusion (negated/NOT) |
| S3 | Candidates should be Indian Nationals. | R1 | Applicant must be an Indian national | `is_citizen` (existing registry attribute) | inclusion |
| S4 | Candidates should have adequate general education to pursue their training effectively. | R2 | Applicant must have adequate general education | `x_has_adequate_general_education` (existing custom attribute) | inclusion |
| S5 | Candidates must give evidence of their desire to make the pursuit of their training effectively. | R3 | Applicant must show evidence of desire to pursue training | `x_shows_desire_to_pursue_training` (existing custom attribute) | inclusion |
| S6 | As the scholarships are meant for advanced training and not for beginners, candidates must have already acquired a degree of proficiency in the chosen field. | R4 | Applicant must have proficiency in chosen field | `x_has_proficiency_in_chosen_field` (existing custom attribute) | inclusion |
| S7 | The candidate should have undergone a minimum of 5 years of training with their Guru/Institutes. | R5 | Applicant must have undergone minimum 5 years of training | `x_training_years` (existing custom attribute) | inclusion |
| S8 | Candidates should have adequate knowledge of the connected arts/ disciplines. | R6 | Applicant must have adequate knowledge of connected arts/disciplines | `x_has_adequate_knowledge_of_connected_arts` (existing custom attribute) | inclusion |
| S9 | The candidate's age should not be less than 18 years and not more than 25 years as of 1st April of the year in which the application is being made. | R7 | Applicant age must be between 18 and 25 years | `age` → profile field `age` | inclusion |

## 184. Internship Programme Of The Wildlife Crime Control Bureau (MoEFCC) (scheme_id 209)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be an Indian Citizen. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should be a student pursuing graduation/post-graduation/diploma in any of the following subjects - Zoology, Botany, Law, Any subject related to Wildlife Management/Conservation/Protection. | R2 | Applicant must be pursuing graduation, post-graduation or diploma | `education_level` → profile field `education` | inclusion |
| S3 | The applicant should not be in a regular job either in the Public/Private Sector. | R3 | Applicant must not be in a regular job in public or private sector | `x_in_regular_job_public_or_private` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | The applicant should not be more than 30 years of age. | R4 | Applicant must not be more than 30 years old | `age` → profile field `age` | inclusion |

## 185. Central Vigilance Commission (CVC) Internship Scheme (scheme_id 210)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Declaration of Secrecy The interns will be required to furnish a Declaration of Secrecy prior to the commencement of the internship. | R4 | Applicant must furnish a Declaration of Secrecy before internship starts | `x_furnished_declaration_of_secrecy` (existing custom attribute) | inclusion |
| S2 | The applicant should be a citizen of India. | R1 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S3 | The applicant should be a Graduate (awaiting final year results) /Post Graduate or Research Student enrolled in reputed Universities/Institutions within India or abroad and preferably studying Law, IT, MBA, Social Sciences and associated subjects. | R2 | Applicant must be a graduate, postgraduate, or research student | `education_level` → profile field `education` | inclusion |
| S3 | The applicant should be a Graduate (awaiting final year results) /Post Graduate or Research Student enrolled in reputed Universities/Institutions within India or abroad and preferably studying Law, IT, MBA, Social Sciences and associated subjects. | R3 | Applicant must be enrolled in a reputed university or institution | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |

## 186. Usha Kiran Yojana (scheme_id 211)

Source method: `db_ok` · Logic: `{"op": "any", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | All women of all age groups. | R1 | Applicant must be a woman of any age | `gender` → profile field `gender` | inclusion |
| S2 | All children under the age of 18. | R2 | Applicant must be a child below 18 years | `age` → profile field `age` | inclusion |

## 187. Marriage Assistance To Daughters Of Differently Abled Parents (Parinayam-I) (scheme_id 212)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R11", "R12"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Kerala. | R1 | Applicant must be a permanent resident (domicile) of Kerala | `state` → profile field `state` | inclusion |
| S1 | The applicant should be a permanent resident of Kerala. | R2 | Applicant must be a permanent resident (domicile) of Kerala | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The differently abled parents for the marriage of their daughters should be eligible to apply under the scheme. | R3 | Applicant must be differently abled parents applying for marriage of their daughters | `x_is_differently_abled_parent_applying_for_daughter_marriage` (existing custom attribute) | inclusion |
| S3 | While submitting the application for marriage assistance the bride should have completed 18 years of age. | R4 | Bride must be at least 18 years old at application | `x_bride_completed_18_years_at_application` (existing custom attribute) | inclusion |
| S4 | The combined annual family income should not exceed ₹1,00,000/-. | R5 | Combined annual family income must not exceed ₹1,00,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | Note 01: Applications for assistance can be submitted for the marriage of two daughters. | R6 | Assistance can be claimed for at most two daughters | `x_num_daughters_for_marriage_assistance` (existing custom attribute) | inclusion |
| S6 | Note 02: The financial assistance for a second child's marriage can be submitted only after 3 years after the initial grant of allowance. | R7 | Second daughter marriage assistance only after 3 years from initial grant | `x_three_years_elapsed_since_initial_grant` (existing custom attribute) | inclusion; conditional on x_num_daughters_for_marriage_assistance eq 2.0 |
| S7 | Note 03: After receiving the financial aid as per these terms, if the marriage has to be separated for any reason and the girl has to marry a second time, then the financial aid can be given for the second marriage. | R8 | Financial aid may be given for second marriage after separation | verbatim question (`__condition__`) | inclusion |
| S8 | In such cases, the annual income of the family should be calculated taking into account the compensation received from the ex-husband. | R9 | Family income includes compensation received from ex-husband | `x_family_income_includes_ex_husband_compensation` (existing custom attribute) | inclusion |
| S9 | Note 04: If the applicant with disabilities dies before the marriage of the daughters, the said financial assistance can be given to the elder member of the family or any other member of the family who is responsible for conducting the marriage. | R10 | If differently abled applicant dies before marriage, assistance goes to elder or responsible family member | verbatim question (`__condition__`) | post_enrolment_or_procedural |
| S10 | Note 05: In case the applicant PWD dies after the marriage of his daughter but before receiving financial assistance, the senior member of the family or the married member or the individual can be given financial assistance on adequate security. | R11 | If differently abled applicant dies after marriage but before receiving aid, senior/married family member or individual can receive aid on adequate security | verbatim question (`__condition__`) | inclusion |
| S11 | The application should be submitted at least one month before the date fixed for the marriage. | R12 | Application must be submitted at least one month before the marriage date | verbatim question (`__condition__`) | inclusion |

## 188. Skill Development Scheme (PBAOCWWB) (scheme_id 213)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a citizen of India. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should be registered as a Construction Worker with the Puducherry Building and Other Construction Workers Welfare Board. | R2 | Applicant must be registered as a Construction Worker with Puducherry BOCW Board | `x_registered_with_puducherry_bocw_board` (existing custom attribute) | inclusion |
| S3 | The applicant should have completed the age of 18 years. | R3 | Applicant must be at least 18 years old | `age` → profile field `age` | inclusion |
| S4 | The applicant should not have completed the age of 60 years during the preceding 12 months in the construction work. | R4 | Applicant must not have completed 60 years in preceding 12 months | `age` → profile field `age` | exclusion (negated/NOT) |
| S5 | The beneficiary should be contributing to the Board's Fund. | R5 | Applicant must be contributing to the Board's Fund | `x_contributing_to_board_fund` (existing custom attribute) | inclusion |
| S6 | The applicant should not have defaulted in payment of contribution to the Board for a continuous period of more than one year. | R6 | Applicant must not have defaulted on contribution for more than one year | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |

## 189. Indira Mahila Shakti Prashikshan Evam Kaushal Sanvardhan Yojna -RS-CIT (scheme_id 214)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant is a native citizen of Rajasthan. | R1 | Applicant must be a native citizen of Rajasthan | `state` → profile field `state` | inclusion |
| S2 | Only women of the state will be considered eligible for the scheme. | R2 | Applicant must be a woman | `gender` → profile field `gender` | inclusion |
| S3 | Only girls and women between the ages of 16 years to 40 years will be considered eligible for the scheme. | R3 | Applicant must be between 16 and 40 years old | `age` → profile field `age` | inclusion |
| S4 | Widow/divorced/abandoned women suffering from violence be given priority. | R7 | Widow, divorced or abandoned women suffering from violence get priority | `marital_status` → profile field `marital_status` | inclusion; not in eligibility tree |
| S5 | The applicant trainees who have passed class 10th from a government school and are graduates. | R4 | Applicant must have passed class 10th from a government school | `x_enrolled_in_state_selected_school` (existing custom attribute) | inclusion |
| S5 | The applicant trainees who have passed class 10th from a government school and are graduates. | R5 | Applicant must be a graduate | `education_level` → profile field `education` | inclusion |
| S6 | The applicant Anganwadi worker must be a Graduate. | R6 | Applicant must be an Anganwadi worker | `occupation` → profile field `occupation` | inclusion |

## 190. Disability Pension (MBOCWWB) (scheme_id 215)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The beneficiary should be a resident of Meghalaya. | R1 | Applicant must be a resident of Meghalaya | `state` → profile field `state` | inclusion |
| S2 | The beneficiary should be engaged in a building or other construction work. | R2 | Applicant must be engaged in building or other construction work | `is_construction_worker` (existing registry attribute) | inclusion |
| S3 | The beneficiary should be registered under the Meghalaya Building & Other Construction Workers Welfare Board. | R3 | Applicant must be registered under MBOCWWB | `x_registered_with_manipur_bocw_board` (existing custom attribute) | inclusion |
| S4 | The beneficiary should have an active membership of the Board. | R4 | Applicant must have active membership of the Board | `x_registered_with_state_social_security_board` (existing custom attribute) | inclusion |
| S5 | Registered construction workers who have become permanently disabled due to conditions such as paralysis, leprosy, tuberculosis (T.B.), accidents, etc., are eligible to avail of the benefits under the scheme. | R5 | Applicant must be permanently disabled due to specified conditions | `is_disabled` → profile field `is_disabled` | inclusion |

## 191. Assistance For Purchase of Aids/Appliances (scheme_id 216)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident of UT, Chandigarh to avail of benefits under the scheme. | R1 | Applicant must be a resident of Chandigarh | `state` → profile field `state` | inclusion |
| S2 | Annual income of the applicant from all sources should not exceed ₹1,50,000/- per annum. | R2 | Applicant's annual income must be at most ₹1,50,000 per year | `annual_income` → profile field `income` | inclusion |
| S3 | Applicant must be resident of UT, Chandigarh for more than 3 years. | R3 | Applicant must have lived in Chandigarh for more than 3 years | `years_in_state` (existing registry attribute) | inclusion |
| S4 | Applicant's Disability should be to the extent of 40% and above. | R4 | Applicant's certified disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |

## 192. Rashtriya Gram Swaraj Abhiyan - Internship Program (scheme_id 217)

Source method: `db_ok` · Logic: `{"op": "all", "items": [{"op": "any", "items": ["R1", "R2", "R3"]}, "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicants i.e., ‘Students’ are enrolled/pursuing Undergraduate/Graduate/Postgraduate degree programme or ‘Research Scholars’ enrolled/pursuing Doctoral (Ph.D.)/Post-Doctoral degree in recognised/reputed University(s)/Institution(s) or completed any of the mentioned course , within last 2 years from India or Abroad are eligible to apply for the Internship Program. | R1 | Applicant must be enrolled or pursuing an eligible degree program | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |
| S1 | The applicants i.e., ‘Students’ are enrolled/pursuing Undergraduate/Graduate/Postgraduate degree programme or ‘Research Scholars’ enrolled/pursuing Doctoral (Ph.D.)/Post-Doctoral degree in recognised/reputed University(s)/Institution(s) or completed any of the mentioned course , within last 2 years from India or Abroad are eligible to apply for the Internship Program. | R2 | Applicant must be enrolled or pursuing a doctoral or post-doctoral degree | `x_studying_in_recognized_university` (existing custom attribute) | inclusion |
| S1 | The applicants i.e., ‘Students’ are enrolled/pursuing Undergraduate/Graduate/Postgraduate degree programme or ‘Research Scholars’ enrolled/pursuing Doctoral (Ph.D.)/Post-Doctoral degree in recognised/reputed University(s)/Institution(s) or completed any of the mentioned course , within last 2 years from India or Abroad are eligible to apply for the Internship Program. | R3 | Applicant must have completed an eligible course within the last 2 years | `x_years_since_degree_completion` (existing custom attribute) | inclusion |
| S2 | The preferred academic disciplines of Public Policy Studies, Social Policy Studies, Development Studies, Economics, Governance and Public Administration Studies, Rural Development Management, Business Administration, Environment and Energy Studies, Public Health Studies, Sociology, Political Science, Social Work, Statistics, Data Analysis, and other relevant Social Sciences, Management, and Engineering streams. | R4 | Applicant must be studying in a preferred academic discipline | `x_studying_in_recognized_university` (existing custom attribute) | inclusion; not in eligibility tree |
| S3 | Interns will be required to have their own laptop. | R5 | Applicant must have their own laptop | `x_has_own_laptop` (existing custom attribute) | inclusion |
| S4 | A candidate can apply for an internship only once during a financial year. | R7 | Applicant must not apply more than once in a financial year | `x_already_applied_internship_this_fy` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | The candidates needs to register himself on ServicePlus [website ](https://serviceonline.gov.in/loginWindow.do)if not already registered. | R6 | Applicant must register on ServicePlus website | `x_registered_on_serviceplus_portal` (existing custom attribute) | inclusion |

## 193. Scheme for Pension Benefits to the Journalists/Photojournalists (scheme_id 218)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be 18 years or older. | R1 | Applicant must be 18 years or older | `age` → profile field `age` | inclusion |
| S2 | The applicant retired from the job as an accredited journalist/photojournalist in Tripura. | R2 | Applicant must be a retired accredited journalist or photojournalist in Tripura | `occupation` → profile field `occupation` | inclusion |
| S3 | The applicant should have done 10 years of service in Tripura. | R3 | Applicant must have done 10 years of service in Tripura | `x_service_in_tripura_years` (existing custom attribute) | inclusion |
| S4 | The applicant should not have received a pension from other sources, except under the Employees Provident Fund (EPF). | R4 | Applicant must not have received a pension from other sources except EPF | `is_pensioner` → profile field `is_pensioner` | exclusion (negated/NOT) |
| S5 | The beneficiary should be 60 years or older to receive the pension. | R5 | Beneficiary must be 60 years or older to receive the pension | `age` → profile field `age` | inclusion |

## 194. Nirman Shramikon ke Liye Vyavsayik Rin Par Byaj ki Punarbharan Yojana (scheme_id 219)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must be construction worker and registered with the board are regularly depositing contributions. | R1 | Applicant must be a construction worker registered with the board | `is_construction_worker` (existing registry attribute) | inclusion |
| S1 | Applicant must be construction worker and registered with the board are regularly depositing contributions. | R2 | Applicant must be regularly depositing contributions to the board | `x_registered_with_ukbocwwb` (existing custom attribute) | inclusion |
| S2 | Applicant can utilities the loan amount only for own business work. | R3 | Loan must be used only for own business work | `x_loan_for_own_business` (existing custom attribute) | inclusion |
| S3 | Application can not use loan amount for purchase of shop/plot/vehicle or household goods. | R4 | Loan must not be used to buy shop, plot, vehicle or household goods | `x_loan_for_prohibited_purchase` (existing custom attribute) | benefit_restriction |
| S4 | Applicant have to submit a certificate of intention to repay interest to the financial institution every year. | R5 | Applicant must submit annual certificate of intention to repay interest | `x_submits_annual_repayment_intention_certificate` (existing custom attribute) | inclusion |
| S5 | This scheme will be applicable only on the loan taken by one of the registered beneficiary's wife/husband at a time. | R6 | Scheme applies only to loan taken by applicant's wife or husband at a time | `x_spouse_has_registered_loan` (existing custom attribute) | inclusion |

## 195. Free Medical Card for Media Persons (scheme_id 220)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a citizen of India. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should be a native of the Union Territory of Puducherry by birth or by continuous residence for not less than five years. | R2 | Applicant must be a native of Puducherry by birth or five years continuous residence | `x_native_of_puducherry_by_birth_or_five_years_residence` (existing custom attribute) | inclusion |
| S3 | The applicant should be a Press Correspondent. | R3 | Applicant must be a Press Correspondent | `x_is_press_correspondent` (existing custom attribute) | inclusion |

## 196. The Andaman & Nicobar Islands Disability Allowance Scheme (scheme_id 221)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Persons who are permanent residents of the Union Territory of Andaman and Nicobar Islands or have resided in the Union Territory of Andaman and Nicobar Islands for more than 10 years at the time of making the application. | R1 | Applicant must be a permanent resident of Andaman and Nicobar Islands or have resided there for more than 10 years at application time | `x_resident_or_10_years_resident_andaman_nicobar` (existing custom attribute) | inclusion |
| S1 | Persons who are permanent residents of the Union Territory of Andaman and Nicobar Islands or have resided in the Union Territory of Andaman and Nicobar Islands for more than 10 years at the time of making the application. | R1_STATE | Applicant must live in Andaman & Nicobar Islands | `state` → profile field `state` | inclusion; not in eligibility tree |
| S2 | A person of age 01 month or more and having 40% & above disability is eligible under the scheme. | R2 | Applicant age must be at least 1 month | `x_age_at_least_1_month` (existing custom attribute) | inclusion |
| S2 | A person of age 01 month or more and having 40% & above disability is eligible under the scheme. | R3 | Applicant must have certified disability of 40% or more | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S3 | There is no income ceiling to avail this allowance. | R4 | No income ceiling applies to avail this allowance | `x_no_income_ceiling_for_allowance` (existing custom attribute) | informational |
| S4 | The applicant is neither in receipt of any other financial assistance/allowances nor employed anywhere. | R5 | Applicant must not receive any other financial assistance or allowance and must not be employed anywhere | `x_receiving_other_financial_assistance_or_employed_anywhere` (existing custom attribute) | exclusion (negated/NOT) |

## 197. Laxman Award / Rani Laxmi Bai Award Scheme (scheme_id 222)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The player must be a bonafide native of Uttar Pradesh. | R1 | Applicant must be a bonafide native of Uttar Pradesh | `state` → profile field `state` | inclusion |
| S2 | The sportspersons for at least three consecutive times for the year 2020-21 (year 2018-19, 2019-20 & 2020-21) must have been a member of the state senior team for the year 2021-22 (2019-20, 2020-21 & 2021-22) participated in the National Games/National Senior Championship and also the medal earned by him in the year for which the award is recommended. | R2 | Applicant must have been a member of the state senior team for at least three consecutive years | `x_consecutive_years_state_senior_team` (existing custom attribute) | inclusion |
| S2 | The sportspersons for at least three consecutive times for the year 2020-21 (year 2018-19, 2019-20 & 2020-21) must have been a member of the state senior team for the year 2021-22 (2019-20, 2020-21 & 2021-22) participated in the National Games/National Senior Championship and also the medal earned by him in the year for which the award is recommended. | R3 | Applicant must have participated in National Games or National Senior Championship | `x_participates_in_national_level_sports` (existing custom attribute) | inclusion |
| S3 | The player will have to give an affidavit along with his application that he has never been a participant in the consumption of drugs in any competition/championship or sports event nor has he been found guilty in this case. | R4 | Applicant must not have participated in drug consumption in any sports event | `x_is_blacklisted` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | The applicant shall also submit an oath that he has not been found guilty in any suit by the Hon'ble Court nor has he been found guilty in connection with sexual harassment | R5 | Applicant must not have been found guilty in any court suit | `x_is_blacklisted` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | The applicant shall also submit an oath that he has not been found guilty in any suit by the Hon'ble Court nor has he been found guilty in connection with sexual harassment | R6 | Applicant must not have been found guilty in connection with sexual harassment | `x_is_blacklisted` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | One person will be rewarded only once. | R7 | Applicant must not have previously received this award | `x_one_application_per_person` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Any form of conveying (pleading) about a recommendation will disqualify that entry. | R8 | Applicant must not make any recommendation pleading | `x_made_recommendation_pleading` (existing custom attribute) | exclusion (negated/NOT) |

## 198. Pension Benefit (ANBOCWWB) (scheme_id 223)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The beneficiary should be a resident of the Union territory of Andaman & Nicobar Islands. | R1 | Applicant must be a resident of Andaman & Nicobar Islands | `state` → profile field `state` | inclusion |
| S2 | The beneficiary should be engaged in building or other construction works and continue as such work for a continuous period of not less than five years. | R2 | Applicant must be engaged in building or other construction works | `is_construction_worker` (existing registry attribute) | inclusion |
| S2 | The beneficiary should be engaged in building or other construction works and continue as such work for a continuous period of not less than five years. | R3 | Applicant must have continued construction work for at least five years | `x_engaged_in_construction_work_90_days_year` (existing custom attribute) | inclusion |
| S3 | The beneficiary should be registered under the A&N Islands Building and Other Construction Workers Welfare Board. | R4 | Applicant must be registered under A&N Islands Building and Other Construction Workers Welfare Board | `x_registered_with_manipur_bocw_board` (existing custom attribute) | inclusion |
| S4 | The registered construction worker, who has completed 55 years of age, is eligible to apply under the scheme. | R5 | Applicant must have completed 55 years of age | `age` → profile field `age` | inclusion |
| S5 | The beneficiary must have made regular contributions to the welfare fund for at least 5 years. | R6 | Applicant must have made regular contributions to the welfare fund for at least 5 years | `x_years_outstanding_contributions` (existing custom attribute) | inclusion |

## 199. Nirman Shramik Avm Unke Aashrit Bacchon Dwara Bhartiya Rajasthan Prashasnik Seva Hetu Aayojit Pratibhabhik Yojana (scheme_id 224)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant should be registered construction workers who are continuously depositing contributions | R1 | Applicant must be a registered construction worker continuously depositing contributions | `x_registered_with_rajasthan_bocw_board` (existing custom attribute) | inclusion |
| S2 | The annual income of the applicant parents from all sources should not exceed ₹2,50,000/- | R2 | Annual family income of applicant parents must not exceed ₹2,50,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S3 | Applicant who are already working in government services will not be given benefits. | R3 | Applicant must not be working in government services | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |
| S4 | The applicant must have passed the following preliminary competitive examination:- 1. Indian Administrative Service. 1. Rajasthan Administrative Service. | R4 | Applicant must have passed IAS or RAS preliminary examination | `x_passed_ias_or_ras_preliminary_exam` (existing custom attribute) | inclusion |
| S5 | No benefit will be payable under this scheme for administrative examination of states other than Rajasthan state. | R5 | Benefit applies only to Rajasthan state administrative examinations | `state` → profile field `state` | inclusion |
| S6 | Incentive amount will be given maximum once only for Indian Administrative Service and Rajasthan Administrative Service, that is, if incentive amount has been given for competitive examination in the past, then in the coming year, incentive amount will be given again for passing the preliminary examination of the same competitive examination. | R6 | Incentive given only once for IAS or RAS preliminary examination | `x_availed_incentive_for_ias_or_ras_before` (existing custom attribute) | inclusion |

## 200. Supply of Agriculture Machineries Scheme (scheme_id 225)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Meghalaya. | R1 | Applicant must be a permanent resident of Meghalaya | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a bonafide farmer engaged in agriculture. | R2 | Applicant must be a bonafide farmer engaged in agriculture | `is_farmer` → profile field `is_farmer` | inclusion |

## 201. “Training in Coir” Component of the "Development of Coir" Scheme (scheme_id 226)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native of Puducherry Union Territory or a continuous resident for the past three years. | R1 | Applicant must be a native of Puducherry UT or resident for 3 years | `x_is_puducherry_native_or_3yr_resident` (existing custom attribute) | inclusion |
| S2 | The applicant should be between 18 to 35 years of age. | R2 | Applicant must be between 18 and 35 years old | `age` → profile field `age` | inclusion |
| S3 | The applicant should be literate. | R3 | Applicant must be literate | `education_level` → profile field `education` | inclusion |
| S4 | The applicant should not have already been trained through this scheme. | R4 | Applicant must not have already been trained through this scheme | `x_has_received_training_before` (existing custom attribute) | exclusion (negated/NOT) |

## 202. "Advanced Training in Handicrafts" Component of the "Development of Handicrafts" Scheme (scheme_id 227)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be between 18 and 35 years of age. | R1 | Applicant must be between 18 and 35 years old | `age` → profile field `age` | inclusion |
| S2 | The applicant should be a native of the Union Territory of Puducherry or a continuous resident for the past three years. | R2 | Applicant must be a Puducherry native or 3-year resident | `x_is_puducherry_native_or_3yr_resident` (existing custom attribute) | inclusion |
| S3 | The applicant should possess the education qualification as required by the Training Unit/Institution. | R3 | Applicant must possess required education qualification | `x_has_completed_required_qualifying_education` (existing custom attribute) | inclusion |

## 203. Organic Manure Scheme (scheme_id 228)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a resident of Meghalaya. | R1 | Applicant must be a resident of Meghalaya | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a bonafide farmer engaged in agriculture. | R2 | Applicant must be a bonafide farmer engaged in agriculture | `is_farmer` → profile field `is_farmer` | inclusion |
| S3 | The bonafide farmers having sufficient available cultivable land on a first come first served basis. | R3 | Applicant must have sufficient available cultivable land | `owns_agricultural_land` → profile field `own_agricultural_land` | inclusion |

## 204. Mukhyamantri Samajik Sahayata Prakalpa - Unorganized Workers (scheme_id 229)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R5"]}, "R6", "R7", "R8", "R9", "R10", "R11", "R12", "R13", "R14"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The objective of this scheme is to provide financial assistance to the Unorganized Workers (home-based workers, self-employed workers or a wage workers) in the unorganized sector. | R1 | Applicant must be an unorganized worker (home-based worker, self-employed worker or wage worker) in the unorganized sector | `occupation` → profile field `occupation` | inclusion |
| S2 | The applicant should be a resident of Tripura. | R2 | Applicant must be a resident of Tripura | `state` → profile field `state` | inclusion |
| S3 | The annual income of the family of the applicant should not exceed ₹1,00,000/-. | R3 | Annual family income must not exceed ₹1,00,000 per year | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S4 | The age of the applicant should be 55 years and above (except for ‘Greha Sahayika’). | R4 | Applicant age must be at least 55 years, except for Greha Sahayika | `age` → profile field `age` | inclusion; conditional on x_is_greha_sahayika is_false None |
| S5 | In the case of ‘Greha Shahayika’ (Female Domestic Worker), the age of the applicant should be between 23 to 59 years. | R5 | Greha Sahayika applicant age must be between 23 and 59 years | `age` → profile field `age` | inclusion; conditional on x_is_greha_sahayika is_true None |
| S5 | In the case of ‘Greha Shahayika’ (Female Domestic Worker), the age of the applicant should be between 23 to 59 years. | R15 | Applicant is a Greha Sahayika (Female Domestic Worker) | verbatim question (`__condition__`) | duplicate_information |
| S6 | If the family has children in the age group of 6 to 14 years, those children must be enrolled in a school recognized by the Government of Tripura. | R6 | If the family has children aged 6 to 14 years, they must be enrolled in a school recognized by the Government of Tripura | `x_children_6_to_14_enrolled_in_recognized_tripura_school` (existing custom attribute) | inclusion |
| S7 | Death of Beneficiary. | R11 | Beneficiary must not be deceased | `x_beneficiary_deceased` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | Fulfillment of any exclusion criteria during the lifetime of a beneficiary: - Remarriage of a widow. | R12 | Applicant must not be a widow who remarries | `x_widow_remarried` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | A member of the family of the beneficiary getting a Government Job. | R13 | No family member must get a Government Job | `x_family_member_gets_government_job` (existing custom attribute) | exclusion (negated/NOT) |
| S10 | The annual family income of the beneficiary exceeding ₹1,00,000/-, etc. | R14 | Annual family income must not exceed ₹1,00,000 per year | verbatim question (`__condition__`) | exclusion |
| S11 | Income taxpayers are not eligible. | R7 | Applicant must not be an income taxpayer | `is_income_tax_payer` (existing registry attribute) | exclusion (negated/NOT) |
| S12 | Government employees are not eligible. | R8 | Applicant must not be a government employee | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |
| S13 | The individuals whose family members are already getting benefits under any of the Category/Sub-Category under ‘Mukhyamantri Samajik Sahayata Prakalpa' (except infirm & PwDs) are not eligible. | R9 | No family member must already receive benefits under any Category/Sub-Category of Mukhyamantri Samajik Sahayata Prakalpa, except infirm & PwDs | `x_family_member_receives_mukhyamantri_samajik_sahayata_prakalpa_benefits_except_infirm_pwds` (existing custom attribute) | exclusion (negated/NOT) |
| S14 | Pensioners who are getting benefits under the “National Social Assistance Program (NSAP)” or the 32 State Social Pension Schemes run by the Social Welfare & Social Education Department, Govt. of Tripura are not eligible. | R10 | Applicant must not be a pensioner receiving NSAP or State Social Pension Scheme benefits | `x_receives_nsap_or_state_social_pension` (existing custom attribute) | exclusion (negated/NOT) |

## 205. Agriculture Research Stations and Laboratories Scheme (scheme_id 230)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Meghalaya. | R1 | Applicant must be a permanent resident of Meghalaya | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a bonafide farmer engaged in agriculture. | R2 | Applicant must be a bonafide farmer engaged in agriculture | `is_farmer` → profile field `is_farmer` | inclusion |

## 206. Agriculture Academic Studies Scheme (scheme_id 231)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4"]}, "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant/student should be a permanent resident of Meghalaya. | R1 | Applicant must be a permanent resident of Meghalaya | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | Students interested in pursuing a four-year degree course in Agriculture/Horticulture can apply under the scheme. | R2 | Applicant must be pursuing a four-year degree in Agriculture/Horticulture | `x_pursuing_eligible_course` (existing custom attribute) | inclusion |
| S3 | The students, general & OBC category, who should have passed 10+2 in the Science stream with 55% aggregate marks having Physics, Chemistry, Biology & English as compulsory subjects are eligible under the scheme. | R3 | General/OBC applicants must have passed 10+2 Science with 55% marks | `exam_percentage` (existing registry attribute) | inclusion; conditional on social_category eq ['general', 'obc'] |
| S4 | The students, SC & ST category, who should have passed 10+2 in the Science stream with 45% aggregate marks having Physics, Chemistry, Biology & English as compulsory subjects are eligible under the scheme. | R4 | SC/ST applicants must have passed 10+2 Science with 45% marks | `exam_percentage` (existing registry attribute) | inclusion; conditional on social_category eq ['sc', 'st'] |
| S5 | The applicant should also qualify for the Indian Council of Agricultural Research (ICAR) All India Entrance Examinations for Admission (AIEEA) conducted by the National Testing Agency (NTA). | R5 | Applicant must qualify ICAR AIEEA entrance examination | `x_qualified_icar_aieea_entrance_exam` (existing custom attribute) | inclusion |

## 207. Nirman Shramik Auzaar Toolkit Sahayata Yojana (scheme_id 232)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a native of the Rajasthan state. | R1 | Applicant must be a native of Rajasthan | `state` → profile field `state` | inclusion |
| S2 | The applicant must be a registered construction worker for 3 years. | R2 | Applicant must be a registered construction worker for 3 years | `x_registered_construction_worker` (existing custom attribute) | inclusion |
| S3 | Amount payable only on purchasing tools/toolkits related to one's work or business. | R3 | Applicant must purchase tools related to own work or business | `x_purchase_tools_for_own_work` (existing custom attribute) | inclusion |
| S4 | The purchase of tools/toolkits will be done by the construction worker himself and the bill is required to be attached to the application. | R4 | Applicant must purchase tools himself and attach bill | `x_self_purchase_with_bill` (existing custom attribute) | inclusion |

## 208. Indira Mahila Shakti Udyam Protsahan Yojana (scheme_id 233)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant's age should be 18 years or more. | R1 | Applicant must be 18 years or older | `age` → profile field `age` | inclusion |
| S2 | The applicant should be a permanent resident of Rajasthan. | R2 | Applicant must be a permanent resident of Rajasthan | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The women's self-help group or group of these groups (cluster/ federation) must be registered under any department of the state government and in case of cluster/federation of groups, it will be necessary to be registered under the Cooperative Act as per the rules. | R3 | SHG or group must be registered under a state government department | `x_registered_with_state_department` (existing custom attribute) | inclusion |
| S3 | The women's self-help group or group of these groups (cluster/ federation) must be registered under any department of the state government and in case of cluster/federation of groups, it will be necessary to be registered under the Cooperative Act as per the rules. | R4 | Cluster or federation of groups must be registered under the Cooperative Act | `x_registered_under_cooperative_act` (existing custom attribute) | inclusion |
| S4 | Such applicants whose family members have benefited from any other central/state employment-oriented, grant program/ scheme in the last 5 years. | R5 | No family member must have benefited from an employment grant scheme in the last 5 years | `x_has_availed_similar_scheme_before` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Applicants in whose family any member is a defaulter or defaulter of any financial institution/bank. - Note:-Family means husband, wife and minor children. - The following activities will be ineligible under the scheme:- 1. | R6 | No family member must be a defaulter of any financial institution or bank | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |

## 209. Indira Gandhi National Widow Pension Scheme-Madhya Pradesh (scheme_id 234)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a domicile of the state of Madhya Pradesh. | R1 | Applicant must be a domicile of Madhya Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be from a Below Poverty Line (BPL) family. | R2 | Applicant must be from a Below Poverty Line family | `is_bpl` → profile field `is_bpl` | inclusion |
| S3 | The application should be aged between 40 to 79 years. | R3 | Applicant must be aged between 40 and 79 years | `age` → profile field `age` | inclusion |

## 210. Maintenance of Horti Hubs (scheme_id 235)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicants should be a permanent resident of Meghalaya. | R1 | Applicant must be a permanent resident of Meghalaya | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a bonafide farmer engaged in agriculture. | R2 | Applicant must be a bonafide farmer engaged in agriculture | `is_farmer` → profile field `is_farmer` | inclusion |
| S3 | The applicant/farmer should own or lease land of at least 0.2 hectares or more. | R3 | Applicant must own or lease at least 0.2 hectares of land | `x_land_size_hectares` (existing custom attribute) | inclusion |

## 211. 6 Varsh Se Adhik Aayu Ke Bahuviklang Aur Mansik Roop Se Aviksit Nisaktjan Ke Liye Sahayata Anudan Yojana (scheme_id 236)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `x_is_individual` (existing custom attribute) | inclusion |
| S2 | The applicant should be a native of Madhya Pradesh. | R2 | Applicant must be a native (domicile) of Madhya Pradesh | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a native of Madhya Pradesh. | R3 | Applicant must be a permanent resident (domicile) of Madhya Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S3 | The applicant should have a Certificate of 40 percent or more disability. | R4 | Applicant must have certified disability of 40 percent or more | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S4 | The applicant's name should be mentioned on the Samagra portal and verified on the Sparsh portal | R5 | Applicant's name must be mentioned on Samagra portal and verified on Sparsh portal | `x_name_on_samagra_and_verified_on_sparsh` (existing custom attribute) | inclusion |
| S5 | The applicant should have an age certificate for being above six years of age. | R6 | Applicant must hold an age certificate showing age above six years | `x_has_age_certificate_above_six_years` (existing custom attribute) | inclusion |

## 212. Grant of Transport Allowance to Differently Abled Persons (scheme_id 237)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R3", "R3_STATE", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R3 | Must have lived in Puducherry for at least 5 years | `years_in_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R3_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R2 | Must be a native/resident of Puducherry for at least 5 years | verbatim question (`__condition__`) | duplicate_information |
| S3 | The applicant should have orthopaedic disability of 40% or above. | R4 | Must have orthopaedic disability of 40% or above | `x_has_orthopaedic_disability_40_percent_or_above` (existing custom attribute) | inclusion |
| S4 | The annual income of the applicant should not exceed ₹ 75,000/-. | R5 | Annual income must be at most ₹ 75,000 | `annual_income` → profile field `income` | inclusion |
| S5 | The applicant should not be in receipt of any other financial assistance for conveyance purpose from the department or any other source. | R6 | Must not receive other financial assistance for conveyance from any source | `x_has_other_conveyance_financial_assistance` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | The age of the applicant should be 5 years and above. | R7 | Age must be at least 5 years | `age` → profile field `age` | inclusion |
| S7 | The applicant should not have a formal education qualification. | R8 | Must not have a formal education qualification | `education_level` → profile field `education` | exclusion |
| S8 | If the applicant possess a free bus pass, then the same should be surrendered to the Directorate of Social Welfare. | R9 | Must surrender free bus pass to the Directorate of Social Welfare if possessed | verbatim question (`__condition__`) | inclusion |

## 213. Assistance to Scheduled Caste Farmers for Installation of Submersible / Centrifugal Motor Pumpsets With Accessories (scheme_id 238)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be from the Scheduled Caste Category. | R1 | Applicant must belong to the Scheduled Caste category | `social_category` → profile field `caste` | inclusion |
| S2 | The applicant should be a farmer in the Union Territory of Puducherry. | R2 | Applicant must be a farmer in Puducherry | `is_farmer` → profile field `is_farmer` | inclusion |
| S2 | The applicant should be a farmer in the Union Territory of Puducherry. | R3 | Applicant must reside in Puducherry | `state` → profile field `state` | inclusion |
| S3 | The tubewell in which the submersible/centrifugal motor pump sets is going to be erect and should have been registered in Pondicherry Ground Water Authority, Puducherry. | R4 | Tubewell must be registered with Pondicherry Ground Water Authority | `x_registered_with_ground_water_authority` (existing custom attribute) | inclusion |
| S4 | The applicant should hold a minimum of 1.5 acres of land under the command area of the tubewell to be constructed and the applicant should have ownership of the land at least for 2 years and should have a clear ownership title deed in his/her name. | R5 | Applicant must hold at least 1.5 acres of land | `land_size_acres` → profile field `land_owned_acres` | inclusion |
| S4 | The applicant should hold a minimum of 1.5 acres of land under the command area of the tubewell to be constructed and the applicant should have ownership of the land at least for 2 years and should have a clear ownership title deed in his/her name. | R6 | Applicant must own the land for at least 2 years | `x_has_land_documents_10_years` (existing custom attribute) | inclusion |
| S4 | The applicant should hold a minimum of 1.5 acres of land under the command area of the tubewell to be constructed and the applicant should have ownership of the land at least for 2 years and should have a clear ownership title deed in his/her name. | R7 | Applicant must have clear ownership title deed | `has_land_records` (existing registry attribute) | inclusion |
| S5 | The eligible land holding of 1.5 acres should be in favour of the applicant farmer or in favour of the spouse or favour of the member of a joint/undivided family. | R8 | Land may be owned by applicant, spouse, or joint family member | `x_family_owns_land_for_unit` (existing custom attribute) | inclusion |
| S6 | The farmers who have already availed themselves of the subsidy for the said purpose within 5 years are not entitled to any benefit under this scheme. | R9 | Applicant must not have availed subsidy for same purpose within 5 years | `x_availed_govt_subsidy_same_purpose` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | The applicant should not convert the lands for a maximum period of 10 years from the date of construction of the tubewell/filter point to any purpose other than agriculture and should execute a bond accordingly. | R10 | Applicant must not convert land from agriculture for 10 years | `x_land_not_converted_10_years` (existing custom attribute) | inclusion |

## 214. Mahila Samman Savings Certificate (scheme_id 239)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Key Features of the Scheme: - Provides attractive and secured investment options to all girls and women. - An account can be opened under this scheme on or before March 31, 2025 for a tenure of two years. - The deposit made under MSSC will bear interest at the rate of 7.5% per annum which will be compounded quarterly. - Minimum of ₹1,000/- and any sum in multiple of 100 may be deposited within the maximum limit of ₹2,00,000/-. - The maturity of the investment under this scheme is two years from the date of opening of the account under the scheme. - It envisions flexibility not only in investment but also in partial withdrawal during the scheme tenor. | R6 | Account must be opened on or before 31 March 2025 | `x_account_opened_by_31_march_2025` (existing custom attribute) | inclusion |
| S2 | The applicants must have Indian citizenship. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S3 | This scheme is only for women and girl children. | R2 | Applicant must be female | `gender` → profile field `gender` | inclusion |
| S4 | Any Individual Woman can apply under the scheme. | R3 | Applicant must be an individual woman | `x_is_individual_woman` (existing custom attribute) | inclusion |
| S5 | The minor account can also be opened by the guardian. | R4 | Guardian may open account on behalf of a minor girl | verbatim question (`__condition__`) | inclusion |
| S6 | There is no upper age limit and women of all ages can avail the benefits of this scheme. | R5 | No upper age limit applies | `x_no_upper_age_limit` (existing custom attribute) | inclusion |
| S7 | Note: An account opened under this Scheme shall be a single-holder type account. | U1 | Note: An account opened under this Scheme shall be a single-holder type account. | verbatim question (`__condition__`) | inclusion |
| S8 | An application for opening an account under this Scheme shall be made by a woman for herself, or by the guardian on behalf of a minor girl on or before March 31, 2025. | R7 | Application must be submitted by woman or guardian for minor girl by 31 March 2025 | `x_application_submitted_by_31_march_2025` (existing custom attribute) | inclusion |
| S9 | Note: An application for opening an account under this Scheme shall be made by a woman for herself, or by the guardian on behalf of a minor girl on or before March 31, 2025. | U2 | Note: An application for opening an account under this Scheme shall be made by a woman for herself, or by the guardian on behalf of a minor girl on or before March 31, 2025. | verbatim question (`__condition__`) | duplicate_information |

## 215. Aravanaippu Illam (scheme_id 240)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be lacking basic needs and proper care in society. | R1 | Applicant must be lacking basic needs and proper care in society | `x_lacks_basic_needs_and_proper_care` (existing custom attribute) | inclusion |
| S2 | The applicant should be 20 years or above in age. | R2 | Applicant must be 20 years or above in age | `age` → profile field `age` | inclusion |
| S3 | The applicant should not be suffering from communicable disease. | R3 | Applicant must not be suffering from communicable disease | `x_has_communicable_disease` (existing custom attribute) | exclusion (negated/NOT) |

## 216. Divyang Shiksha Protsahan Yojana (scheme_id 241)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `x_is_individual` (existing custom attribute) | inclusion |
| S2 | The applicant should Be a native of Madhya Pradesh. | R2 | Applicant must be a native of Madhya Pradesh | `state` → profile field `state` | inclusion |
| S3 | Disabled persons aged between 6 years to 18 years. | R3 | Applicant must be aged between 6 and 18 years | `age` → profile field `age` | inclusion |
| S3 | Disabled persons aged between 6 years to 18 years. | R4 | Applicant must be a disabled person | `is_disabled` → profile field `is_disabled` | inclusion |
| S4 | The applicant's percentage of disability is 40 or more. | R5 | Disability percentage must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S5 | The name should be mentioned on the Samagra portal and verified on the Sparsh portal. | R6 | Name must be mentioned on Samagra portal and verified on Sparsh portal | `x_name_on_samagra_and_verified_on_sparsh` (existing custom attribute) | inclusion |

## 217. Post Harvest Marketing Scheme (scheme_id 242)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a permanent resident of Meghalaya. | R1 | Applicant must be a permanent resident of Meghalaya | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a bonafide farmer engaged in agriculture. | R2 | Applicant must be a bonafide farmer engaged in agriculture | `is_farmer` → profile field `is_farmer` | inclusion |
| S3 | The applicant should possess owned or leased land of at least 0.2 hectares or more. | R3 | Applicant must possess owned or leased land of at least 0.2 hectares | `x_land_size_hectares` (existing custom attribute) | inclusion |

## 218. “Medical Camps (Allopathy and Indian systems of Medicine)" under Grant-in-Aid to Pondicherry Society for the Care of the Aged (PONCARE) (scheme_id 243)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be 60 years or above in age. | R1 | Applicant must be 60 years or older | `age` → profile field `age` | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R2 | Applicant must be a native or resident of Puducherry | `state` → profile field `state` | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R3 | Applicant must have resided in Puducherry for at least 5 years | `years_in_state` (existing registry attribute) | inclusion |

## 219. SERB - POWER Research Grants (scheme_id 244)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The aim of the ‘SERB - POWER Research Grants’ is to encourage emerging and eminent women researchers for an individual-centric and competitive mode of research funding to undertake R&D activities in frontier areas of science and engineering. | R3 | Applicant must be a woman researcher | `gender` → profile field `gender` | inclusion |
| S2 | Applicants [Principal Investigator (PI) and Co-Principal Investigator(s) (Co-PI(s))] should be Indian citizens. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S3 | The Applicant(s) must hold a regular academic/research position in a recognized academic institution or national laboratory or in any other recognized R&D institution in India. | R2 | Applicant must hold a regular academic/research position in a recognized institution in India | `x_holds_regular_position_in_india` (existing custom attribute) | inclusion |
| S4 | Male CO-PI is not allowed in the POWER Grant Research Scheme. | R4 | Applicant must not be a male Co-PI | `gender` → profile field `gender` | exclusion (negated/NOT) |
| S5 | PIs who have already got a POWER Grant, are not allowed to apply again in POWER Grant Scheme. | R5 | Applicant must not have already received a POWER Grant | `x_received_power_grant` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | JC Bose fellows and the PIs who have already completed two CRG are not allowed to apply for the POWER Grant Research Scheme. | R6 | Applicant must not be a JC Bose Fellow or have completed two CRG projects | `x_is_jc_bose_fellow_or_completed_two_crg` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | Note 01: Women Scientists cannot hold POWER Fellowship and POWER Grant at the same time. | R7 | Applicant cannot hold POWER Fellowship and POWER Grant simultaneously | `x_holds_power_fellowship` (existing custom attribute) | exclusion (negated/NOT) |

## 220. Awasiya Vidyala Yojana (scheme_id 245)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Initially, residential school scheme will be operated in districts Etawah, Bhadohi, Kannauj, Moradabad, Firozabad, Lalitpur, Bahraich, Ghaziabad, Kanpur, Azamgarh, Agra and Meerut. | R3 | Child must reside in an eligible district | `x_resides_in_eligible_district` (existing custom attribute) | inclusion |
| S2 | Parent must be registered construction workers. | R1 | Parent must be a registered construction worker | `x_child_of_registered_construction_worker` (existing custom attribute) | inclusion |
| S3 | Child must be fall within the range of 6 to 14 years. | R2 | Child must be between 6 and 14 years old | `x_child_below_14_years` (existing custom attribute) | inclusion |

## 221. Financial Assistance to Poor Scheduled Caste People Suffering From Prolonged Diseases (scheme_id 246)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a citizen of India. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should have resided continuously in the Union Territory of Puducherry for at least five years. | R2 | Applicant must have lived in Puducherry for at least 5 years | `years_in_state` (existing registry attribute) | inclusion |
| S3 | The applicant should be from Scheduled Caste. | R3 | Applicant must belong to Scheduled Caste | `social_category` → profile field `caste` | inclusion |
| S4 | The applicant should be at least 18 years of age. | R4 | Applicant must be at least 18 years old | `age` → profile field `age` | inclusion |
| S5 | The annual income of the applicant should not be more than ₹2,00,000/-. | R5 | Applicant's annual income must not exceed ₹2,00,000 | `annual_income` → profile field `income` | inclusion |

## 222. Award of Pre-matric Scholarship to the Students Whose Parents Are Engaged in Unclean Occupation (scheme_id 247)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be from a Scheduled Caste. | R1 | Applicant must be from a Scheduled Caste | `social_category` → profile field `caste` | inclusion |
| S2 | The applicant should be a Student. | R2 | Applicant must be a student | `is_student` (existing registry attribute) | inclusion |
| S3 | The applicant should be studying in Class 1st to Class 10th. | R3 | Applicant must be studying in Class 1st to Class 10th | `x_pursuing_pre_matric_education` (existing custom attribute) | inclusion |
| S4 | The applicant should be a Native/Resident of the Union Territory of Puducherry. | R4 | Applicant must be a native or resident of Puducherry | `x_is_puducherry_native_or_3yr_resident` (existing custom attribute) | inclusion |
| S5 | Either or both the parents of the applicant should be engaged in unclean occupation (Scavenger/ Flayer/ Tarner). | R5 | Either or both parents must be engaged in unclean occupation | `x_parent_engaged_in_unclean_occupation` (existing custom attribute) | inclusion |

## 223. Biju Patnaik Bravery Award (scheme_id 248)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a citizen of India. | R1 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Anybody who performs any spectacular act of bravery inside Odisha will be eligible to be considered for the Award. A resident of Odisha performing the spectacular act of bravery outside will also be eligible for this award. | R2 | Act of bravery must be performed inside Odisha or applicant must be an Odisha resident performing it outside | `x_act_in_odisha_or_resident` (existing custom attribute) | inclusion |
| S3 | The applicant should have rendered the act of bravery from 1st January to 31st December of the preceding year. | R3 | Act of bravery must be rendered between 1st January and 31st December of the preceding year | `x_act_in_preceding_year` (existing custom attribute) | inclusion |
| S4 | The applicant should not have been convicted of any criminal offence. | R4 | Applicant must not have been convicted of any criminal offence | `x_convicted_of_criminal_offence` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | The award shall be given to a person only once in his lifetime. | R5 | Applicant must not have received the award before in their lifetime | `x_received_award_before` (existing custom attribute) | exclusion (negated/NOT) |

## 224. AICTE-LILAVATI AWARD (scheme_id 249)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Institutional/ Team Level comprises either of students/ faculty/ both from AICTE approved technical institution/Deemed to be University. | R1 | Team must be from an AICTE approved technical institution or Deemed to be University | `x_is_aicte_approved_institution` (existing custom attribute) | inclusion |
| S1 | Institutional/ Team Level comprises either of students/ faculty/ both from AICTE approved technical institution/Deemed to be University. | R2 | Team must comprise students, faculty, or both | `x_employee_of_university_educational_institution_or_government` (existing custom attribute) | inclusion |
| S2 | Had undertaken remarkable intervention in the various sub-themes and made an impact in the society. | R3 | Team must have undertaken remarkable intervention and made an impact | `x_undertaken_remarkable_intervention` (existing custom attribute) | inclusion |
| S3 | The team has to showcase their work undertaken in the last two years from the date of announcement of the award for the cause of women empowerment. | R4 | Work must have been undertaken in the last two years from award announcement | `x_work_undertaken_in_last_two_years` (existing custom attribute) | inclusion |
| S4 | Note: The maximum team size will be 5 members having a minimum of 2 (two) women members. | R5 | Team must have a minimum of two women members | `x_team_has_min_two_women_members` (existing custom attribute) | inclusion |

## 225. Supply of Prosthetic Appliances to Differently Abled Persons (scheme_id 250)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R1_STATE", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R1 | Applicant must be a native/resident of Puducherry for at least 5 years | `x_is_puducherry_native_or_resident_for_at_least_5_years` (existing custom attribute) | inclusion |
| S1 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R1_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |
| S2 | The annual income of the applicant should not exceed ₹ 75,000/-. | R2 | Applicant's annual income must not exceed ₹ 75,000 | `annual_income` → profile field `income` | inclusion |
| S3 | The applicant should have a disability of 40% or above. | R3 | Applicant must have certified disability of 40% or above | `disability_percentage` → profile field `disability_percentage` | inclusion |

## 226. Supply of Invalid Carriages (Motorized Tri-cycles) to the Persons With Disabilities (scheme_id 251)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R1_STATE", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R1 | Applicant must be a native/resident of Puducherry UT for at least 5 years | `x_is_puducherry_native_or_resident_for_at_least_5_years` (existing custom attribute) | inclusion |
| S1 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R1_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |
| S2 | The annual income of the applicant should not exceed ₹ 75,000/- per annum. | R2 | Applicant's annual income must be at most ₹ 75,000 per year | `annual_income` → profile field `income` | inclusion |
| S3 | The applicant should have a locomotor disability affecting lower limbs to a degree not less than 65%. | R3 | Applicant must have a locomotor disability affecting lower limbs with certified disability percentage of at least 65% | `x_has_locomotor_disability_affecting_lower_limbs_at_least_65_percent` (existing custom attribute) | inclusion |
| S4 | The applicant should be certified by the Medical Authority that he/she is fit for operating the invalid carriage (motor tricycle). | R4 | Must have medical authority certification of fitness to operate the motor tricycle | `x_has_medical_certification_fit_for_motor_tricycle` (existing custom attribute) | inclusion |
| S5 | The applicant should not be in receipt of transport allowance for conveyance from the Department or any other source. | R5 | Applicant must not receive transport allowance for conveyance from the Department or any other source | `x_receives_transport_allowance_for_conveyance` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | The applicant should be in gainful employment or pursuing higher studies. | R6 | Applicant must be in gainful employment or pursuing higher studies | verbatim question (`__condition__`) | inclusion |

## 227. Rashtriya Vigyan Puraskar (scheme_id 252)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Scientists/ technologists / innovators working in government, private sector organizations or individuals working outside any organisation, who have made distinguished contributions in terms of path-breaking research or innovation or discovery in any fields of science, technology or technology- led innovation shall be eligible for the awards. | R2 | Must have made path-breaking research, innovation or discovery | `x_has_pathbreaking_contribution` (existing custom attribute) | inclusion |
| S2 | People of Indian origin staying abroad with exceptional contributions benefiting the Indian communities or society shall also be eligible for the awards The awards shall be given in the following four categories a) Vigyan Ratna (VR) award to be awarded to recognize lifetime achievements & contributions made in any field of science and technology. | R4 | Must have exceptional contributions benefiting Indian communities or society | `x_has_exceptional_contributions_benefiting_india` (existing custom attribute) | inclusion |
| S3 | All scientists, technologists and innovators working in any field of science in government or private organizations who have contributed or done pathbreaking research, technology led innovation or discovery in any fields of science or development of innovative technologies/ significant societal impact shall be eligible for the award. | R1 | Must be a scientist, technologist or innovator with distinguished contributions | `x_is_scientist_technologist_or_innovator` (existing custom attribute) | inclusion |
| S4 | Scientists, technologists and innovators of Indian origin abroad with exceptional contributions benefitting the Indian communities or society at large shall also be eligible. | R3 | Must be an Indian citizen or person of Indian origin staying abroad | `x_is_indian_or_pio_abroad` (existing custom attribute) | inclusion |
| S5 | Must work in one of the 13 specified domains | R5 | Must work in one of the 13 specified domains | verbatim question (`__unverified__`) | inclusion |
| S6 | Name as per Aadhaar/Valid Identity Proof. | R6 | Must have name as per Aadhaar or valid identity proof | `x_has_name_as_per_aadhaar` (existing custom attribute) | inclusion |

## 228. Grant of Financial Assistance to Differently Abled Person (scheme_id 253)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R2_STATE", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `x_is_individual` (existing custom attribute) | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R2 | Applicant must be a native/resident of Puducherry UT for at least 5 years | `x_is_puducherry_native_or_resident_for_at_least_5_years` (existing custom attribute) | inclusion |
| S2 | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. | R2_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |
| S3 | The applicant should have an annual income not exceeding ₹75,000/- per annum. | R3 | Annual income must be at most ₹75,000 per year | `annual_income` → profile field `income` | inclusion |
| S4 | For Orthopaedic/Deaf/Dumb/Blind, the disability of the applicant should be 40% and above. | R4 | For orthopaedic/deaf/dumb/blind, certified disability must be at least 40% | `disability_percentage` → profile field `disability_percentage` | inclusion |
| S5 | For the Mentally Retarded, the Intelligence Quotient (IQ) of the applicant should be below 69. | R5 | For mentally retarded, IQ must be below 69 | `x_iq_below_69_for_mentally_retarded` (existing custom attribute) | inclusion |

## 229. Opening and Maintenance of Boys and Girls Hostels (scheme_id 254)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R3_STATE", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be from a Scheduled Caste. | R1 | Applicant must belong to a Scheduled Caste | `social_category` → profile field `caste` | inclusion |
| S2 | The applicant should be a Student. | R2 | Applicant must be a student | `x_is_student` (existing custom attribute) | inclusion |
| S3 | The applicant should be a Native/Resident of the Union Territory of Puducherry for not less than 5 years. | R3 | Applicant must be a native/resident of Puducherry UT for at least 5 years | `x_is_puducherry_native_or_resident_for_at_least_5_years` (existing custom attribute) | inclusion |
| S3 | The applicant should be a Native/Resident of the Union Territory of Puducherry for not less than 5 years. | R3_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |
| S4 | For Other Economically Backward Classes, the Income of the parent/guardian should not exceed ₹ 75,000/-. | R4 | Parent/guardian income must not exceed ₹75,000 per year for Other Economically Backward Classes | verbatim question (`__condition__`) | exclusion (negated/NOT) |
| S5 | The Parent/Guardian of the applicant should not be living within a radius of 5 km from the hostel. | R5 | Parent/guardian must not live within 5 km of the hostel | `x_parent_guardian_lives_within_5_km_of_hostel` (existing custom attribute) | exclusion (negated/NOT) |

## 230. National Grassroots Innovation and Outstanding Traditional Knowledge Awards (scheme_id 255)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | National Innovation Foundation (NIF)-India, an autonomous body of the Department of Science and Technology, Government of India, invites entries of unaided technological innovations and traditional knowledge developed at grassroots by an individual (Citizen of India) or group. | R1 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | Uneducated or school dropout. | R2 | Applicant must be uneducated, a school dropout, a school student up to class 12, out of school up to age 17-18, an ITI/polytechnic student or diploma holder, or an individual innovator with no professional/technical training or science/technology education | `x_grassroots_innovator_eligible_education` (existing custom attribute) | inclusion |
| S3 | Students enrolled in professional courses like engineering, medical, pharmacy, etc., and professional graduates/ postgraduates. | R3 | Applicant must not be enrolled in professional courses or be a professional graduate/postgraduate | `x_enrolled_in_professional_course_or_graduate` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | Individuals affiliated with any formal institution and engaged in Scientific, Technological/ Technical or Research and Development related work. | R4 | Applicant must not be affiliated with a formal institution engaged in S&T/technical/R&D work | `x_institution_affiliated_staff_rd_work` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | Self-employed well qualified individuals, Professional freelancers. | R5 | Applicant must not be a self-employed well qualified individual or professional freelancer | `x_self_employed_well_qualified_or_freelancer` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | Retired persons with professional Scientific, Technological/ Technical or Research and Development related work experience. | R6 | Applicant must not be a retired person with professional S&T/technical/R&D work experience | `x_retired_with_st_rd_experience` (existing custom attribute) | exclusion (negated/NOT) |

## 231. Balika Samrithi Yojana (scheme_id 256)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R5_STATE", "U1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `x_is_child` (existing custom attribute) | inclusion |
| S2 | The target beneficiaries are girl children born on or after 15-8-97. | R2 | Applicant must be a girl child born on or after 15 August 1997 | `x_is_girl_child_born_on_or_after_15_august_1997` (existing custom attribute) | inclusion |
| S3 | The applicant should be a girl child born on or after 15-8-97. | U1 | - The applicant should be a girl child born on or after 15-8-97. | verbatim question (`__condition__`) | inclusion |
| S4 | The annual income of the family of the applicant should not exceed ₹15,000. | R3 | Annual family income must not exceed ₹15,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | The applicant should be a citizen of India. | R4 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S6 | The applicant should be a native of the Union Territory of Pondicherry by birth or continuous residence for not less than 3 years. | R5 | Applicant must be a native of Puducherry by birth or have continuous residence for not less than 3 years | `x_is_puducherry_native_or_resident_for_at_least_3_years` (existing custom attribute) | inclusion |
| S6 | The applicant should be a native of the Union Territory of Pondicherry by birth or continuous residence for not less than 3 years. | R5_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |

## 232. Educational Allowances to the Children of Widows (scheme_id 257)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R2_STATE", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a citizen of India. | R1 | Applicant must be a citizen of India | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The applicant should be a native of the Union Territory of Pondicherry by birth or continuous residence for not less than 3 years. | R2 | Applicant must be a native of Puducherry by birth or have continuous residence for at least 3 years | `x_is_puducherry_native_or_resident_for_at_least_3_years` (existing custom attribute) | inclusion |
| S2 | The applicant should be a native of the Union Territory of Pondicherry by birth or continuous residence for not less than 3 years. | R2_STATE | Applicant must live in Puducherry | `state` → profile field `state` | inclusion |
| S3 | The applicant should be a widow. | R3 | Applicant must be a widow | verbatim question (`__condition__`) | inclusion |
| S4 | The annual income of the applicant should not exceed ₹24,000. | R4 | Applicant's annual income must be at most ₹24,000 | `annual_income` → profile field `income` | inclusion |
| S5 | The child of the applicant should be a Student. | R5 | Applicant must have a child who is a student | `x_child_is_student` (existing custom attribute) | inclusion |
| S6 | The child of the applicant should have obtained not less than 50% marks in every class. | R6 | Applicant's child must have obtained at least 50% marks in every class | `x_child_marks_at_least_50_percent_every_class` (existing custom attribute) | inclusion |

## 233. Grant of Subsidy for Procurement of Vehicle (scheme_id 258)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should belong to the fishermen's community and must be a resident of the Union Territory of Puducherry by domicile or birth. | R1 | Applicant must belong to the fishermen's community | `is_fisherman` (existing registry attribute) | inclusion |
| S1 | The applicant should belong to the fishermen's community and must be a resident of the Union Territory of Puducherry by domicile or birth. | R2 | Applicant must be a resident of Puducherry by domicile or birth | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant's age should not be less than 18 years old or more than 50 years of age. | R3 | Applicant must be between 18 and 50 years old | `age` → profile field `age` | inclusion |
| S3 | The applicant should not have availed the benefit of a loan/subsidy under the scheme earlier for the purpose for which the subsidy is sought. | R4 | Applicant must not have availed subsidy under this scheme earlier | `x_availed_self_employment_benefit` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | The applicant should be a member of a Fishermen Cooperative Society and should not have any overdue with the society/department. | R5 | Applicant must be a member of a Fishermen Cooperative Society | `x_member_of_fisheries_cooperative_society` (existing custom attribute) | inclusion |
| S4 | The applicant should be a member of a Fishermen Cooperative Society and should not have any overdue with the society/department. | R6 | Applicant must not have any overdue with society or department | `loan_default_history` (existing registry attribute) | exclusion (negated/NOT) |
| S5 | The applicant should possess a driving license issued by the Transport Authority for driving a moped/auto goods carrier or transport vehicle. | R7 | Applicant must possess a valid driving license for moped/auto goods carrier or transport vehicle | `x_has_valid_transport_license` (existing custom attribute) | inclusion |
| S6 | The applicant should not be employed in Government/Government undertakings/Societies either on a regular/part-time or temporary basis. | R8 | Applicant must not be employed in Government/Government undertakings/Societies | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |

## 234. Subsidy for the Purchase of Wooden/Fiber Reinforced Plastic/Steel Mechanised Boats (scheme_id 259)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", {"op": "any", "items": ["R9", "R10", "R11"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should either belong to the fishermen community or be one of those professionally engaged in fishing/fish trade occupation on a full-time basis/prospective entrepreneurs. | R1 | Applicant must be a fisherman or full-time fishing trade professional or entrepreneur | `x_engaged_in_marine_fisheries_full_time` (existing custom attribute) | inclusion |
| S2 | The applicant must have resided in the Union territory of Puducherry for a continuous period of not less than five years at the time of applying for extending subsidies/ grants. - The applicant must have been enrolled as a member of the Fishermen Co-operative Society and be above the age of 23 years and below 60 years. | R2 | Applicant must have resided in Puducherry for at least 5 years continuously | `years_in_state` (existing registry attribute) | inclusion |
| S2 | The applicant must have resided in the Union territory of Puducherry for a continuous period of not less than five years at the time of applying for extending subsidies/ grants. - The applicant must have been enrolled as a member of the Fishermen Co-operative Society and be above the age of 23 years and below 60 years. | R3 | Applicant must be a member of Fishermen Co-operative Society | `x_member_of_fisheries_cooperative_society` (existing custom attribute) | inclusion |
| S2 | The applicant must have resided in the Union territory of Puducherry for a continuous period of not less than five years at the time of applying for extending subsidies/ grants. - The applicant must have been enrolled as a member of the Fishermen Co-operative Society and be above the age of 23 years and below 60 years. | R4 | Applicant age must be above 23 years | `age` → profile field `age` | inclusion |
| S2 | The applicant must have resided in the Union territory of Puducherry for a continuous period of not less than five years at the time of applying for extending subsidies/ grants. - The applicant must have been enrolled as a member of the Fishermen Co-operative Society and be above the age of 23 years and below 60 years. | R5 | Applicant age must be below 60 years | `age` → profile field `age` | inclusion |
| S3 | The applicant must not have been a recipient of Old Age Pension, issued by the department. - The applicant should not be employed in Government/ Government Undertakings/Fishermen Co-operative Society. - The applicant must not have any dues to be paid to the Department/Fishermen Co-operative Societies at the time of making the application. - In the case of male applicants, they should possess sea fishing experience in any mechanized boat for a minimum period of 5 years. | R6 | Applicant must not be employed in Government or Government Undertakings or Fishermen Co-operative Society | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |
| S3 | The applicant must not have been a recipient of Old Age Pension, issued by the department. - The applicant should not be employed in Government/ Government Undertakings/Fishermen Co-operative Society. - The applicant must not have any dues to be paid to the Department/Fishermen Co-operative Societies at the time of making the application. - In the case of male applicants, they should possess sea fishing experience in any mechanized boat for a minimum period of 5 years. | R7 | Applicant must not be a recipient of Old Age Pension | `is_pensioner` → profile field `is_pensioner` | exclusion (negated/NOT) |
| S3 | The applicant must not have been a recipient of Old Age Pension, issued by the department. - The applicant should not be employed in Government/ Government Undertakings/Fishermen Co-operative Society. - The applicant must not have any dues to be paid to the Department/Fishermen Co-operative Societies at the time of making the application. - In the case of male applicants, they should possess sea fishing experience in any mechanized boat for a minimum period of 5 years. | R8 | Applicant must have no dues to Department or Fishermen Co-operative Societies | `x_is_defaulter_government_scheme` (existing custom attribute) | exclusion (negated/NOT) |
| S3 | The applicant must not have been a recipient of Old Age Pension, issued by the department. - The applicant should not be employed in Government/ Government Undertakings/Fishermen Co-operative Society. - The applicant must not have any dues to be paid to the Department/Fishermen Co-operative Societies at the time of making the application. - In the case of male applicants, they should possess sea fishing experience in any mechanized boat for a minimum period of 5 years. | R9 | Male applicants must have 5 years sea fishing experience in mechanized boat | `x_has_sea_fishing_experience_5_years` (existing custom attribute) | inclusion |
| S4 | In the case of women applicants, they should possess sufficient fishing trade experience. - In the case of entrepreneurs, they should possess fishing trade experience. | R10 | Women applicants must have sufficient fishing trade experience | `x_has_fishing_trade_experience` (existing custom attribute) | inclusion |
| S4 | In the case of women applicants, they should possess sufficient fishing trade experience. - In the case of entrepreneurs, they should possess fishing trade experience. | R11 | Entrepreneur applicants must have fishing trade experience | `x_has_fishing_trade_experience` (existing custom attribute) | inclusion |

## 235. Widow Pension (CBOCWWB) (scheme_id 260)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme “Widow Pension” was started by the Chandigarh Building and Other Construction Workers Welfare Board (CBOCWWB), Labour Department, Chandigarh. | R3 | Applicant must be resident of Chandigarh | `state` → profile field `state` | inclusion |
| S2 | The deceased worker should have been working at the establishment, registered under the Punjab Labour Welfare Fund Act, 1965 and his contributions to the labour welfare fund should have been regularly received by the board. | R5 | Deceased worker must have been registered under Punjab Labour Welfare Fund Act, 1965 | `x_deceased_worker_registered_under_plwf_act` (existing custom attribute) | inclusion |
| S2 | The deceased worker should have been working at the establishment, registered under the Punjab Labour Welfare Fund Act, 1965 and his contributions to the labour welfare fund should have been regularly received by the board. | R6 | Deceased worker contributions must be regularly received by the Board | `x_deceased_worker_contributions_regular` (existing custom attribute) | inclusion |
| S3 | The financial assistance will be given on the production of the death certificate issued by the competent authority along with self-declaration for not withdrawing pension from any other sources/office/factory. | R7 | Death certificate must be produced | `x_has_death_certificate` (existing custom attribute) | inclusion |
| S3 | The financial assistance will be given on the production of the death certificate issued by the competent authority along with self-declaration for not withdrawing pension from any other sources/office/factory. | R8 | Self-declaration for not withdrawing pension from other sources | `x_self_declaration_no_other_pension` (existing custom attribute) | inclusion |
| S4 | The financial assistance will not be given to those beneficiaries who are covered under EPF. | R4 | Applicant must not be covered under EPF | `is_pensioner` → profile field `is_pensioner` | exclusion (negated/NOT) |
| S5 | The widow of a male construction worker would be eligible to avail the benefit of this scheme only if the male construction worker was a member of the Board for at least the last six months. | R1 | Applicant must be a widow | `is_widow` → profile field `is_widow` | inclusion |
| S5 | The widow of a male construction worker would be eligible to avail the benefit of this scheme only if the male construction worker was a member of the Board for at least the last six months. | R2 | Applicant must be female | `gender` → profile field `gender` | inclusion |
| S5 | The widow of a male construction worker would be eligible to avail the benefit of this scheme only if the male construction worker was a member of the Board for at least the last six months. | R9 | Deceased worker must have been Board member for at least six months | `x_deceased_worker_board_member_six_months` (existing custom attribute) | inclusion |
| S6 | The widow should apply for the benefit of this scheme within one year. | R10 | Application must be submitted within one year | `x_application_within_one_year` (existing custom attribute) | inclusion |

## 236. Scholarship to the Ward of Beneficiary (CBOCWWB) (scheme_id 261)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Under this scheme, financial assistance in the form of scholarship shall be granted to the children/wards of workers who are registered under the CBOCWWB on the basis of the percentage of marks obtained in 10th, 12th & Graduation. | R1 | Parent must be a registered CBOCWWB beneficiary member | `x_parent_registered_with_bocw_board` (existing custom attribute) | inclusion |
| S2 | Any worker/beneficiary will be eligible to avail the benefit of the scheme only after 06 months of becoming the beneficiary member of the Chandigarh Building and Other Construction Workers Welfare Board at least for the last six months. | R2 | Parent must be a member for at least six months | `x_months_since_bocw_membership` (existing custom attribute) | inclusion |
| S3 | The scholarship application will not be entertained on getting a compartment in any of the subjects. | R3 | Student must not have a compartment in any subject | `x_has_compartment_in_subject` (existing custom attribute) | exclusion (negated/NOT) |
| S4 | In case a scholarship is granted to the children of the workers from any other institution then he will not be entitled to get a scholarship from the Board. | R4 | Student must not receive a scholarship from any other institution | `x_availing_other_scholarship_stipend_assistance` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | The scholarship will be given upto two children of the worker. | R5 | Student must be one of up to two children of the worker | `x_i_am_first_or_second_child_of_worker` (existing custom attribute) | inclusion |
| S6 | The applicant should apply for a Scholarship within three months from the date of issue of the mark sheet of the student. | R6 | Application must be made within three months of mark sheet issue | `x_application_within_three_months_of_delivery` (existing custom attribute) | inclusion |

## 237. Amma Two Wheeler Scheme for Working Women (scheme_id 262)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native of and residing in Tamil Nadu. | R1 | Applicant must be a native of and residing in Tamil Nadu | `state` → profile field `state` | inclusion |
| S2 | The applicant should be in the age group of 18 to 40 years. | R2 | Applicant must be between 18 and 40 years old | `age` → profile field `age` | inclusion |
| S3 | The applicant should know how to drive and possess a valid Two Wheeler / Learner License Registration (LLR) at the time of applying. | R3 | Applicant must know how to drive and hold a valid two-wheeler license or LLR | `x_has_valid_transport_license` (existing custom attribute) | inclusion |
| S4 | The annual income of the beneficiary should not exceed ₹ 2,50,000/-. | R4 | Annual income must not exceed ₹2,50,000 | `annual_income` → profile field `income` | inclusion |
| S5 | Only woman and only one woman will be eligible to avail of the benefit in a family. | R5 | Only one woman per family is eligible | `x_one_person_per_family` (existing custom attribute) | inclusion |
| S5 | Only woman and only one woman will be eligible to avail of the benefit in a family. | R7 | Applicant must be a woman or transgender | `gender` → profile field `gender` | inclusion |
| S6 | The applicant should have appeared for the class 8th examination (Passed/Failed). | R6 | Applicant must have appeared for class 8th examination | `education_level` → profile field `education` | inclusion |
| S7 | Women who are engaged individually or collectively as a group for a livelihood activity/wage employment and are commuting for a long distance and their earnings being the primary source of income for the family are the intended beneficiaries. | R8 | Applicant must be engaged in livelihood activity or wage employment | `x_engaged_in_trade_on_registration` (existing custom attribute) | inclusion |

## 238. Mukhya mantri Krishak Udyami Yojana (scheme_id 263)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant must be a permanent resident of Madhya Pradesh. | R1 | Applicant must be a permanent resident of Madhya Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The age of the applicant should be between 18 to 45 years. | R2 | Applicant must be between 18 and 45 years old | `age` → profile field `age` | inclusion |
| S3 | Educational qualification should be a minimum of 10th class. | R3 | Applicant must have at least 10th class education | `education_level` → profile field `education` | inclusion |
| S4 | The parents of the beneficiary should not have their agricultural land. | R4 | Parents of the beneficiary must not own agricultural land | `owns_agricultural_land` → profile field `own_agricultural_land` | exclusion (negated/NOT) |
| S5 | The applicant should not be an income taxpayer. | R5 | Applicant must not be an income taxpayer | `is_income_tax_payer` (existing registry attribute) | exclusion (negated/NOT) |

## 239. Widow Pension-West Bengal (scheme_id 264)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The beneficiary must be widow girl/woman. | R1 | Applicant must be a widow | verbatim question (`__condition__`) | inclusion |
| S2 | The beneficiary should attain the age of 60 years or more. | R2 | Applicant must be at least 60 years old | `age` → profile field `age` | inclusion |
| S3 | The beneficiary must be a citizen of India and a resident of West Bengal. | R3 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S3 | The beneficiary must be a citizen of India and a resident of West Bengal. | R4 | Applicant must be a resident of West Bengal | `state` → profile field `state` | inclusion |
| S4 | The beneficiary family income must not exceed ₹ 1,000/- per month. | R5 | Annual family income must be at most ₹ 12,000 | `annual_family_income` → profile field `annual_family_income` | inclusion |
| S5 | The beneficiary must not be maintained by any of her relative. | R6 | Applicant must not be maintained by any relative | verbatim question (`__condition__`) | exclusion |
| S6 | The beneficiary must have been a resident of West Bengal for at least ten years on the date of making the application. | R7 | Applicant must have been a resident of West Bengal for at least 10 years | `x_years_resident_in_west_bengal` (new custom — pending review) | inclusion |
| S7 | Professional beggars and mendicants are not eligible for the pension. | R8 | Applicant must not be a professional beggar or mendicant | `x_is_professional_beggar_or_mendicant` (existing custom attribute) | exclusion (negated/NOT) |
| S8 | An applicant who is already a recipient of a pension under another scheme, such as the Disability Pension, Old Age Pension, or Farmers’ Pension, is not eligible for the Widow Pension. | R9 | Applicant must not already receive a pension under another scheme such as Disability Pension, Old Age Pension, or Farmers’ Pension | `x_receives_pension_under_another_scheme` (existing custom attribute) | exclusion (negated/NOT) |

## 240. Biotechnology Ignition Grant Scheme (scheme_id 265)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The individual applicant should be an Indian citizen. | R1 | Applicant must be an Indian citizen | `is_citizen` (existing registry attribute) | inclusion |
| S2 | The primary applicant should be the Project Leader. | R2 | Applicant must be the Project Leader | `x_is_project_leader` (existing custom attribute) | inclusion |
| S3 | The applicant has to be incubated in an incubator (Incubator could be located anywhere in the country and may/may not be supported by BIRAC). | R3 | Applicant must be incubated in an incubator | `x_is_incubated_in_incubator` (existing custom attribute) | inclusion |
| S4 | If the applicant is formally employed (or registered as a student) with an academic or research organization, then | R6 | Applicant must not be formally employed or a student without NOC or undertaking | `x_is_formally_employed_or_registered_as_student_without_noc_or_undertaking` (existing custom attribute) | exclusion (negated/NOT) |
| S5 | If the applicant is formally employed with a for-profit company/LLP, | R7 | Applicant must not be formally employed with a for-profit company/LLP without undertaking or company route | `x_is_formally_employed_with_for_profit_company_without_undertaking_or_company_route` (existing custom attribute) | exclusion (negated/NOT) |
| S6 | An individual who is a promoter shareholder of a Biotech company or one of the partners in a Biotech LLP will not be allowed to apply as an individual, irrespective of the percentage of shareholding of the applicant in the company. | R4 | Applicant must not be a promoter shareholder or partner in a Biotech company or LLP | `x_is_promoter_shareholder_or_partner_in_biotech_company_or_llp` (existing custom attribute) | exclusion (negated/NOT) |
| S7 | The Project Leader must have completed basic undergraduate training in any discipline. | R8 | Project Leader must have completed basic undergraduate training | `education_level` → profile field `education` | inclusion |
| S8 | Note 06: BIG support can be provided only once to any individual/startup. | R5 | Applicant must not have received BIG support before | `x_has_received_big_support_before` (existing custom attribute) | exclusion (negated/NOT) |
| S9 | Note 08: Scientists, Faculty, Research Scholars, and Graduates in any discipline incubating/ intend to incubate at a Bio Incubator. | R9 | Applicant must be a Scientist, Faculty, Research Scholar, or Graduate incubating at a Bio Incubator | `x_is_scientist_faculty_research_scholar_or_graduate_incubating_at_bio_incubator` (existing custom attribute) | inclusion |

## 241. Green Business Scheme (scheme_id 266)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "individual", "label": "Individual"}] | R1 | Applicant must be an individual | `applies_as_organisation` (existing registry attribute) | inclusion |
| S2 | Safai Karamcharis, Scavengers, and their Dependents are eligible for the scheme. | R2 | Applicant must be a Safai Karamchari, Scavenger, or their dependent | `x_is_safai_karamchari_scavenger_or_dependent` (existing custom attribute) | inclusion |

## 242. Mukhyamantri Shramik Siyaan Sahayata Yojana (scheme_id 267)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Labor Department of Chhattisgarh State started this scheme &quot;Mukhyamantri Shramik Siyaan Sahayata Yojana&quot; for Construction Workers on 12 May 2022. | R3 | Applicant must reside in Chhattisgarh | `state` → profile field `state` | inclusion |
| S2 | The beneficiary should be registered under the Board as a construction worker for at least the last 03 years. | R2 | Applicant must be registered as a construction worker for at least 3 years | `x_registered_construction_worker` (existing custom attribute) | inclusion |
| S3 | Workers must be between the ages of 59 and 60. | R1 | Applicant must be between 59 and 60 years old | `age` → profile field `age` | inclusion |

## 243. Bina Mulya Samajik Suraksha Yojana (scheme_id 268)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", {"op": "any", "items": ["R5", "R6"]}, "R7", "R8"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The scheme covers all unorganized workers, including construction workers, transport workers, and self-employed workers. | R1 | Applicant must be an unorganized worker (construction worker, transport worker, or self-employed worker) | `x_is_unorganized_worker_under_wb_unorganized_sector_workers_welfare_act` (existing custom attribute) | inclusion |
| S2 | All wage earners that also includes self-employed person mentioned under Part A and Part B of the Schedule for the West Bengal Unorganized Sector Workers Welfare Act, 2007, Forty-six (46) unorganized industries as mentioned under Part A of the Schedule: 1. | R2 | Applicant must be a wage earner or self-employed person listed under Part A or Part B of the Schedule of the West Bengal Unorganized Sector Workers Welfare Act, 2007 | `x_is_wage_earner_or_self_employed_under_wb_unorganized_sector_workers_welfare_act_schedule` (existing custom attribute) | inclusion |
| S3 | Applicant must be a resident of West Bengal. | R3 | Applicant must be a resident of West Bengal | `state` → profile field `state` | inclusion |
| S4 | Applicant should be between 18-60 years of age. | R4 | Applicant age must be between 18 and 60 years | `age` → profile field `age` | inclusion |
| S5 | Applicant family income should not exceed ₹ 6, 500/- per month except construction & transport workers. | R5 | Annual family income must be at most ₹ 78,000 per year unless the applicant is a construction or transport worker | verbatim question (`__condition__`) | exclusion (negated/NOT) |
| S5 | Applicant family income should not exceed ₹ 6, 500/- per month except construction & transport workers. | R8 | Applicant must be a construction worker or transport worker to be exempt from the family income cap | verbatim question (`__condition__`) | inclusion |
| S6 | For construction & transport workers family income has no upper limit. | R6 | No family income limit applies if the applicant is a construction or transport worker | verbatim question (`__condition__`) | inclusion |
| S7 | The period for calculation of average family income will be 12 months prior to the month in which application is made. | R7 | Family income must be calculated over the 12 months prior to the month of application | verbatim question (`__condition__`) | inclusion |

## 244. Thakur Sen Negi Utkrisht Chatravriti Yojana (scheme_id 269)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a bona fide of Himachal Pradesh. | R1 | Applicant must be a bona fide resident of Himachal Pradesh | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant should be a Student. | R2 | Applicant must be a student | `is_student` (existing registry attribute) | inclusion |
| S3 | The applicant should belong to the Scheduled Tribes Category. | R3 | Applicant must belong to the Scheduled Tribes category | `social_category` → profile field `caste` | inclusion |
| S4 | The applicant should have passed Class 10th. | R4 | Applicant must have passed Class 10th | `education_level` → profile field `education` | inclusion |
| S5 | The applicant should be in the top 100 Girls or top 100 Boys students, as declared in the result of the Matric Examination conducted by the Himachal Pradesh Board of School Education. | R5 | Applicant must be among top 100 girls or top 100 boys in Matric result | `x_top_one_percent_class_10_board` (existing custom attribute) | inclusion |
| S6 | The applicant should be studying in a recognized (including Professional / Technical) institution within or outside the State. | R6 | Applicant must be studying in a recognized institution | `x_studying_at_recognized_government_school` (existing custom attribute) | inclusion |
| S7 | The applicant should have a Bank Account. | R7 | Applicant must have a bank account | `has_bank_account` → profile field `bank_account_available` | inclusion |

## 245. Anti Bird Net (scheme_id 270)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be a native of Rajasthan. | R1 | Applicant must be a native of Rajasthan | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The applicant must have ownership of cultivable land, his own fruit orchard, and an irrigation source. | R2 | Applicant must own cultivable land | `owns_agricultural_land` → profile field `own_agricultural_land` | inclusion |
| S2 | The applicant must have ownership of cultivable land, his own fruit orchard, and an irrigation source. | R3 | Applicant must own a fruit orchard | `x_owns_fruit_orchard` (existing custom attribute) | inclusion |
| S2 | The applicant must have ownership of cultivable land, his own fruit orchard, and an irrigation source. | R4 | Applicant must have an irrigation source | `x_has_irrigation_source` (existing custom attribute) | inclusion |

## 246. Full Medical Checkup Assistance Scheme- Gujarat Labour Welfare Board (scheme_id 271)

Source method: `db_ok` · Logic: `{"op": "any", "items": [{"op": "all", "items": ["R1", "R3", "R4", "R5"]}, {"op": "all", "items": ["R2", "R3", "R4", "R5"]}]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The objective of the scheme is to conduct health check-ups for male Shramyogis above 45 years of age and female Shram Yogis above 35 years of age who are working in the organized sector in the state of Gujarat. | R2 | Applicant must be a female Shram Yogi above 35 years old | `age` → profile field `age` | inclusion |
| S1 | The objective of the scheme is to conduct health check-ups for male Shramyogis above 45 years of age and female Shram Yogis above 35 years of age who are working in the organized sector in the state of Gujarat. | R3 | Applicant must work in the organized sector | `is_industrial_worker` (existing registry attribute) | inclusion |
| S1 | The objective of the scheme is to conduct health check-ups for male Shramyogis above 45 years of age and female Shram Yogis above 35 years of age who are working in the organized sector in the state of Gujarat. | R4 | Applicant must reside in Gujarat | `state` → profile field `state` | inclusion |
| S2 | Only those workers (Shramyogi) who’s Labour Welfare Fund has been paid regularly by their organization/unit for the last one year will be eligible. | R5 | Labour Welfare Fund must have been paid regularly for one year | `x_lwf_paid_regularly_last_year` (new custom — pending review) | inclusion |
| S3 | The male Shram Yogis above 45 years of age and female Shram Yogis above 35 years of age working in the organized sector will be eligible to avail of the benefits under the scheme. | R1 | Applicant must be a male Shram Yogi above 45 years old | `age` → profile field `age` | inclusion |

## 247. Mumkin - Livelihood Generation Scheme (scheme_id 272)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | Applicant must be domicile of Jammu and Kashmir. | R1 | Applicant must be a domicile of Jammu and Kashmir | `is_domicile_of_state` (existing registry attribute) | inclusion |
| S2 | The age of the applicant should be between 18 to 35 years. | R2 | Applicant must be between 18 and 35 years old | `age` → profile field `age` | inclusion |
| S3 | Applicant must be unemployed. | R3 | Applicant must be unemployed | `is_unemployed` (existing registry attribute) | inclusion |
| S4 | Applicant must have commercial driving license - In case, renting a vehicle to someone else : Affidavit required to be submit with his/her commercial driving license 1. | R4 | Applicant must hold a commercial driving license | `x_has_commercial_driving_license` (existing custom attribute) | inclusion |
| S5 | Applicant must not be received any financial assistance or subsidy from government organization for self employment. | R5 | Applicant must not have received government financial assistance or subsidy for self-employment before | `x_has_received_government_self_employment_assistance` (existing custom attribute) | exclusion (negated/NOT) |

## 248. Spectacle Grant (Sainik Welfare) (scheme_id 273)

Source method: `db_ok` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The members of the Ex-Servicemen Contributory Health Scheme (ECHS) are not eligible. | R3 | Applicant must not be a member of ECHS | `x_member_of_echs` (existing custom attribute) | exclusion (negated/NOT) |
| S2 | The applicant should be an [Ex-serviceman](https://sainik.py.gov.in/definition-ex-servicemen)/Widow of an Ex-serviceman.- The applicant should be [registered ](https://sainik.py.gov.in/registration-procedure)with the Department of Sainik Welfare, Puducherry.- The applicant should not be a member of the Ex-Servicemen Contributory Health Scheme (ECHS). | R1 | Applicant must be an Ex-serviceman or widow of an Ex-serviceman | `x_is_ex_serviceman_or_dependent` (existing custom attribute) | inclusion |
| S2 | The applicant should be an [Ex-serviceman](https://sainik.py.gov.in/definition-ex-servicemen)/Widow of an Ex-serviceman.- The applicant should be [registered ](https://sainik.py.gov.in/registration-procedure)with the Department of Sainik Welfare, Puducherry.- The applicant should not be a member of the Ex-Servicemen Contributory Health Scheme (ECHS). | R2 | Applicant must be registered with the Department of Sainik Welfare, Puducherry | `x_registered_with_state_department` (existing custom attribute) | inclusion |
| S3 | The scope of this scheme will not apply to those ESM / living spouse/widows who are re-employed as regular / deemed to be regular in Government/Public Sector Undertakings/Private Organizations and self-employed IT assesses. | R4 | Applicant must not be re-employed as regular in Government/Public Sector/Private Organizations | `is_government_employee` (existing registry attribute) | exclusion (negated/NOT) |
| S3 | The scope of this scheme will not apply to those ESM / living spouse/widows who are re-employed as regular / deemed to be regular in Government/Public Sector Undertakings/Private Organizations and self-employed IT assesses. | R5 | Applicant must not be a self-employed IT assessee | `is_self_employed` (existing registry attribute) | exclusion (negated/NOT) |

## 249. Scheme of Awarding Porkizhi to the Indigent Kalaimamani Awardee Artists (scheme_id 274)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R3", "R4", "R5", "GEO_SCHEME"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | [{"value": "artists", "label": "Artists"}] | R1 | Applicant must be an artist | `is_artist` (existing registry attribute) | inclusion |
| S1 | [{"value": "artists", "label": "Artists"}] | U1 | [{"value": "artists", "label": "Artists"}] | verbatim question (`__condition__`) | duplicate_information |
| S2 | "Scheme of Awarding Porkizhi to the Indigent Kalaimamani Awardee Artists" was launched by the Art and Culture Department, Government of Tamil Nadu. | GEO_SCHEME | Applicant must live in Tamil Nadu | `state` → profile field `state` | inclusion |
| S3 | The artists who have already received the Kalaimamani Award and who are presently in indigent circumstances are awarded financial assistance of ₹15,000/-. | U2 | 1. The applicant should be an artist. | verbatim question (`__condition__`) | benefit_description |
| S4 | The applicant should have received the Kalaimamani Award. | R2 | Must have received the Kalaimamani Award | `x_has_received_kalaimamani_award` (existing custom attribute) | inclusion |
| S5 | The applicant should be living under indigent circumstances. | R3 | Must be living under indigent circumstances | verbatim question (`__condition__`) | inclusion |
| S6 | The age of the applicant should be 58 years or above. | R4 | Age must be at least 58 years | `age` → profile field `age` | inclusion |
| S7 | The annual income of the applicant should not exceed ₹12,000/-. | R5 | Annual income must not exceed ₹12,000 | `annual_income` → profile field `income` | inclusion |

## 250. Scheme of Encouragement to Young Artists (scheme_id 275)

Source method: `llm_missing_run` · Logic: `{"op": "all", "items": ["R1", "R2", "R6", {"op": "any", "items": ["R3", "R4", "R5"]}, "V1"]}`

| Source ID | Original Source Statement | Rule ID | Extracted Condition | Attribute Mapping | Logical Role |
|---|---|---|---|---|---|
| S1 | The applicant should be an artist. | R1 | Applicant must be an artist | `x_is_artist` (existing custom attribute) | inclusion |
| S2 | The applicant should be a domicile of Tamil Nadu. | R2 | Applicant must be a domicile of Tamil Nadu | `state` → profile field `state` | inclusion |
| S3 | In the case of music artist, the age should be above 16 years and within 30 years. | R3 | Music artist age must be above 16 years and at most 30 years | verbatim question (`__condition__`) | inclusion |
| S4 | In the case of Bharatanatyam artist, the age should be over 15 years and within 30 years. | R4 | Bharatanatyam artist age must be above 15 years and at most 30 years | verbatim question (`__condition__`) | inclusion |
| S5 | The orchestra artists such as ghatam, ganjira, muharshingh, konnakkol are also eligible to apply. | R5 | Orchestra artists such as ghatam, ganjira, muharshingh, konnakkol are eligible | `x_is_orchestra_artist_ghatam_ganjira_muharshingh_konnakkol` (existing custom attribute) | inclusion |
| S6 | The artist should participate in any one of the following performances: Vocal, Bharatanatyam, Kathakalakshepam, Veena, Violin (solo) Nadaswaram, Flute, Jalatharangam, Gottuvadhyam, Clarinet, Guitar, Mandolin, Saxophone. | R6 | Applicant must participate in one of the listed performances | `x_participates_in_listed_performance` (existing custom attribute) | inclusion |
| S7 | The artiste selected already in one art discipline can apply for another also. | V1 | The artiste selected already in one art discipline can apply for another also. | verbatim question (`__condition__`) | inclusion |
