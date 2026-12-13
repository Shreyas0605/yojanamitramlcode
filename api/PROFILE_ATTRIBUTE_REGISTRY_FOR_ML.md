# YojanaMitra canonical profile attributes for scheme extraction

Use these IDs exactly when a scheme requirement is asking for the applicant's
profile fact. Do not create an `x_` attribute when one of these IDs has the
same meaning. Preserve a scheme-specific `x_...` attribute when the condition
has an extra qualifier that the profile field cannot prove.

## Personal

`date_of_birth`, `age`, `gender`, `marital_status`, `is_widow`,
`is_single_woman`, `is_transgender`, `is_senior_citizen`, `is_minor`,
`is_citizen`

## Location

`pin_code`, `address`, `state`, `district`, `block_taluk`, `residence_area`,
`is_rural`, `is_urban`, `is_domicile_of_state`, `years_in_state`

Important: `state` means current state of residence. `is_domicile_of_state`
means legal/permanent domicile. They are not interchangeable. `residence_area`
means rural/urban, not a state.

## Social and religion

`social_category`, `sub_caste`, `is_ews`, `is_tribal`, `religion`,
`is_minority`

## Economic and financial

`annual_income`, `annual_family_income`, `income_slab`, `is_bpl`,
`has_ration_card`, `ration_card_type`, `has_bank_account`,
`aadhaar_bank_linked`, `is_income_tax_payer`, `family_member_income_tax_payer`,
`loan_default_history`, `is_disaster_affected`, `is_destitute`

## Education

`is_student`, `education_level`, `education_status`, `current_course`,
`institution_type`, `year_of_study`, `exam_percentage`, `is_first_gen_student`,
`is_school_dropout`

## Occupation and work

`occupation`, `employment_status`, `work_sector`, `is_farmer`,
`is_tenant_farmer`, `is_agricultural_labourer`, `is_government_employee`,
`is_self_employed`, `is_unemployed`, `is_construction_worker`,
`is_bocw_registered`, `is_industrial_worker`, `is_fisherman`, `is_artisan`,
`is_weaver`, `is_artist`, `is_street_vendor`, `is_daily_wage_worker`,
`is_migrant_worker`, `is_shg_member`, `is_woman_entrepreneur`, `is_pensioner`,
`applies_as_organisation`

## Family and household

`is_orphan`, `has_senior_citizen_at_home`, `govt_employee_in_family`,
`is_ex_serviceman_or_dependent`, `is_freedom_fighter_or_dependent`,
`father_occupation`, `mother_occupation`, `family_type`,
`total_family_members`, `is_head_of_family`, `num_children`, `num_daughters`,
`num_sons`, `has_girl_child`

## Health and disability

`has_critical_illness`, `is_pregnant`, `is_lactating_mother`,
`is_acid_attack_survivor`, `is_disabled`, `disability_type`,
`disability_percentage`

## Property and land

`has_pucca_house`, `house_type`, `owns_agricultural_land`, `land_size_acres`,
`is_landless`, `has_tractor`

## Documents and evidence

`has_domicile_certificate`, `has_aadhaar`, `has_income_certificate`,
`has_vending_certificate`, `documents_available`, `has_caste_certificate`,
`has_disability_certificate`, `has_land_records`, `has_voter_id`,
`has_pan_card`, `achievement_certificates`

Document possession is not the same as satisfying the underlying eligibility
fact. Keep certificate requirements separate from age, income, caste, state,
occupation, or other eligibility rules.

## Other

`profile_notes`

## Extraction rules

1. Map only exact semantic matches to the canonical IDs above.
2. “Resident of Karnataka” maps to `state = karnataka`; “domiciled/permanent
   resident” additionally requires `is_domicile_of_state` when the source means
   legal domicile.
3. Do not map family, spouse, couple, parent, child, institution, company, or
   organization conditions to the applicant's personal attribute.
4. Do not turn benefits, objectives, application instructions, document lists,
   reporting duties, or “anyone can apply” prose into yes/no eligibility
   questions.
5. Use `applies_as_organisation` and entity-specific custom attributes when the
   applicant is an organization. Do not ask organization requirements of an
   individual user.
6. Preserve AND/OR/NOT logic, thresholds, exceptions, dates, and qualifiers.
7. Use a new `x_...` attribute only when no canonical field represents the
   complete requirement. Mark it user-answerable and retain the verbatim
   evidence sentence.
