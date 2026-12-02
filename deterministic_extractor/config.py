"""Versioned, deterministic extraction configuration."""
from pathlib import Path

VERSION = "0.5.0"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "scheme_catalog.json.gz"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "output"
CHECKPOINT_EVERY = 50
RETRY_LIMIT = 2
SOURCE_FIELDS = (
    "eligibility", "exclusions", "description", "benefits",
    "documents_required", "application_process", "target_audience",
)
ELIGIBILITY_FIELDS = {"eligibility", "exclusions"}
STRUCTURED_RULE_FIELDS = (
    "min_age","max_age","allowed_genders","min_income","max_income",
    "allowed_occupations","allowed_castes","allowed_states","allowed_education",
    "allowed_marital_status","disability_requirement","disability_percentage_min",
    "residence_requirement","allowed_father_occupations","allowed_mother_occupations",
    "allowed_religions","land_type_requirement","orphan_requirement","tribal_requirement",
    "minority_requirement","senior_citizen_requirement","widow_requirement",
    "bank_account_required","aadhaar_required","allowed_ration_card_types",
    "min_education_level","mutually_exclusive_with",
)
PRIORITY_CUES = ("priority will", "preference will", "priority is given", "preferential")
EXCEPTION_CUES = ("except", "unless", "provided that", "subject to", "however", "relaxation")
ELIGIBILITY_CUES = (
    "eligible", "eligibility", "must", "shall", "should", "required", "requirement",
    "not eligible", "ineligible", "only if", "only those", "provided that", "beneficiary",
    "applicant", "candidate", "age of", "income", "belong to", "belongs to", "holding",
)
NON_ELIGIBILITY_CUES = (
    "benefit", "amount of", "subsidy", "will receive", "provided to", "apply online",
    "application form", "submit the form", "visit the", "contact the", "how to apply",
    "documents required", "upload", "after approval", "after selection", "disbursed",
)\n