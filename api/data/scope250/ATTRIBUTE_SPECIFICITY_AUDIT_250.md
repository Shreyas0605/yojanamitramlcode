# Attribute Specificity Audit — First 250 Schemes

This audit tests whether each mapped attribute means exactly what the source requires. It targets broad-proxy substitutions and missing qualifiers (thresholds, durations, registration, scope). Flags are review items; high-confidence corrections are recorded in the scheme models.

High-severity flags: **0**; medium: **24**; low: **0**.

## Flags by check

| Check | Flags |
|---|---:|
| threshold encoded in boolean name (`threshold_in_boolean_name`) | 19 |
| self-declaration on a documentary attribute (`self_declaration_on_documentary`) | 2 |
| duration qualifier missing (`duration_qualifier_missing`) | 2 |
| generic farmer for tenant farmer (`generic_farmer_for_tenant`) | 1 |

## Schemes with high-severity specificity flags (0)

| # | id | Scheme | Flags | Checks |
|---:|---:|---|---:|---|

## Per-scheme findings

### 15. Pradhan Mantri Fasal Bima Yojana (PMFBY) (scheme_id 15)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `self_declaration_on_documentary` | R4 | `x_insured_area_matches_land_records_and_sowing_declaration` | applicant-reported attribute | The source allows a self-declaration, but the mapped attribute implies documentary evidence. | The area insured must match the area specified in the land records and the sowing declaration. |

### 16. Kisan Credit Card (KCC) (scheme_id 16)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `generic_farmer_for_tenant` | R1 | `is_farmer` | is_tenant_farmer / tenant-specific status | Tenant/sharecropper status is more specific than a generic farmer flag. | Individual farmers, including owner cultivators, tenant farmers, oral lessees, and sharecroppers. |

### 60. Aapki Beti Hamari Beti (scheme_id 85)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R10 | `x_at_least_one_parent_and_girl_child_reside_in_haryana` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | All parents resident of Haryana or having a Haryana domicile and at least one of the parents along with the girl child should be residing in Haryana. |

### 62. Incentive To Owners Of Artificial Insemination Born Female Calf Through Pure Breeding In Indigenous Cow (scheme_id 87)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R5 | `x_received_benefit_for_more_than_one_calf_in_a_year` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The benefit of this scheme is eligible once per year for a maximum of one calf per beneficiary. |

### 72. Biotechnology Career Advancement And Re-orientation (BioCARe) Programme For Women Scientists (scheme_id 97)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R27 | `x_spend_100_percent_research_time_on_biocare_project` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The candidates are required to spend 100% of their research time on the BioCARe project. |

### 73. Chief Minister Divyangjan Empowerment Scheme (Sambal) (scheme_id 98)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R5 | `x_beneficiary_age_at_least_18_years_for_shelter_home` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | For shelter home (Ashiyana / Saket), the minimum age limit of the beneficiary (male/female) will be 18 years. |

### 74. Uttam Pashu Puraskar Yojana (scheme_id 99)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R3 | `x_owns_cattle_or_buffalo_yielding_15_liters_or_more_milk_per_day` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The beneficiary/livestock owner of Cattle/Buffaloes giving 15 liters or more milk per day is eligible to apply under the scheme. |

### 81. Medical Assistance (APB&OCWWB) (scheme_id 106)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R5 | `x_hospitalized_five_or_more_days` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The state government has proposed and implemented this scheme through the APB&OCWWB for providing medical assistance to registered workers who are hospitalized for five or more tha |

### 93. Unemployment Allowance Scheme (scheme_id 118)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R4 | `x_registered_with_employment_exchange_in_himachal_pradesh_for_at_least_1_year` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | She/he should be registered with any Employment Exchange in Himachal Pradesh as on the date of application since 1 year. |
| medium | `threshold_in_boolean_name` | R8 | `x_convicted_of_offence_imprisonment_48_hours_or_more` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | She/he should not be convicted of any offence resulting in imprisonment for a period of 48 hours or more. |

### 174. Government of Goa State Scholarship to NDA Cadets (scheme_id 199)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R1 | `x_born_in_goa_or_domiciled_in_goa_for_at_least_15_years` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The cadet should have been born in Goa and/or domiciled in Goa for a period of at least 15 years. |

### 177. Unemployed Youth Employment Generation Programme (scheme_id 202)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R7 | `x_willing_to_contribute_10_percent_cost` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant's contribution should be 10% of the project cost for the General category; or 5% for the Special category. |
| medium | `threshold_in_boolean_name` | R8 | `x_willing_to_contribute_10_percent_cost` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant's contribution should be 10% of the project cost for the General category; or 5% for the Special category. |

### 207. Nirman Shramik Auzaar Toolkit Sahayata Yojana (scheme_id 232)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `duration_qualifier_missing` | R2 | `x_registered_construction_worker` | duration/validity attribute | A duration qualifier appears in the source but the mapped attribute is not time-based. | The applicant must be a registered construction worker for 3 years. |

### 212. Grant of Transport Allowance to Differently Abled Persons (scheme_id 237)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R4 | `x_has_orthopaedic_disability_40_percent_or_above` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should have orthopaedic disability of 40% or above. |

### 213. Assistance to Scheduled Caste Farmers for Installation of Submersible / Centrifugal Motor Pumpsets With Accessories (scheme_id 238)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `duration_qualifier_missing` | R7 | `has_land_records` | duration/validity attribute | A duration qualifier appears in the source but the mapped attribute is not time-based. | The applicant should hold a minimum of 1.5 acres of land under the command area of the tubewell to be constructed and the applicant should have ownership of the land at least for 2 |

### 226. Supply of Invalid Carriages (Motorized Tri-cycles) to the Persons With Disabilities (scheme_id 251)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R1 | `x_is_puducherry_native_or_resident_for_at_least_5_years` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should be a Native/Resident of the Union Territory of Puducherry for at least 5 years. |
| medium | `threshold_in_boolean_name` | R3 | `x_has_locomotor_disability_affecting_lower_limbs_at_least_65_percent` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should have a locomotor disability affecting lower limbs to a degree not less than 65%. |

### 229. Opening and Maintenance of Boys and Girls Hostels (scheme_id 254)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R3 | `x_is_puducherry_native_or_resident_for_at_least_5_years` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should be a Native/Resident of the Union Territory of Puducherry for not less than 5 years. |

### 231. Balika Samrithi Yojana (scheme_id 256)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R5 | `x_is_puducherry_native_or_resident_for_at_least_3_years` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should be a native of the Union Territory of Pondicherry by birth or continuous residence for not less than 3 years. |

### 232. Educational Allowances to the Children of Widows (scheme_id 257)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R2 | `x_is_puducherry_native_or_resident_for_at_least_3_years` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should be a native of the Union Territory of Pondicherry by birth or continuous residence for not less than 3 years. |
| medium | `threshold_in_boolean_name` | R6 | `x_child_marks_at_least_50_percent_every_class` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The child of the applicant should have obtained not less than 50% marks in every class. |

### 235. Widow Pension (CBOCWWB) (scheme_id 260)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `self_declaration_on_documentary` | R7 | `x_has_death_certificate` | applicant-reported attribute | The source allows a self-declaration, but the mapped attribute implies documentary evidence. | The financial assistance will be given on the production of the death certificate issued by the competent authority along with self-declaration for not withdrawing pension from any |

### 244. Thakur Sen Negi Utkrisht Chatravriti Yojana (scheme_id 269)

| Severity | Check | Rule | Mapped attribute | Required specificity | Finding | Evidence |
|---|---|---|---|---|---|---|
| medium | `threshold_in_boolean_name` | R5 | `x_top_one_percent_class_10_board` | separate numeric threshold attribute | The threshold is embedded in the attribute name and is not independently evaluable. | The applicant should be in the top 100 Girls or top 100 Boys students, as declared in the result of the Matric Examination conducted by the Himachal Pradesh Board of School Educati |

## Validation gate

A rule is not semantically accepted merely because its attribute exists in the registry. High-severity flags require a documented correction or an explicit review acceptance before the scheme's semantics are treated as verified. The traceability table remains the source of truth for source-to-rule comparison.