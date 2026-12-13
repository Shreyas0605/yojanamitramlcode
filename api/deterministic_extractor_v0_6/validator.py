from __future__ import annotations
from .types import SOURCE_CLASSES, CONDITION_KINDS, ATTRIBUTE_STATUSES, REVIEW_STATUSES

REQUIRED={"condition_id","scheme_id","source_field","source_sentence","condition_text","source_classification","condition_kind","attributes","logic_group","review_status","review_required"}

def validate_condition(c: dict) -> list[str]:
    errors=[]
    missing=REQUIRED-set(c)
    if missing: errors.append("missing_fields:"+",".join(sorted(missing)))
    if c.get("source_classification") not in SOURCE_CLASSES: errors.append("invalid_source_classification")
    if c.get("condition_kind") not in CONDITION_KINDS: errors.append("invalid_condition_kind")
    if c.get("review_status") not in REVIEW_STATUSES: errors.append("invalid_review_status")
    if not isinstance(c.get("review_required"),bool): errors.append("review_required_not_boolean")
    if not str(c.get("source_sentence") or "").strip(): errors.append("missing_source_evidence")
    if not str(c.get("condition_text") or "").strip(): errors.append("missing_condition_text")
    if not isinstance(c.get("attributes"),list): errors.append("attributes_not_list")
    for a in c.get("attributes",[]):
        if a.get("status") not in ATTRIBUTE_STATUSES: errors.append("invalid_attribute_status")
        if not str(a.get("attribute_key") or ""): errors.append("missing_attribute_key")
    if c.get("value") is not None and c.get("operator") is None: errors.append("value_without_operator")
    return errors

def validate_statement(s: dict) -> list[str]:
    errors=[]
    if s.get("source_classification") not in SOURCE_CLASSES: errors.append("invalid_source_classification")
    if not s.get("source_text"): errors.append("missing_source_text")
    if not isinstance(s.get("condition_ids"),list): errors.append("condition_ids_not_list")
    return errors
