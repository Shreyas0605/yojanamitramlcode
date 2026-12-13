from pathlib import Path

VERSION = "0.6.0"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "scheme_catalog.json.gz"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "output"
SOURCE_FIELDS = ("eligibility", "exclusions", "description", "benefits", "documents_required", "application_process", "target_audience")
STRUCTURED_RULE_FIELDS = (
    "min_age", "max_age", "min_income", "max_income", "allowed_genders", "allowed_castes",
    "allowed_states", "allowed_occupations", "allowed_education", "allowed_marital_status",
    "disability_requirement", "disability_percentage_min", "residence_requirement",
    "allowed_father_occupations", "allowed_mother_occupations", "allowed_religions",
    "land_type_requirement", "orphan_requirement", "tribal_requirement", "minority_requirement",
    "senior_citizen_requirement", "widow_requirement", "bank_account_required", "aadhaar_required",
    "allowed_ration_card_types", "min_education_level", "mutually_exclusive_with",
)
CHECKPOINT_EVERY = 50
RETRY_LIMIT = 2
