"""
Convert legacy structured `conditions` rows into requirement dicts + a logic tree.

The legacy rows are a flat list per scheme and their values are messy (free-text
occupations, "Class 8", caste names, ...). Conversion rules:

* JSON-encoded values are decoded (the old engine compared raw JSON strings).
* Values that map onto the canonical vocabulary become deterministic requirements.
* Values that can't be mapped become requirements that evaluate to UNKNOWN and are
  flagged `needs_review` + not askable: they never cause a rejection and never turn
  into a poorly-worded question; instead the scheme is queued for full-text AI review.
* Conditions on the same field with positive operators (eq / one_of) are OR-ed
  (e.g. several states); bounds and negative operators are AND-ed; fields are AND-ed.
* `hard` -> mandatory, `soft` -> optional (display only), `acquirable` -> mandatory but
  flagged as something the user can obtain (e.g. a bank account).
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from .attributes import (EDUCATION_LEVEL, REGISTRY, STATIC, Attr, InvalidValue, _key, normalize)

POSITIVE_OPS = {"eq", "in", "one_of", "boolean"}
SKIP_VALUES = {"all", "any", "none", "null", "", "na", "n/a", "everyone", "all categories", "both",
               "all india", "pan india", "pan-india", "all states", "all states and uts", "all states uts",
               "across india", "nationwide", "all over india", "whole of india", "entire india"}

FIELD_TO_ATTR = {
    "state": "state", "category": "social_category", "age": "age", "education_level": "education_level",
    "annual_income": "annual_family_income", "gender": "gender", "is_student": "is_student",
    "is_farmer": "is_farmer", "is_citizen": "is_citizen", "is_construction_worker": "is_construction_worker",
    "is_self_employed": "is_self_employed", "is_disabled": "is_disabled", "land_ownership_size": "land_size_acres",
    "disability_percentage": "disability_percentage", "is_bpl": "is_bpl", "marital_status": "marital_status",
    "is_pensioner": "is_pensioner", "is_tribal": "is_tribal", "is_industrial_worker": "is_industrial_worker",
    "is_landless": "is_landless", "loan_default_history": "loan_default_history",
    "residence_type": "residence_area", "num_daughters": "num_daughters", "is_widow": "is_widow",
    "is_rural": "is_rural", "has_bank_account": "has_bank_account", "is_minority": "is_minority",
    "has_aadhaar": "has_aadhaar", "religion": "religion", "is_urban": "is_urban",
    "is_school_dropout": "is_school_dropout", "has_pucca_house": "has_pucca_house",
    "has_ration_card": "has_ration_card", "is_orphan": "is_orphan", "ration_card_type": "ration_card_type",
    "has_income_cert": "has_income_certificate", "has_vending_certificate": "has_vending_certificate",
    "is_first_gen_student": "is_first_gen_student", "occupation": "occupation", "residence": "residence_area",
}

# Occupation values that correspond to a dedicated boolean attribute.
OCCUPATION_FLAGS = {
    "farmer": "is_farmer", "construction_worker": "is_construction_worker", "fisherman": "is_fisherman",
    "unemployed": "is_unemployed", "government_employee": "is_government_employee", "student": "is_student",
    "artisan": "is_artisan", "weaver": "is_weaver", "street_vendor": "is_street_vendor",
    "agricultural_labourer": "is_agricultural_labourer", "daily_wage_worker": "is_daily_wage_worker",
    "self_employed": "is_self_employed",
}
OCCUPATION_EXTRA = {
    "artist": "is_artist", "folk artist": "is_artist", "artists": "is_artist",
    "building construction worker": "is_construction_worker", "building worker": "is_construction_worker",
    "construction workers": "is_construction_worker", "industrial worker": "is_industrial_worker",
    "industrial_worker": "is_industrial_worker", "factory worker": "is_industrial_worker",
    "fish farmer": "is_fisherman", "fishermen": "is_fisherman", "inland fisheries": "is_fisherman",
    "unorganized worker": "is_daily_wage_worker", "unorganised worker": "is_daily_wage_worker",
    "ex-serviceman": "is_ex_serviceman_or_dependent", "ex serviceman": "is_ex_serviceman_or_dependent",
    "ex-servicemen": "is_ex_serviceman_or_dependent", "government service": "is_government_employee",
    "employed": None,  # handled as employment, ambiguous -> review
}

CATEGORY_EXTRA = {
    "ews": ("is_ews", True), "economically weaker section": ("is_ews", True),
    "ex-servicemen": ("is_ex_serviceman_or_dependent", True), "ex-serviceman": ("is_ex_serviceman_or_dependent", True),
    "minority": ("is_minority", True), "bpl": ("is_bpl", True), "pwd": ("is_disabled", True),
    "divyang": ("is_disabled", True), "disabled": ("is_disabled", True), "tribal": ("is_tribal", True),
}

_CLASS_RE = re.compile(r"^(?:class|std|standard|grade)?\s*(\d{1,2})(?:st|nd|rd|th)?\s*(?:class|std|standard|grade|pass|passed)?$")


def _decode(raw: Any) -> Any:
    if raw is None:
        return None
    if not isinstance(raw, str):
        return raw
    s = raw.strip()
    if s in ("None", "null", ""):
        return None
    try:
        return json.loads(s)
    except Exception:
        return s


def _skip_value(v: Any) -> bool:
    if v is None:
        return True
    if isinstance(v, str) and _key(v) in SKIP_VALUES:
        return True
    if isinstance(v, list):
        vals = [x for x in v if not (isinstance(x, str) and _key(x) in SKIP_VALUES)]
        return len(vals) == 0
    return False


def _education_value(v: Any) -> Optional[str]:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        n = int(v)
        if float(v) != n or not 1 <= n <= 12:
            return None
        v = str(n)
    k = _key(v)
    m = _CLASS_RE.match(k)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 5:
            return "primary"
        if 6 <= n <= 8:
            return "upper_primary"
        if 9 <= n <= 10:
            return "secondary"
        if 11 <= n <= 12:
            return "higher_secondary"
        return None
    k = k.replace("post_graduate", "postgraduate").replace("_", " ")
    k = re.sub(r"\b(pass|passed|standard|std)\b", "", k).strip()
    try:
        return normalize(STATIC["education_level"], k)
    except InvalidValue:
        return None


def _describe(attr: Attr, op: str, value: Any, kind: str = "inclusion") -> str:
    lab = attr.label
    def fmt(x):
        if attr.options:
            if isinstance(x, list):
                return ", ".join(attr.option_label(i) for i in x)
            return attr.option_label(x)
        if isinstance(x, list):
            return ", ".join(str(i) for i in x)
        if isinstance(x, float) and x.is_integer():
            return f"{int(x):,}"
        if isinstance(x, (int, float)):
            return f"{x:,}"
        return str(x)
    if op == "is_true":
        s = f"Must be: {lab}"
    elif op == "is_false":
        s = f"Must not be: {lab}"
    elif op == "eq":
        s = f"{lab} must be {fmt(value)}"
    elif op == "neq":
        s = f"{lab} must not be {fmt(value)}"
    elif op == "in":
        s = f"{lab} must be one of: {fmt(value)}"
    elif op == "not_in":
        s = f"{lab} must not be any of: {fmt(value)}"
    elif op == "gte":
        s = f"{lab} must be at least {fmt(value)}"
    elif op == "gt":
        s = f"{lab} must be more than {fmt(value)}"
    elif op == "lte":
        s = f"{lab} must be at most {fmt(value)}"
    elif op == "lt":
        s = f"{lab} must be less than {fmt(value)}"
    elif op == "between":
        s = f"{lab} must be between {fmt(value[0])} and {fmt(value[1])}"
    else:
        s = f"{lab} {op} {fmt(value)}"
    if attr.unit and op in ("gte", "gt", "lte", "lt", "between"):
        s += f" {attr.unit}"
    return s


class _Builder:
    def __init__(self, scheme_id: int):
        self.scheme_id = scheme_id
        self.reqs: dict[str, dict] = {}
        self.groups: dict[str, list] = {}     # group key -> list of req ids (OR group)
        self.ands: list[str] = []             # req ids AND-ed at root

    def add(self, cond, attr_id: str, op: str, value: Any, *, kind="inclusion", positive_group: Optional[str] = None,
            askable=True, needs_review=False, description=None):
        attr = REGISTRY.get(attr_id)
        rid = f"S{str(cond.id)[:8]}_{len(self.reqs)}"
        ctype = (cond.condition_type or "hard").lower()
        req = {
            "id": rid, "attribute": attr_id, "operator": op, "value": value, "kind": kind,
            "mandatory": ctype != "soft", "acquirable": ctype == "acquirable", "source": "structured",
            "structured_ids": [str(cond.id)], "evidence": (cond.source_fragment or "")[:400],
            "askable": askable, "needs_review": needs_review, "user_answerable": True,
            "category": attr.category if attr else "other",
            "description": description or (_describe(attr, op, value, kind) if attr else f"{cond.field} {op} {value}"),
        }
        self.reqs[rid] = req
        if not req["mandatory"]:
            return rid
        if positive_group:
            self.groups.setdefault(positive_group, []).append(rid)
        else:
            self.ands.append(rid)
        return rid

    def tree(self) -> dict:
        items = [{"req": r} for r in self.ands]
        for g, rids in self.groups.items():
            if len(rids) == 1:
                items.append({"req": rids[0]})
            else:
                items.append({"op": "any", "items": [{"req": r} for r in rids]})
        return {"op": "all", "items": items}


def _review(b: _Builder, cond, attr_id: str, op: str, value: Any, group: Optional[str]):
    """Add an un-mappable condition: evaluates UNKNOWN, never asked, never rejects."""
    b.add(cond, attr_id, op, value, positive_group=group, askable=False, needs_review=True,
          description=f"{(cond.source_fragment or '').strip()[:160] or (cond.field + ' ' + str(value))} (to be verified)")


def build_structured(scheme_id: int, conditions: list) -> dict:
    """Return {"requirements": {...}, "logic": tree, "needs_review": bool} for a scheme."""
    b = _Builder(scheme_id)
    for cond in conditions:
        # A legacy extractor once inferred caste eligibility from scheme titles
        # (for example, treating a scholarship title as SC-only). Titles are not
        # evidence of eligibility; only explicit source text may create a rule.
        if (cond.source_fragment or "").strip().lower() == "title_inference":
            continue
        field = (cond.field or "").strip()
        op_raw = (cond.operator or "eq").strip().lower()
        value = _decode(cond.value)
        attr_id = FIELD_TO_ATTR.get(field)
        if attr_id is None:
            continue
        attr = STATIC.get(attr_id)
        op = {"one_of": "in", "not_one_of": "not_in", "boolean": "eq"}.get(op_raw, op_raw)
        positive = op in ("eq", "in")
        group = field if positive else None

        if op in ("exists", "not_exists"):
            # "must have some value" is not an eligibility constraint
            continue
        if _skip_value(value):
            continue
        if isinstance(value, list) and len(value) == 1:
            value = value[0]

        # ---------------------------------------------------------- booleans
        if attr.type == "bool":
            if isinstance(value, list):
                if set(value) >= {True, False}:
                    continue
                value = value[0]
            try:
                bv = normalize(attr, value)
            except InvalidValue:
                # e.g. loan_default_history neq "NPA" => must not be a defaulter
                if field == "loan_default_history" and op == "neq":
                    b.add(cond, attr_id, "is_false", None)
                else:
                    _review(b, cond, attr_id, op, value, None)
                continue
            if op == "neq":
                bv = not bv
            elif op not in ("eq", "in"):
                _review(b, cond, attr_id, op, value, None)
                continue
            b.add(cond, attr_id, "is_true" if bv else "is_false", None)
            continue

        # ---------------------------------------------------------- numbers
        if attr.type in ("int", "float"):
            if op not in ("gt", "gte", "lt", "lte", "eq", "neq", "between"):
                _review(b, cond, attr_id, op, value, None)
                continue
            try:
                num = float(value) if op != "between" else [float(x) for x in value]
            except (TypeError, ValueError):
                _review(b, cond, attr_id, op, value, None)
                continue
            b.add(cond, attr_id, op, num)
            continue

        # ---------------------------------------------------------- occupation
        if field == "occupation":
            vals = value if isinstance(value, list) else [value]
            for v in vals:
                k = _key(v).replace("_", " ")
                flag = None
                try:
                    occ = normalize(attr, v)
                    flag = OCCUPATION_FLAGS.get(occ)
                except InvalidValue:
                    occ = None
                if flag is None:
                    flag = OCCUPATION_EXTRA.get(k)
                if flag:
                    if op in ("eq", "in"):
                        b.add(cond, flag, "is_true", None, positive_group="occupation")
                    elif op in ("neq", "not_in"):
                        b.add(cond, flag, "is_false", None)
                    else:
                        _review(b, cond, "occupation", op, v, None)
                else:
                    _review(b, cond, "occupation", op, v, "occupation" if op in ("eq", "in") else None)
            continue

        # ---------------------------------------------------------- social category
        if field == "category":
            vals = value if isinstance(value, list) else [value]
            mapped, extra, unmapped = [], [], []
            for v in vals:
                k = _key(v)
                if k in CATEGORY_EXTRA:
                    extra.append(CATEGORY_EXTRA[k])
                    continue
                try:
                    mapped.append(normalize(attr, v))
                except InvalidValue:
                    unmapped.append(v)
            if op in ("eq", "in"):
                if mapped:
                    b.add(cond, "social_category", "in", sorted(set(mapped)), positive_group="category")
                for a, bv in extra:
                    b.add(cond, a, "is_true" if bv else "is_false", None, positive_group="category")
                for v in unmapped:
                    _review(b, cond, "social_category", "eq", v, "category")
            elif op in ("neq", "not_in"):
                if mapped:
                    b.add(cond, "social_category", "not_in", sorted(set(mapped)))
                for a, bv in extra:
                    b.add(cond, a, "is_false" if bv else "is_true", None)
                for v in unmapped:
                    _review(b, cond, "social_category", "neq", v, None)
            else:
                _review(b, cond, "social_category", op, value, None)
            continue

        # ---------------------------------------------------------- residence (mixed semantics)
        if field in ("residence", "residence_type"):
            vals = value if isinstance(value, list) else [value]
            for v in vals:
                k = _key(v)
                if k == "india":
                    # "resident of India": having a state of residence in India establishes it
                    if op in ("eq", "in"):
                        b.add(cond, "state", "exists", None, positive_group=field + "_india",
                              description="Must live in India")
                    else:
                        _review(b, cond, "state", op, v, None)
                    continue
                target_attr = None
                tv = None
                for cand in ("residence_area", "state"):
                    try:
                        tv = normalize(STATIC[cand], v)
                        target_attr = cand
                        break
                    except InvalidValue:
                        continue
                if target_attr:
                    if op in ("eq", "in"):
                        b.add(cond, target_attr, "eq", tv, positive_group=field + "_" + target_attr)
                    elif op in ("neq", "not_in"):
                        b.add(cond, target_attr, "neq", tv)
                    else:
                        _review(b, cond, target_attr, op, v, None)
                else:
                    _review(b, cond, "residence_area", op, v, field if op in ("eq", "in") else None)
            continue

        # ---------------------------------------------------------- education
        if attr_id == "education_level":
            vals = value if isinstance(value, list) else [value]
            levels = [_education_value(v) for v in vals]
            if any(l is None for l in levels):
                _review(b, cond, attr_id, op, value, group)
                continue
            if op in ("eq", "in"):
                b.add(cond, attr_id, "in", sorted(set(levels)), positive_group=group)
            elif op in ("neq", "not_in"):
                b.add(cond, attr_id, "not_in", sorted(set(levels)))
            elif op in ("gt", "gte", "lt", "lte") and len(levels) == 1:
                b.add(cond, attr_id, op, levels[0])
            else:
                _review(b, cond, attr_id, op, value, None)
            continue

        # ---------------------------------------------------------- other enums
        if attr.type == "enum":
            vals = value if isinstance(value, list) else [value]
            norm, bad = [], []
            for v in vals:
                try:
                    norm.append(normalize(attr, v))
                except InvalidValue:
                    bad.append(v)
            if attr_id == "gender" and set(norm) >= {"male", "female"} and op in ("eq", "in"):
                continue  # "male or female" == no gender restriction
            if not norm:
                _review(b, cond, attr_id, op, value, group)
                continue
            if op in ("eq", "in"):
                b.add(cond, attr_id, "in", sorted(set(norm)), positive_group=group)
                for v in bad:
                    _review(b, cond, attr_id, "eq", v, group)
            elif op in ("neq", "not_in"):
                b.add(cond, attr_id, "not_in", sorted(set(norm)))
                for v in bad:
                    _review(b, cond, attr_id, "neq", v, None)
            else:
                _review(b, cond, attr_id, op, value, None)
            continue

        _review(b, cond, attr_id, op, value, group)

    needs_review = any(r.get("needs_review") and r.get("mandatory") for r in b.reqs.values())
    return {"requirements": b.reqs, "logic": b.tree(), "needs_review": needs_review}
