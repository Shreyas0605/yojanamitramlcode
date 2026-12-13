"""Synthetic schemes XT11-XT18 (fictional names, realistic Indian-government style)."""
from gtlib import cond, aw, ALL, ANY, TA_INDIVIDUAL, TA_ORG

NE8 = ["assam", "arunachal_pradesh", "manipur", "meghalaya", "mizoram", "nagaland", "sikkim", "tripura"]
EDU_10_PLUS = ["secondary", "higher_secondary", "diploma", "graduate", "postgraduate", "doctorate"]


def _s(code, name, category, beneficiary, phenomena, ta=TA_INDIVIDUAL, **text):
    s = {"scheme_code": code, "name": name, "category": category}
    for k in ("description", "eligibility", "exclusions", "benefits", "documents_required", "application_process"):
        s[k] = text.get(k, "")
    s["target_audience"] = ta
    s.update({"beneficiary_type": beneficiary, "source": "synthetic", "phenomena": phenomena})
    return s


def xt11():
    s = _s("XT11", "Samudra Suraksha Marine Fisher Safety Assistance Scheme", "Fisheries", "individual",
           ["lookalike_facts", "geographic", "geo_single_state", "geo_domicile_duration", "negation_numeric",
            "document_qualifiers", "decoys"],
           description="The Samudra Suraksha Marine Fisher Safety Assistance Scheme is implemented by the Department of Fisheries, Government of Kerala, to provide sea-safety equipment to traditional marine fishers operating along the Kerala coast.",
           eligibility="1. The applicant must be a domicile of Kerala for a continuous period of not less than 10 years on the date of application. 2. The applicant must hold a valid marine fishing licence issued under the Kerala Marine Fishing Regulation Act, 1980. An inland fishing licence issued by the Inland Fisheries wing shall not qualify. 3. The applicant must have not less than 5 years of active sea-fishing experience. Experience in inland fishing, aquaculture or farming shall not be counted towards this requirement. 4. The applicant shall not be below 18 years of age and shall not be above 60 years of age on the date of application. 5. The applicant must be a registered member of the State Fisherfolk Welfare Board with subscription paid up to date. 6. The applicant must not own a mechanised fishing vessel exceeding 15 metres in overall length. 7. The applicant must possess a savings bank account seeded with Aadhaar for Direct Benefit Transfer.",
           exclusions="1. No applicant whose annual family income is more than ₹1,50,000 shall be eligible. 2. Fishers holding only an inland fishing licence may apply under the separate Inland Fisher Support Scheme and are not covered here.",
           benefits="A safety kit worth up to ₹25,000 comprising a life jacket, a GPS unit and a distress alert transmitter. Preference will be given to fishers who lost equipment in the cyclone of 2024.",
           documents_required="Marine fishing licence, Fisherfolk Welfare Board passbook, Aadhaar card, bank passbook, domicile certificate.",
           application_process="Applications may be submitted at the nearest Matsyabhavan office between 1 June and 31 July. For assistance, contact the District Fisheries Officer helpline 0471-2300000.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be a domicile of Kerala", "A", "state", "eq", "kerala", intent="Domicile of Kerala",
             qualifiers=["domicile"], tv={"pass": "kerala", "fail": "tamil_nadu"}),
        cond(2, "eligibility", "for a continuous period of not less than 10 years on the date of application", "G", "years_in_state",
             "gte", 10, intent="Lived in Kerala continuously for >= 10 years",
             qualifiers=["state: kerala", "continuous", "as on the date of application"], tv={"pass": 12, "fail": 9}),
        cond(3, "eligibility", "must hold a valid marine fishing licence issued under the Kerala Marine Fishing Regulation Act, 1980", "B",
             None, "is_true", True, intent="Holds a valid MARINE fishing licence (inland licence does not count)",
             meaning="holds a valid marine (sea) fishing licence issued under the Kerala Marine Fishing Regulation Act, 1980",
             qualifiers=["marine, not inland", "issued under the Kerala Marine Fishing Regulation Act, 1980", "valid"],
             notes="Look-alike: an inland fishing licence explicitly does not qualify; is_fisherman alone is not sufficient."),
        cond(4, "eligibility", "must have not less than 5 years of active sea-fishing experience", "G", None, "gte", 5,
             intent="Years of active sea-fishing experience >= 5",
             meaning="years of active marine (sea) fishing experience", tv={"pass": 7, "fail": 4},
             notes="Look-alike: inland fishing, aquaculture and farming years must NOT be counted."),
        cond(5, "eligibility", "shall not be below 18 years of age and shall not be above 60 years of age", "G", "age", "between",
             [18, 60], rel="NOT", intent="Age 18-60 inclusive (double negative)", qualifiers=["as on the date of application"],
             tv={"pass": 60, "fail": 61}, notes="Both bounds inclusive: 18 and 60 pass."),
        cond(6, "eligibility", "must be a registered member of the State Fisherfolk Welfare Board with subscription paid up to date", "B",
             None, "is_true", True, intent="Registered member of the Fisherfolk Welfare Board (subscription up to date)",
             meaning="is a registered member of the State Fisherfolk Welfare Board with subscription paid up to date",
             qualifiers=["subscription paid up to date"]),
        cond(7, "eligibility", "must not own a mechanised fishing vessel exceeding 15 metres in overall length", "E", None, "lte", 15,
             rel="NOT", intent="Does not own a mechanised vessel longer than 15 m",
             meaning="overall length (metres) of the largest mechanised fishing vessel owned by the applicant (0 if none)",
             tv={"pass": 12, "fail": 18}, secondary=["G"]),
        cond(8, "eligibility", "must possess a savings bank account seeded with Aadhaar", "C", None, "is_true", True,
             intent="Savings account seeded (linked) with Aadhaar",
             meaning="has a savings bank account seeded (linked) with Aadhaar for DBT",
             qualifiers=["savings account", "seeded/linked with Aadhaar"],
             notes="has_bank_account is WRONG (loses the Aadhaar-seeding qualifier)."),
        cond(9, "exclusions", "No applicant whose annual family income is more than ₹1,50,000 shall be eligible", "E",
             "annual_family_income", "lte", 150000, rel="NOT", intent="Annual family income <= 150000",
             tv={"pass": 150000, "fail": 150001}, secondary=["G"]),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9)
    s["decoys"] = [
        {"section": "benefits", "text": "Preference will be given to fishers who lost equipment in the cyclone of 2024", "why": "preference"},
        {"section": "benefits", "text": "worth up to ₹25,000", "why": "benefit amount"},
        {"section": "application_process", "text": "0471-2300000", "why": "contact detail"},
        {"section": "exclusions", "text": "may apply under the separate Inland Fisher Support Scheme", "why": "restates C03; not a new condition"},
    ]
    return s


def xt12():
    s = _s("XT12", "Vidarbha Laghu Krishak Samriddhi Input Support Scheme", "Agriculture", "individual",
           ["geographic", "geo_district", "unit_conversion", "negation_numeric", "lookalike_facts",
            "conditional_exception", "decoys"],
           description="A State scheme of the Agriculture Department, Government of Maharashtra, to provide input support to small farmers in the drought-prone Vidarbha region.",
           eligibility="1. The applicant must be a farmer residing in one of the following districts of the Vidarbha region of Maharashtra: Amravati, Akola, Buldhana, Washim, Yavatmal, Wardha or Nagpur. Farmers of Marathwada districts may apply under the separate Marathwada window and are not covered by this scheme. 2. The applicant must have at least 3 years of farming experience. 3. The applicant must not own agricultural land exceeding 2 hectares. 4. Tenant farmers must, in addition, cultivate at least 0.5 hectare under a registered lease deed. 5. The applicant must be a shareholder member of a registered Farmer Producer Organisation (FPO). Membership of a Primary Agricultural Cooperative Society (PACS) alone shall not be treated as sufficient. 6. The applicant must not have availed of a crop loan waiver under any State scheme during the last 3 years. 7. The monthly household income from all sources must not exceed ₹12,500.",
           exclusions="Income-tax payers are not eligible.",
           benefits="Input assistance of ₹6,000 per acre for seeds and bio-fertilisers, limited to 5 acres per beneficiary. Preference will be given to women farmers and to farmers practising natural farming.",
           documents_required="7/12 extract, registered lease deed (for tenant farmers), FPO share certificate, Aadhaar card, income self-declaration.",
           application_process="Apply on the MahaDBT farmer portal. The Taluka Agriculture Officer will verify the documents.")
    s["ground_truth"] = [
        cond(1, "eligibility", "The applicant must be a farmer", "A", "is_farmer", "is_true", True, intent="Applicant is a farmer",
             alt=[{"expected_attribute": "occupation", "expected_operator": "eq", "expected_value": "farmer"}]),
        cond(2, "eligibility", "Vidarbha region of Maharashtra", "A", "state", "eq", "maharashtra", intent="State is Maharashtra",
             tv={"pass": "maharashtra", "fail": "telangana"}),
        cond(3, "eligibility", "Amravati, Akola, Buldhana, Washim, Yavatmal, Wardha or Nagpur", "D", "district", "in",
             ["amravati", "akola", "buldhana", "washim", "yavatmal", "wardha", "nagpur"],
             intent="District is one of the 7 listed Vidarbha districts", tv={"pass": "yavatmal", "fail": "aurangabad"},
             notes="Only the 7 listed districts (not all 11 Vidarbha districts); Marathwada districts are excluded."),
        cond(4, "eligibility", "must have at least 3 years of farming experience", "B", None, "gte", 3,
             intent="Years of farming experience >= 3", meaning="years of farming (crop cultivation) experience",
             tv={"pass": 5, "fail": 2}),
        cond(5, "eligibility", "must not own agricultural land exceeding 2 hectares", "E", "land_size_acres", "lte", 4.94, rel="NOT",
             intent="Owned agricultural land <= 2 ha (4.94 acres)", tv={"pass": 4.5, "fail": 5.2}, secondary=["G"],
             notes="2 ha x 2.47105 = 4.9421 acres; accept 4.94 +/- 0.01."),
        cond(6, "eligibility", "Tenant farmers must, in addition, cultivate at least 0.5 hectare under a registered lease deed", "D",
             None, "gte", 1.24, rel="CONDITIONAL", intent="(Tenant farmers) cultivate >= 0.5 ha (1.24 acres) under a registered lease",
             meaning="area (acres) cultivated by the applicant under a registered lease deed",
             qualifiers=["registered lease deed", "0.5 ha = 1.24 acres"],
             applies_when=aw("is_tenant_farmer", "is_true", True), tv={"pass": 2.0, "fail": 1.0}, secondary=["G"]),
        cond(7, "eligibility", "must be a shareholder member of a registered Farmer Producer Organisation (FPO)", "B", None, "is_true",
             True, intent="Shareholder member of a registered FPO (PACS membership does not count)",
             meaning="is a shareholder member of a registered Farmer Producer Organisation (FPO)",
             notes="Look-alike: cooperative society (PACS) membership is explicitly insufficient."),
        cond(8, "eligibility", "must not have availed of a crop loan waiver under any State scheme during the last 3 years", "E", None,
             "is_false", False, rel="NOT", intent="No State crop-loan waiver in the last 3 years",
             meaning="has availed a crop loan waiver under any State scheme during the last 3 years"),
        cond(9, "eligibility", "The monthly household income from all sources must not exceed ₹12,500", "G", "annual_family_income",
             "lte", 150000, subject="household", intent="Household income <= 12,500/month (150000/year)",
             tv={"pass": 140000, "fail": 160000}, notes="Monthly -> annual: 12,500 x 12 = 1,50,000."),
        cond(10, "exclusions", "Income-tax payers are not eligible", "E", "is_income_tax_payer", "is_false", False, rel="NOT",
             intent="Not an income-tax payer"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
    s["decoys"] = [
        {"section": "benefits", "text": "limited to 5 acres per beneficiary", "why": "benefit cap, not a land-ownership ceiling"},
        {"section": "benefits", "text": "Preference will be given to women farmers and to farmers practising natural farming", "why": "preference"},
        {"section": "eligibility", "text": "Farmers of Marathwada districts may apply under the separate Marathwada window", "why": "restates the district restriction"},
    ]
    return s


def xt13():
    s = _s("XT13", "Himachal Balika Bhavishya Nidhi Deposit Scheme", "Women & Child Development", "family",
           ["subject_not_applicant", "conditional_exception", "nested_logic", "document_qualifiers", "geographic",
            "geo_single_state", "decoys"],
           description="A savings-linked incentive scheme of the Department of Women and Child Development, Government of Himachal Pradesh, to secure the future of the girl child.",
           eligibility="1. The account may be opened by a natural or legal guardian in the name of a girl child who has not completed 10 years of age on the date of opening of the account. 2. The girl child must be a resident of Himachal Pradesh. 3. Benefits are restricted to two girl children per family. However, where the second delivery results in twins or triplets, all girl children so born shall be covered. 4. Neither parent of the girl child should be an income-tax assessee. 5. The family must hold an Antyodaya Anna Yojana (AAY) or Priority Household (PHH) ration card. 6. The birth certificate of the girl child must have been issued by the Registrar of Births and Deaths; affidavits or hospital discharge slips will not be accepted. 7. The girl child must have been immunised as per the State immunisation schedule, as certified by the ANM of the area.",
           benefits="The State Government will deposit ₹5,000 in the account at opening and ₹2,000 every year until the girl attains 10 years of age. Interest at 8.2% per annum is credited annually. Partial withdrawal of up to 50% is permitted after the girl attains 18 years of age for higher education, and the account matures when she attains 21 years of age.",
           documents_required="Birth certificate of the girl child, AAY/PHH ration card, Aadhaar of the guardian, immunisation card.",
           application_process="The guardian should apply at the Anganwadi Centre or the nearest post office. The Child Development Project Officer (CDPO) will sanction the account.",
           ta='[{"value": "family", "label": "Family"}]')
    s["ground_truth"] = [
        cond(1, "eligibility", "in the name of a girl child", "A", "has_girl_child", "is_true", True,
             intent="Applicant (guardian) has a daughter", notes="The applicant is the guardian; the beneficiary is the girl."),
        cond(2, "eligibility", "who has not completed 10 years of age on the date of opening of the account", "G", None, "lt", 10,
             subject="child", intent="Girl child is below 10 years (has not completed 10)",
             meaning="age in completed years of the girl child on the date of account opening", tv={"pass": 9, "fail": 10},
             notes="'has not completed 10 years' = age < 10; a 10-year-old fails. The guardian's own age is irrelevant."),
        cond(3, "eligibility", "The girl child must be a resident of Himachal Pradesh", "A", "state", "eq", "himachal_pradesh",
             subject="child", intent="Girl child resides in Himachal Pradesh", tv={"pass": "himachal_pradesh", "fail": "punjab"},
             notes="Residence of the girl (household); evaluated through the household's state."),
        cond(4, "eligibility", "Benefits are restricted to two girl children per family", "G", None, "lt", 2, rel="OR",
             subject="household", intent="Fewer than 2 girls of the family already covered",
             meaning="number of girl children of the family already holding an account under this scheme",
             tv={"pass": 1, "fail": 2},
             alt=[{"expected_attribute": "num_daughters", "expected_operator": "lte", "expected_value": 2,
                   "note": "approximation; counts daughters rather than accounts"}]),
        cond(5, "eligibility", "where the second delivery results in twins or triplets, all girl children so born shall be covered", "D",
             None, "is_true", True, rel="EXCEPTION", subject="child",
             intent="(Exception) girl born as twin/triplet in the second delivery",
             meaning="the girl child was born in the family's second delivery that resulted in twins or triplets"),
        cond(6, "eligibility", "Neither parent of the girl child should be an income-tax assessee", "E", None, "is_false", False,
             rel="NOT", subject="parent", intent="Neither parent pays income tax",
             meaning="either parent of the girl child is an income-tax assessee",
             alt=[{"expected_attribute": "family_member_income_tax_payer", "expected_operator": "is_false", "expected_value": False,
                   "note": "broader (any family member); acceptable approximation"}]),
        cond(7, "eligibility", "must hold an Antyodaya Anna Yojana (AAY) or Priority Household (PHH) ration card", "A",
             "ration_card_type", "in", ["aay", "phh"], subject="household", intent="Ration card type AAY or PHH",
             tv={"pass": "phh", "fail": "apl"}),
        cond(8, "eligibility", "The birth certificate of the girl child must have been issued by the Registrar of Births and Deaths", "C",
             None, "is_true", True, subject="child", intent="Girl's birth certificate issued by the Registrar of Births and Deaths",
             meaning="the girl child has a birth certificate issued by the Registrar of Births and Deaths",
             qualifiers=["issued by the Registrar of Births and Deaths", "affidavits or hospital discharge slips not accepted"]),
        cond(9, "eligibility", "must have been immunised as per the State immunisation schedule, as certified by the ANM of the area", "B",
             None, "is_true", True, subject="child", intent="Girl immunised per State schedule (ANM-certified)",
             meaning="the girl child is immunised as per the State immunisation schedule, certified by the ANM",
             qualifiers=["certified by the ANM of the area"]),
    ]
    s["logic"] = ALL(1, 2, 3, ANY(4, 5), 6, 7, 8, 9)
    s["decoys"] = [
        {"section": "benefits", "text": "after the girl attains 18 years of age for higher education", "why": "withdrawal rule, not an age limit"},
        {"section": "benefits", "text": "matures when she attains 21 years of age", "why": "maturity rule"},
        {"section": "benefits", "text": "Interest at 8.2% per annum", "why": "benefit term"},
    ]
    return s


def xt14():
    s = _s("XT14", "Navkiran Rural Women and Transgender Enterprise Fund", "Entrepreneurship", "individual",
           ["nested_logic", "negation_numeric", "geographic", "geo_single_state", "condition_in_application_process",
            "subjective_procedural", "decoys"],
           description="A State scheme of the MSME Department, Government of Odisha, providing margin money to first-generation women and transgender entrepreneurs in rural and semi-urban Odisha.",
           eligibility="1. The applicant must be either a woman or a transgender person. 2. The applicant must (a) belong to a Scheduled Caste or a Scheduled Tribe, or (b) belong to a family holding a BPL card; and must also (c) have passed the Class 10 examination, or (d) have completed a certified skill training course of not less than 3 months' duration. 3. The applicant must be a resident of Odisha and, in addition, must either reside in a rural area, or both reside in a semi-urban area and be an active member of a Self-Help Group. 4. The applicant must be aged between 21 and 45 years. 5. The applicant must either be a first-time entrepreneur, or both own an existing enterprise registered on the Udyam portal not more than 3 years ago and have an annual turnover not exceeding ₹10 lakh.",
           exclusions="No applicant who has defaulted on a loan from any bank or financial institution shall be eligible.",
           benefits="Margin money assistance of 35% of the project cost, subject to a maximum of ₹3.5 lakh. Preference will be given to applicants from Particularly Vulnerable Tribal Groups (PVTGs).",
           documents_required="Aadhaar, caste certificate or BPL card, Class 10 certificate or skill certificate, Udyam certificate (existing enterprises), project report.",
           application_process="Apply through the District Industries Centre. Selected applicants must complete a 6-day Entrepreneurship Development Programme before release of assistance.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be either a woman or a transgender person", "D", "gender", "in", ["female", "transgender"],
             rel="OR", intent="Gender is female or transgender", tv={"pass": "transgender", "fail": "male"}),
        cond(2, "eligibility", "belong to a Scheduled Caste or a Scheduled Tribe", "D", "social_category", "in", ["sc", "st"],
             rel="OR", intent="Social category SC or ST", tv={"pass": "st", "fail": "obc"}),
        cond(3, "eligibility", "belong to a family holding a BPL card", "D", "is_bpl", "is_true", True, rel="OR", subject="household",
             intent="Family holds a BPL card",
             alt=[{"expected_attribute": "ration_card_type", "expected_operator": "eq", "expected_value": "bpl"}]),
        cond(4, "eligibility", "have passed the Class 10 examination", "D", "education_level", "in", EDU_10_PLUS, rel="OR",
             intent="Passed Class 10 (secondary or higher)", tv={"pass": "higher_secondary", "fail": "upper_primary"},
             alt=[{"expected_attribute": "education_level", "expected_operator": "gte", "expected_value": "secondary"}]),
        cond(5, "eligibility", "completed a certified skill training course of not less than 3 months' duration", "D", None, "gte", 3,
             rel="OR", intent="Completed a certified skill course of >= 3 months",
             meaning="duration (months) of a certified skill training course completed by the applicant", tv={"pass": 6, "fail": 2}),
        cond(6, "eligibility", "must be a resident of Odisha", "A", "state", "eq", "odisha", intent="Resident of Odisha",
             tv={"pass": "odisha", "fail": "jharkhand"}),
        cond(7, "eligibility", "reside in a rural area", "D", "residence_area", "eq", "rural", rel="OR", intent="Lives in a rural area",
             tv={"pass": "rural", "fail": "urban"}),
        cond(8, "eligibility", "reside in a semi-urban area", "D", "residence_area", "eq", "semi_urban", rel="AND",
             intent="Lives in a semi-urban area (with SHG membership)", tv={"pass": "semi_urban", "fail": "urban"}),
        cond(9, "eligibility", "be an active member of a Self-Help Group", "D", "is_shg_member", "is_true", True, rel="AND",
             intent="Active SHG member (required only for semi-urban residents)", qualifiers=["active membership"]),
        cond(10, "eligibility", "must be aged between 21 and 45 years", "A", "age", "between", [21, 45], intent="Age 21-45",
             tv={"pass": 30, "fail": 46}),
        cond(11, "eligibility", "be a first-time entrepreneur", "D", None, "is_true", True, rel="OR",
             intent="First-time entrepreneur", meaning="has never owned or run an enterprise before (first-time entrepreneur)"),
        cond(12, "eligibility", "own an existing enterprise registered on the Udyam portal not more than 3 years ago", "D", None, "lte",
             3, rel="AND", intent="Existing Udyam-registered enterprise, registered <= 3 years ago",
             meaning="years since the applicant's existing enterprise was registered on the Udyam portal", tv={"pass": 2, "fail": 4}),
        cond(13, "eligibility", "have an annual turnover not exceeding ₹10 lakh", "D", None, "lte", 1000000, rel="AND",
             intent="Existing enterprise turnover <= 10 lakh/year",
             meaning="annual turnover (Rs per year) of the applicant's existing enterprise", tv={"pass": 800000, "fail": 1200000},
             secondary=["G"]),
        cond(14, "exclusions", "No applicant who has defaulted on a loan from any bank or financial institution shall be eligible",
             "E", "loan_default_history", "is_false", False, rel="NOT", intent="No loan default history"),
        cond(15, "application_process", "Selected applicants must complete a 6-day Entrepreneurship Development Programme before release of assistance",
             "F", None, None, None, fallback=True, nature="procedural", intent="Completes the 6-day EDP before release (post-selection)",
             notes="Condition found only in application_process."),
    ]
    s["logic"] = ALL(1, ANY(2, 3), ANY(4, 5), 6, ANY(7, ALL(8, 9)), 10, ANY(11, ALL(12, 13)), 14, 15)
    s["decoys"] = [
        {"section": "benefits", "text": "subject to a maximum of ₹3.5 lakh", "why": "benefit cap"},
        {"section": "benefits", "text": "Preference will be given to applicants from Particularly Vulnerable Tribal Groups (PVTGs)", "why": "preference"},
    ]
    return s


def xt15():
    s = _s("XT15", "Swabhiman Livelihood Support for Women Heads of Household", "Women & Child Development", "individual",
           ["conditional_exception", "subject_not_applicant", "geographic", "geo_single_state", "geo_domicile_duration",
            "document_qualifiers", "unit_conversion", "decoys"],
           description="A livelihood support scheme of the Women and Child Development Department, Government of Rajasthan, for women who head their households.",
           eligibility="1. The applicant must be a woman who is the head of her household. 2. The applicant must be between 30 and 58 years of age, except widows, who are exempt from the upper age limit. 3. For General category applicants, the annual family income must not exceed ₹2.5 lakh; for SC/ST applicants, it must not exceed ₹6 lakh; and for OBC applicants, it must not exceed ₹4 lakh. 4. If the applicant is married, her husband must not be employed in any Government department or Public Sector Undertaking. 5. The applicant must have resided in Rajasthan for at least 5 years immediately preceding the date of application. 6. The applicant must have a Pradhan Mantri Jan Dhan Yojana (Jan Dhan) account in her own name.",
           exclusions="Women who are already receiving the State widow pension are not excluded on that ground alone.",
           benefits="Livelihood support of ₹2,000 per month for 24 months, and a one-time skilling voucher of ₹10,000. Preference will be given to women with disabilities.",
           documents_required="Jan Dhan passbook, Aadhaar, Jan Aadhaar card, income certificate, caste certificate (if applicable), husband's death certificate (for widows).",
           application_process="Apply through the e-Mitra kiosk. The Block-level Women Empowerment Officer will verify the application.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be a woman who is the head of her household", "A", "gender", "eq", "female",
             intent="Applicant is a woman", tv={"pass": "female", "fail": "male"}),
        cond(2, "eligibility", "must be a woman who is the head of her household", "A", "is_head_of_family", "is_true", True,
             intent="Applicant is the head of the household"),
        cond(3, "eligibility", "must be between 30 and 58 years of age", "A", "age", "gte", 30, intent="Age >= 30 (applies to everyone)",
             tv={"pass": 35, "fail": 29}, notes="The lower limit also applies to widows."),
        cond(4, "eligibility", "between 30 and 58 years of age, except widows, who are exempt from the upper age limit", "D", "age",
             "lte", 58, rel="CONDITIONAL", intent="Age <= 58 unless widow", applies_when=aw("is_widow", "is_false", False),
             tv={"pass": 55, "fail": 60}, notes="A 62-year-old widow is eligible; a 62-year-old married woman is not."),
        cond(5, "eligibility", "For General category applicants, the annual family income must not exceed ₹2.5 lakh", "D",
             "annual_family_income", "lte", 250000, rel="CONDITIONAL", intent="(General) family income <= 250000",
             applies_when=aw("social_category", "eq", "general"), tv={"pass": 240000, "fail": 260000}),
        cond(6, "eligibility", "for SC/ST applicants, it must not exceed ₹6 lakh", "D", "annual_family_income", "lte", 600000,
             rel="CONDITIONAL", intent="(SC/ST) family income <= 600000", applies_when=aw("social_category", "in", ["sc", "st"]),
             tv={"pass": 550000, "fail": 650000}),
        cond(7, "eligibility", "for OBC applicants, it must not exceed ₹4 lakh", "D", "annual_family_income", "lte", 400000,
             rel="CONDITIONAL", intent="(OBC) family income <= 400000", applies_when=aw("social_category", "in", ["obc", "obc_ii"]),
             tv={"pass": 380000, "fail": 420000},
             notes="Categories not named in the text (nt, vjnt, dnc) have no stated ceiling - a grader should accept either no rule or a flagged ambiguity."),
        cond(8, "eligibility", "If the applicant is married, her husband must not be employed in any Government department or Public Sector Undertaking",
             "D", None, "is_false", False, rel="CONDITIONAL", polarity="negative", subject="spouse",
             intent="(If married) husband is not a Government/PSU employee",
             meaning="the applicant's husband is employed in a Government department or Public Sector Undertaking",
             applies_when=aw("marital_status", "eq", "married"), secondary=["E"],
             alt=[{"expected_attribute": "govt_employee_in_family", "expected_operator": "is_false", "expected_value": False,
                   "note": "broader (any family member) - partial credit only"}],
             notes="Subject is the spouse; is_government_employee (the applicant) is WRONG."),
        cond(9, "eligibility", "must have resided in Rajasthan", "A", "state", "eq", "rajasthan", intent="Resides in Rajasthan",
             tv={"pass": "rajasthan", "fail": "gujarat"}),
        cond(10, "eligibility", "resided in Rajasthan for at least 5 years immediately preceding the date of application", "G",
             "years_in_state", "gte", 5, intent="Lived in Rajasthan >= 5 years immediately before applying",
             qualifiers=["state: rajasthan", "immediately preceding the date of application"], tv={"pass": 6, "fail": 4}),
        cond(11, "eligibility", "must have a Pradhan Mantri Jan Dhan Yojana (Jan Dhan) account in her own name", "C", None, "is_true",
             True, intent="Has a Jan Dhan account in her own name",
             meaning="has a Pradhan Mantri Jan Dhan Yojana (Jan Dhan) bank account in her own name",
             qualifiers=["Jan Dhan (PMJDY) account", "in her own name"],
             notes="has_bank_account is WRONG (loses the account type)."),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
    s["decoys"] = [
        {"section": "exclusions", "text": "Women who are already receiving the State widow pension are not excluded on that ground alone",
         "why": "double-negative clarification: NOT a condition (pensioners are allowed)"},
        {"section": "benefits", "text": "Preference will be given to women with disabilities", "why": "preference"},
        {"section": "benefits", "text": "₹2,000 per month for 24 months", "why": "benefit amount"},
    ]
    return s


def xt16():
    s = _s("XT16", "Purvodaya Bamboo and Cane Artisan Toolkit Grant", "Handicrafts", "individual",
           ["geographic", "geo_multi_state", "geo_state_in_description_only", "document_qualifiers", "negation_numeric", "decoys"],
           description="The Purvodaya Bamboo and Cane Artisan Toolkit Grant is a Central Sector scheme of the Ministry of Textiles being implemented in the North Eastern States of Assam, Arunachal Pradesh, Manipur, Meghalaya, Mizoram, Nagaland, Sikkim and Tripura to modernise the tools of traditional bamboo and cane artisans.",
           eligibility="1. The applicant must be a bamboo or cane artisan who has been practising the craft for at least 3 years. 2. The applicant must hold a valid Artisan Identity Card issued by the Office of the Development Commissioner (Handicrafts). 3. The applicant must be 18 years of age or above. 4. The applicant must not have received a toolkit under any Central or State Government scheme during the last 5 years. 5. The applicant must be a member of a registered artisan cluster or a producer company.",
           benefits="An improved toolkit worth up to ₹40,000 and a 15-day design and technology workshop with a daily stipend of ₹300. The scheme is funded 90:10 by the Centre and the States.",
           documents_required="Artisan Identity Card, Aadhaar, cluster or producer company membership letter, bank passbook.",
           application_process="Applications are routed through the cluster coordinator to the Handicrafts Service Centre.")
    s["ground_truth"] = [
        cond(1, "description", "being implemented in the North Eastern States of Assam, Arunachal Pradesh, Manipur, Meghalaya, Mizoram, Nagaland, Sikkim and Tripura",
             "A", "state", "in", NE8, intent="State is one of the 8 North Eastern States", tv={"pass": "mizoram", "fail": "west_bengal"},
             notes="The States appear ONLY in the description; the eligibility section never names a State."),
        cond(2, "eligibility", "must be a bamboo or cane artisan", "B", None, "is_true", True, intent="Bamboo or cane artisan",
             meaning="is an artisan practising bamboo or cane craft",
             alt=[{"expected_attribute": "is_artisan", "expected_operator": "is_true", "expected_value": True,
                   "note": "partial: loses the bamboo/cane craft"}]),
        cond(3, "eligibility", "practising the craft for at least 3 years", "G", None, "gte", 3,
             intent="Practising bamboo/cane craft >= 3 years", meaning="years of practising bamboo or cane craft",
             tv={"pass": 5, "fail": 2}),
        cond(4, "eligibility", "must hold a valid Artisan Identity Card issued by the Office of the Development Commissioner (Handicrafts)",
             "C", None, "is_true", True, intent="Valid Artisan ID card from the Development Commissioner (Handicrafts)",
             meaning="holds a valid Artisan Identity Card issued by the Office of the Development Commissioner (Handicrafts)",
             qualifiers=["issued by the Office of the Development Commissioner (Handicrafts)", "valid"]),
        cond(5, "eligibility", "must be 18 years of age or above", "A", "age", "gte", 18, intent="Age >= 18", tv={"pass": 18, "fail": 17}),
        cond(6, "eligibility", "must not have received a toolkit under any Central or State Government scheme during the last 5 years",
             "E", None, "is_false", False, rel="NOT", intent="No Government toolkit in the last 5 years",
             meaning="has received a toolkit under any Central or State Government scheme during the last 5 years"),
        cond(7, "eligibility", "must be a member of a registered artisan cluster or a producer company", "B", None, "is_true", True,
             intent="Member of a registered artisan cluster or producer company",
             meaning="is a member of a registered artisan cluster or an artisan producer company"),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7)
    s["decoys"] = [
        {"section": "benefits", "text": "funded 90:10 by the Centre and the States", "why": "funding pattern"},
        {"section": "benefits", "text": "a daily stipend of ₹300", "why": "benefit amount"},
    ]
    return s


def xt17():
    s = _s("XT17", "Bunkar Samman Handloom Weaver Loom Upgradation and Health Cover Scheme", "Handloom & Textiles", "individual",
           ["lookalike_facts", "geographic", "geo_district", "document_qualifiers", "subject_not_applicant", "decoys"],
           description="A scheme of the Department of Handloom and Textiles, Government of Uttar Pradesh, to upgrade the looms of handloom weavers and provide them health cover.",
           eligibility="1. The applicant must be a handloom weaver who derives at least 50% of the household income from handloom weaving. Powerloom weavers and workers employed in powerloom units are not eligible. 2. The applicant must hold a valid Weaver Identity Card issued for handloom weavers. 3. The applicant must be a member of a Primary Handloom Weavers' Cooperative Society. Membership of a Farmer Producer Organisation or a Self-Help Group does not qualify. 4. The applicant must be between 18 and 65 years of age as on 1st April of the year of application. 5. The applicant must reside in Varanasi, Mau, Ambedkar Nagar or Barabanki district of Uttar Pradesh.",
           benefits="Loom upgradation assistance of up to ₹50,000 and health insurance cover of ₹5 lakh per family per year. Preference will be given to weavers producing GI-tagged Banarasi saris.",
           documents_required="Weaver Identity Card (handloom), cooperative society membership certificate, Aadhaar, bank passbook.",
           application_process="Submit the application to the Assistant Commissioner (Handloom) of the district. Helpline: 1800-180-0000.")
    s["ground_truth"] = [
        cond(1, "eligibility", "must be a handloom weaver", "B", None, "is_true", True, intent="Handloom (not powerloom) weaver",
             meaning="is a handloom weaver (not a powerloom weaver)",
             alt=[{"expected_attribute": "is_weaver", "expected_operator": "is_true", "expected_value": True,
                   "note": "partial: loses handloom vs powerloom"}]),
        cond(2, "eligibility", "derives at least 50% of the household income from handloom weaving", "G", None, "gte", 50,
             subject="household", intent=">= 50% of household income from handloom weaving",
             meaning="percentage of household income derived from handloom weaving", tv={"pass": 70, "fail": 40}),
        cond(3, "eligibility", "Powerloom weavers and workers employed in powerloom units are not eligible", "E", None, "is_false", False,
             rel="NOT", intent="Not a powerloom weaver / powerloom-unit worker",
             meaning="works as a powerloom weaver or is employed in a powerloom unit",
             notes="Look-alike: contrast XT09, where powerloom units below 5 HP ARE eligible."),
        cond(4, "eligibility", "must hold a valid Weaver Identity Card issued for handloom weavers", "C", None, "is_true", True,
             intent="Valid handloom Weaver Identity Card", meaning="holds a valid Weaver Identity Card issued for handloom weavers",
             qualifiers=["handloom (not powerloom) card", "valid"]),
        cond(5, "eligibility", "must be a member of a Primary Handloom Weavers' Cooperative Society", "B", None, "is_true", True,
             intent="Member of a Primary Handloom Weavers' Cooperative Society (FPO/SHG do not count)",
             meaning="is a member of a Primary Handloom Weavers' Cooperative Society",
             notes="Look-alike: FPO or SHG membership explicitly does not qualify; is_shg_member is WRONG."),
        cond(6, "eligibility", "between 18 and 65 years of age as on 1st April of the year of application", "A", "age", "between",
             [18, 65], intent="Age 18-65 (as on 1 April)", qualifiers=["age as on 1st April of the year of application"],
             tv={"pass": 50, "fail": 66}),
        cond(7, "eligibility", "district of Uttar Pradesh", "A", "state", "eq", "uttar_pradesh", intent="State is Uttar Pradesh",
             tv={"pass": "uttar_pradesh", "fail": "bihar"}),
        cond(8, "eligibility", "Varanasi, Mau, Ambedkar Nagar or Barabanki", "D", "district", "in",
             ["varanasi", "mau", "ambedkar nagar", "barabanki"], intent="District is Varanasi, Mau, Ambedkar Nagar or Barabanki",
             tv={"pass": "mau", "fail": "lucknow"}),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8)
    s["decoys"] = [
        {"section": "benefits", "text": "health insurance cover of ₹5 lakh per family per year", "why": "benefit amount (not an income limit)"},
        {"section": "benefits", "text": "Preference will be given to weavers producing GI-tagged Banarasi saris", "why": "preference"},
        {"section": "application_process", "text": "1800-180-0000", "why": "contact detail"},
    ]
    return s


def xt18():
    s = _s("XT18", "Krishi Udyam Sangathan FPO Equity Support Grant", "Agriculture", "organisation",
           ["organisation_only", "nested_logic", "document_qualifiers", "subjective_procedural", "unit_conversion",
            "lookalike_facts", "decoys"], ta=TA_ORG,
           description="A Central Sector scheme to strengthen the equity base of Farmer Producer Organisations (FPOs) so that they can access institutional credit.",
           eligibility="1. The applicant must be a Farmer Producer Organisation registered under Part IXA of the Companies Act, 1956 or Chapter XXIA of the Companies Act, 2013, or under a State Cooperative Societies Act. 2. The FPO must have a minimum of 300 shareholder members. In the case of FPOs operating in hilly areas or in the North Eastern States, the minimum shall be 100 shareholder members. 3. Not less than 50% of the shareholders must be small or marginal farmers holding up to 2 hectares of land each. 4. The FPO must have at least one woman member on its Board of Directors. 5. The FPO must have been in operation for not less than one year and must have audited accounts for at least one financial year. 6. The FPO must maintain a current account in its own name with a scheduled commercial bank. Savings accounts of office-bearers will not be accepted. 7. The business plan of the FPO must be appraised and recommended by the District Level Monitoring Committee (D-MC). 8. The FPO must not have been declared a wilful defaulter by any bank or financial institution.",
           exclusions="Individual farmers cannot apply directly under this scheme.",
           benefits="Matching equity grant equal to the shareholder equity raised, up to ₹15 lakh per FPO, released in up to three tranches. Preference will be given to FPOs with a majority of women shareholders.",
           documents_required="Certificate of incorporation or registration, list of shareholders with landholding, audited balance sheet, statement of the current account, board resolution.",
           application_process="Apply through the national portal for FPOs. Applications are scrutinised by the implementing agency and placed before the D-MC.")
    s["ground_truth"] = [
        cond(1, "eligibility", "The applicant must be a Farmer Producer Organisation", "A", "applies_as_organisation", "is_true", True,
             intent="Applicant is an organisation (FPO)", notes="Reinforced by the exclusion 'Individual farmers cannot apply directly'."),
        cond(2, "eligibility", "registered under Part IXA of the Companies Act, 1956 or Chapter XXIA of the Companies Act, 2013, or under a State Cooperative Societies Act",
             "C", None, "is_true", True, intent="FPO registered under the Companies Act (producer company) or a State Cooperative Societies Act",
             meaning="the FPO is registered as a producer company under the Companies Act (Part IXA of 1956 / Chapter XXIA of 2013) or under a State Cooperative Societies Act"),
        cond(3, "eligibility", "must have a minimum of 300 shareholder members", "G", None, "gte", 300, rel="OR",
             intent="At least 300 shareholder members (general areas)", meaning="number of shareholder members of the FPO",
             tv={"pass": 350, "fail": 250}),
        cond(4, "eligibility", "In the case of FPOs operating in hilly areas or in the North Eastern States", "D", None, "is_true", True,
             rel="CONDITIONAL", intent="FPO operates in a hilly area or a North Eastern State",
             meaning="the FPO operates in a hilly area or in a North Eastern State"),
        cond(5, "eligibility", "the minimum shall be 100 shareholder members", "D", None, "gte", 100, rel="EXCEPTION",
             intent="(Hilly/NE FPOs) at least 100 shareholder members", meaning="number of shareholder members of the FPO",
             tv={"pass": 120, "fail": 80}),
        cond(6, "eligibility", "Not less than 50% of the shareholders must be small or marginal farmers holding up to 2 hectares of land each",
             "G", None, "gte", 50, subject="other", intent=">= 50% of shareholders are small/marginal farmers (<= 2 ha each)",
             meaning="percentage of the FPO's shareholders who are small or marginal farmers (holding up to 2 ha = 4.94 acres each)",
             qualifiers=["small/marginal = up to 2 hectares (4.94 acres) each"], tv={"pass": 60, "fail": 40}),
        cond(7, "eligibility", "must have at least one woman member on its Board of Directors", "G", None, "gte", 1,
             intent="At least one woman director", meaning="number of women on the FPO's Board of Directors", tv={"pass": 2, "fail": 0}),
        cond(8, "eligibility", "must have been in operation for not less than one year", "G", None, "gte", 1,
             intent="In operation for >= 1 year", meaning="years since the FPO began operations", tv={"pass": 2, "fail": 0.5}),
        cond(9, "eligibility", "must have audited accounts for at least one financial year", "C", None, "gte", 1,
             intent="Audited accounts for >= 1 financial year", meaning="number of financial years for which the FPO has audited accounts",
             tv={"pass": 1, "fail": 0}),
        cond(10, "eligibility", "must maintain a current account in its own name with a scheduled commercial bank", "C", None, "is_true",
             True, intent="Current account in the FPO's own name with a scheduled commercial bank",
             meaning="the FPO maintains a current account in its own name with a scheduled commercial bank",
             qualifiers=["current account", "in the FPO's own name", "scheduled commercial bank", "office-bearers' savings accounts not accepted"]),
        cond(11, "eligibility", "must be appraised and recommended by the District Level Monitoring Committee (D-MC)", "F", None, None, None,
             fallback=True, nature="procedural", intent="Business plan appraised and recommended by the D-MC"),
        cond(12, "eligibility", "must not have been declared a wilful defaulter by any bank or financial institution", "E", None, "is_false",
             False, rel="NOT", intent="Not declared a wilful defaulter",
             meaning="the FPO has been declared a wilful defaulter by a bank or financial institution",
             alt=[{"expected_attribute": "loan_default_history", "expected_operator": "is_false", "expected_value": False,
                   "note": "broader than wilful-defaulter status; partial credit"}]),
    ]
    s["logic"] = ALL(1, 2, ANY(3, ALL(4, 5)), 6, 7, 8, 9, 10, 11, 12)
    s["decoys"] = [
        {"section": "benefits", "text": "up to ₹15 lakh per FPO", "why": "benefit cap"},
        {"section": "benefits", "text": "Preference will be given to FPOs with a majority of women shareholders", "why": "preference"},
    ]
    return s


def build():
    return [f() for f in (xt11, xt12, xt13, xt14, xt15, xt16, xt17, xt18)]
