"""Transparent phrase families; changes require benchmark updates."""
from .condition_detector import _STATE_NAMES, _CATEGORY_TERMS, _GENDER_TERMS, _OCC_TERMS, _EDU_TERMS, _DOC_TERMS

PATTERNS = {
    "state_names": list(_STATE_NAMES), "social_categories": list(_CATEGORY_TERMS),
    "gender_terms": list(_GENDER_TERMS), "occupation_terms": list(_OCC_TERMS),
    "education_terms": list(_EDU_TERMS), "document_terms": list(_DOC_TERMS),
    "logic_terms": ["and", "or", "unless", "except", "provided that", "subject to", "either", "neither"],
}\n