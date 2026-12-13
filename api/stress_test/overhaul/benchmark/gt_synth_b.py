"""Synthetic schemes XT21-XT27 (fictional names, realistic Indian-government style)."""
from gtlib import cond, aw, ALL, ANY, TA_INDIVIDUAL, TA_ORG
from gt_synth_a import _s

NON_SCST = ["general", "obc", "obc_ii", "nt", "vjnt", "dnc"]


def xt21():
    s = _s("XT21", "Kala Sadhana Senior Folk Artist Fellowship", "Art & Culture", "individual",
           ["subjective_procedural", "negation_numeric", "unit_conversion", "geographic", "geo_single_state", "decoys"],
           description="A fellowship of the Department of Information and Cultural Affairs, Government of West Bengal, for senior practitioners of traditional folk art forms such as Baul, Chhau, Jhumur and Patachitra.",
           eligibility="1. The applicant must be a resident of West Bengal and a practising folk artist with not less than 10 years of experience in a traditional folk art form. 2. The applicant shall not be less than 50 years of age on 1st January of the year of application. 3. The applicant's personal income from all sources must not exceed ₹4,000 per month. 4. The applicant must not be receiving any other artist pension or fellowship from the Ministry of Culture or the State Government exceeding ₹2,000 per month. 5. The applicant should have demonstrated genuine dedication to the preservation and promotion of the folk art form. 6. The application must be recommended by the Gram Panchayat or the Urban Local Body concerned. 7. The applicant must be selected by the District Level Selection Committee constituted for the purpose. 8. The applicant must fulfil such other conditions as may be prescribed by the competent authority from time to time.",
           exclusions="Notwithstanding anything contained above, the State Government may relax any of the conditions in deserving cases for reasons to be recorded in writing.",
           benefits="A fellowship of ₹3,000 per month for two years and free medical cover. Preference will be given to women artists and to artists from tribal communities.",
           documents_required="Age proof, income self-declaration, Gram Panchayat or ULB recommendation letter, photographs or recordings of performances.",
           application_process="Submit the application to the District Information and Cultural Officer. Enquiries may be made at the office of the District Information and Cultural Officer on working days between 10 am and 5 pm.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be a resident of West Bengal", "A", "state", "eq", "west_bengal", intent="Resident of West Bengal",
             tv={"pass": "west_bengal", "fail": "odisha"}),
        cond(2, "eligibility", "a practising folk artist", "B", None, "is_true", True, intent="Practising folk artist",
             meaning="is a practising artist of a traditional folk art form",
             alt=[{"expected_attribute": "is_artist", "expected_operator": "is_true", "expected_value": True,
                   "note": "partial: loses 'folk'"}]),
        cond(3, "eligibility", "not less than 10 years of experience in a traditional folk art form", "G", None, "gte", 10,
             intent=">= 10 years of experience in a folk art form", meaning="years of experience practising a traditional folk art form",
             tv={"pass": 15, "fail": 8}),
        cond(4, "eligibility", "shall not be less than 50 years of age on 1st January of the year of application", "G", "age", "gte", 50,
             intent="Age >= 50 (as on 1 January)", qualifiers=["age as on 1st January of the year of application"],
             tv={"pass": 50, "fail": 49}),
        cond(5, "eligibility", "personal income from all sources must not exceed ₹4,000 per month", "G", "annual_income", "lte", 48000,
             intent="Personal income <= 4,000/month (48000/year)", tv={"pass": 40000, "fail": 60000},
             notes="PERSONAL income (annual_income), not family income; 4,000 x 12 = 48,000."),
        cond(6, "eligibility", "must not be receiving any other artist pension or fellowship from the Ministry of Culture or the State Government exceeding ₹2,000 per month",
             "E", None, "lte", 24000, rel="NOT", intent="Other artist pension/fellowship (MoC/State) <= 2,000/month",
             meaning="amount (Rs per year) of any other artist pension or fellowship received from the Ministry of Culture or the State Government (0 if none)",
             tv={"pass": 12000, "fail": 30000}, secondary=["G"],
             notes="is_pensioner = false is WRONG: a pension of up to Rs 2,000/month (24,000/year) is allowed."),
        cond(7, "eligibility", "should have demonstrated genuine dedication to the preservation and promotion of the folk art form", "F",
             None, None, None, fallback=True, intent="Genuine dedication to preserving the folk art form (subjective)"),
        cond(8, "eligibility", "must be recommended by the Gram Panchayat or the Urban Local Body concerned", "F", None, None, None,
             fallback=True, nature="procedural", intent="Recommended by the Gram Panchayat / ULB"),
        cond(9, "eligibility", "must be selected by the District Level Selection Committee constituted for the purpose", "F", None, None,
             None, fallback=True, nature="procedural", intent="Selected by the District Level Selection Committee"),
        cond(10, "eligibility", "must fulfil such other conditions as may be prescribed by the competent authority from time to time", "F",
             None, None, None, fallback=True, nature="procedural", intent="Catch-all: other conditions prescribed by the competent authority"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
    s["decoys"] = [
        {"section": "exclusions", "text": "the State Government may relax any of the conditions in deserving cases", "why": "general relaxation power; flag, do not model as a condition"},
        {"section": "benefits", "text": "Preference will be given to women artists and to artists from tribal communities", "why": "preference"},
        {"section": "application_process", "text": "on working days between 10 am and 5 pm", "why": "contact detail"},
    ]
    return s


def xt22():
    s = _s("XT22", "Udyam Sahayata Credit-Linked Capital Subsidy for Micro Enterprises", "Business & Finance", "individual",
           ["document_qualifiers", "conditional_exception", "nested_logic", "unit_conversion", "geographic", "geo_single_state", "decoys"],
           description="A credit-linked capital subsidy scheme of the Industries and Mines Department, Government of Gujarat, for first-generation micro entrepreneurs.",
           eligibility="1. The applicant must be an individual entrepreneur aged not less than 18 years and not more than 50 years on the date of application. 2. The applicant must be a resident of Gujarat. 3. The enterprise must be registered on the Udyam Registration Portal. 4. The annual family income of the applicant must not exceed ₹6 lakh. 5. Applicants belonging to Scheduled Castes or Scheduled Tribes must produce a caste certificate issued by an officer not below the rank of Sub-Divisional Magistrate. 6. The enterprise must operate a current account in its own name; a savings account will not be accepted for this purpose. 7. The applicant's personal savings bank account must be seeded with Aadhaar and mapped on the NPCI mapper for receipt of Direct Benefit Transfer. 8. Where the annual turnover of the enterprise exceeds ₹40 lakh, the enterprise must hold a valid GST registration.",
           exclusions="Enterprises engaged in trading activities only are not eligible. An applicant who has availed capital subsidy under any other Central or State scheme for the same project shall not be eligible.",
           benefits="Capital subsidy of 25% of the project cost (35% for SC/ST and women entrepreneurs), subject to a maximum of ₹25 lakh, credited to the loan account. Preference will be given to enterprises located in aspirational districts.",
           documents_required="1. Udyam Registration Certificate. 2. Income certificate issued by the Mamlatdar not earlier than six months before the date of application (certificates issued by a Gram Panchayat will not be accepted). 3. PAN card of the applicant (mandatory). 4. Caste certificate (SC/ST applicants). 5. Last three months' statement of the current account.",
           application_process="Apply online on the Industries Commissionerate portal. For assistance call the toll-free helpline 1800-233-0000.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be an individual entrepreneur", "A", "applies_as_organisation", "is_false", False,
             intent="Applies as an individual (not an organisation)",
             notes="The beneficiary is an individual entrepreneur; firms/companies applying as such are out of scope."),
        cond(2, "eligibility", "aged not less than 18 years and not more than 50 years on the date of application", "G", "age", "between",
             [18, 50], intent="Age 18-50 inclusive", qualifiers=["as on the date of application"], tv={"pass": 50, "fail": 51}),
        cond(3, "eligibility", "must be a resident of Gujarat", "A", "state", "eq", "gujarat", intent="Resident of Gujarat",
             tv={"pass": "gujarat", "fail": "rajasthan"}),
        cond(4, "eligibility", "The enterprise must be registered on the Udyam Registration Portal", "C", None, "is_true", True,
             intent="Enterprise has Udyam registration", meaning="the applicant's enterprise is registered on the Udyam Registration Portal"),
        cond(5, "eligibility", "annual family income of the applicant must not exceed ₹6 lakh", "G", "annual_family_income", "lte", 600000,
             intent="Annual family income <= 600000", tv={"pass": 550000, "fail": 650000}, notes="6 lakh = 6,00,000."),
        cond(6, "eligibility", "must produce a caste certificate issued by an officer not below the rank of Sub-Divisional Magistrate", "C",
             None, "is_true", True, rel="CONDITIONAL", intent="(SC/ST) caste certificate issued by an officer of SDM rank or above",
             meaning="has a caste certificate issued by an officer not below the rank of Sub-Divisional Magistrate",
             qualifiers=["issued by an officer not below the rank of Sub-Divisional Magistrate"],
             applies_when=aw("social_category", "in", ["sc", "st"]),
             alt=[{"expected_attribute": "has_caste_certificate", "expected_operator": "is_true", "expected_value": True,
                   "note": "partial: loses the issuing-authority qualifier"}]),
        cond(7, "eligibility", "must operate a current account in its own name", "C", None, "is_true", True,
             intent="Enterprise has a current account in its own name",
             meaning="the enterprise operates a current account in its own name", qualifiers=["current account", "in the enterprise's own name", "savings account not accepted"]),
        cond(8, "eligibility", "personal savings bank account must be seeded with Aadhaar and mapped on the NPCI mapper", "C", None,
             "is_true", True, intent="Personal savings account Aadhaar-seeded and NPCI-mapped (DBT-enabled)",
             meaning="the applicant's personal savings bank account is seeded with Aadhaar and mapped on the NPCI mapper",
             qualifiers=["applicant's personal savings account", "seeded with Aadhaar", "mapped on the NPCI mapper"]),
        cond(9, "eligibility", "Where the annual turnover of the enterprise exceeds ₹40 lakh", "D", None, "lte", 4000000, rel="CONDITIONAL",
             intent="Enterprise turnover <= 40 lakh (otherwise GST registration needed)",
             meaning="annual turnover (Rs per year) of the enterprise", tv={"pass": 3000000, "fail": 5000000},
             notes="'If turnover > 40 lakh then GST' is encoded as ANY(turnover <= 40 lakh, has GST registration)."),
        cond(10, "eligibility", "the enterprise must hold a valid GST registration", "C", None, "is_true", True, rel="CONDITIONAL",
             intent="Enterprise holds a valid GST registration", meaning="the enterprise holds a valid GST registration"),
        cond(11, "documents_required", "Income certificate issued by the Mamlatdar not earlier than six months before the date of application",
             "C", None, "is_true", True, intent="Income certificate from the Mamlatdar issued within the last 6 months",
             meaning="has an income certificate issued by the Mamlatdar (Tahsildar) within the six months before the application date",
             qualifiers=["issued within the last 6 months", "issued by the Mamlatdar (Tahsildar)", "Gram Panchayat certificates not accepted"],
             notes="Condition found only in documents_required. has_income_certificate is WRONG (loses recency and issuer)."),
        cond(12, "documents_required", "PAN card of the applicant (mandatory)", "C", "has_pan_card", "is_true", True,
             intent="Applicant has a PAN card"),
        cond(13, "exclusions", "Enterprises engaged in trading activities only are not eligible", "E", None, "is_false", False, rel="NOT",
             subject="other", intent="Enterprise is not trading-only",
             meaning="the applicant's enterprise is engaged only in trading activities"),
        cond(14, "exclusions", "An applicant who has availed capital subsidy under any other Central or State scheme for the same project shall not be eligible",
             "E", None, "is_false", False, rel="NOT", intent="No other capital subsidy for the same project",
             meaning="has availed capital subsidy under another Central or State scheme for the same project"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, ANY(9, 10), 11, 12, 13, 14)
    s["decoys"] = [
        {"section": "benefits", "text": "35% for SC/ST and women entrepreneurs", "why": "subsidy rate by category"},
        {"section": "benefits", "text": "subject to a maximum of ₹25 lakh", "why": "benefit cap"},
        {"section": "benefits", "text": "Preference will be given to enterprises located in aspirational districts", "why": "preference"},
        {"section": "application_process", "text": "1800-233-0000", "why": "contact detail"},
    ]
    return s


def xt23():
    s = _s("XT23", "Shramik Suraksha Unorganised Worker Accident and Maternity Assistance Scheme", "Labour & Employment", "individual",
           ["negation_numeric", "lookalike_facts", "unit_conversion", "subject_not_applicant", "conditional_exception",
            "geographic", "geo_single_state", "decoys"],
           description="A social security scheme of the Labour, Employment and Training Department, Government of Jharkhand, for unorganised workers.",
           eligibility="1. The applicant must be an unorganised worker and a resident of Jharkhand. 2. No person who is below 18 years of age or above 59 years of age shall be eligible. 3. The worker must not earn more than ₹15,000 per month. 4. The worker must not be a member of the EPFO or the ESIC. 5. A worker who has not been engaged in unorganised work for at least 90 days during the preceding 12 months shall not be eligible. 6. A worker shall not be treated as ineligible merely because he or she owns agricultural land, provided that such land does not exceed 1 hectare. 7. Persons who are not registered on the e-Shram portal are not eligible. 8. The worker must not be an income-tax payer. If the worker is married, the spouse must also not be an income-tax payer. 9. Construction workers registered with the Jharkhand Building and Other Construction Workers Welfare Board are not covered under this scheme, as they are covered by the Board's own schemes.",
           benefits="Accidental death: ₹2 lakh; permanent disability: ₹1 lakh. Maternity assistance (Component B) of ₹5,000 is payable to women workers for the first two live births only.",
           documents_required="e-Shram card, Aadhaar, bank passbook, self-declaration of income.",
           application_process="Apply at the office of the Labour Superintendent or at a Common Service Centre.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be an unorganised worker", "A", "is_daily_wage_worker", "is_true", True,
             intent="Applicant is an unorganised (daily wage) worker"),
        cond(2, "eligibility", "a resident of Jharkhand", "A", "state", "eq", "jharkhand", intent="Resident of Jharkhand",
             tv={"pass": "jharkhand", "fail": "bihar"}),
        cond(3, "eligibility", "No person who is below 18 years of age or above 59 years of age shall be eligible", "G", "age", "between",
             [18, 59], rel="NOT", intent="Age 18-59 inclusive (negatively phrased)", tv={"pass": 59, "fail": 60}),
        cond(4, "eligibility", "must not earn more than ₹15,000 per month", "G", "annual_income", "lte", 180000, rel="NOT",
             intent="Personal income <= 15,000/month (180000/year)", tv={"pass": 150000, "fail": 200000},
             notes="15,000 x 12 = 1,80,000; the worker's own earnings."),
        cond(5, "eligibility", "must not be a member of the EPFO or the ESIC", "E", None, "is_false", False, rel="NOT",
             intent="Not an EPFO or ESIC member", meaning="is a member of the EPFO or the ESIC"),
        cond(6, "eligibility", "A worker who has not been engaged in unorganised work for at least 90 days during the preceding 12 months shall not be eligible",
             "G", None, "gte", 90, rel="NOT", intent="Worked >= 90 days in unorganised work in the last 12 months (double negative)",
             meaning="days engaged in unorganised work during the preceding 12 months", tv={"pass": 120, "fail": 60}),
        cond(7, "eligibility", "A worker shall not be treated as ineligible merely because he or she owns agricultural land, provided that such land does not exceed 1 hectare",
             "G", "land_size_acres", "lte", 2.47, rel="NOT", intent="Agricultural land (if any) <= 1 ha (2.47 acres)",
             tv={"pass": 2.0, "fail": 3.0}, notes="Double negative with proviso; landless workers pass; 1 ha = 2.47105 acres."),
        cond(8, "eligibility", "Persons who are not registered on the e-Shram portal are not eligible", "B", None, "is_true", True,
             rel="NOT", polarity="negative", intent="Registered on the e-Shram portal (double negative)",
             meaning="is registered on the e-Shram portal (holds an e-Shram card / UAN)"),
        cond(9, "eligibility", "The worker must not be an income-tax payer", "E", "is_income_tax_payer", "is_false", False, rel="NOT",
             intent="Worker does not pay income tax"),
        cond(10, "eligibility", "If the worker is married, the spouse must also not be an income-tax payer", "D", None, "is_false", False,
             rel="CONDITIONAL", polarity="negative", subject="spouse", intent="(If married) spouse does not pay income tax",
             meaning="the worker's spouse is an income-tax payer", applies_when=aw("marital_status", "eq", "married"),
             alt=[{"expected_attribute": "family_member_income_tax_payer", "expected_operator": "is_false", "expected_value": False,
                   "note": "broader (any family member); partial credit"}]),
        cond(11, "eligibility", "Construction workers registered with the Jharkhand Building and Other Construction Workers Welfare Board are not covered under this scheme",
             "E", "is_bocw_registered", "is_false", False, rel="NOT", intent="Not registered with the BOCW Welfare Board",
             notes="Look-alike: is_construction_worker = false is WRONG - unregistered construction workers ARE covered."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
    s["decoys"] = [
        {"section": "benefits", "text": "for the first two live births only", "why": "restriction on one benefit component, not scheme eligibility"},
        {"section": "benefits", "text": "Accidental death: ₹2 lakh", "why": "benefit amount"},
    ]
    return s


def xt24():
    s = _s("XT24", "Veer Parivar Higher Education Grant for Children of Ex-Servicemen", "Education", "individual",
           ["subject_not_applicant", "conditional_exception", "nested_logic", "geographic", "decoys"],
           description="An education grant of the Department of Defence Services Welfare, Government of Punjab, for the children of ex-servicemen.",
           eligibility="1. The applicant must be the son or daughter of an ex-serviceman of the Indian Army, Navy or Air Force who retired as a Junior Commissioned Officer or in an Other Rank (or equivalent). 2. The applicant's father must have been a domicile of Punjab at the time of his enrolment in the Armed Forces. 3. The applicant's father must have rendered not less than 10 years of qualifying service. This condition shall not apply where he was invalided out of service on account of a disability attributable to military service. 4. The applicant must be below 25 years of age and unmarried. 5. The applicant must be pursuing a full-time graduate or postgraduate course in a recognised institution. 6. The annual family income, excluding the father's service pension, must not exceed ₹3,00,000. This ceiling shall not apply where the father died in service as a battle casualty.",
           benefits="Annual grant of ₹20,000 for graduate courses and ₹30,000 for postgraduate courses. Preference will be given to the children of gallantry award winners.",
           documents_required="Discharge book of the father, ex-serviceman identity card, Zila Sainik Board certificate, income certificate, admission proof.",
           application_process="Apply through the Zila Sainik Welfare Office of the district. The Deputy Director will verify the service particulars of the father.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be the son or daughter of an ex-serviceman", "A", "is_ex_serviceman_or_dependent", "is_true", True,
             intent="Applicant is the child (dependant) of an ex-serviceman", qualifiers=["applicant is the son/daughter"]),
        cond(2, "eligibility", "who retired as a Junior Commissioned Officer or in an Other Rank (or equivalent)", "B", None, "is_true", True,
             subject="parent", intent="Father retired as JCO or Other Rank",
             meaning="the applicant's father retired as a Junior Commissioned Officer or Other Rank (or equivalent), not as a commissioned officer"),
        cond(3, "eligibility", "The applicant's father must have been a domicile of Punjab at the time of his enrolment in the Armed Forces",
             "B", None, "is_true", True, subject="parent", intent="Father was a Punjab domicile at enrolment",
             meaning="the applicant's father was a domicile of Punjab at the time of his enrolment in the Armed Forces",
             qualifiers=["state: punjab", "at the time of the father's enrolment"],
             notes="TRAP: does not require the applicant to live in Punjab now; state = punjab for the applicant is WRONG."),
        cond(4, "eligibility", "must have rendered not less than 10 years of qualifying service", "G", None, "gte", 10, rel="OR",
             subject="parent", intent="Father's qualifying service >= 10 years",
             meaning="years of qualifying service rendered by the applicant's father", tv={"pass": 12, "fail": 8}),
        cond(5, "eligibility", "invalided out of service on account of a disability attributable to military service", "D", None, "is_true",
             True, rel="EXCEPTION", subject="parent", intent="(Exception) father invalided out due to service-attributable disability",
             meaning="the applicant's father was invalided out of service on account of a disability attributable to military service"),
        cond(6, "eligibility", "must be below 25 years of age", "A", "age", "lt", 25, intent="Age below 25", tv={"pass": 24, "fail": 25}),
        cond(7, "eligibility", "below 25 years of age and unmarried", "A", "marital_status", "eq", "never_married", intent="Unmarried",
             tv={"pass": "never_married", "fail": "married"}),
        cond(8, "eligibility", "must be pursuing a full-time graduate or postgraduate course in a recognised institution", "A",
             "education_status", "eq", "pursuing", intent="Currently pursuing a full-time UG/PG course",
             qualifiers=["full-time", "graduate or postgraduate course", "recognised institution"],
             tv={"pass": "pursuing", "fail": "completed"},
             alt=[{"expected_attribute": "is_student", "expected_operator": "is_true", "expected_value": True}]),
        cond(9, "eligibility", "The annual family income, excluding the father's service pension, must not exceed ₹3,00,000", "A",
             "annual_family_income", "lte", 300000, rel="OR", intent="Family income (excluding father's pension) <= 300000",
             qualifiers=["excluding the father's service pension"], tv={"pass": 280000, "fail": 320000}),
        cond(10, "eligibility", "where the father died in service as a battle casualty", "D", None, "is_true", True, rel="EXCEPTION",
             subject="parent", intent="(Exception) father died in service as a battle casualty",
             meaning="the applicant's father died in service as a battle casualty"),
    ]
    s["logic"] = ALL(1, 2, 3, ANY(4, 5), 6, 7, 8, ANY(9, 10))
    s["decoys"] = [
        {"section": "benefits", "text": "Preference will be given to the children of gallantry award winners", "why": "preference"},
        {"section": "benefits", "text": "₹30,000 for postgraduate courses", "why": "benefit amount"},
    ]
    return s


def xt25():
    s = _s("XT25", "Haritha Ksheera Smallholder Dairy Induction Scheme", "Animal Husbandry", "individual",
           ["unit_conversion", "negation_numeric", "lookalike_facts", "geographic", "geo_district", "subjective_procedural",
            "nested_logic", "decoys"],
           description="A dairy development scheme of the Animal Husbandry Department, Government of Andhra Pradesh, to supply milch animals to smallholders in the drought-prone Rayalaseema region.",
           eligibility="1. The applicant must reside in one of the Rayalaseema districts of Andhra Pradesh, namely Anantapur, Kurnool, YSR Kadapa or Chittoor. 2. The applicant must be between 21 and 60 years of age. 3. The applicant's total landholding must not exceed 1.5 hectares. 4. The household income must not exceed ₹9,000 per month. 5. The applicant must not already own more than 2 milch animals. 6. The applicant must be a member of the village Milk Producers' Cooperative Society. Membership of a Farmer Producer Organisation does not qualify for this scheme. 7. The applicant must either have a cattle shed with a floor area of at least 100 square feet, or give an undertaking to construct one before the animals are delivered. 8. Each milch animal to be purchased must yield not less than 8 litres of milk per day at the time of purchase.",
           benefits="Unit cost of ₹1.2 lakh for two Murrah buffaloes, with 50% subsidy (75% for SC/ST beneficiaries). Insurance of the animals for 3 years is included. Preference will be given to women applicants.",
           documents_required="Aadhaar, land records (pattadar passbook), cooperative society membership card, income certificate.",
           application_process="Apply at the Rythu Bharosa Kendram of the village. The Mandal Animal Husbandry Officer will inspect the cattle shed.")
    s["ground_truth"] = [
        cond(1, "eligibility", "Rayalaseema districts of Andhra Pradesh", "A", "state", "eq", "andhra_pradesh",
             intent="State is Andhra Pradesh", tv={"pass": "andhra_pradesh", "fail": "karnataka"}),
        cond(2, "eligibility", "Anantapur, Kurnool, YSR Kadapa or Chittoor", "D", "district", "in",
             ["anantapur", "kurnool", "ysr kadapa", "chittoor"], intent="District is Anantapur, Kurnool, YSR Kadapa or Chittoor",
             tv={"pass": "kurnool", "fail": "guntur"}),
        cond(3, "eligibility", "must be between 21 and 60 years of age", "A", "age", "between", [21, 60], intent="Age 21-60",
             tv={"pass": 40, "fail": 61}),
        cond(4, "eligibility", "total landholding must not exceed 1.5 hectares", "G", "land_size_acres", "lte", 3.71,
             intent="Land <= 1.5 ha (3.71 acres)", tv={"pass": 3.0, "fail": 4.0},
             notes="1.5 x 2.47105 = 3.7066 acres; accept 3.71 +/- 0.01."),
        cond(5, "eligibility", "The household income must not exceed ₹9,000 per month", "G", "annual_family_income", "lte", 108000,
             subject="household", intent="Household income <= 9,000/month (108000/year)", tv={"pass": 100000, "fail": 120000}),
        cond(6, "eligibility", "must not already own more than 2 milch animals", "E", None, "lte", 2, rel="NOT",
             intent="Owns at most 2 milch animals", meaning="number of milch animals currently owned by the applicant",
             tv={"pass": 2, "fail": 3}, secondary=["G"]),
        cond(7, "eligibility", "must be a member of the village Milk Producers' Cooperative Society", "B", None, "is_true", True,
             intent="Member of the village Milk Producers' Cooperative Society (FPO does not count)",
             meaning="is a member of the village Milk Producers' Cooperative Society",
             notes="Look-alike: FPO membership explicitly does not qualify."),
        cond(8, "eligibility", "have a cattle shed with a floor area of at least 100 square feet", "D", None, "gte", 100, rel="OR",
             intent="Existing cattle shed >= 100 sq ft", meaning="floor area (square feet) of the applicant's existing cattle shed (0 if none)",
             tv={"pass": 120, "fail": 60}),
        cond(9, "eligibility", "give an undertaking to construct one before the animals are delivered", "F", None, None, None,
             fallback=True, nature="procedural", rel="OR", intent="Undertakes to construct a cattle shed before delivery"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, ANY(8, 9))
    s["decoys"] = [
        {"section": "eligibility", "text": "Each milch animal to be purchased must yield not less than 8 litres of milk per day at the time of purchase",
         "why": "specification of the animal to be bought, not an applicant condition"},
        {"section": "benefits", "text": "Unit cost of ₹1.2 lakh", "why": "benefit amount"},
        {"section": "benefits", "text": "Preference will be given to women applicants", "why": "preference"},
    ]
    return s


def xt26():
    s = _s("XT26", "Navachar Agri-Tech Startup Innovation Grant", "Entrepreneurship", "organisation",
           ["organisation_only", "nested_logic", "conditional_exception", "unit_conversion", "negation_numeric",
            "subjective_procedural", "geographic", "geo_single_state", "decoys"], ta=TA_ORG,
           description="A grant programme of the Department of Agriculture, Government of Karnataka, for early-stage agri-tech startups.",
           eligibility="1. The applicant must be an entity incorporated as a private limited company, a registered partnership firm or a limited liability partnership. 2. The entity must hold a valid startup recognition certificate issued by DPIIT. 3. Not more than 7 years must have elapsed from the date of incorporation; for entities working in the biotechnology sector, the limit is 10 years. 4. The turnover of the entity must not have exceeded ₹25 crore in any financial year since incorporation. 5. At least 51% of the shareholding must be held by Indian promoters. 6. The entity must not have been formed by splitting up or reconstruction of an existing business. 7. The registered office of the entity must be located in Karnataka. 8. The proposed agri-tech solution must have reached at least proof-of-concept stage, as assessed by the Expert Evaluation Committee.",
           exclusions="Individuals and unregistered teams are not eligible to apply.",
           benefits="Milestone-based grant of up to ₹50 lakh. Preference will be given to startups led by women founders.",
           documents_required="Certificate of incorporation, DPIIT recognition certificate, audited financial statements, shareholding pattern certified by a Chartered Accountant, pitch deck.",
           application_process="Apply online during the annual call for proposals. Shortlisted startups will pitch to the Expert Evaluation Committee.")
    s["ground_truth"] = [
        cond(1, "exclusions", "Individuals and unregistered teams are not eligible to apply", "A", "applies_as_organisation", "is_true",
             True, rel="NOT", polarity="negative", intent="Applicant is an organisation (individuals excluded)"),
        cond(2, "eligibility", "must be an entity incorporated as a private limited company, a registered partnership firm or a limited liability partnership",
             "B", None, "is_true", True, intent="Incorporated as Pvt Ltd company, registered partnership firm or LLP",
             meaning="the entity is incorporated as a private limited company, a registered partnership firm or an LLP"),
        cond(3, "eligibility", "must hold a valid startup recognition certificate issued by DPIIT", "C", None, "is_true", True,
             intent="Valid DPIIT startup recognition", meaning="the entity holds a valid DPIIT startup recognition certificate",
             qualifiers=["issued by DPIIT", "valid"]),
        cond(4, "eligibility", "Not more than 7 years must have elapsed from the date of incorporation", "G", None, "lte", 7, rel="OR",
             intent="Incorporated <= 7 years ago", meaning="years elapsed since the entity's date of incorporation", tv={"pass": 5, "fail": 8}),
        cond(5, "eligibility", "for entities working in the biotechnology sector", "D", None, "is_true", True, rel="CONDITIONAL",
             intent="Entity works in the biotechnology sector", meaning="the entity works in the biotechnology sector"),
        cond(6, "eligibility", "the limit is 10 years", "D", None, "lte", 10, rel="EXCEPTION",
             intent="(Biotech) incorporated <= 10 years ago", meaning="years elapsed since the entity's date of incorporation",
             tv={"pass": 9, "fail": 11}),
        cond(7, "eligibility", "must not have exceeded ₹25 crore in any financial year since incorporation", "G", None, "lte", 250000000,
             rel="NOT", intent="Turnover never above 25 crore in any FY",
             meaning="highest annual turnover (Rs) in any financial year since incorporation", tv={"pass": 100000000, "fail": 300000000},
             notes="1 crore = 1,00,00,000; 25 crore = 250,000,000."),
        cond(8, "eligibility", "At least 51% of the shareholding must be held by Indian promoters", "G", None, "gte", 51,
             intent="Indian promoters hold >= 51%", meaning="percentage of shareholding held by Indian promoters", tv={"pass": 60, "fail": 49}),
        cond(9, "eligibility", "must not have been formed by splitting up or reconstruction of an existing business", "E", None, "is_false",
             False, rel="NOT", intent="Not formed by splitting/reconstructing an existing business",
             meaning="the entity was formed by splitting up or reconstruction of an existing business"),
        cond(10, "eligibility", "The registered office of the entity must be located in Karnataka", "A", "state", "eq", "karnataka",
             intent="Registered office in Karnataka", qualifiers=["registered office location"], tv={"pass": "karnataka", "fail": "kerala"}),
        cond(11, "eligibility", "must have reached at least proof-of-concept stage, as assessed by the Expert Evaluation Committee", "F",
             None, None, None, fallback=True, nature="procedural", intent="Solution at proof-of-concept stage (committee assessment)"),
    ]
    s["logic"] = ALL(1, 2, 3, ANY(4, ALL(5, 6)), 7, 8, 9, 10, 11)
    s["decoys"] = [
        {"section": "benefits", "text": "Milestone-based grant of up to ₹50 lakh", "why": "benefit amount"},
        {"section": "benefits", "text": "Preference will be given to startups led by women founders", "why": "preference"},
    ]
    return s


def xt27():
    s = _s("XT27", "Swachh Rasoi Induction Cooking Assistance Scheme", "Energy", "family",
           ["lookalike_facts", "negation_numeric", "subject_not_applicant", "document_qualifiers", "geographic",
            "geo_multi_state", "decoys"], ta='[{"value": "family", "label": "Family"}]',
           description="A clean-cooking pilot scheme of the Ministry of Power, implemented through the State power utilities, providing induction cooktops to poor households that do not use LPG.",
           eligibility="1. The applicant must be a woman aged 18 years or above who is a member of the household. 2. The household must have a metered domestic electricity connection in the name of a household member, with a sanctioned load of at least 1 kW. 3. The household must not have an LPG connection from any Oil Marketing Company. Households that surrendered an LPG connection less than 12 months before the date of application are also not eligible. 4. The average monthly electricity consumption of the household over the last 6 billing months must not exceed 100 units. 5. The household must hold an Antyodaya Anna Yojana (AAY) or Priority Household (PHH) ration card. 6. The applicant must be a resident of Tripura, Mizoram or Manipur.",
           benefits="An induction cooktop with two compatible vessels and an energy-efficient LED bulb kit, worth about ₹4,500. Preference will be given to households in hilly and remote habitations.",
           documents_required="Electricity bill for the latest billing month in the name of a household member, AAY or PHH ration card, Aadhaar, self-declaration of no LPG connection.",
           application_process="Apply at the Block Development Office. The State power utility will verify the electricity connection and consumption.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be a woman aged 18 years or above", "A", "gender", "eq", "female", intent="Applicant is a woman",
             tv={"pass": "female", "fail": "male"}),
        cond(2, "eligibility", "must be a woman aged 18 years or above", "A", "age", "gte", 18, intent="Age >= 18", tv={"pass": 18, "fail": 17}),
        cond(3, "eligibility", "must have a metered domestic electricity connection in the name of a household member", "B", None, "is_true",
             True, subject="household", intent="Household has a metered domestic ELECTRICITY connection",
             meaning="the household has a metered domestic electricity connection in the name of a household member",
             qualifiers=["metered", "domestic", "in the name of a household member"],
             notes="Look-alike: electricity connection (required) vs LPG connection (must NOT exist)."),
        cond(4, "eligibility", "with a sanctioned load of at least 1 kW", "G", None, "gte", 1, subject="household",
             intent="Sanctioned load >= 1 kW", meaning="sanctioned load (kW) of the household's domestic electricity connection",
             tv={"pass": 2, "fail": 0.5}),
        cond(5, "eligibility", "The household must not have an LPG connection from any Oil Marketing Company", "E", None, "is_false", False,
             rel="NOT", subject="household", intent="Household has NO LPG connection",
             meaning="the household has an LPG connection from any Oil Marketing Company"),
        cond(6, "eligibility", "Households that surrendered an LPG connection less than 12 months before the date of application are also not eligible",
             "E", None, "is_false", False, rel="NOT", subject="household", intent="Did not surrender an LPG connection in the last 12 months",
             meaning="the household surrendered an LPG connection less than 12 months before the application date", secondary=["G"]),
        cond(7, "eligibility", "average monthly electricity consumption of the household over the last 6 billing months must not exceed 100 units",
             "G", None, "lte", 100, subject="household", intent="Average monthly consumption (last 6 months) <= 100 units",
             meaning="average monthly electricity consumption (kWh units) of the household over the last 6 billing months",
             tv={"pass": 80, "fail": 120}),
        cond(8, "eligibility", "must hold an Antyodaya Anna Yojana (AAY) or Priority Household (PHH) ration card", "A", "ration_card_type",
             "in", ["aay", "phh"], subject="household", intent="Ration card AAY or PHH", tv={"pass": "aay", "fail": "apl"}),
        cond(9, "eligibility", "must be a resident of Tripura, Mizoram or Manipur", "A", "state", "in", ["tripura", "mizoram", "manipur"],
             intent="Resident of Tripura, Mizoram or Manipur", tv={"pass": "mizoram", "fail": "assam"}),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9)
    s["decoys"] = [
        {"section": "benefits", "text": "worth about ₹4,500", "why": "benefit amount"},
        {"section": "benefits", "text": "Preference will be given to households in hilly and remote habitations", "why": "preference"},
        {"section": "documents_required", "text": "Electricity bill for the latest billing month", "why": "proof of C03, not a separate condition"},
    ]
    return s


def build():
    return [f() for f in (xt21, xt22, xt23, xt24, xt25, xt26, xt27)]
