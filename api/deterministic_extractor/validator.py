"""Structural, provenance and contradiction-risk validators."""
from __future__ import annotations
import re

REQUIRED_CONDITION_KEYS={"condition_id","scheme_id","source_field","source_sentence","source_sentence_index","condition_text","kind","attribute_mapping","operator","value","negated","logic_group","extraction_method","confidence","status","review_required"}

def validate_condition(c):
    errors=[]
    missing=REQUIRED_CONDITION_KEYS-set(c)
    if missing: errors.append("missing_keys:"+",".join(sorted(missing)))
    if not str(c.get("source_sentence") or "").strip(): errors.append("missing_source_evidence")
    if not str(c.get("condition_text") or "").strip(): errors.append("missing_condition_text")
    key=(c.get("attribute_mapping") or {}).get("attribute_key")
    if key and not re.fullmatch(r"(?:x_)?[a-z][a-z0-9_]*",key): errors.append("invalid_attribute_key")
    if c.get("value") is not None and c.get("operator") is None: errors.append("value_without_operator")
    if c.get("status")=="approved" and c.get("review_required"): errors.append("approved_but_review_required")
    return errors\n