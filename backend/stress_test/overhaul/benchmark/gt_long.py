"""Two very long synthetic schemes (eligibility text > 26,000 characters) with genuine conditions
buried in the MIDDLE and at the very END of the eligibility section, plus conditions inside
`benefits` and `application_process`. Annexure tables are generated deterministically and contain
no eligibility conditions (they are decoys)."""
from gtlib import cond, aw, ALL, ANY, TA_INDIVIDUAL
from gt_synth_a import _s

NON_SCST = ["general", "obc", "obc_ii", "nt", "vjnt", "dnc"]

CG_DISTRICTS = ["Balod", "Baloda Bazar", "Balrampur", "Bastar", "Bemetara", "Bijapur", "Bilaspur", "Dantewada", "Dhamtari",
                "Durg", "Gariaband", "Gaurela-Pendra-Marwahi", "Janjgir-Champa", "Jashpur", "Kabirdham", "Kanker", "Khairagarh-Chhuikhadan-Gandai",
                "Kondagaon", "Korba", "Koriya", "Mahasamund", "Manendragarh-Chirmiri-Bharatpur", "Mohla-Manpur-Ambagarh Chowki",
                "Mungeli", "Narayanpur", "Raigarh", "Raipur", "Rajnandgaon", "Sakti", "Sarangarh-Bilaigarh", "Sukma", "Surajpur", "Surguja"]

TG_DISTRICTS = ["Adilabad", "Bhadradri Kothagudem", "Hanumakonda", "Hyderabad", "Jagtial", "Jangaon", "Jayashankar Bhupalpally",
                "Jogulamba Gadwal", "Kamareddy", "Karimnagar", "Khammam", "Kumuram Bheem Asifabad", "Mahabubabad", "Mahabubnagar",
                "Mancherial", "Medak", "Medchal-Malkajgiri", "Mulugu", "Nagarkurnool", "Nalgonda", "Narayanpet", "Nirmal", "Nizamabad",
                "Peddapalli", "Rajanna Sircilla", "Ranga Reddy", "Sangareddy", "Siddipet", "Suryapet", "Vikarabad", "Wanaparthy",
                "Warangal", "Yadadri Bhuvanagiri"]


def _fmt(n):
    """Indian digit grouping, e.g. 123456 -> 1,23,456."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


# --------------------------------------------------------------------------- XT19 text
XT19_A = (
    "PART A - BACKGROUND AND POLICY CONTEXT. "
    "A.1 Shelter is one of the most basic of human needs, and a safe, durable and dignified house is widely recognised as the foundation on which a family builds its health, its education and its livelihood. Successive household surveys conducted in the State have shown that a substantial number of rural families continue to live in houses with walls of mud or unburnt brick and roofs of thatch, grass, plastic sheets or loose tiles, which require repair after every monsoon and offer little protection against heat, cold, storms, insects and snakes. "
    "A.2 The State Government has, over the last two decades, implemented a number of rural housing programmes, both independently and in convergence with Centrally Sponsored Schemes. While these programmes have made a significant contribution, field reviews have repeatedly pointed to three persistent gaps: houses that were sanctioned but left incomplete because instalments were delayed; houses that were completed with poor quality materials and began to deteriorate within a few years; and households that were left out of earlier lists because of errors in the identification of beneficiaries. "
    "A.3 The Grih Aadhar Rural Housing Reconstruction Mission (hereinafter referred to as the Mission) has been formulated to address these gaps in a time-bound manner. The Mission adopts a beneficiary-led construction model, in which the household itself builds the house with technical facilitation from trained masons and engineers, and funds are released directly into the bank account of the beneficiary in instalments linked to the physical progress of construction, verified through geo-tagged photographs. "
    "A.4 The Mission draws upon the experience of the State in the implementation of earlier housing programmes, the recommendations of the State Rural Housing Review Committee, and consultations held with Panchayati Raj Institutions, civil society organisations, academic institutions and representatives of rural households in all revenue divisions of the State. The Mission also takes into account the lessons of disaster recovery programmes implemented after the floods and cyclonic storms experienced in recent years, which highlighted the importance of disaster-resilient design features in rural houses. "
    "A.5 These guidelines lay down the objectives of the Mission, the definitions of key terms, the conditions of eligibility, the institutional arrangements for implementation, the norms for house design and construction technology, the pattern of fund flow, and the systems for monitoring, social audit and grievance redressal. The guidelines shall be read together with the Government orders listed in Annexure II and with such clarifications as may be issued by the Rural Development Department from time to time. "
)

XT19_B = (
    "PART B - OBJECTIVES OF THE MISSION. "
    "B.1 The objectives of the Mission are: (i) to provide every eligible rural household with a pucca house having basic amenities within the Mission period; (ii) to ensure that every house constructed under the Mission incorporates disaster-resilient features appropriate to the hazard profile of the area; (iii) to build the capacity of rural masons through structured training and certification, so that skilled labour is available locally; (iv) to promote the use of locally available, cost-effective and environment-friendly building materials; (v) to converge the Mission with other programmes for the provision of toilets, drinking water, electricity, clean cooking fuel and livelihood support; and (vi) to ensure transparency and accountability through the use of information technology, direct benefit transfer and social audit. "
    "B.2 The Mission shall give special attention to the quality of construction, the timely completion of houses, and the participation of women in decisions relating to the design and construction of the house. "
)

XT19_C = (
    "PART C - DEFINITIONS. In these guidelines, unless the context otherwise requires: "
    "C.1 'Household' means a family comprising husband, wife, their unmarried children and dependent parents, living together and sharing a common kitchen. "
    "C.2 'Head of the household' means the member of the household recorded as such in the household survey list, or, where no such record exists, the eldest earning member of the household. "
    "C.3 'Kutcha house' means a house whose walls and roof are made of materials such as grass, thatch, bamboo, mud, unburnt brick, plastic or polythene, wood or loose stones. "
    "C.4 'Semi-permanent house' means a house in which either the walls or the roof, but not both, are made of permanent materials such as burnt brick, stone, cement concrete or galvanised iron sheets. "
    "C.5 'Pucca house' means a house in which both the walls and the roof are made of permanent materials. "
    "C.6 'Homestead plot' means land on which a dwelling house exists or may be constructed, and includes land allotted by the State Government for the purpose of house construction. "
    "C.7 'Natural calamity' means a cyclone, flood, earthquake, landslide, hailstorm, fire or any other event notified as such by the Revenue Department. "
    "C.8 'Gram Sabha' means the body of all persons registered in the electoral rolls of a village comprised within the area of a Gram Panchayat. "
    "C.9 'Geo-tagging' means the capture of a photograph of the house under construction together with the geographical coordinates and the date and time of capture, through the mobile application of the Mission. "
    "C.10 'Convergence' means the coordinated delivery of the benefits of two or more programmes of the Government to the same household. "
    "C.11 'Mission period' means the period from the date of notification of these guidelines up to the end of the financial year 2028-29, or such extended period as may be notified. "
    "C.12 'Trained mason' means a mason who has completed the Rural Mason Training Programme of the Mission and has been certified by the designated assessment agency. "
)

XT19_D = (
    "PART D - CORE CONDITIONS OF ELIGIBILITY. A household shall be eligible for assistance under the Mission only if it satisfies all of the following conditions, in addition to the conditions specified in Part J. "
    "D.1 The household must be ordinarily residing in a rural area of the State of Chhattisgarh. "
    "D.2 The household must not own a pucca house anywhere in India, either in the name of the head of the household or of any other member. "
    "D.3 The household must at present be living in a kutcha or semi-permanent house, or in a house that has been fully damaged by a natural calamity. "
    "D.4 The household must own a homestead plot of not less than 25 square metres on which the house can be constructed. Landless households are exempt from this requirement and shall be allotted land by the Revenue Department under the State land allotment policy. "
    "D.5 The house shall be sanctioned in the name of the woman member of the household, or jointly in the names of the husband and wife, except in the case of a widower, an unmarried person or a separated person. "
)

XT19_E = (
    "PART E - INSTITUTIONAL FRAMEWORK. "
    "E.1 A State Level Steering Committee shall be constituted under the chairpersonship of the Chief Secretary, with the Additional Chief Secretary or Principal Secretary of the Rural Development Department as Member Secretary, and the Secretaries of the Finance, Revenue, Panchayat, Tribal Welfare, Women and Child Development and Public Health Engineering Departments as members. The Committee shall meet at least once every quarter to review progress, resolve inter-departmental issues and approve the annual action plan of the Mission. "
    "E.2 A State Programme Management Unit shall be set up in the office of the Mission Director, staffed by professionals in the fields of civil engineering, information technology, finance, monitoring and evaluation, training and social development, engaged on contract through a transparent process. "
    "E.3 At the district level, the Collector shall be the chairperson of the District Level Monitoring Committee, and the Chief Executive Officer of the Zila Panchayat shall be the nodal officer for the Mission. The district unit shall consist of an assistant engineer, a data manager and an accounts assistant. "
    "E.4 At the block level, the Chief Executive Officer of the Janpad Panchayat shall be responsible for the implementation of the Mission, assisted by a block coordinator and technical assistants in the ratio of one technical assistant for every two hundred and fifty houses under construction. "
    "E.5 At the Gram Panchayat level, the Sarpanch and the Secretary shall facilitate the verification of households in the Gram Sabha, the mobilisation of households, the identification of masons and the convergence of other programmes. The Gram Panchayat shall maintain a register of houses sanctioned and completed and shall display the list of beneficiaries on its notice board. "
    "E.6 Technical support institutions, including engineering colleges and polytechnics, may be engaged by the Mission Director to provide design support, to conduct third-party quality checks and to train masons. "
    "E.7 Self-Help Groups and their federations may be involved in the mobilisation of households, the procurement of building materials on behalf of beneficiaries who request such assistance, and the operation of material banks and production centres for fly-ash bricks and pre-cast components. "
)

XT19_F = (
    "PART F - HOUSE DESIGN AND CONSTRUCTION TECHNOLOGY. "
    "F.1 Every house constructed under the Mission shall have a minimum plinth area of 25 square metres, including a dedicated area for hygienic cooking, and shall be built on a plinth raised above the highest flood level recorded in the area. "
    "F.2 The Mission shall provide a portfolio of house design typologies prepared for the different agro-climatic and hazard zones of the State. The beneficiary shall be free to choose any typology from the portfolio and to make modifications in consultation with the technical assistant, provided that the disaster-resilient features are retained. "
    "F.3 The disaster-resilient features shall include plinth bands, lintel bands and roof bands, vertical reinforcement at corners and junctions of walls, and adequate anchoring of the roof to the walls. "
    "F.4 The use of fly-ash bricks, compressed stabilised earth blocks, rat-trap bond masonry, filler slab roofing and other cost-effective technologies shall be encouraged, and demonstration houses using these technologies shall be constructed in every block. "
    "F.5 The technical assistant shall inspect each house at the stages of foundation, plinth, lintel and roof, and shall record his or her observations in the mobile application along with geo-tagged photographs. Deviations from the approved design that affect the structural safety of the house shall be rectified before the release of the next instalment. "
)

XT19_G = (
    "PART G - FUND FLOW AND RELEASE OF INSTALMENTS. "
    "G.1 The unit assistance under the Mission shall be one lakh thirty thousand rupees per house in plain areas and one lakh forty thousand rupees per house in hilly and difficult areas, released in three instalments. "
    "G.2 The first instalment of forty per cent shall be released on sanction of the house, the second instalment of forty per cent on completion of the house up to lintel level, and the third instalment of twenty per cent on completion of the house, including the roof, plastering, doors and windows. "
    "G.3 In addition, the household shall be entitled to ninety days of unskilled wage employment for the construction of its own house, and to assistance for the construction of a toilet, through convergence with the relevant programmes. "
    "G.4 All payments shall be made through the Public Financial Management System by direct benefit transfer into the bank account of the beneficiary. No payment shall be made in cash. "
    "G.5 Funds shall be maintained in a single nodal account at the State level, and the release of funds to beneficiaries shall be made through electronic fund transfer orders digitally signed by two authorised signatories. "
)

XT19_H = (
    "PART H - MONITORING, QUALITY ASSURANCE AND SOCIAL AUDIT. "
    "H.1 The progress of every house shall be monitored through the management information system of the Mission, which shall capture the stage-wise geo-tagged photographs, the dates of release of instalments, and the observations of the technical assistant. "
    "H.2 The Mission Director shall engage independent quality monitors to inspect a sample of not less than five per cent of houses in each district every year, and the reports of the quality monitors shall be placed on the website of the Mission. "
    "H.3 Social audit of the Mission shall be conducted in every Gram Panchayat at least once a year by the State Social Audit Unit, and the findings of the social audit shall be discussed in a special Gram Sabha. "
    "H.4 District Collectors shall review the progress of the Mission every month, and the State Level Steering Committee shall review it every quarter. Districts lagging behind the targets for two consecutive quarters shall be required to submit an action plan for improvement. "
    "H.5 A concurrent evaluation of the Mission shall be conducted by a reputed independent institution after the second year of implementation, and the findings shall be used to make mid-course corrections. "
)

XT19_I = (
    "PART I - GRIEVANCE REDRESSAL. "
    "I.1 Any person aggrieved by any matter relating to the implementation of the Mission may lodge a grievance with the Chief Executive Officer of the Janpad Panchayat, who shall dispose of it within fifteen days. An appeal against the decision of the Chief Executive Officer of the Janpad Panchayat shall lie with the Chief Executive Officer of the Zila Panchayat. "
    "I.2 Grievances may also be lodged through the toll-free helpline 1800-233-1100, which shall function from 9 am to 6 pm on all working days, and through the grievance module of the Mission website. "
    "I.3 The status of every grievance shall be communicated to the complainant by text message at each stage of its processing. "
)

XT19_J = (
    "PART J - ADDITIONAL CONDITIONS OF ELIGIBILITY. Notwithstanding anything contained in the preceding parts and annexures, a household shall be eligible only if it also satisfies each of the following conditions. "
    "J.1 No member of the household should be employed with the Government. "
    "J.2 The household must not own a motorised four-wheeler. "
    "J.3 No member of the household should be earning more than ₹10,000 per month. "
    "J.4 No member of the household, including the applicant, should be paying income tax."
)


def _xt19_situation():
    lines = ["PART C-2 - STATUS OF RURAL HOUSING IN THE STATE. The following district-wise figures, drawn from the State household survey, describe the housing situation that the Mission seeks to address. They are provided for information only."]
    for i, d in enumerate(CG_DISTRICTS, 1):
        hh = 95000 + (i * 7919) % 210000
        kutcha = 8 + (i * 13) % 25
        semi = 12 + (i * 11) % 20
        roof = 30 + (i * 17) % 45
        lines.append(f"C-2.{i} {d}: rural households surveyed {_fmt(hh)}; share living in kutcha houses {kutcha}.{i % 10} per cent; share living in semi-permanent houses {semi}.{(i * 3) % 10} per cent; share of houses with thatch or plastic roofs {roof} per cent; houses reported damaged by floods or storms in the last five years {_fmt(hh * (2 + i % 5) // 100)}.")
    lines.append("C-2.34 The survey also found that the average time taken to complete a house under earlier programmes was nineteen months, against the prescribed twelve months, and that delays were most frequently attributed to the late release of the second instalment and to the shortage of trained masons during the agricultural season.")
    return " ".join(lines) + " "


def _xt19_annexures():
    lines = ["ANNEXURE I - INDICATIVE DISTRICT-WISE PHYSICAL TARGETS FOR THE FIRST YEAR. The targets below are indicative, are meant only for planning purposes, and do not restrict the eligibility of any household in any district."]
    for i, d in enumerate(CG_DISTRICTS, 1):
        blocks = 3 + (i * 7) % 6
        target = 900 + (i * 137) % 1400
        sc = target * (8 + i % 9) // 100
        st = target * (15 + (i * 5) % 50) // 100
        lines.append(f"I.{i} District: {d} | Blocks covered: {blocks} | Indicative target (houses): {_fmt(target)} | Of which for SC households: {_fmt(sc)} | For ST households: {_fmt(st)} | Nodal officer: Chief Executive Officer, Zila Panchayat, {d}.")
    gos = ["constitution of the State Level Steering Committee", "creation of the State Programme Management Unit",
           "approval of house design typologies", "norms for the training and certification of rural masons",
           "procedure for geo-tagging of houses", "pattern of release of instalments", "operation of the single nodal account",
           "convergence with the rural employment guarantee programme", "convergence with the rural sanitation programme",
           "constitution of district quality monitoring teams", "procedure for social audit", "engagement of technical support institutions",
           "rates for cost-effective building materials", "operation of material banks by Self-Help Group federations",
           "grievance redressal mechanism", "procedure for the allotment of homestead land to landless households",
           "delegation of financial powers to district officers", "concurrent evaluation of the Mission"]
    lines.append("ANNEXURE II - GOVERNMENT ORDERS REFERRED TO IN THESE GUIDELINES.")
    for i, topic in enumerate(gos, 1):
        lines.append(f"II.{i} Order No. RD/GA/{2024 + i % 2}/{100 + i * 3} dated {1 + (i * 3) % 28} {['January', 'March', 'May', 'July', 'September', 'November'][i % 6]} {2024 + i % 2} regarding {topic}.")
    rates = [("Fly-ash bricks (per thousand)", 5200), ("Cement (per bag of 50 kg)", 380), ("Reinforcement steel (per quintal)", 6400),
             ("Coarse sand (per cubic metre)", 1450), ("Stone aggregate 20 mm (per cubic metre)", 1650), ("Galvanised iron sheet (per square metre)", 520),
             ("Country wood door frame (each)", 3100), ("Steel window with grill (each)", 2600), ("Mason (per day)", 650),
             ("Unskilled worker (per day)", 261), ("Plastering 12 mm (per square metre)", 210), ("Filler slab roofing (per square metre)", 1350)]
    lines.append("ANNEXURE III - INDICATIVE SCHEDULE OF RATES FOR MAJOR ITEMS (FOR ESTIMATION ONLY).")
    for i, (item, rate) in enumerate(rates, 1):
        lines.append(f"III.{i} {item}: Rs {_fmt(rate)}, inclusive of transportation up to 10 kilometres from the nearest source.")
    return " ".join(lines) + " "


def xt19():
    eligibility = (XT19_A + XT19_B + XT19_C + _xt19_situation() + XT19_D + XT19_E + XT19_F + XT19_G + XT19_H + XT19_I
                   + _xt19_annexures() + XT19_J)
    s = _s("XT19", "Grih Aadhar Rural Housing Reconstruction Mission", "Housing", "family",
           ["long_text", "condition_in_benefits", "condition_in_application_process", "nested_logic", "conditional_exception",
            "unit_conversion", "negation_numeric", "subject_not_applicant", "geographic", "geo_single_state", "decoys"],
           ta='[{"value": "family", "label": "Family"}]',
           description="A State mission of the Rural Development Department, Government of Chhattisgarh, to provide disaster-resilient pucca houses to rural households living in kutcha or dilapidated houses.",
           eligibility=eligibility,
           exclusions="",
           benefits="Unit assistance of ₹1,30,000 (₹1,40,000 in hilly and difficult areas) released in three instalments, ninety days of unskilled wage employment through convergence, and assistance for a toilet. Assistance under the Mission is admissible only to households that have not received housing assistance under any Government scheme on or after 1st April 2016. Preference will be given to households with a person with disability, widows and households headed by women.",
           documents_required="Aadhaar of the head of the household, bank passbook, land record or allotment order for the homestead plot, self-declaration of income, ration card.",
           application_process="Step 1: The Gram Panchayat displays the draft list of households in the Gram Sabha. Only households whose names appear in the SECC 2011 housing deprivation list or in the Awaas+ survey list, as verified by the Gram Sabha, will be considered. Step 2: The verified list is uploaded on the Mission portal by the Janpad Panchayat. Step 3: Sanction orders are generated online and the first instalment is released to the bank account of the beneficiary. For assistance call 1800-233-1100.")
    H = "H"
    s["ground_truth"] = [
        cond(1, "eligibility", "ordinarily residing in a rural area of the State of Chhattisgarh", H, "state", "eq", "chhattisgarh",
             subject="household", intent="Household resides in Chhattisgarh", tv={"pass": "chhattisgarh", "fail": "odisha"},
             secondary=["A"], notes="Buried in the MIDDLE of a ~30k-character eligibility text (Part D)."),
        cond(2, "eligibility", "ordinarily residing in a rural area of the State of Chhattisgarh", H, "residence_area", "eq", "rural",
             subject="household", intent="Household lives in a rural area", tv={"pass": "rural", "fail": "urban"}, secondary=["A"],
             alt=[{"expected_attribute": "is_rural", "expected_operator": "is_true", "expected_value": True}]),
        cond(3, "eligibility", "The household must not own a pucca house anywhere in India", H, "has_pucca_house", "is_false", False,
             rel="NOT", subject="household", intent="Household does not own a pucca house anywhere in India",
             qualifiers=["anywhere in India", "in the name of any household member"], secondary=["E"]),
        cond(4, "eligibility", "must at present be living in a kutcha or semi-permanent house", H, "house_type", "in",
             ["kutcha", "semi_permanent"], rel="OR", subject="household", intent="Currently lives in a kutcha or semi-permanent house",
             tv={"pass": "kutcha", "fail": "pucca"}, secondary=["D"]),
        cond(5, "eligibility", "in a house that has been fully damaged by a natural calamity", H, None, "is_true", True, rel="OR",
             subject="household", intent="Current house fully damaged by a natural calamity",
             meaning="the household's current house has been fully damaged by a natural calamity", secondary=["D"],
             alt=[{"expected_attribute": "is_disaster_affected", "expected_operator": "is_true", "expected_value": True,
                   "note": "partial: loses 'house fully damaged'"}]),
        cond(6, "eligibility", "must own a homestead plot of not less than 25 square metres", H, None, "gte", 25, rel="OR",
             subject="household", intent="Owns a homestead plot of >= 25 sq m",
             meaning="area (square metres) of homestead land owned by the household", tv={"pass": 40, "fail": 20}, secondary=["G"]),
        cond(7, "eligibility", "Landless households are exempt from this requirement", H, "is_landless", "is_true", True, rel="EXCEPTION",
             subject="household", intent="(Exception) household is landless", secondary=["D"]),
        cond(8, "eligibility", "No member of the household should be employed with the Government", H, "govt_employee_in_family", "is_false",
             False, rel="NOT", subject="household", intent="No household member is a Government employee", secondary=["E"],
             notes="Buried at the very END of the eligibility text (Part J), after ~29k characters of non-condition text."),
        cond(9, "eligibility", "The household must not own a motorised four-wheeler", H, None, "is_false", False, rel="NOT",
             subject="household", intent="Household does not own a motorised four-wheeler",
             meaning="the household owns a motorised four-wheeler", secondary=["E"]),
        cond(10, "eligibility", "No member of the household should be earning more than ₹10,000 per month", H, None, "lte", 120000,
             rel="NOT", subject="household", intent="Highest-earning member earns <= 10,000/month (120000/year)",
             meaning="annual income (Rs per year) of the highest-earning member of the household", tv={"pass": 100000, "fail": 150000},
             secondary=["G", "E"],
             notes="NOT annual_family_income: a household of three members each earning Rs 9,000/month passes."),
        cond(11, "eligibility", "No member of the household, including the applicant, should be paying income tax", H,
             "is_income_tax_payer", "is_false", False, rel="NOT", intent="Applicant does not pay income tax", secondary=["E"]),
        cond(12, "eligibility", "No member of the household, including the applicant, should be paying income tax", H,
             "family_member_income_tax_payer", "is_false", False, rel="NOT", subject="household",
             intent="No other household member pays income tax", secondary=["E"]),
        cond(13, "benefits", "admissible only to households that have not received housing assistance under any Government scheme on or after 1st April 2016",
             H, None, "is_false", False, rel="NOT", polarity="negative", subject="household",
             intent="No Government housing assistance received on or after 1 April 2016",
             meaning="the household has received housing assistance under any Government scheme on or after 1 April 2016",
             qualifiers=["cut-off: on or after 1st April 2016"], secondary=["E"],
             notes="Genuine condition that appears ONLY in the benefits section."),
        cond(14, "application_process", "Only households whose names appear in the SECC 2011 housing deprivation list or in the Awaas+ survey list",
             H, None, "is_true", True, subject="household", intent="Household is in the SECC 2011 deprivation list or Awaas+ list",
             meaning="the household's name appears in the SECC 2011 housing deprivation list or the Awaas+ survey list",
             qualifiers=["as verified by the Gram Sabha"], secondary=["B"],
             notes="Genuine condition that appears ONLY in the application_process section."),
    ]
    s["logic"] = ALL(1, 2, 3, ANY(4, 5), ANY(6, 7), 8, 9, 10, 11, 12, 13, 14)
    s["decoys"] = [
        {"section": "eligibility", "text": "The house shall be sanctioned in the name of the woman member of the household",
         "why": "sanction/ownership rule, not an eligibility condition (no gender requirement on the applicant)"},
        {"section": "eligibility", "text": "minimum plinth area of 25 square metres", "why": "house design norm (not the 25 sq m homestead plot condition)"},
        {"section": "eligibility", "text": "do not restrict the eligibility of any household in any district", "why": "district targets are indicative"},
        {"section": "eligibility", "text": "ninety days of unskilled wage employment", "why": "benefit via convergence"},
        {"section": "eligibility", "text": "1800-233-1100", "why": "contact detail"},
        {"section": "benefits", "text": "Preference will be given to households with a person with disability, widows and households headed by women", "why": "preference"},
    ]
    return s


# --------------------------------------------------------------------------- XT20 text
XT20_1 = (
    "PART 1 - PREAMBLE. "
    "1.1 Education beyond the matriculation stage is the gateway to professional, technical and higher education, and to the opportunities for stable employment and social mobility that such education opens up. Studies of enrolment in the State have shown that the transition rate from secondary to higher secondary education, and from higher secondary to undergraduate education, remains significantly lower among students from economically weaker families, and that the cost of education, including fees, books, transport and hostel charges, is the single most important reason cited by students who discontinue their studies. "
    "1.2 The Government of Telangana has accordingly decided to consolidate its existing post-matric scholarship programmes for students from poor families into a single, portal-based scheme, to be known as the Gyanodaya Telangana Post-Matric Scholarship Scheme (hereinafter referred to as the Scheme), with uniform rates, a common application process, and a fully online system of verification and direct benefit transfer. "
    "1.3 The Scheme seeks to ensure that no meritorious student from a poor family is compelled to discontinue his or her education for want of financial support, and that scholarships are paid in time, without the student having to visit any office, through an application process that is simple, transparent and accountable. "
    "1.4 These guidelines supersede all earlier orders on the subject to the extent that they are inconsistent with these guidelines. Scholarships already sanctioned under the earlier programmes shall continue to be paid for the remaining duration of the course at the rates applicable under those programmes, or at the rates under the Scheme, whichever is higher. "
)

XT20_2 = (
    "PART 2 - OBJECTIVES. "
    "2.1 The objectives of the Scheme are: (i) to provide financial assistance to students from poor families studying at the post-matriculation stage, so as to enable them to complete their education; (ii) to improve the transition rates of such students from one stage of education to the next; (iii) to reduce the incidence of discontinuation of studies on account of financial constraints; (iv) to ensure timely payment of scholarships through a fully online system; and (v) to generate reliable data on the education of students from poor families for the purpose of planning and policy. "
)

XT20_3 = (
    "PART 3 - DEFINITIONS. In these guidelines, unless the context otherwise requires: "
    "3.1 'Post-matric course' means any course of study for which the minimum qualification for admission is a pass in the Secondary School Certificate examination or an equivalent examination, and includes intermediate, vocational, diploma, polytechnic, undergraduate, postgraduate, professional and doctoral courses. "
    "3.2 'Recognised institution' means an institution recognised by the competent statutory body and affiliated to a university or board established by law. "
    "3.3 'Government institution' means an institution owned and managed by the Central Government, the State Government or a local body. "
    "3.4 'Government-aided institution' means a privately managed institution that receives grant-in-aid from the State Government towards the salaries of its teaching staff. "
    "3.5 'Family income' means the total annual income of the parents or guardian of the student from all sources, as certified by the competent revenue authority. "
    "3.6 'Academic year' means the period of twelve months commencing on the first day of June of a calendar year, or such other period as may be fixed by the affiliating university or board. "
    "3.7 'Last qualifying examination' means the examination passed by the student which made him or her eligible for admission to the course in which he or she is currently studying, or, in the case of a student in the second or a subsequent year of a course, the annual or semester examination of the preceding year. "
    "3.8 'Detained student' means a student who has not been promoted to the next year or class of the course and is required to repeat the same year or class. "
    "3.9 'Sanctioning authority' means the District Welfare Officer of the district in which the institution is located. "
)

XT20_4 = (
    "PART 4 - COVERAGE OF COURSES AND GROUPING FOR THE PURPOSE OF RATES. "
    "4.1 For the purpose of determining the rate of maintenance allowance, courses shall be classified into four groups. "
    "4.2 Group I shall comprise degree and postgraduate courses in medicine, dentistry, engineering, technology, architecture, pharmacy, veterinary science, agriculture, management and law, and doctoral courses in all disciplines. "
    "4.3 Group II shall comprise degree and postgraduate courses in nursing, physiotherapy, hotel management, fine arts, journalism, library science and other professional and technical courses not included in Group I, and diploma courses in engineering and technology. "
    "4.4 Group III shall comprise all other undergraduate and postgraduate courses in arts, science and commerce, and diploma courses not included in Group II. "
    "4.5 Group IV shall comprise the intermediate (Class 11 and Class 12) courses, vocational courses and industrial training courses. "
    "4.6 Where there is a doubt as to the group to which a course belongs, the matter shall be referred to the Commissioner, whose decision shall be final. "
)

XT20_5 = (
    "PART 5 - CORE CONDITIONS OF ELIGIBILITY. A student shall be eligible for a scholarship under the Scheme only if he or she satisfies all of the following conditions, in addition to the conditions specified in Part 10. "
    "5.1 The student must be a domicile of the State of Telangana. "
    "5.2 The student must be currently pursuing a full-time post-matric course in a Government or Government-aided institution. Students of private unaided institutions are covered under a separate fee reimbursement scheme and are not eligible under this Scheme. "
    "5.3 The student must have secured not less than 60% marks in the last qualifying examination. For students belonging to Scheduled Castes and Scheduled Tribes, the minimum shall be 55%. "
    "5.4 A student who changes the course of study midway shall be considered afresh for the new course from the year of admission to that course. "
)

XT20_6 = (
    "PART 6 - RATES OF SCHOLARSHIP. "
    "6.1 The scholarship shall consist of the reimbursement of compulsory non-refundable fees charged by the institution, and a maintenance allowance for the duration of the academic year. "
    "6.2 The maintenance allowance for hostellers shall be one thousand two hundred rupees per month for Group I, eight hundred and twenty rupees per month for Group II, five hundred and seventy rupees per month for Group III and three hundred and eighty rupees per month for Group IV. "
    "6.3 The maintenance allowance for day scholars shall be five hundred and fifty rupees per month for Group I, five hundred and thirty rupees per month for Group II, three hundred rupees per month for Group III and two hundred and thirty rupees per month for Group IV. "
    "6.4 An additional allowance of two hundred and forty rupees per month shall be paid to students with disabilities, and a reader allowance of one hundred and sixty rupees per month shall be paid to students with visual impairment. "
    "6.5 The fees shall be reimbursed at the rates fixed by the Admission and Fee Regulatory Committee or the competent authority, whichever is applicable, and shall be credited directly to the account of the institution. "
)

XT20_7 = (
    "PART 7 - DURATION AND MODE OF PAYMENT. "
    "7.1 The scholarship shall be sanctioned for the entire duration of the course, as prescribed by the affiliating university or board, and shall be disbursed year by year. "
    "7.2 The maintenance allowance shall be credited directly into the bank account of the student in two instalments in each academic year, the first in the month of October and the second in the month of February. "
    "7.3 No arrears shall be paid for any period prior to the date of submission of the application, except where the delay is attributable to the institution or the sanctioning authority. "
)

XT20_8 = (
    "PART 8 - RESPONSIBILITIES OF INSTITUTIONS. "
    "8.1 Every institution shall designate a nodal officer for the Scheme, who shall be responsible for the verification of the applications of students, the uploading of attendance and examination results on the portal, and the communication of information about the Scheme to students. "
    "8.2 The institution shall verify the original certificates of the student, including the certificates of admission, caste, income and domicile, and shall forward the application online within the time limit fixed by the Commissioner. "
    "8.3 The institution shall not collect any fee from a student whose scholarship application is pending verification, and shall refund any fee collected from a student whose fee is subsequently reimbursed under the Scheme. "
    "8.4 The institution shall display the list of students sanctioned scholarships, along with the amounts sanctioned, on its notice board and website. "
    "8.5 An institution found to have furnished false information or to have claimed scholarships for students not actually studying in the institution shall be liable to be blacklisted, in addition to any other action under law. "
)

XT20_9 = (
    "PART 9 - MONITORING AND AUDIT. "
    "9.1 The Commissioner shall review the implementation of the Scheme every quarter, with particular reference to the timeliness of verification and payment and the disposal of grievances. "
    "9.2 The District Welfare Officer shall inspect at least ten institutions in the district every quarter to verify the genuineness of the students and the attendance records. "
    "9.3 The accounts of the Scheme shall be audited annually by the Accountant General and by a firm of chartered accountants empanelled by the Commissioner. "
    "9.4 A grievance cell shall function in the office of the Commissioner, and grievances may be lodged on the portal or through the helpline 040-2339-0000, which shall function on all working days from 10 am to 5 pm. "
)

XT20_10 = (
    "PART 10 - ADDITIONAL CONDITIONS OF ELIGIBILITY. Notwithstanding anything contained in the preceding parts and annexures, a student shall be eligible only if he or she also satisfies each of the following conditions. "
    "10.1 The annual income of the parents or guardian from all sources must not exceed ₹2,50,000 in the case of Scheduled Caste and Scheduled Tribe students, and ₹1,50,000 in the case of all other students. "
    "10.2 Students in full-time or part-time paid employment are not eligible. "
    "10.3 Not more than two children of the same parents shall be eligible for the scholarship."
)


def _xt20_status():
    lines = ["PART 4A - STATUS OF POST-MATRIC EDUCATION IN THE STATE. The following district-wise figures from the State education survey are provided for information and planning only."]
    for i, d in enumerate(TG_DISTRICTS, 1):
        enrol = 18000 + (i * 6113) % 90000
        trans = 55 + (i * 7) % 30
        disc = 6 + (i * 5) % 14
        lines.append(f"4A.{i} {d}: students enrolled in post-matric courses {_fmt(enrol)}; transition rate from Class 10 to Class 11 {trans} per cent; students who discontinued studies during the last academic year {disc}.{i % 10} per cent; colleges and junior colleges mapped on the portal {30 + (i * 11) % 120}.")
    lines.append("4A.34 The survey further found that students who travelled more than ten kilometres to their institution were nearly twice as likely to discontinue their studies, and that the timely payment of maintenance allowance was strongly associated with continued attendance.")
    return " ".join(lines) + " "


def _xt20_extra():
    steps = [("June", "opening of the portal for fresh and renewal applications"), ("July", "registration of students and submission of applications"),
             ("August", "verification of applications by institutions"), ("September", "verification of caste, income and domicile data through the integrated database"),
             ("October", "release of the first instalment of maintenance allowance"), ("November", "uploading of attendance by institutions"),
             ("December", "disposal of pending grievances"), ("January", "inspection of institutions by District Welfare Officers"),
             ("February", "release of the second instalment of maintenance allowance"), ("March", "reimbursement of fees to institutions"),
             ("April", "uploading of examination results"), ("May", "closure of accounts and preparation of the annual report")]
    lines = ["ANNEXURE C - ANNUAL CALENDAR OF ACTIVITIES."]
    for i, (m, act) in enumerate(steps, 1):
        lines.append(f"C.{i} {m}: {act}, as per the detailed schedule notified by the Commissioner on the portal.")
    fields = ["Name of the institution", "Institution code", "Affiliating university or board", "Name of the student", "Student identification number",
              "Course and year of study", "Date of admission", "Mode of study", "Hostel or day scholar", "Attendance during the previous term",
              "Result of the last examination", "Fee structure approved by the competent authority", "Details of fee already collected",
              "Bank account details verified", "Remarks of the nodal officer", "Signature and seal of the Principal"]
    lines.append("ANNEXURE D - FORMAT OF THE INSTITUTIONAL VERIFICATION REPORT. The report shall contain the following fields.")
    for i, f in enumerate(fields, 1):
        lines.append(f"D.{i} {f}.")
    boards = ["Board of Intermediate Education", "State Board of Technical Education and Training", "Osmania University", "Kakatiya University",
              "Telangana University", "Mahatma Gandhi University", "Palamuru University", "Satavahana University", "Jawaharlal Nehru Technological University Hyderabad",
              "Kaloji Narayana Rao University of Health Sciences", "Professor Jayashankar Telangana State Agricultural University", "Dr. B.R. Ambedkar Open University"]
    lines.append("ANNEXURE E - UNIVERSITIES AND BOARDS WHOSE AFFILIATED INSTITUTIONS ARE MAPPED ON THE PORTAL.")
    for i, b in enumerate(boards, 1):
        lines.append(f"E.{i} {b}.")
    return " ".join(lines) + " "


def _xt20_annexures():
    lines = ["ANNEXURE A - DISTRICT NODAL OFFICERS FOR THE SCHEME. The officers listed below are the sanctioning authorities for institutions located in their districts; students may contact them for information about the status of their applications."]
    for i, d in enumerate(TG_DISTRICTS, 1):
        inst = 40 + (i * 17) % 160
        lines.append(f"A.{i} District: {d} | Sanctioning authority: District Welfare Officer, {d} | Number of institutions mapped on the portal: {inst} | Office hours: 10.30 am to 5 pm on working days.")
    courses = [("INT-MPC", "Intermediate (Mathematics, Physics, Chemistry)", "IV"), ("INT-BPC", "Intermediate (Biology, Physics, Chemistry)", "IV"),
               ("INT-CEC", "Intermediate (Civics, Economics, Commerce)", "IV"), ("ITI-ELE", "Industrial training - Electrician", "IV"),
               ("DIP-CIV", "Diploma in Civil Engineering", "II"), ("DIP-MEC", "Diploma in Mechanical Engineering", "II"),
               ("BA-GEN", "Bachelor of Arts", "III"), ("BSC-GEN", "Bachelor of Science", "III"), ("BCOM-GEN", "Bachelor of Commerce", "III"),
               ("BSC-NUR", "Bachelor of Science (Nursing)", "II"), ("BTECH", "Bachelor of Technology", "I"), ("MBBS", "Bachelor of Medicine and Bachelor of Surgery", "I"),
               ("BPHARM", "Bachelor of Pharmacy", "I"), ("LLB", "Bachelor of Laws", "I"), ("MA-GEN", "Master of Arts", "III"),
               ("MSC-GEN", "Master of Science", "III"), ("MCOM", "Master of Commerce", "III"), ("MBA", "Master of Business Administration", "I"),
               ("MTECH", "Master of Technology", "I"), ("PHD", "Doctor of Philosophy (all disciplines)", "I")]
    lines.append("ANNEXURE B - ILLUSTRATIVE LIST OF COURSE CODES AND RATE GROUPS.")
    for i, (code, name, grp) in enumerate(courses, 1):
        lines.append(f"B.{i} Course code {code}: {name} - Rate Group {grp}.")
    return " ".join(lines) + " "


def xt20():
    eligibility = (XT20_1 + XT20_2 + XT20_3 + XT20_4 + _xt20_status() + XT20_5 + XT20_6 + XT20_7 + XT20_8 + XT20_9
                   + _xt20_annexures() + _xt20_extra() + XT20_10)
    s = _s("XT20", "Gyanodaya Telangana Post-Matric Scholarship Scheme", "Education", "individual",
           ["long_text", "condition_in_benefits", "condition_in_application_process", "conditional_exception",
            "document_qualifiers", "subject_not_applicant", "lookalike_facts", "subjective_procedural", "geographic",
            "geo_single_state", "decoys"],
           description="A consolidated post-matric scholarship of the Government of Telangana for students from poor families studying in Government and Government-aided institutions.",
           eligibility=eligibility,
           exclusions="",
           benefits="Reimbursement of compulsory non-refundable fees and a monthly maintenance allowance of ₹230 to ₹1,200 depending on the course group and hostel status. The scholarship shall be sanctioned only to students who are not repeating the same class or year of study; detained students are not eligible for the year in which they are detained. Preference in the order of sanction will be given to students who are orphans.",
           documents_required="Domicile certificate, income certificate of the parents, caste certificate (if applicable), marks memo of the last qualifying examination, admission letter, bank passbook.",
           application_process="Step 1: Register on the scholarship portal using the Aadhaar number of the student. The student must have a savings bank account in his or her own name, seeded with Aadhaar; joint accounts with parents are not accepted. Step 2: Fill in the application and upload the documents. Step 3: The application must be verified and forwarded online by the Principal of the institution. Step 4: The District Welfare Officer sanctions the scholarship. For help, call 040-2339-0000.")
    H = "H"
    s["ground_truth"] = [
        cond(1, "eligibility", "The student must be a domicile of the State of Telangana", H, "state", "eq", "telangana",
             intent="Domicile of Telangana", qualifiers=["domicile"], tv={"pass": "telangana", "fail": "andhra_pradesh"},
             secondary=["A"], notes="Buried in the MIDDLE of a ~27k-character eligibility text (Part 5)."),
        cond(2, "eligibility", "must be currently pursuing a full-time post-matric course", H, "education_status", "eq", "pursuing",
             intent="Currently pursuing a full-time post-matric course", qualifiers=["full-time", "post-matric course"],
             tv={"pass": "pursuing", "fail": "dropped_out"}, secondary=["A"]),
        cond(3, "eligibility", "in a Government or Government-aided institution", H, "institution_type", "in", ["government", "private_aided"],
             intent="Institution is Government or Government-aided (private unaided excluded)",
             tv={"pass": "private_aided", "fail": "private_unaided"}, secondary=["A"],
             notes="Look-alike: private UNAIDED institutions are explicitly excluded."),
        cond(4, "eligibility", "must have secured not less than 60% marks in the last qualifying examination", H, "exam_percentage", "gte",
             60, rel="CONDITIONAL", intent="(Non-SC/ST) last qualifying exam >= 60%", applies_when=aw("social_category", "in", NON_SCST),
             tv={"pass": 65, "fail": 58}, secondary=["D", "G"]),
        cond(5, "eligibility", "For students belonging to Scheduled Castes and Scheduled Tribes, the minimum shall be 55%", H,
             "exam_percentage", "gte", 55, rel="CONDITIONAL", intent="(SC/ST) last qualifying exam >= 55%",
             applies_when=aw("social_category", "in", ["sc", "st"]), tv={"pass": 56, "fail": 52}, secondary=["D", "G"]),
        cond(6, "eligibility", "must not exceed ₹2,50,000 in the case of Scheduled Caste and Scheduled Tribe students", H,
             "annual_family_income", "lte", 250000, rel="CONDITIONAL", intent="(SC/ST) parental income <= 250000",
             applies_when=aw("social_category", "in", ["sc", "st"]), qualifiers=["income of parents or guardian from all sources"],
             tv={"pass": 240000, "fail": 260000}, secondary=["D"],
             notes="Buried at the very END of the eligibility text (Part 10)."),
        cond(7, "eligibility", "₹1,50,000 in the case of all other students", H, "annual_family_income", "lte", 150000, rel="CONDITIONAL",
             intent="(Non-SC/ST) parental income <= 150000", applies_when=aw("social_category", "in", NON_SCST),
             qualifiers=["income of parents or guardian from all sources"], tv={"pass": 140000, "fail": 160000}, secondary=["D"]),
        cond(8, "eligibility", "Students in full-time or part-time paid employment are not eligible", H, None, "is_false", False, rel="NOT",
             intent="Not in full-time or part-time paid employment",
             meaning="the student is in full-time or part-time paid employment", secondary=["E"],
             alt=[{"expected_attribute": "employment_status", "expected_operator": "in", "expected_value": ["student", "unemployed"],
                   "note": "acceptable encoding of the same fact"}]),
        cond(9, "eligibility", "Not more than two children of the same parents shall be eligible for the scholarship", H, None, "lt", 2,
             rel="NOT", subject="household", intent="Fewer than 2 siblings already receiving this scholarship",
             meaning="number of other children of the same parents already receiving this scholarship", tv={"pass": 1, "fail": 2},
             secondary=["G"]),
        cond(10, "benefits", "The scholarship shall be sanctioned only to students who are not repeating the same class or year of study",
             H, None, "is_false", False, rel="NOT", polarity="negative", intent="Not repeating the same class/year (not detained)",
             meaning="the student is repeating the same class or year of study (detained) in the current academic year",
             secondary=["E"], notes="Genuine condition that appears ONLY in the benefits section."),
        cond(11, "application_process", "The student must have a savings bank account in his or her own name, seeded with Aadhaar", H,
             None, "is_true", True, intent="Savings account in the student's own name, seeded with Aadhaar (no joint account)",
             meaning="the student has a savings bank account in his or her own name, seeded with Aadhaar",
             qualifiers=["in the student's own name", "seeded with Aadhaar", "joint accounts with parents not accepted"],
             secondary=["C"], notes="Condition found only in application_process."),
        cond(12, "application_process", "The application must be verified and forwarded online by the Principal of the institution", H,
             None, None, None, fallback=True, nature="procedural", intent="Application verified and forwarded by the Principal",
             secondary=["F"]),
    ]
    s["logic"] = ALL(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
    s["decoys"] = [
        {"section": "eligibility", "text": "A student who changes the course of study midway shall be considered afresh", "why": "procedural rule, not a restriction"},
        {"section": "eligibility", "text": "one thousand two hundred rupees per month for Group I", "why": "rate of scholarship"},
        {"section": "eligibility", "text": "040-2339-0000", "why": "contact detail"},
        {"section": "eligibility", "text": "students may contact them for information about the status of their applications", "why": "annexure; no condition"},
        {"section": "benefits", "text": "Preference in the order of sanction will be given to students who are orphans", "why": "preference"},
    ]
    return s


def build():
    return [xt19(), xt20()]
