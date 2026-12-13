"""Generate the 30-scheme ground-truth manifest BEFORE running AI extraction."""
import json
import os

def cond(cid, text, cat, *, section="eligibility", mandatory=True, polarity="positive",
         logic="AND", attr=None, dynamic=False, fallback=False, intent="", op=None, val=None):
    return {
        "condition_id": cid,
        "source_text": text,
        "section": section,
        "category": cat,
        "mandatory": mandatory,
        "polarity": polarity,
        "logical_relationship": logic,
        "expected_attribute": attr,
        "dynamic_attribute_required": dynamic,
        "fallback_appropriate": fallback,
        "expected_question_intent": intent,
        "expected_operator": op,
        "expected_value": val,
    }

SCHEMES = [
    # ── A. Basic deterministic conditions (ST01–ST04) ──
    {
        "scheme_code": "ST01",
        "name": "Karnataka Yuva Nidhi Stipend Scheme",
        "category": "Employment & Training",
        "description": "Monthly unemployment allowance for educated youth in Karnataka.",
        "eligibility": (
            "1. The applicant must be a permanent resident (domicile) of Karnataka.\n"
            "2. The applicant must be between 18 and 35 years of age.\n"
            "3. Annual family income must not exceed Rs. 3,00,000.\n"
            "4. The applicant must currently be unemployed."
        ),
        "exclusions": "",
        "documents_required": "Aadhaar Card, Domicile Certificate, Income Certificate",
        "benefits": "Rs. 3,000 per month for graduates.",
        "ground_truth": [
            cond("ST01-C01", "permanent resident (domicile) of Karnataka", "A", attr="state", intent="State of residence", op="eq", val="Karnataka"),
            cond("ST01-C02", "between 18 and 35 years of age", "A", attr="age", intent="Applicant age (18-35)", op="between", val=[18, 35]),
            cond("ST01-C03", "Annual family income must not exceed Rs. 3,00,000", "A", attr="annual_family_income", intent="Annual family income <= 300000", op="lte", val=300000),
            cond("ST01-C04", "must currently be unemployed", "A", attr="employment_status", intent="Current employment status is unemployed", op="eq", val="unemployed"),
        ],
    },
    {
        "scheme_code": "ST02",
        "name": "Mahila Udyog Shakti Grant",
        "category": "Women & Child Development",
        "description": "Capital grant for women micro-entrepreneurs from reserved categories.",
        "eligibility": (
            "1. The applicant must be a woman.\n"
            "2. The applicant must belong to SC, ST, or OBC category.\n"
            "3. Annual family income must be below Rs. 2,50,000.\n"
            "4. The applicant must be at least 21 years old."
        ),
        "exclusions": "",
        "documents_required": "Caste Certificate, Income Certificate, Bank Passbook",
        "benefits": "One-time grant of Rs. 50,000.",
        "ground_truth": [
            cond("ST02-C01", "must be a woman", "A", attr="gender", intent="Gender is female", op="eq", val="female"),
            cond("ST02-C02", "belong to SC, ST, or OBC category", "A", attr="social_category", intent="Social category in SC/ST/OBC", op="in", val=["sc", "st", "obc"]),
            cond("ST02-C03", "Annual family income must be below Rs. 2,50,000", "A", attr="annual_family_income", intent="Annual family income < 250000", op="lt", val=250000),
            cond("ST02-C04", "at least 21 years old", "A", attr="age", intent="Age >= 21", op="gte", val=21),
        ],
    },
    {
        "scheme_code": "ST03",
        "name": "Gramin Senior Citizen Pension Top-Up",
        "category": "Social Welfare",
        "description": "Additional monthly pension for rural senior citizens.",
        "eligibility": (
            "1. Applicant must be a citizen of India.\n"
            "2. Applicant must be 60 years of age or above.\n"
            "3. Applicant must reside in a rural area.\n"
            "4. Applicant must hold a BPL ration card."
        ),
        "exclusions": "",
        "documents_required": "Age proof, BPL Ration Card",
        "benefits": "Rs. 1,000/month additional pension.",
        "ground_truth": [
            cond("ST03-C01", "citizen of India", "A", attr="is_citizen", intent="Indian citizenship", op="is_true", val=True),
            cond("ST03-C02", "60 years of age or above", "A", attr="age", intent="Age >= 60", op="gte", val=60),
            cond("ST03-C03", "reside in a rural area", "A", attr="residence_type", intent="Rural residence", op="eq", val="rural"),
            cond("ST03-C04", "hold a BPL ration card", "A", attr="ration_card_type", intent="BPL ration card", op="eq", val="bpl"),
        ],
    },
    {
        "scheme_code": "ST04",
        "name": "Vidya Jyoti Postgraduate Scholarship",
        "category": "Education",
        "description": "Merit-cum-means scholarship for postgraduate students.",
        "eligibility": (
            "1. Applicant must be currently enrolled in a Postgraduate course.\n"
            "2. Applicant must be a resident of Maharashtra.\n"
            "3. Annual family income must not exceed Rs. 8,00,000.\n"
            "4. Applicant must be unmarried."
        ),
        "exclusions": "",
        "documents_required": "Bonafide certificate, Income certificate",
        "benefits": "Full tuition fee reimbursement.",
        "ground_truth": [
            cond("ST04-C01", "currently enrolled in a Postgraduate course", "A", attr="education_level", intent="Education level is postgraduate", op="eq", val="postgraduate"),
            cond("ST04-C02", "resident of Maharashtra", "A", attr="state", intent="State is Maharashtra", op="eq", val="Maharashtra"),
            cond("ST04-C03", "Annual family income must not exceed Rs. 8,00,000", "A", attr="annual_family_income", intent="Annual family income <= 800000", op="lte", val=800000),
            cond("ST04-C04", "must be unmarried", "A", attr="marital_status", intent="Marital status is single/unmarried", op="eq", val="single"),
        ],
    },

    # ── B. Previously unknown custom conditions (ST05–ST10) ──
    {
        "scheme_code": "ST05",
        "name": "Krishi Dakshata Tractor & Machinery Subsidy",
        "category": "Agriculture",
        "description": "Capital subsidy for experienced farmers trained in modern machinery.",
        "eligibility": (
            "1. Applicant must be a resident of Karnataka.\n"
            "2. Annual family income must be below Rs. 3,00,000.\n"
            "3. Applicant must have at least two years of prior agricultural experience.\n"
            "4. Applicant must hold a valid agricultural training certificate.\n"
            "5. Applicant must have hands-on experience operating agricultural machinery."
        ),
        "exclusions": "",
        "documents_required": "Training certificate, Experience declaration",
        "benefits": "50% subsidy on agricultural machinery.",
        "ground_truth": [
            cond("ST05-C01", "resident of Karnataka", "A", attr="state", intent="State is Karnataka", op="eq", val="Karnataka"),
            cond("ST05-C02", "Annual family income must be below Rs. 3,00,000", "A", attr="annual_family_income", intent="Income < 300000", op="lt", val=300000),
            cond("ST05-C03", "at least two years of prior agricultural experience", "B", dynamic=True, intent="Years of agricultural experience >= 2", op="gte", val=2),
            cond("ST05-C04", "valid agricultural training certificate", "B", dynamic=True, intent="Holds valid agricultural training certificate", op="is_true", val=True),
            cond("ST05-C05", "hands-on experience operating agricultural machinery", "B", dynamic=True, intent="Has experience operating agricultural machinery", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST06",
        "name": "Kaushalya Artisan Apprenticeship Support",
        "category": "Skill Development",
        "description": "Toolkits and working capital for certified apprentices.",
        "eligibility": (
            "1. Applicant must have completed a certified skill development programme.\n"
            "2. Applicant must have completed a recognised apprenticeship of at least 6 months.\n"
            "3. Applicant must be between 18 and 40 years of age."
        ),
        "exclusions": "",
        "documents_required": "Skill certificate, Apprenticeship completion certificate",
        "benefits": "Rs. 25,000 toolkit grant.",
        "ground_truth": [
            cond("ST06-C01", "completed a certified skill development programme", "B", dynamic=True, intent="Completed certified skill development programme", op="is_true", val=True),
            cond("ST06-C02", "completed a recognised apprenticeship of at least 6 months", "B", dynamic=True, intent="Completed recognised apprenticeship >= 6 months", op="is_true", val=True),
            cond("ST06-C03", "between 18 and 40 years of age", "A", attr="age", intent="Age between 18 and 40", op="between", val=[18, 40]),
        ],
    },
    {
        "scheme_code": "ST07",
        "name": "Sahakari Dairy Cooperative Modernization Grant",
        "category": "Animal Husbandry",
        "description": "Support for dairy cooperative members to upgrade chilling units.",
        "eligibility": (
            "1. Applicant must be registered as a member with a recognised cooperative society.\n"
            "2. Applicant must own at least 3 milch cattle.\n"
            "3. Applicant must have supplied milk to the cooperative for at least 12 consecutive months."
        ),
        "exclusions": "",
        "documents_required": "Cooperative membership card, Veterinary certificate",
        "benefits": "Up to Rs. 1,50,000 equipment subsidy.",
        "ground_truth": [
            cond("ST07-C01", "registered as a member with a recognised cooperative society", "B", dynamic=True, intent="Registered member of recognised cooperative society", op="is_true", val=True),
            cond("ST07-C02", "own at least 3 milch cattle", "B", dynamic=True, intent="Number of milch cattle owned >= 3", op="gte", val=3),
            cond("ST07-C03", "supplied milk to the cooperative for at least 12 consecutive months", "B", dynamic=True, intent="Supplied milk to cooperative >= 12 months", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST08",
        "name": "Navodyam Startup Seed Assistance",
        "category": "Entrepreneurship",
        "description": "Seed funding for graduates of government entrepreneurship programmes.",
        "eligibility": (
            "1. Applicant must have participated in a government-sponsored entrepreneurship programme.\n"
            "2. Applicant must possess a valid professional licence or trade registration.\n"
            "3. The enterprise must be registered within the last 24 months."
        ),
        "exclusions": "",
        "documents_required": "Programme certificate, Professional licence, Udyam registration",
        "benefits": "Interest-free seed loan up to Rs. 5,00,000.",
        "ground_truth": [
            cond("ST08-C01", "participated in a government-sponsored entrepreneurship programme", "B", dynamic=True, intent="Participated in government-sponsored entrepreneurship programme", op="is_true", val=True),
            cond("ST08-C02", "possess a valid professional licence or trade registration", "B", dynamic=True, intent="Possesses valid professional licence or trade registration", op="is_true", val=True),
            cond("ST08-C03", "enterprise must be registered within the last 24 months", "B", dynamic=True, intent="Enterprise registered within last 24 months", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST09",
        "name": "Matsya Boat Engine Safety Retrofit",
        "category": "Fisheries",
        "description": "Financial aid for licensed traditional marine fishers.",
        "eligibility": (
            "1. Applicant must hold a valid marine fishing licence issued by the Fisheries Department.\n"
            "2. Applicant must have at least 3 years of active sea-fishing experience.\n"
            "3. Applicant's boat length must not exceed 12 metres."
        ),
        "exclusions": "",
        "documents_required": "Fishing licence, Boat registration",
        "benefits": "Rs. 75,000 safety and engine retrofit subsidy.",
        "ground_truth": [
            cond("ST09-C01", "hold a valid marine fishing licence", "B", dynamic=True, intent="Holds valid marine fishing licence", op="is_true", val=True),
            cond("ST09-C02", "at least 3 years of active sea-fishing experience", "B", dynamic=True, intent="Years of active sea-fishing experience >= 3", op="gte", val=3),
            cond("ST09-C03", "boat length must not exceed 12 metres", "B", dynamic=True, intent="Boat length in metres <= 12", op="lte", val=12),
        ],
    },
    {
        "scheme_code": "ST10",
        "name": "Solar Pump Irrigation Incentive",
        "category": "Renewable Energy",
        "description": "Subsidy for farmers adopting off-grid solar water pumps.",
        "eligibility": (
            "1. Applicant must have a functional borewell or open well on their farm.\n"
            "2. Applicant must not already have a grid-connected agricultural electricity connection.\n"
            "3. Applicant must use micro-irrigation (drip or sprinkler) on the irrigated plot."
        ),
        "exclusions": "",
        "documents_required": "Well certificate, Micro-irrigation invoice",
        "benefits": "60% subsidy on 5 HP solar pump.",
        "ground_truth": [
            cond("ST10-C01", "functional borewell or open well on their farm", "B", dynamic=True, intent="Has functional borewell or open well", op="is_true", val=True),
            cond("ST10-C02", "must not already have a grid-connected agricultural electricity connection", "E", polarity="negative", dynamic=True, intent="Does not have grid-connected agricultural electricity", op="is_false", val=False),
            cond("ST10-C03", "must use micro-irrigation (drip or sprinkler)", "B", dynamic=True, intent="Uses drip or sprinkler micro-irrigation", op="is_true", val=True),
        ],
    },

    # ── C. Document-specific conditions (ST11–ST14) ──
    {
        "scheme_code": "ST11",
        "name": "Janani Financial Aid Verification Scheme",
        "category": "Social Welfare",
        "description": "Direct benefit transfer requiring recent income and caste verification.",
        "eligibility": (
            "1. Applicant must possess a valid income certificate issued within the last six months.\n"
            "2. Annual family income must not exceed Rs. 2,00,000.\n"
            "3. Applicant must submit a caste certificate issued by a competent authority.\n"
            "4. Applicant must belong to SC or ST category."
        ),
        "exclusions": "",
        "documents_required": "Income Certificate (within 6 months), Caste Certificate",
        "benefits": "Rs. 15,000 annual financial aid.",
        "ground_truth": [
            cond("ST11-C01", "valid income certificate issued within the last six months", "C", dynamic=True, intent="Income certificate issued within last 6 months", op="is_true", val=True),
            cond("ST11-C02", "Annual family income must not exceed Rs. 2,00,000", "A", attr="annual_family_income", intent="Income <= 200000", op="lte", val=200000),
            cond("ST11-C03", "caste certificate issued by a competent authority", "C", attr="has_caste_certificate", intent="Has caste certificate", op="is_true", val=True),
            cond("ST11-C04", "belong to SC or ST category", "A", attr="social_category", intent="Social category in SC/ST", op="in", val=["sc", "st"]),
        ],
    },
    {
        "scheme_code": "ST12",
        "name": "Divyangjan Assistive Device Grant",
        "category": "Disability Welfare",
        "description": "Free assistive aids for persons with benchmark disability.",
        "eligibility": (
            "1. Applicant must have a disability percentage of 40% or more.\n"
            "2. Applicant must possess a valid UDID or disability certificate issued by a medical board.\n"
            "3. Applicant must provide a bank account linked to Aadhaar for DBT."
        ),
        "exclusions": "",
        "documents_required": "UDID / Disability Certificate, Aadhaar-seeded Bank Passbook",
        "benefits": "Assistive devices up to Rs. 30,000.",
        "ground_truth": [
            cond("ST12-C01", "disability percentage of 40% or more", "A", attr="disability_percentage", intent="Disability percentage >= 40", op="gte", val=40),
            cond("ST12-C02", "valid UDID or disability certificate", "C", attr="has_disability_certificate", intent="Has disability/UDID certificate", op="is_true", val=True),
            cond("ST12-C03", "bank account linked to Aadhaar", "C", attr="aadhaar_bank_linked", intent="Bank account linked to Aadhaar", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST13",
        "name": "Bhumi Soil Health & Crop Input Aid",
        "category": "Agriculture",
        "description": "Input subsidy for verified landowners.",
        "eligibility": (
            "1. Applicant must be a farmer.\n"
            "2. Applicant must have a valid land ownership document (RTC / Pahani / Patta).\n"
            "3. Applicant must possess an Aadhaar card."
        ),
        "exclusions": "",
        "documents_required": "RTC / Land Ownership Document, Aadhaar Card",
        "benefits": "Rs. 6,000/year crop input credit.",
        "ground_truth": [
            cond("ST13-C01", "must be a farmer", "A", attr="occupation", intent="Occupation is farmer", op="eq", val="farmer"),
            cond("ST13-C02", "valid land ownership document", "C", attr="has_land_records", intent="Has land ownership document", op="is_true", val=True),
            cond("ST13-C03", "possess an Aadhaar card", "C", attr="has_aadhaar", intent="Has Aadhaar card", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST14",
        "name": "MSME Mudra Collateral Guarantee",
        "category": "Business & Finance",
        "description": "Guarantee cover for tax-registered micro-enterprises.",
        "eligibility": (
            "1. Applicant must possess a valid PAN card.\n"
            "2. Applicant must hold a valid GST registration certificate OR Udyam registration.\n"
            "3. Applicant must maintain an active current bank account."
        ),
        "exclusions": "",
        "documents_required": "PAN Card, GST or Udyam Certificate, Bank Statement",
        "benefits": "85% credit guarantee.",
        "ground_truth": [
            cond("ST14-C01", "valid PAN card", "C", attr="has_pan_card", intent="Has PAN card", op="is_true", val=True),
            cond("ST14-C02", "valid GST registration certificate OR Udyam registration", "C", logic="OR", dynamic=True, intent="Has GST or Udyam registration", op="is_true", val=True),
            cond("ST14-C03", "active current bank account", "C", dynamic=True, intent="Has active current bank account", op="is_true", val=True),
        ],
    },

    # ── D. Complex & nested conditions (ST15–ST18) ──
    {
        "scheme_code": "ST15",
        "name": "Yuva Tech & Skill Placement Incentive",
        "category": "Employment & Training",
        "description": "Placement grant with alternative qualification pathways.",
        "eligibility": (
            "1. Applicant must be a resident of Karnataka AND belong to SC, ST, or OBC category.\n"
            "2. Applicant must be either unemployed OR earning less than Rs. 1,50,000 annually.\n"
            "3. Applicant must possess a Diploma OR a recognised skill certificate, AND have at least one year of relevant work experience."
        ),
        "exclusions": "",
        "documents_required": "Caste certificate, Diploma or Skill certificate, Experience letter",
        "benefits": "Rs. 40,000 placement incentive.",
        "ground_truth": [
            cond("ST15-C01", "resident of Karnataka", "D", logic="AND", attr="state", intent="State is Karnataka", op="eq", val="Karnataka"),
            cond("ST15-C02", "belong to SC, ST, or OBC category", "D", logic="AND", attr="social_category", intent="Social category in SC/ST/OBC", op="in", val=["sc", "st", "obc"]),
            cond("ST15-C03", "either unemployed", "D", logic="OR", attr="employment_status", intent="Unemployed", op="eq", val="unemployed"),
            cond("ST15-C04", "earning less than Rs. 1,50,000 annually", "D", logic="OR", attr="annual_income", intent="Annual income < 150000", op="lt", val=150000),
            cond("ST15-C05", "possess a Diploma", "D", logic="OR", attr="education_level", intent="Has Diploma", op="eq", val="diploma"),
            cond("ST15-C06", "recognised skill certificate", "D", logic="OR", dynamic=True, intent="Has recognised skill certificate", op="is_true", val=True),
            cond("ST15-C07", "at least one year of relevant work experience", "D", logic="AND", dynamic=True, intent="Relevant work experience >= 1 year", op="gte", val=1),
        ],
    },
    {
        "scheme_code": "ST16",
        "name": "Krishi Parivar Crop Insurance Top-Up",
        "category": "Agriculture",
        "description": "Crop loss cover extending eligibility to spouse registration.",
        "eligibility": (
            "1. Either the applicant OR the applicant's spouse must be a registered farmer.\n"
            "2. Total family agricultural landholding must not exceed 5 acres.\n"
            "3. If the applicant is married, the spouse's Aadhaar must also be linked to the farm record."
        ),
        "exclusions": "",
        "documents_required": "Farmer ID, Land record",
        "benefits": "Additional 20% crop loss cover.",
        "ground_truth": [
            cond("ST16-C01", "applicant", "D", logic="OR", attr="occupation", intent="Applicant is registered farmer", op="eq", val="farmer"),
            cond("ST16-C02", "applicant's spouse must be a registered farmer", "D", logic="OR", dynamic=True, intent="Spouse is registered farmer (subject=spouse)", op="is_true", val=True),
            cond("ST16-C03", "Total family agricultural landholding must not exceed 5 acres", "D", attr="land_holding_acres", intent="Land holding <= 5 acres", op="lte", val=5),
            cond("ST16-C04", "If the applicant is married, the spouse's Aadhaar must also be linked", "D", logic="CONDITIONAL", mandatory=True, dynamic=True, intent="Conditional on marital_status=married: spouse Aadhaar linked", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST17",
        "name": "Higher Education Differential Income Support",
        "category": "Education",
        "description": "Tuition waiver with category-based income ceiling exception.",
        "eligibility": (
            "1. Applicant must be a full-time college student.\n"
            "2. For General category applicants, annual family income must not exceed Rs. 2,50,000; however, SC/ST/OBC applicants qualify up to an annual family income of Rs. 6,00,000.\n"
            "3. Applicant must have scored at least 60% marks in the previous qualifying examination."
        ),
        "exclusions": "",
        "documents_required": "Marksheet, Income Certificate, Caste Certificate",
        "benefits": "Annual tuition reimbursement up to Rs. 50,000.",
        "ground_truth": [
            cond("ST17-C01", "full-time college student", "D", attr="is_student", intent="Is a full-time student", op="is_true", val=True),
            cond("ST17-C02", "For General category applicants, annual family income must not exceed Rs. 2,50,000", "D", logic="CONDITIONAL", attr="annual_family_income", intent="General category income <= 250000", op="lte", val=250000),
            cond("ST17-C03", "SC/ST/OBC applicants qualify up to an annual family income of Rs. 6,00,000", "D", logic="EXCEPTION", attr="annual_family_income", intent="SC/ST/OBC income <= 600000", op="lte", val=600000),
            cond("ST17-C04", "at least 60% marks in the previous qualifying examination", "G", dynamic=True, intent="Previous exam percentage >= 60", op="gte", val=60),
        ],
    },
    {
        "scheme_code": "ST18",
        "name": "Widow & Single Mother Livelihood Mission",
        "category": "Women & Child Development",
        "description": "Self-employment support for widows or single women with school-going children.",
        "eligibility": (
            "1. Applicant must be a widow OR a divorced/separated single woman.\n"
            "2. Applicant must have at least one dependent child aged below 18.\n"
            "3. Applicant must NOT be an income tax payer."
        ),
        "exclusions": "",
        "documents_required": "Death/Divorce certificate, Child birth certificate",
        "benefits": "Rs. 35,000 livelihood grant.",
        "ground_truth": [
            cond("ST18-C01", "widow OR a divorced/separated single woman", "D", logic="OR", attr="marital_status", intent="Marital status in widowed/divorced", op="in", val=["widowed", "divorced"]),
            cond("ST18-C02", "at least one dependent child aged below 18", "D", attr="num_children", intent="Has >= 1 child (below 18)", op="gte", val=1),
            cond("ST18-C03", "must NOT be an income tax payer", "E", polarity="negative", logic="NOT", attr="is_income_tax_payer", intent="Not an income tax payer", op="is_false", val=False),
        ],
    },

    # ── E. Negative and exclusion conditions (ST19–ST22) ──
    {
        "scheme_code": "ST19",
        "name": "First-Time Solar Rooftop Subsidy",
        "category": "Housing & Energy",
        "description": "Subsidy restricted to first-time residential beneficiaries.",
        "eligibility": "1. Applicant must own a residential house.\n2. Applicant must have an active domestic electricity connection.",
        "exclusions": (
            "1. Applicant must not have received the same solar subsidy previously.\n"
            "2. Applicant must not be employed in any central or state government organisation.\n"
            "3. Applicants who have already received assistance under PM Surya Ghar Yojana are excluded."
        ),
        "documents_required": "Property tax receipt, Electricity bill",
        "benefits": "Rs. 30,000/kW subsidy.",
        "ground_truth": [
            cond("ST19-C01", "own a residential house", "A", attr="owns_house", intent="Owns residential house", op="is_true", val=True),
            cond("ST19-C02", "active domestic electricity connection", "B", dynamic=True, intent="Has active domestic electricity connection", op="is_true", val=True),
            cond("ST19-C03", "must not have received the same solar subsidy previously", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Has NOT received same solar subsidy previously", op="is_false", val=False),
            cond("ST19-C04", "must not be employed in any central or state government organisation", "E", section="exclusions", polarity="negative", logic="NOT", attr="is_govt_employee", intent="Is NOT a government employee", op="is_false", val=False),
            cond("ST19-C05", "already received assistance under PM Surya Ghar Yojana are excluded", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Has NOT received PM Surya Ghar assistance", op="is_false", val=False),
        ],
    },
    {
        "scheme_code": "ST20",
        "name": "Small Farmer Micro-Credit Interest Subvention",
        "category": "Agriculture",
        "description": "Interest subvention for small/marginal non-defaulting farmers.",
        "eligibility": "1. Applicant must be a farmer.",
        "exclusions": (
            "1. Applicant must not own agricultural land exceeding 2 hectares.\n"
            "2. Applicant must not have any history of bank loan default.\n"
            "3. Applicant must not be receiving any other state agricultural interest subsidy."
        ),
        "documents_required": "Land record, Bank no-dues certificate",
        "benefits": "4% interest subvention on crop loans.",
        "ground_truth": [
            cond("ST20-C01", "must be a farmer", "A", attr="occupation", intent="Occupation is farmer", op="eq", val="farmer"),
            cond("ST20-C02", "must not own agricultural land exceeding 2 hectares", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Agricultural land <= 2 hectares", op="lte", val=2),
            cond("ST20-C03", "must not have any history of bank loan default", "E", section="exclusions", polarity="negative", logic="NOT", attr="loan_default_history", intent="No loan default history", op="is_false", val=False),
            cond("ST20-C04", "must not be receiving any other state agricultural interest subsidy", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Not receiving other state agri interest subsidy", op="is_false", val=False),
        ],
    },
    {
        "scheme_code": "ST21",
        "name": "Unorganised Worker Old Age Security",
        "category": "Labour & Employment",
        "description": "Contributory pension for unorganised sector workers.",
        "eligibility": (
            "1. Applicant must be an unorganised sector worker aged 18 to 40.\n"
            "2. Monthly income must be Rs. 15,000 or less."
        ),
        "exclusions": (
            "1. Applicant must NOT be covered under EPFO, ESIC, or NPS.\n"
            "2. No family member should be an income tax payer."
        ),
        "documents_required": "Aadhaar, e-Shram card",
        "benefits": "Rs. 3,000/month pension after age 60.",
        "ground_truth": [
            cond("ST21-C01", "unorganised sector worker", "A", dynamic=True, intent="Works in unorganised sector", op="is_true", val=True),
            cond("ST21-C02", "aged 18 to 40", "A", attr="age", intent="Age between 18 and 40", op="between", val=[18, 40]),
            cond("ST21-C03", "Monthly income must be Rs. 15,000 or less", "G", attr="annual_income", intent="Annual income <= 180000 (15000/mo)", op="lte", val=180000),
            cond("ST21-C04", "must NOT be covered under EPFO, ESIC, or NPS", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Not covered under EPFO/ESIC/NPS", op="is_false", val=False),
            cond("ST21-C05", "No family member should be an income tax payer", "E", section="exclusions", polarity="negative", logic="NOT", attr="family_member_income_tax_payer", intent="No family member pays income tax", op="is_false", val=False),
        ],
    },
    {
        "scheme_code": "ST22",
        "name": "Clean Fuel Rural Cooking Assistance",
        "category": "Social Welfare",
        "description": "Free LPG connection for rural households lacking clean fuel.",
        "eligibility": "1. Applicant must be an adult woman aged 18 years or above.",
        "exclusions": (
            "1. Household must NOT already have an LPG connection from any OMC.\n"
            "2. Applicant must not own a four-wheeler motorised vehicle."
        ),
        "documents_required": "Aadhaar, Ration Card",
        "benefits": "Free LPG cylinder and regulator.",
        "ground_truth": [
            cond("ST22-C01", "adult woman", "A", attr="gender", intent="Gender is female", op="eq", val="female"),
            cond("ST22-C02", "aged 18 years or above", "A", attr="age", intent="Age >= 18", op="gte", val=18),
            cond("ST22-C03", "Household must NOT already have an LPG connection", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Household does not have existing LPG connection", op="is_false", val=False),
            cond("ST22-C04", "must not own a four-wheeler motorised vehicle", "E", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Does not own four-wheeler vehicle", op="is_false", val=False),
        ],
    },

    # ── F. Ambiguous & difficult natural-language conditions (ST23–ST25) ──
    {
        "scheme_code": "ST23",
        "name": "Gram Swaraj Rural Leadership Fellowship",
        "category": "Rural Development",
        "description": "Fellowship for youth dedicated to grassroots rural transformation.",
        "eligibility": (
            "1. Applicant must be a graduate aged 21 to 32.\n"
            "2. Applicant should demonstrate a genuine commitment to rural development.\n"
            "3. Applicant must have sufficient practical knowledge of agricultural activities.\n"
            "4. Applicant must be actively involved in community development."
        ),
        "exclusions": "",
        "documents_required": "Degree certificate, Statement of Purpose",
        "benefits": "Rs. 25,000/month fellowship stipend.",
        "ground_truth": [
            cond("ST23-C01", "must be a graduate", "A", attr="education_level", intent="Graduate education", op="eq", val="graduate"),
            cond("ST23-C02", "aged 21 to 32", "A", attr="age", intent="Age 21-32", op="between", val=[21, 32]),
            cond("ST23-C03", "demonstrate a genuine commitment to rural development", "F", fallback=True, intent="Subjective/ambiguous commitment to rural development"),
            cond("ST23-C04", "sufficient practical knowledge of agricultural activities", "F", fallback=True, intent="Subjective/ambiguous practical agricultural knowledge"),
            cond("ST23-C05", "actively involved in community development", "F", fallback=True, intent="Subjective/ambiguous community involvement"),
        ],
    },
    {
        "scheme_code": "ST24",
        "name": "Agri-Enterprise Viability Fund",
        "category": "Agriculture",
        "description": "Co-financed enterprise grant based on project quality.",
        "eligibility": (
            "1. Applicant must demonstrate financial capacity to contribute their 25% promoter share.\n"
            "2. Applicant should have a satisfactory project proposal approved by the district committee.\n"
            "3. Applicant must fulfil such additional conditions as may be prescribed by the competent authority from time to time."
        ),
        "exclusions": "",
        "documents_required": "DPR, Bank solvency letter",
        "benefits": "Up to Rs. 10,00,000 matching grant.",
        "ground_truth": [
            cond("ST24-C01", "demonstrate financial capacity to contribute their 25% promoter share", "F", fallback=True, intent="Subjective financial capacity / 25% promoter share"),
            cond("ST24-C02", "satisfactory project proposal approved by the district committee", "F", fallback=True, intent="Approved/satisfactory project proposal"),
            cond("ST24-C03", "fulfil such additional conditions as may be prescribed by the competent authority", "F", fallback=True, intent="Catch-all authority-prescribed condition"),
        ],
    },
    {
        "scheme_code": "ST25",
        "name": "Lok Kala Heritage Artist Honour",
        "category": "Art & Culture",
        "description": "Pension for folk artists of eminence.",
        "eligibility": (
            "1. Applicant must be at least 55 years old.\n"
            "2. Applicant must have made a significant and recognised contribution to traditional folk arts.\n"
            "3. Applicant should be in indigent circumstances requiring financial support."
        ),
        "exclusions": "",
        "documents_required": "Age proof, Cultural body recommendation",
        "benefits": "Rs. 6,000/month honorarium.",
        "ground_truth": [
            cond("ST25-C01", "at least 55 years old", "A", attr="age", intent="Age >= 55", op="gte", val=55),
            cond("ST25-C02", "significant and recognised contribution to traditional folk arts", "F", fallback=True, intent="Subjective contribution to folk arts"),
            cond("ST25-C03", "indigent circumstances requiring financial support", "F", fallback=True, intent="Subjective indigent financial condition"),
        ],
    },

    # ── G. Numerical & boundary conditions (ST26–ST27) ──
    {
        "scheme_code": "ST26",
        "name": "Precision Farming & Training Incentive",
        "category": "Agriculture",
        "description": "Boundary-checked agricultural training and attendance incentive.",
        "eligibility": (
            "1. Applicant must have a minimum of 2 years of farming experience.\n"
            "2. Annual family income must be strictly below Rs. 3,00,000.\n"
            "3. Applicant's agricultural landholding must not exceed 2 hectares.\n"
            "4. Applicant must have achieved at least 75% attendance in the training programme."
        ),
        "exclusions": "",
        "documents_required": "Attendance certificate, Land record, Income certificate",
        "benefits": "Rs. 20,000 incentive.",
        "ground_truth": [
            cond("ST26-C01", "minimum of 2 years of farming experience", "G", dynamic=True, intent="Farming experience >= 2 years", op="gte", val=2),
            cond("ST26-C02", "Annual family income must be strictly below Rs. 3,00,000", "G", attr="annual_family_income", intent="Income < 300000", op="lt", val=300000),
            cond("ST26-C03", "agricultural landholding must not exceed 2 hectares", "G", dynamic=True, intent="Landholding <= 2 hectares", op="lte", val=2),
            cond("ST26-C04", "at least 75% attendance in the training programme", "G", dynamic=True, intent="Training attendance >= 75%", op="gte", val=75),
        ],
    },
    {
        "scheme_code": "ST27",
        "name": "Certified Technical Upskilling Rebate",
        "category": "Skill Development",
        "description": "Rebate for recent certified technical training.",
        "eligibility": (
            "1. Applicant's skill certificate must remain valid for at least 90 days from the date of application.\n"
            "2. Applicant must have completed the training within the previous 3 years.\n"
            "3. Applicant must be aged between 18 and 45 years inclusive."
        ),
        "exclusions": "",
        "documents_required": "Valid skill certificate",
        "benefits": "Up to Rs. 15,000 fee rebate.",
        "ground_truth": [
            cond("ST27-C01", "skill certificate must remain valid for at least 90 days", "G", dynamic=True, intent="Certificate validity >= 90 days", op="gte", val=90),
            cond("ST27-C02", "completed the training within the previous 3 years", "G", dynamic=True, intent="Training completed within <= 3 years", op="is_true", val=True),
            cond("ST27-C03", "aged between 18 and 45 years inclusive", "G", attr="age", intent="Age between 18 and 45", op="between", val=[18, 45]),
        ],
    },

    # ── H. Long-form schemes with 20-24 conditions distributed across sections & >cap/truncation (ST28–ST30) ──
    {
        "scheme_code": "ST28",
        "name": "Comprehensive Integrated Rural Agri-Entrepreneurship Mission",
        "category": "Agriculture",
        "description": (
            "A flagship multi-component mission supporting rural agri-entrepreneurs. "
            "Only citizens of India residing in rural areas of Karnataka are eligible to apply under this mission. "
            "Applicants must possess an active savings bank account linked with Aadhaar."
        ),
        "eligibility": (
            "General Criteria:\n"
            "1. The applicant must be between 21 and 45 years of age.\n"
            "2. Annual family income must not exceed Rs. 4,00,000.\n"
            "3. The applicant must have completed at least Class 10 (secondary) education.\n"
            "4. The applicant must have at least 2 years of prior agricultural experience.\n"
            "5. The applicant must hold a valid agricultural training certificate from a recognised KVK.\n"
            "6. The applicant must be a registered member of a Farmer Producer Organisation (FPO) or cooperative society.\n"
            "7. The applicant must possess a valid soil health card for their plot.\n"
            "8. The applicant must own or lease agricultural land between 0.5 and 5 acres.\n"
            "9. The applicant must have completed a certified business management workshop.\n"
            "10. The applicant must maintain at least 80% attendance during the pre-sanction orientation.\n"
            "11. The applicant must commit to adopting organic or zero-budget natural farming practices.\n"
            "12. The applicant must have access to an assured irrigation source (borewell, canal, or farm pond).\n"
            "13. Preference is given to women applicants (optional preference).\n"
            "Footnote 1: The applicant's FPO membership must be active for at least 6 months prior to application.\n"
            "Footnote 2: For SC/ST applicants, the upper age limit is relaxed to 50 years.\n"
            "Footnote 3: The applicant must not have been convicted of any financial fraud."
        ),
        "exclusions": (
            "1. Government employees (central, state, or PSU) are strictly excluded.\n"
            "2. Income tax payers are not eligible.\n"
            "3. Applicants who have previously defaulted on any agricultural bank loan are excluded.\n"
            "4. Applicants who have already availed capital subsidy under RKVY in the last 5 years are excluded."
        ),
        "documents_required": "Valid PAN card, Caste certificate (if SC/ST), Land ownership or lease deed, Aadhaar-linked bank passbook",
        "benefits": "Up to Rs. 3,00,000 composite grant.",
        "ground_truth": [
            cond("ST28-C01", "citizens of India", "H", section="description", attr="is_citizen", intent="Citizen of India", op="is_true", val=True),
            cond("ST28-C02", "residing in rural areas", "H", section="description", attr="residence_type", intent="Rural residence", op="eq", val="rural"),
            cond("ST28-C03", "Karnataka", "H", section="description", attr="state", intent="State is Karnataka", op="eq", val="Karnataka"),
            cond("ST28-C04", "savings bank account linked with Aadhaar", "H", section="description", attr="aadhaar_bank_linked", intent="Aadhaar-linked bank account", op="is_true", val=True),
            cond("ST28-C05", "between 21 and 45 years of age", "H", attr="age", intent="Age 21-45 (or 50 for SC/ST)", op="between", val=[21, 45]),
            cond("ST28-C06", "Annual family income must not exceed Rs. 4,00,000", "H", attr="annual_family_income", intent="Income <= 400000", op="lte", val=400000),
            cond("ST28-C07", "at least Class 10 (secondary) education", "H", attr="education_level", intent="Education >= secondary", op="gte", val="secondary"),
            cond("ST28-C08", "at least 2 years of prior agricultural experience", "H", dynamic=True, intent="Agricultural experience >= 2 years", op="gte", val=2),
            cond("ST28-C09", "valid agricultural training certificate", "H", dynamic=True, intent="Holds KVK agricultural training certificate", op="is_true", val=True),
            cond("ST28-C10", "registered member of a Farmer Producer Organisation (FPO) or cooperative society", "H", dynamic=True, intent="Member of FPO or cooperative society", op="is_true", val=True),
            cond("ST28-C11", "valid soil health card", "H", dynamic=True, intent="Possesses valid soil health card", op="is_true", val=True),
            cond("ST28-C12", "own or lease agricultural land between 0.5 and 5 acres", "H", attr="land_holding_acres", intent="Land holding 0.5-5 acres", op="between", val=[0.5, 5]),
            cond("ST28-C13", "completed a certified business management workshop", "H", dynamic=True, intent="Completed certified business management workshop", op="is_true", val=True),
            cond("ST28-C14", "at least 80% attendance during the pre-sanction orientation", "H", dynamic=True, intent="Orientation attendance >= 80%", op="gte", val=80),
            cond("ST28-C15", "commit to adopting organic or zero-budget natural farming practices", "H", fallback=True, intent="Commits to organic/natural farming"),
            cond("ST28-C16", "assured irrigation source", "H", dynamic=True, intent="Has assured irrigation source", op="is_true", val=True),
            cond("ST28-C17", "Preference is given to women applicants", "H", mandatory=False, attr="gender", intent="Optional preference for women", op="eq", val="female"),
            cond("ST28-C18", "FPO membership must be active for at least 6 months", "H", dynamic=True, intent="FPO membership >= 6 months", op="is_true", val=True),
            cond("ST28-C19", "not have been convicted of any financial fraud", "H", polarity="negative", logic="NOT", dynamic=True, intent="No financial fraud conviction", op="is_false", val=False),
            cond("ST28-C20", "Government employees (central, state, or PSU) are strictly excluded", "H", section="exclusions", polarity="negative", logic="NOT", attr="is_govt_employee", intent="Not a government employee", op="is_false", val=False),
            cond("ST28-C21", "Income tax payers are not eligible", "H", section="exclusions", polarity="negative", logic="NOT", attr="is_income_tax_payer", intent="Not an income tax payer", op="is_false", val=False),
            cond("ST28-C22", "previously defaulted on any agricultural bank loan are excluded", "H", section="exclusions", polarity="negative", logic="NOT", attr="loan_default_history", intent="No loan default history", op="is_false", val=False),
            cond("ST28-C23", "already availed capital subsidy under RKVY in the last 5 years are excluded", "H", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Not availed RKVY subsidy in last 5 years", op="is_false", val=False),
            cond("ST28-C24", "Valid PAN card", "H", section="documents_required", attr="has_pan_card", intent="Has PAN card", op="is_true", val=True),
        ],
    },
    {
        "scheme_code": "ST29",
        "name": "National Deep-Tech & Industrial Apprenticeship Mega-Scheme",
        "category": "Skill Development",
        "description": (
            "Large-scale industrial apprenticeship and startup placement scheme. "
            "Open to Indian citizens domiciled in Tamil Nadu, Karnataka, or Maharashtra."
        ),
        "eligibility": (
            "Detailed Eligibility Conditions:\n"
            + ("Background policy context: " + ("This programme aligns with national industrial skilling objectives across manufacturing, electronics, clean energy, logistics, and precision engineering clusters. " * 145))
            + "\n1. Applicant must be aged between 18 and 30 years.\n"
            "2. Annual family income must not exceed Rs. 6,00,000.\n"
            "3. Applicant must hold an ITI, Diploma, or Engineering degree.\n"
            "4. Applicant must have scored at least 60% aggregate marks.\n"
            "5. Applicant must NOT currently be enrolled in a full-time regular degree course.\n"
            "6. Applicant must have completed a foundational safety orientation module.\n"
            "7. Applicant must be willing to relocate to an approved industrial cluster.\n"
            "8. Applicant must possess a valid Aadhaar card.\n"
            "9. Applicant must possess a valid PAN card.\n"
            "10. Applicant must have a personal bank account linked with Aadhaar.\n"
            "11. Applicant must have registered on the National Apprenticeship Portal.\n"
            "12. Applicant must not have undergone an apprenticeship under the Apprentices Act earlier.\n"
            "13. Applicant must not have prior formal full-time work experience exceeding 12 months.\n"
            "14. Applicant must pass the medical fitness test prescribed by the host industry.\n"
            "15. Applicant must maintain 85% monthly attendance at the shop floor.\n"
            "16. Applicant must have a valid police verification certificate.\n"
            "17. For persons with benchmark disability (>= 40%), upper age limit is 35 years.\n"
            "18. Applicant must not be a family member of a director in the host establishment.\n"
            "19. Applicant must hold a valid domicile certificate."
        ),
        "exclusions": (
            "1. Employees of central or state government departments are excluded.\n"
            "2. Candidates dismissed for misconduct from any prior apprenticeship are excluded."
        ),
        "documents_required": "Aadhaar Card, PAN Card, Domicile Certificate, Medical Fitness Certificate, Police Clearance",
        "benefits": "Rs. 12,000/month stipend for 12 months.",
        "ground_truth": [
            cond("ST29-C01", "Indian citizens", "H", section="description", attr="is_citizen", intent="Citizen of India", op="is_true", val=True),
            cond("ST29-C02", "Tamil Nadu, Karnataka, or Maharashtra", "H", section="description", attr="state", intent="State in TN/KA/MH", op="in", val=["Tamil Nadu", "Karnataka", "Maharashtra"]),
            cond("ST29-C03", "aged between 18 and 30 years", "H", attr="age", intent="Age 18-30", op="between", val=[18, 30]),
            cond("ST29-C04", "Annual family income must not exceed Rs. 6,00,000", "H", attr="annual_family_income", intent="Income <= 600000", op="lte", val=600000),
            cond("ST29-C05", "hold an ITI, Diploma, or Engineering degree", "H", attr="education_level", intent="ITI/Diploma/Graduate", op="in", val=["diploma", "graduate"]),
            cond("ST29-C06", "at least 60% aggregate marks", "H", dynamic=True, intent="Aggregate marks >= 60%", op="gte", val=60),
            cond("ST29-C07", "must NOT currently be enrolled in a full-time regular degree course", "H", polarity="negative", logic="NOT", attr="is_student", intent="Not full-time student", op="is_false", val=False),
            cond("ST29-C08", "completed a foundational safety orientation module", "H", dynamic=True, intent="Completed safety orientation module", op="is_true", val=True),
            cond("ST29-C09", "willing to relocate to an approved industrial cluster", "H", dynamic=True, intent="Willing to relocate", op="is_true", val=True),
            cond("ST29-C10", "valid Aadhaar card", "H", attr="has_aadhaar", intent="Has Aadhaar", op="is_true", val=True),
            cond("ST29-C11", "valid PAN card", "H", attr="has_pan_card", intent="Has PAN", op="is_true", val=True),
            cond("ST29-C12", "bank account linked with Aadhaar", "H", attr="aadhaar_bank_linked", intent="Aadhaar-linked bank account", op="is_true", val=True),
            cond("ST29-C13", "registered on the National Apprenticeship Portal", "H", dynamic=True, intent="Registered on National Apprenticeship Portal", op="is_true", val=True),
            cond("ST29-C14", "must not have undergone an apprenticeship under the Apprentices Act earlier", "H", polarity="negative", logic="NOT", dynamic=True, intent="No prior Apprentices Act apprenticeship", op="is_false", val=False),
            cond("ST29-C15", "must not have prior formal full-time work experience exceeding 12 months", "H", polarity="negative", logic="NOT", dynamic=True, intent="Prior formal work experience <= 12 months", op="lte", val=12),
            cond("ST29-C16", "pass the medical fitness test", "H", dynamic=True, intent="Passed medical fitness test", op="is_true", val=True),
            cond("ST29-C17", "maintain 85% monthly attendance", "H", dynamic=True, intent="Attendance >= 85%", op="gte", val=85),
            cond("ST29-C18", "valid police verification certificate", "H", dynamic=True, intent="Has police verification certificate", op="is_true", val=True),
            cond("ST29-C19", "not be a family member of a director in the host establishment", "H", polarity="negative", logic="NOT", dynamic=True, intent="Not family member of host director", op="is_false", val=False),
            cond("ST29-C20", "valid domicile certificate", "H", attr="has_domicile_certificate", intent="Has domicile certificate", op="is_true", val=True),
            cond("ST29-C21", "Employees of central or state government departments are excluded", "H", section="exclusions", polarity="negative", logic="NOT", attr="is_govt_employee", intent="Not govt employee", op="is_false", val=False),
        ],
    },
    {
        "scheme_code": "ST30",
        "name": "Comprehensive Women & Tribal Micro-Enterprise Ecosystem Scheme",
        "category": "Women & Child Development",
        "description": "End-to-end enterprise support for tribal women artisans and self-help group members.",
        "eligibility": (
            "1. Applicant must be a woman.\n"
            "2. Applicant must belong to Scheduled Tribe (ST) category.\n"
            "3. Applicant must be between 18 and 50 years of age.\n"
            "4. Annual family income must not exceed Rs. 3,00,000.\n"
            "5. Applicant must be an active member of a registered Self-Help Group (SHG) for at least 1 year.\n"
            "6. Applicant must have completed a recognised craft or enterprise training course.\n"
            "7. Applicant must possess a valid Artisan Identity Card.\n"
            "8. Applicant must hold a valid Caste Certificate.\n"
            "9. Applicant must hold a valid Income Certificate issued within the last 6 months.\n"
            "10. Applicant must have an Aadhaar-linked savings bank account.\n"
            "11. Applicant must have a viable business plan approved by the Block Development Officer.\n"
            "12. Applicant must operate the enterprise in a rural or semi-urban area.\n"
            "13. Applicant must commit to employing at least 2 local women artisans.\n"
            "14. Applicant must not be an income tax payer.\n"
            "15. Applicant must not have defaulted on any SHG or bank micro-loan.\n"
            "16. Applicant must attend the 7-day financial literacy bootcamp.\n"
            "17. Applicant must possess a valid Udyam Registration.\n"
            "18. Applicant must not be employed in any government or PSU job.\n"
            "19. Applicant must not have received a central craft toolkit grant in the last 3 years.\n"
            "20. Applicant must submit two passport-size photographs and a local panchayat recommendation."
        ),
        "exclusions": "1. Existing beneficiaries of Stand-Up India loan > Rs. 10 lakh are excluded.",
        "documents_required": "Caste Certificate, Income Certificate, Artisan ID, SHG Passbook, Udyam Certificate",
        "benefits": "Rs. 1,00,000 grant + Rs. 2,00,000 interest-free loan.",
        "ground_truth": [
            cond("ST30-C01", "must be a woman", "H", attr="gender", intent="Gender is female", op="eq", val="female"),
            cond("ST30-C02", "Scheduled Tribe (ST) category", "H", attr="social_category", intent="Social category is ST", op="eq", val="st"),
            cond("ST30-C03", "between 18 and 50 years of age", "H", attr="age", intent="Age 18-50", op="between", val=[18, 50]),
            cond("ST30-C04", "Annual family income must not exceed Rs. 3,00,000", "H", attr="annual_family_income", intent="Income <= 300000", op="lte", val=300000),
            cond("ST30-C05", "active member of a registered Self-Help Group (SHG) for at least 1 year", "H", dynamic=True, intent="SHG member >= 1 year", op="is_true", val=True),
            cond("ST30-C06", "completed a recognised craft or enterprise training course", "H", dynamic=True, intent="Completed craft/enterprise training", op="is_true", val=True),
            cond("ST30-C07", "valid Artisan Identity Card", "H", dynamic=True, intent="Has Artisan ID Card", op="is_true", val=True),
            cond("ST30-C08", "valid Caste Certificate", "H", attr="has_caste_certificate", intent="Has Caste Certificate", op="is_true", val=True),
            cond("ST30-C09", "valid Income Certificate issued within the last 6 months", "H", dynamic=True, intent="Income certificate <= 6 months old", op="is_true", val=True),
            cond("ST30-C10", "Aadhaar-linked savings bank account", "H", attr="aadhaar_bank_linked", intent="Aadhaar-linked bank account", op="is_true", val=True),
            cond("ST30-C11", "viable business plan approved by the Block Development Officer", "H", fallback=True, intent="BDO-approved viable business plan"),
            cond("ST30-C12", "rural or semi-urban area", "H", attr="residence_type", intent="Rural/semi-urban residence", op="in", val=["rural", "semi_urban"]),
            cond("ST30-C13", "commit to employing at least 2 local women artisans", "H", fallback=True, intent="Commits to employing >= 2 local women"),
            cond("ST30-C14", "not be an income tax payer", "H", polarity="negative", logic="NOT", attr="is_income_tax_payer", intent="Not income tax payer", op="is_false", val=False),
            cond("ST30-C15", "not have defaulted on any SHG or bank micro-loan", "H", polarity="negative", logic="NOT", attr="loan_default_history", intent="No loan default history", op="is_false", val=False),
            cond("ST30-C16", "attend the 7-day financial literacy bootcamp", "H", dynamic=True, intent="Attends 7-day financial literacy bootcamp", op="is_true", val=True),
            cond("ST30-C17", "valid Udyam Registration", "H", dynamic=True, intent="Has Udyam Registration", op="is_true", val=True),
            cond("ST30-C18", "not be employed in any government or PSU job", "H", polarity="negative", logic="NOT", attr="is_govt_employee", intent="Not govt employee", op="is_false", val=False),
            cond("ST30-C19", "not have received a central craft toolkit grant in the last 3 years", "H", polarity="negative", logic="NOT", dynamic=True, intent="No craft toolkit grant in last 3 years", op="is_false", val=False),
            cond("ST30-C20", "panchayat recommendation", "H", dynamic=True, intent="Has local panchayat recommendation", op="is_true", val=True),
            cond("ST30-C21", "beneficiaries of Stand-Up India loan > Rs. 10 lakh are excluded", "H", section="exclusions", polarity="negative", logic="NOT", dynamic=True, intent="Not Stand-Up India >10L beneficiary", op="is_false", val=False),
        ],
    },
]

out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "EXTRACTION_GROUND_TRUTH.json")
total_conds = sum(len(s["ground_truth"]) for s in SCHEMES)
payload = {
    "meta": {
        "total_schemes": len(SCHEMES),
        "total_conditions": total_conds,
        "categories": {c: sum(1 for s in SCHEMES for g in s["ground_truth"] if g["category"] == c) for c in "ABCDEFGH"},
    },
    "schemes": SCHEMES,
}
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)
print(f"Wrote {out_path}: {len(SCHEMES)} schemes, {total_conds} ground-truth conditions")
print("Category breakdown:", payload["meta"]["categories"])
