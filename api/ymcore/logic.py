"""
Three-valued (Kleene) evaluation of scheme requirements.

    compare(...)           -> True / False / None (None = cannot be decided)
    evaluate_requirement() -> MET / NOT_MET / UNKNOWN / NA
    evaluate_tree()        -> MET / NOT_MET / UNKNOWN for an all/any logic tree

UNKNOWN IS NOT ELIGIBLE. UNKNOWN IS NOT INELIGIBLE. Missing information always
propagates as UNKNOWN; it is never coerced into a pass or a fail.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Callable, Optional

from .attributes import (BOOL, DATE, ENUM, FLOAT, INT, MULTI, TEXT, CATEGORY_AMBIGUOUS_FOR, CATEGORY_SATISFIES,
                         INCOME_SLAB_RANGE, REGISTRY, Attr, InvalidValue, _key, normalize)

MET, NOT_MET, UNKNOWN, NA = "met", "not_met", "unknown", "na"

OPERATORS = {"eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte", "between", "is_true", "is_false",
             "exists", "not_exists", "contains_any", "contains_all", "not_contains"}
NUMERIC_OPS = {"gt", "gte", "lt", "lte", "between"}


class _NotApplicable:
    """Value of an attribute that does not apply to this user (e.g. current_course when not studying)."""
    _inst = None

    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
        return cls._inst

    def __repr__(self):
        return "NOT_APPLICABLE"


NOT_APPLICABLE = _NotApplicable()
_NEGATIVE_OPS = {"neq", "not_in", "not_contains", "is_false", "not_exists"}


@dataclass(frozen=True)
class Interval:
    """A numeric value known only to lie within [lo, hi] (hi None = unbounded)."""
    lo: float
    hi: Optional[float]


def income_interval_from_slab(slab: str) -> Optional[Interval]:
    r = INCOME_SLAB_RANGE.get(slab)
    return Interval(r[0], r[1]) if r else None


# --------------------------------------------------------------------------- #
# Target-value normalisation
# --------------------------------------------------------------------------- #
class UnrecognisedTarget(Exception):
    """The requirement's expected value can't be mapped onto the attribute's vocabulary."""


def _norm_target(attr: Attr, v: Any):
    try:
        out = normalize(attr, v)
    except InvalidValue as e:
        raise UnrecognisedTarget(str(e))
    if out is None:
        raise UnrecognisedTarget("empty target")
    return out


def _as_list(v: Any) -> list:
    if isinstance(v, (list, tuple, set)):
        return list(v)
    return [v]


def _num(v: Any) -> float:
    if isinstance(v, bool):
        raise UnrecognisedTarget("boolean is not a number")
    try:
        return float(v)
    except (TypeError, ValueError):
        raise UnrecognisedTarget(f"not a number: {v!r}")


# --------------------------------------------------------------------------- #
# Comparison
# --------------------------------------------------------------------------- #
def _cmp_num(x: float, op: str, t) -> bool:
    if op == "gt":
        return x > t
    if op == "gte":
        return x >= t
    if op == "lt":
        return x < t
    if op == "lte":
        return x <= t
    if op == "eq":
        return abs(x - t) < 1e-9
    if op == "neq":
        return abs(x - t) >= 1e-9
    raise UnrecognisedTarget(op)


def _cmp_interval(iv: Interval, op: str, target) -> Optional[bool]:
    """Decide a numeric comparison for a value known only as an interval."""
    if op == "between":
        lo, hi = target
        return _and(_cmp_interval(iv, "gte", lo), _cmp_interval(iv, "lte", hi))
    hi = iv.hi if iv.hi is not None else float("inf")
    a, b = _cmp_num(iv.lo, op, target), _cmp_num(hi, op, target)
    if a and b:
        return True
    if not a and not b:
        # both extremes fail; for monotone operators that means every value fails
        if op in ("gt", "gte", "lt", "lte"):
            return False
        return None
    return None


def _and(a: Optional[bool], b: Optional[bool]) -> Optional[bool]:
    if a is False or b is False:
        return False
    if a is None or b is None:
        return None
    return True


def _between_target(target) -> tuple:
    if isinstance(target, dict):
        lo, hi = target.get("min"), target.get("max")
    else:
        t = _as_list(target)
        if len(t) != 2:
            raise UnrecognisedTarget("between needs [min, max]")
        lo, hi = t
    lo = _num(lo) if lo is not None else float("-inf")
    hi = _num(hi) if hi is not None else float("inf")
    return lo, hi


def compare(attr: Optional[Attr], user_value: Any, op: str, target: Any) -> Optional[bool]:
    """
    Compare a user's value against a requirement. Returns True/False when decidable and
    None when it cannot be decided (unknown user value or unrecognised target).
    """
    if user_value is NOT_APPLICABLE:
        # e.g. "must be enrolled in B.Tech" for someone who is not studying at all
        return op in _NEGATIVE_OPS
    if op == "exists":
        return None if user_value is None else True
    if op == "not_exists":
        return None if user_value is None else False
    if user_value is None or attr is None:
        return None
    try:
        return _compare_known(attr, user_value, op, target)
    except (UnrecognisedTarget, ValueError, KeyError, TypeError, IndexError):
        return None   # a malformed requirement can never decide anything (and never crash matching)


def _compare_known(attr: Attr, uv: Any, op: str, target: Any) -> Optional[bool]:
    t = attr.type
    if op == "is_true":
        op, target = "eq", True
    elif op == "is_false":
        op, target = "eq", False

    # ---------------------------------------------------------------- boolean
    if t == BOOL:
        if op in ("eq", "neq"):
            tv = _norm_target(attr, target)
            res = (bool(uv) == tv)
            return res if op == "eq" else not res
        if op in ("in", "not_in"):
            tvs = {_norm_target(attr, x) for x in _as_list(target)}
            res = bool(uv) in tvs
            return res if op == "in" else not res
        raise UnrecognisedTarget(f"{op} on boolean")

    # ---------------------------------------------------------------- numeric
    if t in (INT, FLOAT):
        # In Python, bool is a subclass of int (float(True) == 1.0). Treating a
        # malformed yes/no answer as a numeric fact can silently satisfy a
        # threshold such as annual_income <= 100000. Keep it undecidable.
        if isinstance(uv, bool):
            return None
        if op == "between":
            lo, hi = _between_target(target)
            if isinstance(uv, Interval):
                return _cmp_interval(uv, "between", (lo, hi))
            return lo <= float(uv) <= hi
        if op in ("in", "not_in"):
            vals = [_num(x) for x in _as_list(target)]
            if isinstance(uv, Interval):
                return None
            res = any(abs(float(uv) - v) < 1e-9 for v in vals)
            return res if op == "in" else not res
        tv = _num(target)
        if isinstance(uv, Interval):
            return _cmp_interval(uv, op, tv)
        return _cmp_num(float(uv), op, tv)

    # ---------------------------------------------------------------- dates
    if t == DATE:
        if op == 'between':
            bounds = [target.get('min'), target.get('max')] if isinstance(target, dict) else _as_list(target)
            if len(bounds) != 2:
                raise UnrecognisedTarget('date range requires two bounds')
            lo, hi = [_norm_target(attr, bound) for bound in bounds]
            if str(lo) > str(hi):
                raise UnrecognisedTarget('date range bounds are reversed')
            return str(lo) <= str(uv) <= str(hi)
        if op in ('in', 'not_in'):
            values = {_norm_target(attr, value) for value in _as_list(target)}
            found = uv in values
            return found if op == 'in' else not found
        tv = _norm_target(attr, target)
        a, b = str(uv), str(tv)
        if op == "eq":
            return a == b
        if op == "neq":
            return a != b
        if op in ("gt", "gte", "lt", "lte"):
            return {"gt": a > b, "gte": a >= b, "lt": a < b, "lte": a <= b}[op]
        raise UnrecognisedTarget(op)

    # ---------------------------------------------------------------- multi-select
    if t == MULTI:
        have = set(uv or [])
        tvs = {_norm_target(attr, [x])[0] if attr.options else _key(x) for x in _as_list(target)}
        if op in ("contains_any", "in", "eq"):
            if have & tvs:
                return True
            return None  # absence from a self-declared list is not proof of absence
        if op == "contains_all":
            return True if tvs <= have else None
        if op in ("not_contains", "not_in", "neq"):
            return False if have & tvs else None
        raise UnrecognisedTarget(op)

    # ---------------------------------------------------------------- free text
    if t == TEXT:
        targets = [_key(x) for x in _as_list(target) if x is not None]
        u = _key(uv)
        hit = u in targets
        if op in ("eq", "in", "contains_any"):
            return True if hit else None     # textual mismatch is not conclusive
        if op in ("neq", "not_in", "not_contains"):
            return False if hit else None
        raise UnrecognisedTarget(op)

    # ---------------------------------------------------------------- enums
    if t == ENUM:
        if op in NUMERIC_OPS:
            if not attr.ordinal:
                raise UnrecognisedTarget(f"{op} on unordered enum")
            ur = attr.ordinal.get(uv)
            if ur is None:
                return None
            if op == "between":
                lo, hi = _as_list(target) if not isinstance(target, dict) else (target.get("min"), target.get("max"))
                lo_r = attr.ordinal[_norm_target(attr, lo)] if lo is not None else float("-inf")
                hi_r = attr.ordinal[_norm_target(attr, hi)] if hi is not None else float("inf")
                return lo_r <= ur <= hi_r
            tr = attr.ordinal.get(_norm_target(attr, target))
            if tr is None:
                raise UnrecognisedTarget("target outside ordinal scale")
            return _cmp_num(ur, op, tr)

        tvs, unrecognised = [], 0
        for x in _as_list(target):
            try:
                tvs.append(_norm_target(attr, x))
            except UnrecognisedTarget:
                unrecognised += 1
        if not tvs:
            raise UnrecognisedTarget("no recognised target values")
        res = _enum_member(attr, uv, tvs)
        if res is False and unrecognised:
            res = None  # the user's value might be one of the values we couldn't map
        if op in ("eq", "in", "contains_any"):
            return res
        if op in ("neq", "not_in", "not_contains"):
            return None if res is None else (not res)
        raise UnrecognisedTarget(op)

    raise UnrecognisedTarget(f"type {t}")


def _enum_member(attr: Attr, uv: str, targets: list) -> Optional[bool]:
    if uv in targets:
        return True
    if attr.id == "social_category":
        for tv in targets:
            if uv in CATEGORY_SATISFIES.get(tv, ()):
                return True
        for tv in targets:
            if uv in CATEGORY_AMBIGUOUS_FOR.get(tv, ()):
                return None
    if uv == "other" and any(o.value == "other" for o in attr.options):
        # "Other" never proves a mismatch against a specific category we don't list.
        return None
    return False


# --------------------------------------------------------------------------- #
# Requirements
# --------------------------------------------------------------------------- #
@dataclass
class ReqOutcome:
    status: str
    attrs: list = field(default_factory=list)     # attributes this outcome depends on
    blocking_attr: Optional[str] = None           # the attribute that would resolve it (unknown)
    awaiting_scope: bool = False                 # ask applies_when before the dependent fact


Lookup = Callable[[str], tuple]   # attr_id -> (value_or_None, usable: bool)


def _compare_scope(attr_id: str, attr, v, usable: bool, op: str, target):
    """Scope applicability for a known district is conclusive (unlike free-text eligibility).

    District synonyms/containment count as a match. Unknown district values remain undecided.
    """
    if attr_id == "district" and usable and isinstance(v, str) and v.strip():
        u = _key(v)
        tvs = [_key(x) for x in _as_list(target) if x is not None]
        hit = u in tvs or any(u in t or t in u for t in tvs if u and t)
        if op in ("eq", "in", "contains_any"):
            return hit
        if op in ("neq", "not_in", "not_contains"):
            return not hit
    return compare(attr, v if usable else None, op, target)


def evaluate_requirement(req: dict, lookup: Lookup) -> ReqOutcome:
    """Evaluate one requirement dict against facts provided by `lookup`.

    A requirement the applicant cannot answer from their profile (user_answerable=false,
    subjective/procedural, '__condition__') is NOT "not applicable": it evaluates to UNKNOWN
    here and the pipeline asks it verbatim. Only applies_when can make a requirement NA."""
    aw = req.get("applies_when")
    if aw:
        aw_attr_id = REGISTRY.resolve(aw.get("attribute"))
        aw_attr = REGISTRY.get(aw_attr_id)
        v, usable = lookup(aw_attr_id)
        c = _compare_scope(aw_attr_id, aw_attr, v, usable, aw.get("operator", "eq"), aw.get("value"))
        if c is False:
            return ReqOutcome(NA, [aw_attr_id])
        if c is None:
            return ReqOutcome(UNKNOWN, [aw_attr_id], blocking_attr=aw_attr_id, awaiting_scope=True)

    if req.get('requires_source_clarification'):
        attr_id = REGISTRY.resolve(req.get('attribute'))
        return ReqOutcome(UNKNOWN, [attr_id], blocking_attr=attr_id)

    for sufficient in req.get('sufficient_profile_conditions') or []:
        proof = evaluate_requirement(sufficient, lookup)
        if proof.status == MET:
            return proof

    components = req.get('profile_components')
    if components:
        results = [evaluate_requirement(part, lookup) for part in components]
        attrs = list(dict.fromkeys(a for result in results for a in result.attrs))
        if any(result.status == NOT_MET for result in results):
            return ReqOutcome(NOT_MET, attrs)
        unknown = next((result for result in results if result.status == UNKNOWN), None)
        if unknown:
            return ReqOutcome(UNKNOWN, attrs, blocking_attr=unknown.blocking_attr)
        return ReqOutcome(MET, attrs)

    if req.get('age_reference_date'):
        dob, usable = lookup('date_of_birth')
        if not usable or not dob:
            return ReqOutcome(UNKNOWN, ['date_of_birth'], blocking_attr='date_of_birth')
        try:
            born = date.fromisoformat(str(dob))
            reference = date.fromisoformat(req['age_reference_date'])
        except (TypeError, ValueError):
            return ReqOutcome(UNKNOWN, ['date_of_birth'], blocking_attr='date_of_birth')
        if born > reference:
            return ReqOutcome(NOT_MET, ['date_of_birth'])
        years = reference.year - born.year - ((reference.month, reference.day) < (born.month, born.day))
        matched = compare(REGISTRY.get('age'), years, req.get('operator', 'eq'), req.get('value'))
        if matched is None:
            return ReqOutcome(UNKNOWN, ['date_of_birth'], blocking_attr='date_of_birth')
        passed = not matched if req.get('negate') else matched
        return ReqOutcome(MET if passed else NOT_MET, ['date_of_birth'])

    attr_id = REGISTRY.resolve(req.get("attribute"))
    if attr_id == "documents_available" and req.get("operator") in ("contains_any", "contains_all", "in", "eq"):
        return _documents_requirement(req, lookup)
    attr = REGISTRY.get(attr_id)
    v, usable = lookup(attr_id)
    op = req.get("operator", "eq")
    if req.get("is_scope"):
        c = _compare_scope(attr_id, attr, v, usable, op, req.get("value"))
    else:
        c = compare(attr, v if usable else None, op, req.get("value"))
    if c is None:
        for condition in req.get('fallback_met_if') or []:
            proof = evaluate_requirement(condition, lookup)
            if proof.status == MET:
                return proof
        return ReqOutcome(UNKNOWN, [attr_id], blocking_attr=attr_id)
    # `negate` (rule "must_not"): the applicant must NOT be in the described state.
    # `kind` (inclusion/exclusion) is only a display label.
    passed = (not c) if req.get("negate") else c
    return ReqOutcome(MET if passed else NOT_MET, [attr_id])


def _documents_requirement(req: dict, lookup: Lookup) -> ReqOutcome:
    """'Must hold document X' is decided by the per-document yes/no facts (has_caste_certificate, ...),
    which the document list establishes when ticked and the user can answer directly otherwise."""
    from .attributes import DOCUMENT_FLAGS, STATIC
    docs = STATIC["documents_available"]
    vals = req.get("value")
    vals = vals if isinstance(vals, list) else [vals]
    flags = []
    for v in vals:
        try:
            code = normalize(docs, [v])[0]
        except (InvalidValue, IndexError):
            return ReqOutcome(UNKNOWN, ["documents_available"], blocking_attr=None)
        flag = DOCUMENT_FLAGS.get(code)
        if flag is None:
            return ReqOutcome(UNKNOWN, ["documents_available"], blocking_attr=None)
        flags.append(flag)
    results = []
    for f in flags:
        v, usable = lookup(f)
        results.append((f, None if not usable or v is None else bool(v)))
    want_all = req.get("operator") == "contains_all"
    if want_all:
        c = False if any(r is False for _, r in results) else (True if all(r is True for _, r in results) else None)
    else:
        c = True if any(r is True for _, r in results) else (False if all(r is False for _, r in results) else None)
    attrs = [f for f, _ in results]
    if c is None:
        return ReqOutcome(UNKNOWN, attrs, blocking_attr=next(f for f, r in results if r is None))
    passed = (not c) if req.get("negate") else c
    return ReqOutcome(MET if passed else NOT_MET, attrs)


# --------------------------------------------------------------------------- #
# Logic trees: {"op": "all"|"any", "items": [node | {"req": id} | "id"]}
# --------------------------------------------------------------------------- #
def _req_id(node) -> Optional[str]:
    if isinstance(node, str):
        return node
    if isinstance(node, dict) and "req" in node:
        return node["req"]
    return None


def _eval_node(node, statuses: dict) -> str:
    """Truth table (NA = not applicable to this user, and therefore neutral):
         all: any NOT_MET -> NOT_MET; else any UNKNOWN -> UNKNOWN; else any MET -> MET; else NA
         any: any MET -> MET;         else any UNKNOWN -> UNKNOWN; else any NOT_MET -> NOT_MET; else NA
       A requirement id without a status is UNKNOWN (never silently satisfied)."""
    rid = _req_id(node)
    if rid is not None:
        return statuses.get(rid, UNKNOWN)
    vals = [_eval_node(it, statuses) for it in node.get("items") or []]
    if node.get("op") == "any":
        for v in (MET, UNKNOWN, NOT_MET):
            if v in vals:
                return v
        return NA
    for v in (NOT_MET, UNKNOWN, MET):
        if v in vals:
            return v
    return NA


def evaluate_tree(node, statuses: dict) -> str:
    """Root result; a tree with no applicable requirement at all imposes no restriction (MET)."""
    r = _eval_node(node, statuses)
    return MET if r == NA else r


def tree_requirement_ids(node) -> list:
    rid = _req_id(node)
    if rid is not None:
        return [rid]
    out = []
    for it in node.get("items") or []:
        out.extend(tree_requirement_ids(it))
    return out


def relevant_unknowns(node, statuses: dict) -> list:
    """
    Unknown requirements that can still influence the tree's result: those reachable from
    the root through UNKNOWN sub-trees only. A decided sub-tree (MET/NOT_MET) cannot be
    changed by its unknown members, so their answers would be pointless questions.
    """
    out: list = []

    def walk(n):
        rid = _req_id(n)
        if rid is not None:
            if statuses.get(rid, UNKNOWN) == UNKNOWN and rid not in out:
                out.append(rid)
            return
        if _eval_node(n, statuses) != UNKNOWN:
            return
        for it in n.get("items") or []:
            if _eval_node(it, statuses) == UNKNOWN:
                walk(it)

    walk(node)
    return out


def failing_requirements(node, statuses: dict) -> list:
    """Requirements responsible for a NOT_MET result."""
    rid = _req_id(node)
    if rid is not None:
        return [rid] if statuses.get(rid) == NOT_MET else []
    items = node.get("items") or []
    vals = [_eval_node(it, statuses) for it in items]
    out = []
    if node.get("op") == "any":
        if vals and NOT_MET in vals and all(v in (NOT_MET, NA) for v in vals):
            for it in items:
                out.extend(failing_requirements(it, statuses))
    else:
        for it, v in zip(items, vals):
            if v == NOT_MET:
                out.extend(failing_requirements(it, statuses))
    return out


def prune_tree(node, keep: set):
    """Remove references to requirement ids not in `keep`; collapse empty groups."""
    rid = _req_id(node)
    if rid is not None:
        return node if rid in keep else None
    items = [prune_tree(it, keep) for it in node.get("items") or []]
    items = [i for i in items if i is not None]
    if not items:
        return None
    return {"op": node.get("op", "all"), "items": items}
