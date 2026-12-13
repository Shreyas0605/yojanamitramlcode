"""
Formal JSON Schemas.

MODEL_OUTPUT_SCHEMA: what the LLM must return (strict; non-recursive so every provider's structured-output mode
accepts it: the logic tree is a flat list of nodes {node_id, op, children}).
RECORD_SCHEMA: the final per-scheme record written by the pipeline (offsets, statuses, coverage, quality).
"""
from __future__ import annotations

OPERATORS = ["equals", "not_equals", "in", "not_in", "greater_than", "greater_than_or_equal", "less_than",
             "less_than_or_equal", "between", "is_true", "is_false", "exists", "not_exists"]
CONDITION_TYPES = ["inclusion", "exclusion", "exception", "priority"]
STATEMENT_LABELS = ["eligibility_condition", "exclusion", "exception", "priority", "document", "application_instruction",
                    "benefit", "post_approval_obligation", "description", "ambiguous", "irrelevant"]
UNITS = ["years", "months", "days", "INR", "INR_per_year", "INR_per_month", "acres", "hectares", "percent", "count",
         "kilometres", "other"]
APPLIES_TO = ["applicant", "household", "parent", "spouse", "child", "organisation", "other_person"]
DATA_TYPES = ["boolean", "integer", "number", "enum", "text", "date"]
LOGIC_OPS = ["AND", "OR", "NOT"]

_VALUE = {"anyOf": [{"type": "number"}, {"type": "string"}, {"type": "boolean"}, {"type": "null"},
                    {"type": "array", "items": {"anyOf": [{"type": "number"}, {"type": "string"}]}}]}
_STR_OR_NULL = {"type": ["string", "null"]}


def _obj(props: dict, required=None) -> dict:
    return {"type": "object", "properties": props, "required": required or list(props), "additionalProperties": False}


_ITEM_LIST = {"type": "array", "items": _obj({"statement_ids": {"type": "array", "items": {"type": "string"}},
                                             "text": {"type": "string"}})}

MODEL_OUTPUT_SCHEMA = _obj({
    "statement_labels": {"type": "array", "items": _obj({
        "statement_id": {"type": "string"}, "label": {"type": "string", "enum": STATEMENT_LABELS}})},
    "conditions": {"type": "array", "items": _obj({
        "id": {"type": "string"},
        "type": {"type": "string", "enum": CONDITION_TYPES},
        "statement_ids": {"type": "array", "items": {"type": "string"}},
        "evidence_quote": {"type": "string"},
        "condition_text": {"type": "string"},
        "attribute_key": {"type": "string"},
        "attribute_reason": {"type": "string"},
        "operator": {"type": "string", "enum": OPERATORS},
        "value": _VALUE,
        "unit": {"type": ["string", "null"], "enum": UNITS + [None]},
        "negated": {"type": "boolean"},
        "applies_to": {"type": "string", "enum": APPLIES_TO},
        "time_reference": _STR_OR_NULL,
        "confidence": {"type": "number"},
        "ambiguity": _STR_OR_NULL})},
    "logic_nodes": {"type": "array", "items": _obj({
        "node_id": {"type": "string"}, "op": {"type": "string", "enum": LOGIC_OPS},
        "children": {"type": "array", "items": {"type": "string"}}})},
    "logic_root": _STR_OR_NULL,
    "custom_attribute_proposals": {"type": "array", "items": _obj({
        "key": {"type": "string"}, "display_name": {"type": "string"}, "definition": {"type": "string"},
        "data_type": {"type": "string", "enum": DATA_TYPES},
        "values": {"type": "array", "items": {"type": "string"}},
        "unit": {"type": ["string", "null"]},
        "synonyms": {"type": "array", "items": {"type": "string"}},
        "related_but_distinct": {"type": "array", "items": {"type": "string"}},
        "verification": {"type": "string"},
        "confidence": {"type": "number"}})},
    "documents": _ITEM_LIST,
    "application_requirements": _ITEM_LIST,
    "benefits": _ITEM_LIST,
    "post_approval_obligations": _ITEM_LIST,
    "unresolved_items": {"type": "array", "items": _obj({
        "statement_ids": {"type": "array", "items": {"type": "string"}}, "reason": {"type": "string"}})},
})

GAP_REVIEW_SCHEMA = _obj({
    "findings": {"type": "array", "items": _obj({
        "statement_id": {"type": "string"},
        "verdict": {"type": "string", "enum": ["already_covered", "not_a_condition", "missing_condition", "ambiguous"]},
        "explanation": {"type": "string"}})},
    "new_conditions": MODEL_OUTPUT_SCHEMA["properties"]["conditions"],
    "new_custom_attribute_proposals": MODEL_OUTPUT_SCHEMA["properties"]["custom_attribute_proposals"],
})

REVIEW_SCHEMA = _obj({
    "verdict": {"type": "string", "enum": ["accept", "issues_found"]},
    "issues": {"type": "array", "items": _obj({
        "kind": {"type": "string", "enum": ["omission", "unsupported", "wrong_attribute", "wrong_operator_or_value",
                                            "wrong_logic", "wrong_negation", "misclassified", "other"]},
        "condition_ids": {"type": "array", "items": {"type": "string"}},
        "statement_ids": {"type": "array", "items": {"type": "string"}},
        "severity": {"type": "string", "enum": ["high", "medium", "low"]},
        "explanation": {"type": "string"}})},
})

LOGIC_SCHEMA = _obj({
    "logic_nodes": MODEL_OUTPUT_SCHEMA["properties"]["logic_nodes"],
    "logic_root": _STR_OR_NULL,
})

BLIND_REVIEW_SCHEMA = _obj({
    "requirements": {"type": "array", "items": _obj({
        "statement_ids": {"type": "array", "items": {"type": "string"}},
        "kind": {"type": "string", "enum": CONDITION_TYPES},
        "requirement": {"type": "string"}})},
})

RECORD_SCHEMA = {
    "type": "object",
    "required": ["scheme_id", "scheme_name", "extraction_version", "extraction_status", "conditions", "logic_tree",
                 "custom_attribute_proposals", "exclusions", "exceptions", "priorities", "documents",
                 "application_requirements", "benefits", "unresolved_items", "coverage", "quality", "provenance"],
    "properties": {
        "scheme_id": {"type": "integer"}, "scheme_name": {"type": "string"},
        "extraction_version": {"type": "string"},
        "extraction_status": {"type": "string", "enum": ["completed", "needs_review", "failed"]},
        "conditions": {"type": "array", "items": {
            "type": "object",
            "required": ["condition_id", "condition_type", "source_section", "source_text", "source_start", "source_end",
                         "statement_ids", "condition_text", "attribute_key", "attribute_status", "operator", "value",
                         "unit", "negated", "applies_to", "logic_group_id", "confidence", "ambiguity", "evidence_status"],
            "properties": {
                "condition_id": {"type": "string"}, "condition_type": {"enum": CONDITION_TYPES},
                "source_section": {"type": ["string", "null"]}, "source_text": {"type": "string"},
                "source_start": {"type": ["integer", "null"]}, "source_end": {"type": ["integer", "null"]},
                "statement_ids": {"type": "array"}, "condition_text": {"type": "string"},
                "attribute_key": {"type": "string"},
                "attribute_status": {"enum": ["existing_standard", "existing_custom", "proposed", "unresolved"]},
                "operator": {"enum": OPERATORS}, "unit": {"type": ["string", "null"]}, "negated": {"type": "boolean"},
                "applies_to": {"enum": APPLIES_TO}, "logic_group_id": {"type": ["string", "null"]},
                "confidence": {"type": "number"}, "ambiguity": {"type": ["string", "null"]},
                "evidence_status": {"enum": ["verified", "not_found", "missing"]}}}},
        "logic_tree": {"type": ["object", "null"]},
        "coverage": {"type": "object"}, "quality": {"type": "object"}, "provenance": {"type": "object"},
    },
}
