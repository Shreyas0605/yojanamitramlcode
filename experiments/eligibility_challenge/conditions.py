"""
The 20 synthetic eligibility conditions, encoded with YojanaMitra's *real* requirement and
logic-tree schema (the shape produced by ymcore/extraction.py `_materialise`, consumed by
ymcore/pipeline.py `evaluate_entry` / ymcore/logic.py).

Synthetic test data: these are not claims about any real government scheme.

Every requirement uses:
  id, description, condition_text, category, kind, negate, subject, mandatory, attribute,
  operator, value, applies_when, evidence, nature, source, user_answerable, acquirable, askable
and dynamic attributes additionally carry `new_attribute` (registered in-process by the runner).
"""
from __future__ import annotations

SOURCE = "experiment"

# Categories taken from ymcore/extraction.py CATEGORIES.
CATS = {
    "age", "income", "social_category", "gender", "marital_status", "citizenship", "domicile",
    "residence", "education", "occupation", "employment", "disability", "health", "family",
    "land_property", "financial", "documents", "certification", "training_experience", "religion",
    "other",
}


def new_bool(label, question):
    return {"label": label, "data_type": "bool", "question": question, "options": [], "unit": None}


def new_int(label, question, unit=None, lo=None, hi=None):
    return {"label": label, "data_type": "int", "question": question, "options": [], "unit": unit,
            "min_value": lo, "max_value": hi}


def new_float(label, question, unit=None, lo=None, hi=None):
    return {"label": label, "data_type": "float", "question": question, "options": [], "unit": unit,
            "min_value": lo, "max_value": hi}


def new_enum(label, question, options):
    return {"label": label, "data_type": "enum", "question": question,
            "options": [{"value": v, "label": l} for v, l in options], "unit": None}


def req(rid, attribute, operator, value, description, evidence, category, *, mandatory=True,
        negate=False, kind="inclusion", new=None, acquirable=False, nature="objective", subject="applicant"):
    assert category in CATS, f"{rid}: bad category {category}"
    rq = {
        "id": rid, "description": description, "condition_text": evidence, "category": category,
        "kind": kind, "negate": negate, "subject": subject, "mandatory": mandatory,
        "attribute": attribute, "operator": operator, "value": value, "applies_when": None,
        "evidence": evidence, "units": [], "section": "eligibility", "nature": nature,
        "source": SOURCE, "structured_ids": [], "user_answerable": nature == "objective",
        "acquirable": acquirable, "askable": True,
    }
    if new:
        rq["new_attribute"] = new
    return rq


def doc(name, mandatory=True, evidence=""):
    return {"name": name, "mandatory": mandatory, "evidence": evidence}


# --------------------------------------------------------------------------- #
# Dynamic attribute definitions
# --------------------------------------------------------------------------- #
NEW_ATTRIBUTES = {
    # 4
    "x_business_ownership_percentage": new_int(
        "Applicant's ownership share of the business (%)",
        "What percentage of the business does the applicant personally own?", unit="%", lo=0, hi=100),
    "x_women_collective_ownership_percentage": new_int(
        "Women's collective ownership share of the business (%)",
        "What percentage of the business is collectively owned by women?", unit="%", lo=0, hi=100),
    # 5
    "x_has_iti_certificate": new_bool(
        "Holds an ITI certificate",
        "Have you completed an Industrial Training Institute (ITI) certificate course?"),
    "x_has_vocational_training_certificate": new_bool(
        "Holds a recognised vocational training certificate",
        "Do you hold a recognised vocational training certificate?"),
    "x_trade_experience_years": new_float(
        "Documented experience in the relevant trade (years)",
        "How many years of documented experience do you have in the relevant trade?", unit="years", lo=0),
    # 6
    "x_application_for_dependent_family_member": new_bool(
        "Application submitted for a dependent family member",
        "Is this application being submitted on behalf of an eligible dependent family member?"),
    # 7
    "x_runs_non_farm_micro_enterprise": new_bool(
        "Operates a non-farm micro-enterprise",
        "Do you operate a non-farm micro-enterprise?"),
    "x_number_of_workers": new_int(
        "Number of workers in the enterprise",
        "How many workers does the enterprise employ?", lo=0),
    "x_annual_turnover": new_int(
        "Annual turnover of the enterprise",
        "What is the annual turnover of the enterprise?", unit="₹", lo=0),
    # 8
    "x_received_same_benefit_elsewhere": new_bool(
        "Already received the same benefit under another central scheme",
        "Have you already received the same benefit under another central government scheme?"),
    "x_previous_benefit_component_differs": new_bool(
        "Previous benefit covered a different project component",
        "Was the previous benefit for a different component of the proposed project?"),
    # 9
    "x_shg_membership_months": new_int(
        "Self-Help Group membership (months)",
        "For how many months have you been a member of a registered Self-Help Group?", unit="months", lo=0),
    "x_has_district_livelihood_recommendation": new_bool(
        "Has a district-level livelihood mission recommendation",
        "Do you have a recommendation from a recognised district-level livelihood mission?"),
    # 10
    "x_aadhaar_bank_linking_pending": new_bool(
        "Aadhaar-bank linking request officially pending",
        "Is your Aadhaar-bank linking request officially pending?"),
    # 11
    "x_pension_is_disability_pension": new_bool(
        "Pension is a disability pension",
        "Is the pension you receive a disability pension?"),
    "x_pension_monthly_amount": new_int(
        "Monthly pension amount",
        "What is your monthly pension amount?", unit="₹/month", lo=0),
    # 12
    "x_tenant_cultivated_acres": new_float(
        "Area cultivated as a tenant farmer (acres)",
        "How many acres do you cultivate as a tenant farmer?", unit="acres", lo=0),
    "x_tenant_has_valid_lease": new_bool(
        "Holds a valid lease agreement",
        "Do you hold a valid lease agreement for the cultivated land?"),
    # 13
    "x_completed_skill_programme_without_class10": new_bool(
        "Completed a recognised skill programme that accepts candidates without Class 10",
        "Have you completed an officially recognised skill-development programme that accepts candidates "
        "without Class 10 education?"),
    # 14
    "x_covered_by_employer_social_security": new_bool(
        "Covered by employer statutory social security",
        "Are you covered by statutory social-security benefits through your employer (e.g. EPF/EPS/ESIC)?"),
    # 15
    "x_traditional_craft_experience_years": new_float(
        "Experience in a traditional craft (years)",
        "How many years of experience do you have in your traditional craft?", unit="years", lo=0),
    "x_craft_experience_source": new_enum(
        "How the craft experience was gained",
        "How was your craft experience gained?",
        [("independent", "Independently"), ("family_enterprise", "Through a registered family enterprise")]),
    # 16
    "x_convicted_financial_fraud_last_5_years": new_bool(
        "Convicted of financial fraud in the last five years",
        "Have you been convicted of financial fraud during the preceding five years?"),
    "x_pending_financial_criminal_case": new_bool(
        "Pending financial criminal case",
        "Is a financial criminal case currently pending against you?"),
    # 17
    "x_first_time_business_owner": new_bool(
        "First-time business owner",
        "Are you a first-time business owner?"),
    "x_previous_enterprise_closed_by_disaster_or_acquisition": new_bool(
        "Previous enterprise closed by disaster or government acquisition",
        "Was your previous enterprise officially closed due to a natural disaster or government acquisition?"),
    # 18
    "x_has_temporary_disability_certificate": new_bool(
        "Has a temporary disability certificate",
        "Do you hold a temporary disability certificate issued by an authorised medical board?"),
    "x_temporary_certificate_valid_on_application_date": new_bool(
        "Temporary disability certificate valid on the application date",
        "Is that temporary disability certificate still valid on the application date?"),
    # 19
    "x_vending_survey_record_in_ulb_database": new_bool(
        "Vending survey record in the urban local body database",
        "Does the urban local body's official database contain a vending survey record for you?"),
    # 20
    "x_resides_in_eligible_district": new_bool(
        "Resides in an eligible district",
        "Do you reside in one of the districts eligible for this scheme?"),
    "x_has_required_professional_qualification": new_bool(
        "Holds the required professional qualification",
        "Do you hold the professional qualification required by this scheme?"),
    "x_loan_default_amount": new_int(
        "Existing loan default amount",
        "What is the total amount of any existing loan default (0 if none)?", unit="₹", lo=0),
    "x_loan_restructured_and_currently_regular": new_bool(
        "Restructured loan account currently regular",
        "Is your restructured loan account currently being repaid regularly?"),
}


# --------------------------------------------------------------------------- #
# Conditions
# --------------------------------------------------------------------------- #
CONDITIONS = [
    {
        "id": 1,
        "title": "Age band with a widow exception",
        "text": "The applicant must be between 21 and 45 years of age, but applicants who are widows may apply up to 50 years of age.",
        "requirements": {
            "R1": req("R1", "age", "gte", 21, "Applicant must be at least 21 years old.",
                      "between 21 and 45 years of age", "age"),
            "R2": req("R2", "age", "lte", 45, "Applicant must be 45 years old or younger.",
                      "between 21 and 45 years of age", "age"),
            "R3": req("R3", "is_widow", "is_true", None, "Applicant is a widow (extended age band).",
                      "applicants who are widows may apply up to 50 years of age", "marital_status"),
            "R4": req("R4", "age", "lte", 50, "A widow may apply up to 50 years of age.",
                      "applicants who are widows may apply up to 50 years of age", "age"),
        },
        "logic": {"op": "all", "items": ["R1", {"op": "any", "items": ["R2", {"op": "all", "items": ["R3", "R4"]}]}]},
        "exceptions": [["R3", "R4"]],
        "soft": [],
    },
    {
        "id": 2,
        "title": "Income ceiling raised for Scheduled Tribes",
        "text": "The applicant must belong to an economically weaker household with annual family income below ₹2.5 lakh, unless the applicant belongs to a notified Scheduled Tribe category, in which case the income ceiling is ₹3 lakh.",
        "requirements": {
            "R1": req("R1", "annual_family_income", "lt", 250000,
                      "Annual family income must be below ₹2.5 lakh.",
                      "annual family income below ₹2.5 lakh", "income"),
            "R2": req("R2", "social_category", "not_in", ["st"],
                      "Applicant is not in the Scheduled Tribe category (standard income ceiling applies).",
                      "unless the applicant belongs to a notified Scheduled Tribe category", "social_category",
                      kind="exclusion"),
            "R3": req("R3", "social_category", "in", ["st"],
                      "Applicant belongs to a notified Scheduled Tribe category.",
                      "belongs to a notified Scheduled Tribe category", "social_category"),
            "R4": req("R4", "annual_family_income", "lt", 300000,
                      "Annual family income must be below ₹3 lakh for Scheduled Tribe applicants.",
                      "the income ceiling is ₹3 lakh", "income"),
        },
        "logic": {"op": "any", "items": [
            {"op": "all", "items": ["R1", "R2"]},
            {"op": "all", "items": ["R3", "R4"]},
        ]},
        "exceptions": [["R3", "R4"]],
        "soft": [],
    },
    {
        "id": 3,
        "title": "State domicile duration with a disaster exception",
        "text": "The applicant must be a resident of Karnataka for at least five continuous years, except applicants displaced by officially recognised natural disasters.",
        "requirements": {
            "R1": req("R1", "state", "in", ["karnataka"], "Applicant must be a resident of Karnataka.",
                      "resident of Karnataka", "domicile"),
            "R2": req("R2", "years_in_state", "gte", 5,
                      "Applicant must have resided in Karnataka for at least five continuous years.",
                      "for at least five continuous years", "domicile"),
            "R3": req("R3", "is_disaster_affected", "is_true", None,
                      "Applicant was displaced by a recognised natural disaster (duration requirement waived).",
                      "except applicants displaced by officially recognised natural disasters", "residence"),
        },
        "logic": {"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}]},
        "exceptions": [["R3"]],
        "soft": [],
        "assumptions": ["'Officially recognised' is a procedural determination; the registry's "
                        "is_disaster_affected fact is the only available proxy."],
    },
    {
        "id": 4,
        "title": "Woman ownership of the business",
        "text": "The applicant must be a woman entrepreneur who owns at least 51% of the business, or a business jointly owned by women where women collectively hold at least 60% ownership.",
        "requirements": {
            "R1": req("R1", "is_woman_entrepreneur", "is_true", None,
                      "Applicant must be a woman entrepreneur.", "woman entrepreneur", "gender"),
            "R2": req("R2", "x_business_ownership_percentage", "gte", 51,
                      "Applicant must personally own at least 51% of the business.",
                      "owns at least 51% of the business", "financial",
                      new=NEW_ATTRIBUTES["x_business_ownership_percentage"]),
            "R3": req("R3", "x_women_collective_ownership_percentage", "gte", 60,
                      "Women must collectively hold at least 60% ownership of the business.",
                      "women collectively hold at least 60% ownership", "financial",
                      new=NEW_ATTRIBUTES["x_women_collective_ownership_percentage"]),
        },
        "logic": {"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 5,
        "title": "Certificate or experience route",
        "text": "Applicants must possess either an ITI certificate, a recognised vocational training certificate, or at least two years of documented experience in the relevant trade.",
        "requirements": {
            "R1": req("R1", "x_has_iti_certificate", "is_true", None,
                      "Applicant holds an ITI certificate.", "an ITI certificate", "certification",
                      new=NEW_ATTRIBUTES["x_has_iti_certificate"]),
            "R2": req("R2", "x_has_vocational_training_certificate", "is_true", None,
                      "Applicant holds a recognised vocational training certificate.",
                      "a recognised vocational training certificate", "certification",
                      new=NEW_ATTRIBUTES["x_has_vocational_training_certificate"]),
            "R3": req("R3", "x_trade_experience_years", "gte", 2,
                      "Applicant has at least two years of documented experience in the relevant trade.",
                      "at least two years of documented experience in the relevant trade",
                      "training_experience", new=NEW_ATTRIBUTES["x_trade_experience_years"]),
        },
        "logic": {"op": "any", "items": ["R1", "R2", "R3"]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 6,
        "title": "Government employee exclusion with a dependent exception",
        "text": "The applicant must not be a permanent government employee, except a government employee whose application is submitted for an eligible dependent family member.",
        "requirements": {
            "R1": req("R1", "is_government_employee", "is_false", None,
                      "Applicant must not be a permanent government employee.",
                      "must not be a permanent government employee", "employment", kind="exclusion"),
            "R2": req("R2", "x_application_for_dependent_family_member", "is_true", None,
                      "Exception: the application is submitted for an eligible dependent family member.",
                      "except a government employee whose application is submitted for an eligible dependent family member",
                      "family", new=NEW_ATTRIBUTES["x_application_for_dependent_family_member"]),
        },
        "logic": {"op": "any", "items": ["R1", "R2"]},
        "exceptions": [["R2"]],
        "soft": [],
    },
    {
        "id": 7,
        "title": "Micro-enterprise size and turnover",
        "text": "The applicant must operate a non-farm micro-enterprise with fewer than 10 workers and an annual turnover below ₹40 lakh.",
        "requirements": {
            "R1": req("R1", "x_runs_non_farm_micro_enterprise", "is_true", None,
                      "Applicant must operate a non-farm micro-enterprise.",
                      "operate a non-farm micro-enterprise", "occupation",
                      new=NEW_ATTRIBUTES["x_runs_non_farm_micro_enterprise"]),
            "R2": req("R2", "x_number_of_workers", "lt", 10,
                      "The enterprise must have fewer than 10 workers.", "fewer than 10 workers",
                      "employment", new=NEW_ATTRIBUTES["x_number_of_workers"]),
            "R3": req("R3", "x_annual_turnover", "lt", 4000000,
                      "Annual turnover must be below ₹40 lakh.", "annual turnover below ₹40 lakh",
                      "financial", new=NEW_ATTRIBUTES["x_annual_turnover"]),
        },
        "logic": {"op": "all", "items": ["R1", "R2", "R3"]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 8,
        "title": "Double-benefit exclusion with a component exception",
        "text": "Applicants who have already received the same benefit under another central government scheme are ineligible, unless the previous benefit was for a different component of the proposed project.",
        "requirements": {
            "R1": req("R1", "x_received_same_benefit_elsewhere", "is_false", None,
                      "Applicant must not have already received the same benefit under another central scheme.",
                      "already received the same benefit under another central government scheme are ineligible",
                      "financial", kind="exclusion",
                      new=NEW_ATTRIBUTES["x_received_same_benefit_elsewhere"]),
            "R2": req("R2", "x_previous_benefit_component_differs", "is_true", None,
                      "Exception: the previous benefit was for a different component of the project.",
                      "unless the previous benefit was for a different component", "financial",
                      new=NEW_ATTRIBUTES["x_previous_benefit_component_differs"]),
        },
        "logic": {"op": "any", "items": ["R1", "R2"]},
        "exceptions": [["R2"]],
        "soft": [],
    },
    {
        "id": 9,
        "title": "SHG membership route or district recommendation",
        "text": "The applicant must be a member of a registered Self-Help Group for at least six months, or have a recommendation from a recognised district-level livelihood mission.",
        "requirements": {
            "R1": req("R1", "is_shg_member", "is_true", None,
                      "Applicant is a member of a registered Self-Help Group.",
                      "member of a registered Self-Help Group", "financial"),
            "R2": req("R2", "x_shg_membership_months", "gte", 6,
                      "Applicant must have been an SHG member for at least six months.",
                      "for at least six months", "financial",
                      new=NEW_ATTRIBUTES["x_shg_membership_months"]),
            "R3": req("R3", "x_has_district_livelihood_recommendation", "is_true", None,
                      "Alternative: recommendation from a recognised district-level livelihood mission.",
                      "or have a recommendation from a recognised district-level livelihood mission",
                      "certification", new=NEW_ATTRIBUTES["x_has_district_livelihood_recommendation"]),
        },
        "logic": {"op": "any", "items": [{"op": "all", "items": ["R1", "R2"]}, "R3"]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 10,
        "title": "Aadhaar-linked bank account with a pending-linking waiver",
        "text": "The applicant must have a valid bank account linked to Aadhaar, but this requirement may be temporarily waived for applicants whose Aadhaar-bank linking request is officially pending.",
        "requirements": {
            "R1": req("R1", "has_bank_account", "is_true", None,
                      "Applicant must have a valid bank account.", "have a valid bank account",
                      "financial", acquirable=True),
            "R2": req("R2", "aadhaar_bank_linked", "is_true", None,
                      "The bank account must be linked to Aadhaar.", "linked to Aadhaar",
                      "financial", acquirable=True),
            "R3": req("R3", "x_aadhaar_bank_linking_pending", "is_true", None,
                      "Waiver: the Aadhaar-bank linking request is officially pending.",
                      "may be temporarily waived for applicants whose Aadhaar-bank linking request is officially pending",
                      "documents", new=NEW_ATTRIBUTES["x_aadhaar_bank_linking_pending"]),
        },
        "logic": {"op": "all", "items": ["R1", {"op": "any", "items": ["R2", "R3"]}]},
        "exceptions": [["R3"]],
        "soft": [],
    },
    {
        "id": 11,
        "title": "Pension exclusion with a small disability-pension exception",
        "text": "The applicant must be between 18 and 60 years old and must not already receive a pension from another government social-security programme, except a disability pension below ₹1,000 per month.",
        "requirements": {
            "R1": req("R1", "age", "gte", 18, "Applicant must be at least 18 years old.",
                      "between 18 and 60 years old", "age"),
            "R2": req("R2", "age", "lte", 60, "Applicant must be 60 years old or younger.",
                      "between 18 and 60 years old", "age"),
            "R3": req("R3", "is_pensioner", "is_false", None,
                      "Applicant must not already receive a pension from another government programme.",
                      "must not already receive a pension from another government social-security programme",
                      "financial", kind="exclusion"),
            "R4": req("R4", "x_pension_is_disability_pension", "is_true", None,
                      "Exception: the pension received is a disability pension.",
                      "except a disability pension below ₹1,000 per month", "disability",
                      new=NEW_ATTRIBUTES["x_pension_is_disability_pension"]),
            "R5": req("R5", "x_pension_monthly_amount", "lt", 1000,
                      "The disability pension is below ₹1,000 per month.",
                      "below ₹1,000 per month", "financial",
                      new=NEW_ATTRIBUTES["x_pension_monthly_amount"]),
        },
        "logic": {"op": "all", "items": [
            "R1", "R2", {"op": "any", "items": ["R3", {"op": "all", "items": ["R4", "R5"]}]},
        ]},
        "exceptions": [["R4", "R5"]],
        "soft": [],
    },
    {
        "id": 12,
        "title": "Owned land band or registered tenancy",
        "text": "The applicant must own agricultural land between 0.5 and 5 acres, or be a registered tenant farmer cultivating at least 1 acre under a valid lease agreement.",
        "requirements": {
            "R1": req("R1", "owns_agricultural_land", "is_true", None,
                      "Applicant owns agricultural land.", "own agricultural land", "land_property"),
            "R2": req("R2", "land_size_acres", "gte", 0.5, "Owned land must be at least 0.5 acres.",
                      "between 0.5 and 5 acres", "land_property"),
            "R3": req("R3", "land_size_acres", "lte", 5, "Owned land must be at most 5 acres.",
                      "between 0.5 and 5 acres", "land_property"),
            "R4": req("R4", "is_tenant_farmer", "is_true", None,
                      "Applicant is a registered tenant farmer.",
                      "be a registered tenant farmer", "land_property"),
            "R5": req("R5", "x_tenant_cultivated_acres", "gte", 1,
                      "Tenant farmer cultivates at least 1 acre.", "cultivating at least 1 acre",
                      "land_property", new=NEW_ATTRIBUTES["x_tenant_cultivated_acres"]),
            "R6": req("R6", "x_tenant_has_valid_lease", "is_true", None,
                      "Tenant cultivation is under a valid lease agreement.", "under a valid lease agreement",
                      "documents", new=NEW_ATTRIBUTES["x_tenant_has_valid_lease"]),
        },
        "logic": {"op": "any", "items": [
            {"op": "all", "items": ["R1", "R2", "R3"]},
            {"op": "all", "items": ["R4", "R5", "R6"]},
        ]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 13,
        "title": "Class 10 or an equivalent skill-programme route",
        "text": "The applicant must have completed Class 10, unless the applicant has successfully completed an officially recognised skill-development programme that accepts candidates without Class 10 education.",
        "requirements": {
            "R1": req("R1", "education_level", "in",
                      ["secondary", "higher_secondary", "diploma", "graduate", "postgraduate", "doctorate"],
                      "Applicant has completed at least Class 10.",
                      "must have completed Class 10", "education"),
            "R2": req("R2", "x_completed_skill_programme_without_class10", "is_true", None,
                      "Exception: completed a recognised skill-development programme that accepts candidates "
                      "without Class 10.",
                      "unless the applicant has successfully completed an officially recognised skill-development "
                      "programme that accepts candidates without Class 10 education", "training_experience",
                      new=NEW_ATTRIBUTES["x_completed_skill_programme_without_class10"]),
        },
        "logic": {"op": "any", "items": ["R1", "R2"]},
        "exceptions": [["R2"]],
        "soft": [],
    },
    {
        "id": 14,
        "title": "Employer social-security exclusion with a low-income exception",
        "text": "The applicant must not be covered by statutory social-security benefits through their employer, unless their monthly income is below ₹15,000 and the scheme explicitly permits such applicants.",
        "requirements": {
            "R1": req("R1", "x_covered_by_employer_social_security", "is_false", None,
                      "Applicant must not be covered by employer statutory social security.",
                      "must not be covered by statutory social-security benefits through their employer",
                      "employment", kind="exclusion",
                      new=NEW_ATTRIBUTES["x_covered_by_employer_social_security"]),
            "R2": req("R2", "annual_income", "lt", 180000,
                      "Exception: monthly income below ₹15,000 (₹1,80,000 per year).",
                      "unless their monthly income is below ₹15,000", "income"),
        },
        "logic": {"op": "any", "items": ["R1", "R2"]},
        "exceptions": [["R2"]],
        "soft": [],
        "assumptions": ["'The scheme explicitly permits such applicants' is a scheme-level property, not "
                        "applicant data. It is fixed to true for this synthetic scheme and recorded here "
                        "rather than turned into a question.",
                        "The ₹15,000 monthly threshold is modelled on the annual_income attribute as "
                        "₹1,80,000 per year; no monthly-income attribute exists."],
    },
    {
        "id": 15,
        "title": "Artisan community and craft experience",
        "text": "The applicant must belong to a recognised artisan community and demonstrate at least one year of experience in a traditional craft, either independently or through a registered family enterprise.",
        "requirements": {
            "R1": req("R1", "is_artisan", "is_true", None,
                      "Applicant belongs to a recognised artisan community.",
                      "belong to a recognised artisan community", "occupation"),
            "R2": req("R2", "x_traditional_craft_experience_years", "gte", 1,
                      "Applicant has at least one year of experience in a traditional craft.",
                      "at least one year of experience in a traditional craft", "training_experience",
                      new=NEW_ATTRIBUTES["x_traditional_craft_experience_years"]),
            "R3": req("R3", "x_craft_experience_source", "in", ["independent", "family_enterprise"],
                      "Craft experience may be gained independently or through a registered family enterprise "
                      "(display only: either route is acceptable).",
                      "either independently or through a registered family enterprise", "training_experience",
                      mandatory=False, new=NEW_ATTRIBUTES["x_craft_experience_source"]),
        },
        "logic": {"op": "all", "items": ["R1", "R2"]},
        "exceptions": [],
        "soft": ["R3"],
    },
    {
        "id": 16,
        "title": "Financial-fraud conviction exclusion; pending cases are not decisive",
        "text": "The applicant must not have been convicted of financial fraud during the preceding five years; pending criminal cases alone must not automatically result in rejection.",
        "requirements": {
            "R1": req("R1", "x_convicted_financial_fraud_last_5_years", "is_false", None,
                      "Applicant must not have been convicted of financial fraud in the preceding five years.",
                      "must not have been convicted of financial fraud during the preceding five years",
                      "other", kind="exclusion",
                      new=NEW_ATTRIBUTES["x_convicted_financial_fraud_last_5_years"]),
            "R2": req("R2", "x_pending_financial_criminal_case", "is_true", None,
                      "A pending criminal case is recorded for review but is explicitly not a rejection "
                      "ground (display only).",
                      "pending criminal cases alone must not automatically result in rejection",
                      "other", mandatory=False,
                      new=NEW_ATTRIBUTES["x_pending_financial_criminal_case"]),
        },
        "logic": {"op": "all", "items": ["R1"]},
        "exceptions": [],
        "soft": ["R2"],
    },
    {
        "id": 17,
        "title": "First-time business owner with closure exceptions",
        "text": "The applicant must be a first-time business owner, except applicants whose previous enterprise was officially closed due to a natural disaster or government acquisition.",
        "requirements": {
            "R1": req("R1", "x_first_time_business_owner", "is_true", None,
                      "Applicant is a first-time business owner.", "be a first-time business owner",
                      "occupation", new=NEW_ATTRIBUTES["x_first_time_business_owner"]),
            "R2": req("R2", "x_previous_enterprise_closed_by_disaster_or_acquisition", "is_true", None,
                      "Exception: the previous enterprise was officially closed due to a natural disaster or "
                      "government acquisition.",
                      "except applicants whose previous enterprise was officially closed due to a natural "
                      "disaster or government acquisition", "other",
                      new=NEW_ATTRIBUTES["x_previous_enterprise_closed_by_disaster_or_acquisition"]),
        },
        "logic": {"op": "any", "items": ["R1", "R2"]},
        "exceptions": [["R2"]],
        "soft": [],
    },
    {
        "id": 18,
        "title": "Permanent or temporary disability certificate",
        "text": "The applicant must have a disability certificate showing at least 40% disability, or possess a temporary disability certificate issued by an authorised medical board that remains valid on the application date.",
        "requirements": {
            "R1": req("R1", "has_disability_certificate", "is_true", None,
                      "Applicant holds a disability certificate.", "have a disability certificate",
                      "disability", acquirable=True),
            "R2": req("R2", "disability_percentage", "gte", 40,
                      "The certificate shows at least 40% disability.", "showing at least 40% disability",
                      "disability"),
            "R3": req("R3", "x_has_temporary_disability_certificate", "is_true", None,
                      "Alternative: a temporary disability certificate from an authorised medical board.",
                      "possess a temporary disability certificate issued by an authorised medical board",
                      "disability", new=NEW_ATTRIBUTES["x_has_temporary_disability_certificate"]),
            "R4": req("R4", "x_temporary_certificate_valid_on_application_date", "is_true", None,
                      "The temporary certificate remains valid on the application date.",
                      "that remains valid on the application date", "documents",
                      new=NEW_ATTRIBUTES["x_temporary_certificate_valid_on_application_date"]),
        },
        "logic": {"op": "any", "items": [
            {"op": "all", "items": ["R1", "R2"]},
            {"op": "all", "items": ["R3", "R4"]},
        ]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 19,
        "title": "Street vendor certificate or survey record",
        "text": "The applicant must be either a registered street vendor with a valid certificate of vending, or an applicant whose vending survey record is available in the relevant urban local body's official database.",
        "requirements": {
            "R1": req("R1", "is_street_vendor", "is_true", None,
                      "Applicant is a registered street vendor.", "a registered street vendor",
                      "occupation"),
            "R2": req("R2", "has_vending_certificate", "is_true", None,
                      "Applicant holds a valid certificate of vending.", "with a valid certificate of vending",
                      "documents", acquirable=True),
            "R3": req("R3", "x_vending_survey_record_in_ulb_database", "is_true", None,
                      "Alternative: a vending survey record is available in the urban local body's database.",
                      "whose vending survey record is available in the relevant urban local body's official database",
                      "documents", new=NEW_ATTRIBUTES["x_vending_survey_record_in_ulb_database"]),
        },
        "logic": {"op": "any", "items": [{"op": "all", "items": ["R1", "R2"]}, "R3"]},
        "exceptions": [],
        "soft": [],
    },
    {
        "id": 20,
        "title": "District, qualification and default amount with a restructuring carve-out",
        "text": "The applicant must satisfy all three conditions: residence in the eligible district, possession of the required professional qualification, and absence of an existing loan default exceeding ₹50,000. However, applicants with a restructured loan account that is currently regular must not be treated as defaulters.",
        "requirements": {
            "R1": req("R1", "x_resides_in_eligible_district", "is_true", None,
                      "Applicant resides in the eligible district.", "residence in the eligible district",
                      "residence", new=NEW_ATTRIBUTES["x_resides_in_eligible_district"]),
            "R2": req("R2", "x_has_required_professional_qualification", "is_true", None,
                      "Applicant possesses the required professional qualification.",
                      "possession of the required professional qualification", "certification",
                      new=NEW_ATTRIBUTES["x_has_required_professional_qualification"]),
            "R3": req("R3", "x_loan_default_amount", "lte", 50000,
                      "There is no existing loan default exceeding ₹50,000.",
                      "absence of an existing loan default exceeding ₹50,000", "financial",
                      new=NEW_ATTRIBUTES["x_loan_default_amount"]),
            "R4": req("R4", "x_loan_restructured_and_currently_regular", "is_true", None,
                      "Carve-out: a restructured loan account is currently regular, so the applicant must not "
                      "be treated as a defaulter.",
                      "applicants with a restructured loan account that is currently regular must not be "
                      "treated as defaulters", "financial",
                      new=NEW_ATTRIBUTES["x_loan_restructured_and_currently_regular"]),
        },
        "logic": {"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4"]}]},
        "exceptions": [["R4"]],
        "soft": [],
    },
]


# --------------------------------------------------------------------------- #
# Test profiles.  expect: eligible | ineligible | possible (unknown information)
# --------------------------------------------------------------------------- #
def P(pid, cond, values, expect, note, conflict=(), stale=()):
    return {"id": pid, "condition": cond, "values": values, "expect": expect, "note": note,
            "conflict": list(conflict), "stale": list(stale)}


PROFILES = [
    # 1
    P("c01_base_ok", 1, {"age": 30}, "eligible", "age inside the 21-45 band"),
    P("c01_widow_exception", 1, {"age": 48, "is_widow": True}, "eligible", "widow allowed up to 50"),
    P("c01_widow_too_old", 1, {"age": 52, "is_widow": True}, "ineligible", "widow beyond 50"),
    P("c01_non_widow_48", 1, {"age": 48, "is_widow": False}, "ineligible", "48 with no exception"),
    P("c01_unknown_widow", 1, {"age": 48}, "possible", "widow status unknown"),
    P("c01_too_young", 1, {"age": 20}, "ineligible", "below the minimum age"),
    # 2
    P("c02_general_ok", 2, {"annual_family_income": 200000, "social_category": "general"}, "eligible", "standard ceiling"),
    P("c02_st_raised", 2, {"annual_family_income": 280000, "social_category": "st"}, "eligible", "ST ceiling ₹3 lakh"),
    P("c02_st_over", 2, {"annual_family_income": 320000, "social_category": "st"}, "ineligible", "above ST ceiling"),
    P("c02_general_over", 2, {"annual_family_income": 260000, "social_category": "obc"}, "ineligible", "above standard ceiling"),
    P("c02_unknown_category", 2, {"annual_family_income": 200000}, "possible", "category unknown: both branches undecided"),
    # 3
    P("c03_domicile_ok", 3, {"state": "karnataka", "years_in_state": 6}, "eligible", "5+ years in Karnataka"),
    P("c03_disaster_exception", 3, {"state": "karnataka", "is_disaster_affected": True}, "eligible", "duration waived"),
    P("c03_wrong_state", 3, {"state": "maharashtra", "years_in_state": 10, "is_disaster_affected": False}, "ineligible", "not Karnataka"),
    P("c03_short_duration", 3, {"state": "karnataka", "years_in_state": 3, "is_disaster_affected": False}, "ineligible", "under five years"),
    P("c03_unknown_duration", 3, {"state": "karnataka"}, "possible", "duration and disaster status unknown"),
    # 4
    P("c04_sole_owner", 4, {"is_woman_entrepreneur": True, "x_business_ownership_percentage": 60}, "eligible", "51%+ owned"),
    P("c04_joint_owner", 4, {"is_woman_entrepreneur": True, "x_women_collective_ownership_percentage": 60}, "eligible", "joint 60% route"),
    P("c04_too_little", 4, {"is_woman_entrepreneur": True, "x_business_ownership_percentage": 40,
                            "x_women_collective_ownership_percentage": 50}, "ineligible", "both thresholds missed"),
    P("c04_not_woman", 4, {"is_woman_entrepreneur": False, "x_business_ownership_percentage": 100}, "ineligible", "not a woman entrepreneur"),
    P("c04_unknown_share", 4, {"is_woman_entrepreneur": True}, "possible", "ownership shares unknown"),
    # 5
    P("c05_iti", 5, {"x_has_iti_certificate": True}, "eligible", "ITI route"),
    P("c05_vocational", 5, {"x_has_vocational_training_certificate": True}, "eligible", "vocational route"),
    P("c05_experience", 5, {"x_trade_experience_years": 3}, "eligible", "experience route"),
    P("c05_none", 5, {"x_has_iti_certificate": False, "x_has_vocational_training_certificate": False,
                      "x_trade_experience_years": 1}, "ineligible", "no route satisfied"),
    P("c05_unknown", 5, {"x_has_vocational_training_certificate": False}, "possible", "ITI and experience unknown"),
    # 6
    P("c06_not_govt", 6, {"is_government_employee": False}, "eligible", "not a government employee"),
    P("c06_dependent_exception", 6, {"is_government_employee": True, "x_application_for_dependent_family_member": True},
      "eligible", "application for a dependent"),
    P("c06_govt", 6, {"is_government_employee": True, "x_application_for_dependent_family_member": False},
      "ineligible", "government employee, own application"),
    P("c06_unknown_employee", 6, {"x_application_for_dependent_family_member": False}, "possible", "employment status unknown"),
    # 7
    P("c07_ok", 7, {"x_runs_non_farm_micro_enterprise": True, "x_number_of_workers": 5,
                    "x_annual_turnover": 2000000}, "eligible", "5 workers, ₹20 lakh turnover"),
    P("c07_too_many_workers", 7, {"x_runs_non_farm_micro_enterprise": True, "x_number_of_workers": 12,
                                 "x_annual_turnover": 2000000}, "ineligible", "10+ workers"),
    P("c07_turnover", 7, {"x_runs_non_farm_micro_enterprise": True, "x_number_of_workers": 5,
                          "x_annual_turnover": 5000000}, "ineligible", "turnover above ₹40 lakh"),
    P("c07_farm", 7, {"x_runs_non_farm_micro_enterprise": False, "x_number_of_workers": 2,
                      "x_annual_turnover": 500000}, "ineligible", "farm enterprise"),
    P("c07_unknown_turnover", 7, {"x_runs_non_farm_micro_enterprise": True, "x_number_of_workers": 5},
      "possible", "turnover unknown"),
    # 8
    P("c08_never_received", 8, {"x_received_same_benefit_elsewhere": False}, "eligible", "no previous benefit"),
    P("c08_different_component", 8, {"x_received_same_benefit_elsewhere": True,
                                     "x_previous_benefit_component_differs": True}, "eligible", "component exception"),
    P("c08_same_benefit", 8, {"x_received_same_benefit_elsewhere": True,
                              "x_previous_benefit_component_differs": False}, "ineligible", "same benefit received"),
    P("c08_unknown_component", 8, {"x_received_same_benefit_elsewhere": True}, "possible", "component unknown"),
    # 9
    P("c09_shg_six_months", 9, {"is_shg_member": True, "x_shg_membership_months": 12}, "eligible", "SHG route"),
    P("c09_recommendation", 9, {"is_shg_member": False, "x_has_district_livelihood_recommendation": True},
      "eligible", "recommendation route"),
    P("c09_shg_too_short", 9, {"is_shg_member": True, "x_shg_membership_months": 3,
                               "x_has_district_livelihood_recommendation": False}, "ineligible", "3 months, no recommendation"),
    P("c09_unknown_membership", 9, {"x_has_district_livelihood_recommendation": False}, "possible", "SHG facts unknown"),
    # 10
    P("c10_linked", 10, {"has_bank_account": True, "aadhaar_bank_linked": True}, "eligible", "linked account"),
    P("c10_pending_waiver", 10, {"has_bank_account": True, "aadhaar_bank_linked": False,
                                 "x_aadhaar_bank_linking_pending": True}, "eligible", "linking pending"),
    P("c10_not_linked", 10, {"has_bank_account": True, "aadhaar_bank_linked": False,
                             "x_aadhaar_bank_linking_pending": False}, "ineligible", "not linked, nothing pending"),
    P("c10_no_account", 10, {"has_bank_account": False, "aadhaar_bank_linked": True}, "ineligible", "no bank account"),
    P("c10_unknown_linking", 10, {"has_bank_account": True}, "possible", "linking facts unknown"),
    # 11
    P("c11_ok", 11, {"age": 30, "is_pensioner": False}, "eligible", "in band, no pension"),
    P("c11_small_disability_pension", 11, {"age": 30, "is_pensioner": True,
                                           "x_pension_is_disability_pension": True,
                                           "x_pension_monthly_amount": 800}, "eligible", "₹800 disability pension"),
    P("c11_large_disability_pension", 11, {"age": 30, "is_pensioner": True,
                                           "x_pension_is_disability_pension": True,
                                           "x_pension_monthly_amount": 1500}, "ineligible", "₹1,500 pension"),
    P("c11_too_old", 11, {"age": 65, "is_pensioner": False}, "ineligible", "above 60"),
    P("c11_unknown_pension_type", 11, {"age": 30, "is_pensioner": True}, "possible", "pension type unknown"),
    # 12
    P("c12_owner_ok", 12, {"owns_agricultural_land": True, "land_size_acres": 2}, "eligible", "2 acres owned"),
    P("c12_tenant_ok", 12, {"owns_agricultural_land": False, "is_tenant_farmer": True,
                            "x_tenant_cultivated_acres": 1.5, "x_tenant_has_valid_lease": True},
      "eligible", "tenant route"),
    P("c12_too_much_land", 12, {"owns_agricultural_land": True, "land_size_acres": 6,
                                "is_tenant_farmer": False}, "ineligible", "above 5 acres"),
    P("c12_too_little_land", 12, {"owns_agricultural_land": True, "land_size_acres": 0.2,
                                  "is_tenant_farmer": False}, "ineligible", "below 0.5 acres"),
    P("c12_unknown_tenancy", 12, {"owns_agricultural_land": True, "land_size_acres": 6}, "possible",
      "owned-land branch fails, tenancy unknown"),
    # 13
    P("c13_class10", 13, {"education_level": "secondary"}, "eligible", "Class 10 completed"),
    P("c13_skill_route", 13, {"education_level": "primary", "x_completed_skill_programme_without_class10": True},
      "eligible", "skill programme exception"),
    P("c13_primary_only", 13, {"education_level": "primary", "x_completed_skill_programme_without_class10": False},
      "ineligible", "no Class 10 and no exception"),
    P("c13_unknown_education", 13, {"x_completed_skill_programme_without_class10": False}, "possible",
      "education unknown"),
    # 14
    P("c14_uncovered", 14, {"x_covered_by_employer_social_security": False}, "eligible", "not covered"),
    P("c14_low_income_exception", 14, {"x_covered_by_employer_social_security": True,
                                       "annual_income": 120000}, "eligible", "₹10,000/month"),
    P("c14_covered_higher_income", 14, {"x_covered_by_employer_social_security": True,
                                        "annual_income": 240000}, "ineligible", "₹20,000/month"),
    P("c14_unknown_coverage", 14, {"annual_income": 240000}, "possible", "coverage unknown"),
    # 15
    P("c15_artisan_ok", 15, {"is_artisan": True, "x_traditional_craft_experience_years": 2}, "eligible", "2 years"),
    P("c15_one_year_boundary", 15, {"is_artisan": True, "x_traditional_craft_experience_years": 1},
      "eligible", "exactly one year"),
    P("c15_not_artisan", 15, {"is_artisan": False, "x_traditional_craft_experience_years": 5}, "ineligible", "not artisan"),
    P("c15_unknown_experience", 15, {"is_artisan": True}, "possible", "experience unknown"),
    P("c15_soft_absent", 15, {"is_artisan": True, "x_traditional_craft_experience_years": 3}, "eligible",
      "experience source (soft) not required"),
    # 16
    P("c16_clean", 16, {"x_convicted_financial_fraud_last_5_years": False}, "eligible", "no conviction"),
    P("c16_pending_case_only", 16, {"x_convicted_financial_fraud_last_5_years": False,
                                    "x_pending_financial_criminal_case": True}, "eligible",
      "pending case must not reject"),
    P("c16_convicted", 16, {"x_convicted_financial_fraud_last_5_years": True,
                            "x_pending_financial_criminal_case": False}, "ineligible", "recent conviction"),
    P("c16_unknown_conviction", 16, {"x_pending_financial_criminal_case": False}, "possible", "conviction unknown"),
    # 17
    P("c17_first_time", 17, {"x_first_time_business_owner": True}, "eligible", "first-time owner"),
    P("c17_closure_exception", 17, {"x_first_time_business_owner": False,
                                    "x_previous_enterprise_closed_by_disaster_or_acquisition": True},
      "eligible", "enterprise closed by disaster"),
    P("c17_second_business", 17, {"x_first_time_business_owner": False,
                                  "x_previous_enterprise_closed_by_disaster_or_acquisition": False},
      "ineligible", "second business, no exception"),
    P("c17_unknown_closure", 17, {"x_first_time_business_owner": False}, "possible", "closure reason unknown"),
    # 18
    P("c18_40_percent", 18, {"has_disability_certificate": True, "disability_percentage": 45}, "eligible", "45%"),
    P("c18_temporary_valid", 18, {"has_disability_certificate": False,
                                  "x_has_temporary_disability_certificate": True,
                                  "x_temporary_certificate_valid_on_application_date": True}, "eligible",
      "valid temporary certificate"),
    P("c18_below_40", 18, {"has_disability_certificate": True, "disability_percentage": 30,
                           "x_has_temporary_disability_certificate": False}, "ineligible", "30% only"),
    P("c18_temporary_expired", 18, {"has_disability_certificate": False,
                                    "x_has_temporary_disability_certificate": True,
                                    "x_temporary_certificate_valid_on_application_date": False},
      "ineligible", "temporary certificate expired"),
    P("c18_unknown_percentage", 18, {"has_disability_certificate": True,
                                     "x_has_temporary_disability_certificate": False}, "possible", "percentage unknown"),
    # 19
    P("c19_certificate", 19, {"is_street_vendor": True, "has_vending_certificate": True}, "eligible", "certificate route"),
    P("c19_survey_record", 19, {"x_vending_survey_record_in_ulb_database": True}, "eligible", "survey route"),
    P("c19_neither", 19, {"is_street_vendor": True, "has_vending_certificate": False,
                          "x_vending_survey_record_in_ulb_database": False}, "ineligible", "neither route"),
    P("c19_unknown_survey", 19, {"has_vending_certificate": True}, "possible", "vendor status and survey unknown"),
    # 20
    P("c20_all_ok", 20, {"x_resides_in_eligible_district": True,
                         "x_has_required_professional_qualification": True, "x_loan_default_amount": 0},
      "eligible", "all three conditions"),
    P("c20_restructured_regular", 20, {"x_resides_in_eligible_district": True,
                                       "x_has_required_professional_qualification": True,
                                       "x_loan_default_amount": 100000,
                                       "x_loan_restructured_and_currently_regular": True},
      "eligible", "restructured and regular"),
    P("c20_default_too_high", 20, {"x_resides_in_eligible_district": True,
                                   "x_has_required_professional_qualification": True,
                                   "x_loan_default_amount": 100000,
                                   "x_loan_restructured_and_currently_regular": False},
      "ineligible", "₹1 lakh default"),
    P("c20_wrong_district", 20, {"x_resides_in_eligible_district": False,
                                 "x_has_required_professional_qualification": True,
                                 "x_loan_default_amount": 0}, "ineligible", "outside the eligible district"),
    P("c20_unknown_default", 20, {"x_resides_in_eligible_district": True,
                                  "x_has_required_professional_qualification": True}, "possible",
      "default amount unknown"),
    P("c20_missing_qualification", 20, {"x_resides_in_eligible_district": True,
                                        "x_loan_default_amount": 0}, "possible",
      "qualification unknown (near miss)"),
    # contradictory / stale facts
    P("c01_conflicting_age", 1, {"age": 30}, "possible", "age has a conflict, so it is unusable",
      conflict=["age"]),
    P("c16_stale_conviction", 16, {"x_convicted_financial_fraud_last_5_years": False}, "possible",
      "conviction fact is stale, so it cannot confirm eligibility", stale=["x_convicted_financial_fraud_last_5_years"]),
]
