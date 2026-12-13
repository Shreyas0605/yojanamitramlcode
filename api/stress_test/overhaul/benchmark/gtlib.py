"""Shared helpers for authoring the extended extraction ground truth.

Only used by build_extended_gt.py / build_original_supplement.py. Pure data helpers:
no imports from the extraction pipeline.
"""
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "instance" / "yojanamitra.db"

SECTIONS = ("description", "eligibility", "exclusions", "benefits",
            "documents_required", "application_process", "target_audience")

TA_INDIVIDUAL = '[{"value": "individual", "label": "Individual"}]'
TA_FAMILY = '[{"value": "family", "label": "Family"}]'
TA_ORG = '[{"value": "organisation", "label": "Organisation"}]'


def clean(text):
    """Strip HTML tags and collapse whitespace (HTML entities are left untouched)."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def real_scheme(scheme_id):
    """Read one row of the `scheme` table READ-ONLY and return cleaned text fields."""
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        cols = ["id", "name", "category", "is_active"] + list(SECTIONS)
        row = con.execute(f"select {', '.join(cols)} from scheme where id = ?", (scheme_id,)).fetchone()
    finally:
        con.close()
    if row is None:
        raise KeyError(scheme_id)
    data = dict(zip(cols, row))
    for s in SECTIONS:
        data[s] = clean(data[s])
    return data


_BOOL_TV = {"is_true": {"pass": True, "fail": False}, "is_false": {"pass": False, "fail": True}}


def cond(n, section, source_text, category, attr, op, value, *,
         intent, subject="applicant", polarity=None, rel="AND", mandatory=True,
         dyn=None, meaning=None, fallback=False, nature=None, qualifiers=None,
         applies_when=None, tv=None, notes="", alt=None, secondary=None):
    """Build one condition record. `n` is the condition number within the scheme."""
    if dyn is None:
        dyn = attr is None and not fallback
    if polarity is None:
        polarity = "negative" if rel == "NOT" else "positive"
    if nature is None:
        nature = "subjective" if fallback else "objective"
    if tv is None:
        if fallback:
            tv = {"pass": True, "fail": False}
        elif op in _BOOL_TV:
            tv = dict(_BOOL_TV[op])
        else:
            raise ValueError(f"test values required for condition {n} ({op})")
    rec = {
        "_n": n,
        "source_text": source_text,
        "section": section,
        "category": category,
        "mandatory": mandatory,
        "polarity": polarity,
        "logical_relationship": rel,
        "expected_attribute": attr,
        "dynamic_attribute_required": bool(dyn),
        "fallback_appropriate": bool(fallback),
        "expected_question_intent": intent,
        "expected_operator": None if fallback else op,
        "expected_value": None if fallback else value,
        "nature": nature,
        "subject": subject,
        "dynamic_meaning": meaning if dyn else None,
        "qualifiers": list(qualifiers or []),
        "applies_when": applies_when,
        "test_values": tv,
        "notes": notes,
    }
    if alt:
        rec["acceptable_alternatives"] = alt
    if secondary:
        rec["secondary_categories"] = list(secondary)
    return rec


def aw(attribute, operator, value):
    return {"attribute": attribute, "operator": operator, "value": value}


def ALL(*items):
    return {"op": "all", "items": list(items)}


def ANY(*items):
    return {"op": "any", "items": list(items)}


def finalize(scheme):
    """Assign condition ids and resolve integer references inside the logic tree."""
    code = scheme["scheme_code"]
    gt = []
    for c in scheme["ground_truth"]:
        c = dict(c)
        n = c.pop("_n")
        gt.append({"condition_id": f"{code}-C{n:02d}", **c})
    scheme["ground_truth"] = gt

    def resolve(node):
        if isinstance(node, int):
            return f"{code}-C{node:02d}"
        if isinstance(node, str):
            return node
        return {"op": node["op"], "items": [resolve(i) for i in node["items"]]}

    scheme["logic"] = resolve(scheme["logic"])
    scheme["logic_omitted"] = [f"{code}-C{n:02d}" if isinstance(n, int) else n
                               for n in scheme.get("logic_omitted", [])]
    return scheme
