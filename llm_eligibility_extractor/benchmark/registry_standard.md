# Standard attribute registry (YojanaMitra ymcore/attributes.py)

Use these keys only for EXACTLY the same concept; otherwise use custom:<key>.

| key | label | type | unit | values |
|---|---|---|---|---|
| date_of_birth | Date of birth | date |  |  |
| pin_code | PIN code | text |  |  |
| address | Residential address | text |  |  |
| age | Age | int | years |  |
| gender | Gender | enum |  | male, female, transgender, other |
| marital_status | Marital status | enum |  | never_married, married, married_single_parent, widowed, divorced, separated, abandoned |
| is_widow | Widow / widower | bool |  |  |
| is_single_woman | Widow / single woman | bool |  |  |
| is_transgender | Transgender | bool |  |  |
| is_senior_citizen | Senior citizen (60+) | bool |  |  |
| is_minor | Below 18 years | bool |  |  |
| is_citizen | Indian citizen | bool |  |  |
| is_orphan | Orphan | bool |  |  |
| social_category | Social category | enum |  | general, obc, obc_ii, sc, st, nt, vjnt, dnc |
| sub_caste | Caste / sub-caste name | text |  |  |
| is_ews | Economically Weaker Section (EWS) | bool |  |  |
| is_tribal | Tribal community | bool |  |  |
| religion | Religion | enum |  | hindu, muslim, christian, sikh, buddhist, jain, parsi, other |
| is_minority | Religious minority | bool |  |  |
| state | State of residence | enum |  | andhra_pradesh, arunachal_pradesh, assam, bihar, chhattisgarh, goa, gujarat, haryana, himachal_pradesh, jharkhand, karnataka, kerala, madhya_pradesh, maharashtra, manipur, meghalaya, mizoram, nagaland, odisha, punjab, rajasthan, sikkim, tamil_nadu, telangana, tripura, uttar_pradesh, uttarakhand, wes |
| district | District | text |  |  |
| block_taluk | Block / taluk | text |  |  |
| residence_area | Area type | enum |  | urban, rural, semi_urban |
| has_senior_citizen_at_home | Senior citizen at home | bool |  |  |
| is_rural | Lives in a rural area | bool |  |  |
| is_urban | Lives in an urban area | bool |  |  |
| is_domicile_of_state | Permanent resident (domicile) of state | bool |  |  |
| has_domicile_certificate | Domicile certificate | bool |  |  |
| years_in_state | Years lived in current state | int | years |  |
| annual_income | Personal annual income | int | ₹ per year |  |
| annual_family_income | Annual family income | int | ₹ per year |  |
| income_slab | Family income range | enum |  | below_1l, 1l_2_5l, 1l_3l, 3l_5l, 5l_8l, above_8l |
| is_bpl | Below Poverty Line (BPL) | bool |  |  |
| has_ration_card | Has a ration card | bool |  |  |
| ration_card_type | Ration card type | enum |  | apl, bpl, aay, phh, none |
| has_bank_account | Has a bank account | bool |  |  |
| aadhaar_bank_linked | Bank account linked (seeded) with Aadhaar | bool |  |  |
| has_aadhaar | Has Aadhaar | bool |  |  |
| has_income_certificate | Has an income certificate | bool |  |  |
| is_income_tax_payer | Pays income tax | bool |  |  |
| family_member_income_tax_payer | Family member pays income tax | bool |  |  |
| loan_default_history | Has defaulted on a loan | bool |  |  |
| has_pucca_house | Owns a pucca house | bool |  |  |
| house_type | House type | enum |  | kutcha, semi_permanent, pucca |
| owns_agricultural_land | Owns agricultural land | bool |  |  |
| land_size_acres | Agricultural land size | float | acres |  |
| is_landless | Landless | bool |  |  |
| has_tractor | Owns a tractor | bool |  |  |
| occupation | Occupation | enum |  | farmer, agricultural_labourer, self_employed, private_employee, government_employee, business_owner, daily_wage_worker, construction_worker, student, homemaker, unemployed, retired, artisan, fisherman, weaver, street_vendor, domestic_worker, driver, other |
| employment_status | Employment status | enum |  | full_time, part_time, self_employed, unemployed, student, retired, homemaker |
| work_sector | Work sector | enum |  | government, private, unorganised, agriculture, not_working |
| is_student | Currently a student | bool |  |  |
| is_farmer | Farmer | bool |  |  |
| is_tenant_farmer | Tenant farmer / sharecropper | bool |  |  |
| is_agricultural_labourer | Agricultural labourer | bool |  |  |
| is_government_employee | Government employee | bool |  |  |
| govt_employee_in_family | Government employee in family | bool |  |  |
| is_self_employed | Self-employed | bool |  |  |
| is_unemployed | Unemployed | bool |  |  |
| is_construction_worker | Construction worker | bool |  |  |
| is_bocw_registered | Registered construction worker (BOCW) | bool |  |  |
| is_industrial_worker | Industrial / factory worker | bool |  |  |
| is_fisherman | Fisher | bool |  |  |
| is_artisan | Artisan / craftsperson | bool |  |  |
| is_weaver | Weaver | bool |  |  |
| is_artist | Artist / performer | bool |  |  |
| is_street_vendor | Street vendor | bool |  |  |
| has_vending_certificate | Street vending certificate | bool |  |  |
| is_daily_wage_worker | Daily wage / unorganised worker | bool |  |  |
| is_migrant_worker | Migrant worker | bool |  |  |
| is_shg_member | Self-help group member | bool |  |  |
| is_woman_entrepreneur | Woman entrepreneur | bool |  |  |
| is_pensioner | Receives a pension | bool |  |  |
| applies_as_organisation | Applying for an organisation | bool |  |  |
| is_ex_serviceman_or_dependent | Ex-serviceman or dependant | bool |  |  |
| is_freedom_fighter_or_dependent | Freedom fighter or dependant | bool |  |  |
| father_occupation | Father's occupation | enum |  | farmer, agricultural_labourer, government_employee, private_employee, self_employed, daily_wage_worker, homemaker, deceased_na, other |
| mother_occupation | Mother's occupation | enum |  | farmer, agricultural_labourer, government_employee, private_employee, self_employed, daily_wage_worker, homemaker, deceased_na, other |
| education_level | Education level | enum |  | none, primary, upper_primary, secondary, higher_secondary, diploma, graduate, postgraduate, doctorate |
| education_status | Education status | enum |  | pursuing, completed, dropped_out, never_enrolled |
| current_course | Current course | text |  |  |
| institution_type | Institution type | enum |  | government, private_aided, private_unaided, open_distance, not_applicable |
| year_of_study | Year of study | int | year |  |
| exam_percentage | Marks in last qualifying exam | float | % |  |
| is_first_gen_student | First-generation learner | bool |  |  |
| is_school_dropout | School dropout | bool |  |  |
| is_disabled | Person with disability | bool |  |  |
| disability_type | Type of disability | enum |  | visual, hearing, locomotor, intellectual, mental_illness, multiple, other |
| disability_percentage | Certified disability percentage | int | % |  |
| has_critical_illness | Critical illness | bool |  |  |
| is_pregnant | Pregnant | bool |  |  |
| is_lactating_mother | Lactating mother | bool |  |  |
| is_acid_attack_survivor | Acid attack survivor | bool |  |  |
| is_disaster_affected | Affected by a disaster | bool |  |  |
| is_destitute | Destitute | bool |  |  |
| family_type | Family type | enum |  | nuclear, joint, single_parent, orphan |
| total_family_members | Family size | int | members |  |
| is_head_of_family | Head of family | bool |  |  |
| num_children | Number of children | int | children |  |
| num_daughters | Number of daughters | int | daughters |  |
| num_sons | Number of sons | int | sons |  |
| has_girl_child | Has a daughter | bool |  |  |
| documents_available | Documents in possession | multi_enum |  | aadhaar, pan, ration_card, income_certificate, caste_certificate, bank_passbook, land_records, disability_certificate, domicile_certificate, voter_id, marks_card |
| has_caste_certificate | Caste certificate | bool |  |  |
| has_disability_certificate | Disability certificate (UDID) | bool |  |  |
| has_land_records | Land records | bool |  |  |
| has_voter_id | Voter ID | bool |  |  |
| has_pan_card | PAN card | bool |  |  |
| achievement_certificates | Achievement certificates | multi_enum |  | sports_certificate, arts_certificate, ncc_certificate, nss_certificate, merit_certificate, participation_certificate, ex_serviceman_certificate, freedom_fighter_certificate |
| profile_notes | Additional profile notes | text |  |  |
