"""
The centralised user attribute repository.

Read side  — `snapshot(user)` builds the complete, current picture of a user:
    explicit facts      stored answers (profile form, questionnaires, strict audit, ...)
    derived facts       deterministic, explained derivations (age from DOB, BPL from ration card, ...)
    inferred facts      cached LLM inferences that are still backed by the same evidence
    not-applicable      attributes that do not apply (ration card type when there is no card)
  plus freshness (stale facts must be re-confirmed) and conflicts (contradictions are
  never silently resolved — the conflicting facts become unusable until clarified).

Write side — `set_attributes(...)` validates, normalises and stores values in one
transaction, keeps full history, mirrors values to the legacy `user` columns, and
invalidates dependent answers that no longer apply.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Iterable, Optional

from sqlalchemy.exc import IntegrityError

from . import attributes as A
from .attributes import REGISTRY, STATIC, InvalidValue, normalize
from .logic import NOT_APPLICABLE, Interval, compare, income_interval_from_slab
from .models import M

log = logging.getLogger("ymcore.store")

SOURCES = {"profile", "questionnaire", "strict_audit", "document", "legacy_profile", "admin", "migration",
           "registration", "clarification"}
USER_SOURCES = {"profile", "questionnaire", "strict_audit", "clarification", "registration"}

# Columns actually mapped on the SQLAlchemy User model (set at bind time).
_MODEL_COLUMNS: set = set()


def bind_model_columns(user_model):
    global _MODEL_COLUMNS
    try:
        _MODEL_COLUMNS = {c.key for c in user_model.__table__.columns}
    except Exception:
        _MODEL_COLUMNS = set()


def _col(attr: A.Attr) -> Optional[str]:
    if attr.column and attr.column in _MODEL_COLUMNS:
        return attr.column
    return None


class ProfileValidationError(ValueError):
    def __init__(self, errors: dict):
        super().__init__("; ".join(f"{k}: {v}" for k, v in errors.items()))
        self.errors = errors


# --------------------------------------------------------------------------- #
# Dynamic registry loading
# --------------------------------------------------------------------------- #
_reg_lock = threading.Lock()
_reg_state = {"loaded_at": 0.0, "sig": None}


def refresh_registry(force: bool = False):
    """Load dynamic attribute definitions from the DB (throttled; cheap signature check)."""
    if getattr(M, "AttributeDefinition", None) is None:
        return
    now = time.time()
    if not force and now - _reg_state["loaded_at"] < 15:
        return
    with _reg_lock:
        AD = M.AttributeDefinition
        try:
            sig = M.db.session.query(M.db.func.count(AD.id), M.db.func.max(AD.created_at)).one()
            sig = (sig[0], str(sig[1]),
                   M.db.session.query(M.db.func.count(AD.id)).filter(AD.merged_into.isnot(None)).scalar())
        except Exception as e:  # table missing during early start-up
            log.debug("registry refresh skipped: %s", e)
            return
        if force or sig != _reg_state["sig"]:
            REGISTRY.load_dynamic(r.as_row() for r in AD.query.all())
            _reg_state["sig"] = sig
        _reg_state["loaded_at"] = now


# --------------------------------------------------------------------------- #
# Facts & snapshot
# --------------------------------------------------------------------------- #
@dataclass
class Fact:
    attr: str
    value: Any
    kind: str                       # explicit | derived | inferred | not_applicable
    source: str = ""
    updated_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    stale: bool = False
    conflict: bool = False
    evidence: list = field(default_factory=list)
    explanation: str = ""

    @property
    def usable(self) -> bool:
        return not self.stale and not self.conflict

    def public(self) -> dict:
        a = REGISTRY.get(self.attr)
        v = self.value
        if isinstance(v, Interval):
            disp = f"₹{int(v.lo):,} – " + (f"₹{int(v.hi):,}" if v.hi else "above")
            v = {"min": v.lo, "max": v.hi}
        elif self.kind == "not_applicable":
            disp = "Not applicable"
            v = None if self.value is NOT_APPLICABLE else self.value
        else:
            disp = display_value(a, v) if a else str(v)
        return {
            "attribute": self.attr, "label": a.label if a else self.attr, "value": v, "display": disp,
            "kind": self.kind, "source": self.source,
            "updated_at": self.updated_at.isoformat() + "Z" if self.updated_at else None,
            "confirmed_at": self.confirmed_at.isoformat() + "Z" if self.confirmed_at else None,
            "stale": self.stale, "conflict": self.conflict, "evidence": self.evidence,
            "explanation": self.explanation,
        }


def display_value(a: Optional[A.Attr], v: Any) -> str:
    if v is None:
        return ""
    if a is None:
        return str(v)
    if a.type == A.BOOL:
        return "Yes" if v else "No"
    if a.type == A.ENUM:
        return a.option_label(v)
    if a.type == A.MULTI:
        return ", ".join(a.option_label(x) for x in v) or "None"
    if a.type in (A.INT, A.FLOAT):
        if a.unit and a.unit.startswith("₹"):
            return f"₹{v:,.0f}"
        s = f"{v:g}" if isinstance(v, float) else str(v)
        if a.unit == "%":
            return s + "%"
        if a.unit in ("years", "acres"):
            return f"{s} {a.unit}"
        return s
    return str(v)


@dataclass
class Conflict:
    id: str
    attrs: list
    message: str

    def public(self) -> dict:
        return {"id": self.id, "attributes": self.attrs, "message": self.message}


class Snapshot:
    def __init__(self, user_id: int, facts: dict, conflicts: list, profile_version: int):
        self.user_id = user_id
        self.facts: dict[str, Fact] = facts
        self.conflicts: list[Conflict] = conflicts
        self.profile_version = profile_version
        self.fingerprint = self._fingerprint()

    def _fingerprint(self) -> str:
        h = hashlib.sha256()
        for k in sorted(self.facts):
            f = self.facts[k]
            v = f.value
            if isinstance(v, Interval):
                v = ["interval", v.lo, v.hi]
            elif v is NOT_APPLICABLE:
                v = "__na__"
            h.update(json.dumps([k, v, f.kind, f.usable], default=str, sort_keys=True).encode())
        for c in self.conflicts:
            h.update(c.id.encode())
        return h.hexdigest()

    def get(self, attr_id: str) -> Optional[Fact]:
        return self.facts.get(REGISTRY.resolve(attr_id))

    def lookup(self, attr_id: str):
        f = self.get(attr_id)
        if f is None:
            return None, False
        return f.value, f.usable

    def known(self, attr_id: str) -> bool:
        f = self.get(attr_id)
        return f is not None and f.usable

    def explicit_facts(self) -> dict:
        return {k: f for k, f in self.facts.items() if f.kind == "explicit"}

    def public(self) -> dict:
        return {
            "attributes": {k: f.public() for k, f in sorted(self.facts.items())},
            "conflicts": [c.public() for c in self.conflicts],
            "profile_version": self.profile_version,
            "fingerprint": self.fingerprint,
        }


# --------------------------------------------------------------------------- #
# Derivation rules
# --------------------------------------------------------------------------- #
_OCC_EXCLUSIVE = {"student", "government_employee", "private_employee", "retired"}
_EMPLOYED_OCC = {"farmer", "agricultural_labourer", "self_employed", "private_employee", "government_employee",
                 "business_owner", "daily_wage_worker", "construction_worker", "artisan", "fisherman", "weaver",
                 "street_vendor", "domestic_worker", "driver"}
_OCC_FLAG_TRUE = {
    "is_fisherman": {"fisherman"}, "is_weaver": {"weaver"}, "is_artisan": {"artisan"},
    "is_street_vendor": {"street_vendor"}, "is_daily_wage_worker": {"daily_wage_worker"},
    "is_agricultural_labourer": {"agricultural_labourer"}, "is_construction_worker": {"construction_worker"},
}


def _derive(get) -> list:
    """Return derivations: (attr, value, evidence_attrs, explanation)."""
    out = []

    def v(a):
        f = get(a)
        return None if f is None else f.value

    dob = v("date_of_birth")
    if dob:
        age = A.age_from_dob(dob)
        if age is not None:
            out.append(("age", age, ["date_of_birth"], f"Calculated from your date of birth ({dob})"))
    age = A.age_from_dob(dob) if dob else (v("age") if isinstance(v("age"), int) else None)
    age_src = ["date_of_birth"] if dob else ["age"]
    if age is not None:
        out.append(("is_senior_citizen", age >= 60, age_src, f"You are {age} years old"))
        out.append(("is_minor", age < 18, age_src, f"You are {age} years old"))

    ms = v("marital_status")
    if ms:
        out.append(("is_widow", ms == "widowed", ["marital_status"], f"Marital status: {STATIC['marital_status'].option_label(ms)}"))
        # The profile form hides and clears all child-count fields for a user marked Single.
        # Keep matching consistent with that explicit profile-form rule.
        if ms == "never_married":
            out.append(("num_children", 0, ["marital_status"],
                        "Your profile marks you as single, so child-count fields do not apply"))
    g = v("gender")
    if g in ("male", "female", "transgender"):
        out.append(("is_transgender", g == "transgender", ["gender"], f"Gender: {g}"))
    if g == "female" and ms:
        if ms in ("widowed", "divorced", "separated", "abandoned"):
            out.append(("is_single_woman", True, ["gender", "marital_status"], "You are a woman who is " + ms.replace("_", " ")))
        elif ms == "married":
            out.append(("is_single_woman", False, ["gender", "marital_status"], "You are married"))

    cat = v("social_category")
    if cat:
        if cat == "st":
            out.append(("is_tribal", True, ["social_category"], "Your social category is ST"))
        elif cat in ("general", "obc", "obc_ii", "sc"):
            out.append(("is_tribal", False, ["social_category"], f"Your social category is {STATIC['social_category'].option_label(cat)}"))

    rel = v("religion")
    if rel in A.MINORITY_RELIGIONS:
        out.append(("is_minority", True, ["religion"], f"Religion: {STATIC['religion'].option_label(rel)}"))
    elif rel == "hindu":
        out.append(("is_minority", False, ["religion"], "Religion: Hindu"))

    rct = v("ration_card_type")
    if rct in ("bpl", "aay", "phh"):
        out.append(("is_bpl", True, ["ration_card_type"], f"You hold a {STATIC['ration_card_type'].option_label(rct)} ration card"))
        out.append(("has_ration_card", True, ["ration_card_type"], "You hold a ration card"))
    elif rct == "apl":
        out.append(("is_bpl", False, ["ration_card_type"], "You hold an APL ration card"))
        out.append(("has_ration_card", True, ["ration_card_type"], "You hold a ration card"))

    ra = v("residence_area")
    if ra in ("rural", "urban"):
        out.append(("is_rural", ra == "rural", ["residence_area"], f"You live in a {ra} area"))
        out.append(("is_urban", ra == "urban", ["residence_area"], f"You live in a {ra} area"))

    es, occ, emp = v("education_status"), v("occupation"), v("employment_status")
    if es == "pursuing":
        out.append(("is_student", True, ["education_status"], "You are currently studying"))
    elif es in ("completed", "dropped_out", "never_enrolled") and occ != "student" and emp != "student":
        out.append(("is_student", False, ["education_status"], f"Education status: {STATIC['education_status'].option_label(es)}"))
    if occ == "student":
        out.append(("is_student", True, ["occupation"], "Your occupation is Student"))
    if emp == "student":
        out.append(("is_student", True, ["employment_status"], "Your employment status is Student"))

    if occ:
        occ_label = STATIC["occupation"].option_label(occ)
        if occ == "farmer":
            out.append(("is_farmer", True, ["occupation"], "Your occupation is Farmer"))
        if occ == "government_employee":
            out.append(("is_government_employee", True, ["occupation"], "Your occupation is Government Employee"))
        elif occ != "other":
            out.append(("is_government_employee", False, ["occupation"], f"Your occupation is {occ_label}"))
        for flag, trues in _OCC_FLAG_TRUE.items():
            if occ in trues:
                out.append((flag, True, ["occupation"], f"Your occupation is {occ_label}"))
            elif occ in _OCC_EXCLUSIVE:
                out.append((flag, False, ["occupation"], f"Your occupation is {occ_label}"))
        if occ in ("self_employed", "business_owner"):
            out.append(("is_self_employed", True, ["occupation"], f"Your occupation is {occ_label}"))
        elif occ in ("government_employee", "private_employee", "student", "unemployed", "retired"):
            out.append(("is_self_employed", False, ["occupation"], f"Your occupation is {occ_label}"))
        if occ == "unemployed":
            out.append(("is_unemployed", True, ["occupation"], "Your occupation is Unemployed"))
        elif occ in _EMPLOYED_OCC:
            out.append(("is_unemployed", False, ["occupation"], f"Your occupation is {occ_label}"))
    if emp:
        if emp == "unemployed":
            out.append(("is_unemployed", True, ["employment_status"], "Your employment status is Unemployed"))
        elif emp in ("full_time", "part_time", "self_employed"):
            out.append(("is_unemployed", False, ["employment_status"], "You are employed"))
        if emp == "self_employed":
            out.append(("is_self_employed", True, ["employment_status"], "You are self-employed"))
        elif emp in ("unemployed", "retired"):
            out.append(("is_self_employed", False, ["employment_status"], f"Employment status: {emp}"))
    # (no "tenant farmer => farmer" rule: is_tenant_farmer only applies to farmers — that would be circular)
    if v("is_bocw_registered") is True:
        out.append(("is_construction_worker", True, ["is_bocw_registered"], "You are a registered construction worker"))

    owns, land = v("owns_agricultural_land"), v("land_size_acres")
    if owns is True:
        out.append(("is_landless", False, ["owns_agricultural_land"], "You own agricultural land"))
    if isinstance(land, (int, float)) and land > 0:
        out.append(("is_landless", False, ["land_size_acres"], f"You own {land:g} acres"))
        out.append(("owns_agricultural_land", True, ["land_size_acres"], f"You own {land:g} acres"))
    if v("is_landless") is True:
        out.append(("owns_agricultural_land", False, ["is_landless"], "You are landless"))
    if v("aadhaar_bank_linked") is True:
        out.append(("has_bank_account", True, ["aadhaar_bank_linked"], "Your bank account is linked with Aadhaar"))
        out.append(("has_aadhaar", True, ["aadhaar_bank_linked"], "Your bank account is linked with Aadhaar"))
    if v("has_bank_account") is False:
        out.append(("aadhaar_bank_linked", False, ["has_bank_account"], "You do not have a bank account"))

    nc, nd = v("num_children"), v("num_daughters")
    if nc == 0:
        out.append(("num_daughters", 0, ["num_children"], "You have no children"))
        out.append(("num_sons", 0, ["num_children"], "You have no children"))
        out.append(("has_girl_child", False, ["num_children"], "You have no children"))
    if isinstance(nd, int):
        out.append(("has_girl_child", nd > 0, ["num_daughters"], f"You have {nd} daughter(s)"))

    docs = v("documents_available")
    if docs:
        doc_attr = STATIC["documents_available"]
        for d in docs:
            flag = A.DOCUMENT_FLAGS.get(d)
            if flag:
                out.append((flag, True, ["documents_available"], f"You listed '{doc_attr.option_label(d)}' among your documents"))
    if v("has_domicile_certificate") is True:
        out.append(("is_domicile_of_state", True, ["has_domicile_certificate"], "You hold a domicile certificate"))

    if v("annual_family_income") is None and v("income_slab"):
        iv = income_interval_from_slab(v("income_slab"))
        if iv:
            out.append(("annual_family_income", iv, ["income_slab"],
                        f"Your family income range is {STATIC['income_slab'].option_label(v('income_slab'))}"))
    return out


# Explicit values that a derivation overrides without raising a conflict.
_DERIVED_WINS = {"age"}


def _explicit_conflicts(get) -> list:
    out = []

    def v(a):
        f = get(a)
        return None if f is None else f.value

    nc, nd, ns = v("num_children"), v("num_daughters"), v("num_sons")
    if isinstance(nc, int) and isinstance(nd, int) and isinstance(ns, int) and nd + ns > nc:
        out.append(Conflict("children_count", ["num_children", "num_daughters", "num_sons"],
                            f"You said you have {nc} children but {nd} daughter(s) and {ns} son(s)."))
    elif isinstance(nc, int) and isinstance(nd, int) and nd > nc:
        out.append(Conflict("children_count", ["num_children", "num_daughters"],
                            f"You said you have {nc} children but {nd} daughter(s)."))
    inc, slab = v("annual_family_income"), v("income_slab")
    if isinstance(inc, int) and slab:
        lo, hi = A.INCOME_SLAB_RANGE.get(slab, (None, None))
        if lo is not None and (inc < lo or (hi is not None and inc > hi)):
            out.append(Conflict("income_vs_slab", ["annual_family_income", "income_slab"],
                                f"Your family income (₹{inc:,}) is outside the income range you selected "
                                f"({STATIC['income_slab'].option_label(slab)})."))
    es, lvl = v("education_status"), v("education_level")
    if es == "never_enrolled" and lvl and lvl != "none":
        out.append(Conflict("never_enrolled_vs_level", ["education_status", "education_level"],
                            "You said you never enrolled in education but also gave an education level."))
    return out


# --------------------------------------------------------------------------- #
# Snapshot construction
# --------------------------------------------------------------------------- #
def _loads(s):
    try:
        return json.loads(s)
    except Exception:
        return None


def _is_stale(attr: Optional[A.Attr], confirmed_at: Optional[datetime], valid_until: Optional[datetime], now: datetime) -> bool:
    if valid_until and valid_until < now:
        return True
    if attr is None or attr.ttl_days is None or confirmed_at is None:
        return False
    return confirmed_at < now - timedelta(days=attr.ttl_days)


def _archive(row, reason: str, context: Optional[dict] = None):
    M.db.session.add(M.UserAttributeHistory(
        user_id=row.user_id, attr_id=row.attr_id, value_json=row.value_json, source=row.source,
        verification=row.verification, recorded_at=row.updated_at, replaced_at=datetime.utcnow(),
        change_reason=reason, context_json=json.dumps(context) if context else row.context_json))


def snapshot(user, *, sync: bool = True, with_inferences: bool = True) -> Snapshot:
    """
    The complete, current picture of a user. The attribute repository is the only source:
    legacy `user` columns are written FROM it (write-through) and never read back, so values
    the migration deliberately refused (ambiguous zeros, garbage) can't re-enter. (`sync` is
    accepted for backward compatibility and ignored.)
    """
    refresh_registry()
    now = datetime.utcnow()
    rows = M.UserAttribute.query.filter_by(user_id=user.id).all()

    facts: dict[str, Fact] = {}
    for r in sorted(rows, key=lambda r: r.updated_at or now):     # newest wins for merged aliases
        attr = REGISTRY.get(r.attr_id)
        val = _loads(r.value_json)
        if val is None or attr is None:
            continue
        canon = attr.id
        facts[canon] = Fact(canon, val, "explicit", r.source, r.updated_at, r.confirmed_at,
                            stale=_is_stale(attr, r.confirmed_at, r.valid_until, now))

    conflicts: list[Conflict] = []
    explicit_get = lambda a: facts.get(a) if facts.get(a) and facts[a].kind == "explicit" else None

    # ---- 1. derivations (and contradictions between derivations and explicit answers)
    derivs: dict[str, list] = {}
    for attr_id, value, ev, why in _derive(explicit_get):
        derivs.setdefault(attr_id, []).append((value, ev, why))
    for attr_id, items in derivs.items():
        values = []
        for val, _, _ in items:
            if val not in values:
                values.append(val)
        ex = facts.get(attr_id)
        ev_all = sorted({e for _, ev, _ in items for e in ev})
        ev_stale = any(facts.get(e) is not None and facts[e].stale for e in ev_all)
        if ex is not None and ex.kind == "explicit" and attr_id in _DERIVED_WINS:
            # e.g. a separately stored age: the date of birth decides, but a real contradiction
            # (more than a birthday's difference) must be clarified rather than silently overridden
            if all(isinstance(v, (int, float)) for v in values + [ex.value]) and \
                    any(abs(v - ex.value) > 1 for v in values):
                conflicts.append(Conflict(f"derived:{attr_id}", [attr_id] + ev_all,
                                          f"Your stated age ({ex.value}) doesn't match your date of birth."))
                continue
        elif ex is not None and ex.kind == "explicit":
            if any(_differs(val, ex.value) for val in values):
                attrs = [attr_id] + [e for e in ev_all if e != attr_id]
                a = REGISTRY.get(attr_id)
                why = "; ".join(w for _, _, w in items)
                conflicts.append(Conflict(f"derived:{attr_id}", attrs,
                                          f"You answered '{display_value(a, ex.value)}' for “{a.label}”, "
                                          f"but other details in your profile suggest otherwise ({why})."))
            continue
        if len(values) > 1:
            conflicts.append(Conflict(f"derived:{attr_id}", ev_all,
                                      f"Your profile details disagree about “{REGISTRY.get(attr_id).label}”: "
                                      + "; ".join(w for _, _, w in items)))
            continue
        val, ev, why = items[0]
        facts[attr_id] = Fact(attr_id, val, "derived", "derived", stale=ev_stale, evidence=ev_all, explanation=why)

    conflicts.extend(_explicit_conflicts(lambda a: facts.get(a) if facts.get(a) and not isinstance(facts[a].value, Interval) else None))

    # ---- 2. applicability rules on explicit answers (ration card type when there's no card, ...)
    #         A parent that is itself contradicted can't decide anything -> the rule is skipped.
    conflicted = {a for c in conflicts for a in c.attrs}
    for attr in REGISTRY.all():
        rule = attr.applicable_if
        if not rule:
            continue
        parent = facts.get(rule["attr"])
        if parent is None or not parent.usable or rule["attr"] in conflicted:
            continue
        ok = compare(REGISTRY.get(rule["attr"]), parent.value, rule.get("op", "eq"), rule.get("value"))
        if ok is False:
            na_val = attr.na_value if attr.na_value is not None else NOT_APPLICABLE
            prev = facts.get(attr.id)
            facts[attr.id] = Fact(attr.id, na_val, "not_applicable", "derived", evidence=[rule["attr"]],
                                  explanation=f"Not applicable because {REGISTRY.get(rule['attr']).label}: "
                                              f"{display_value(REGISTRY.get(rule['attr']), parent.value)}"
                                              + (" (earlier answer ignored)" if prev and prev.kind == "explicit" else ""))

    # ---- 3. mark contradictions, and everything that was derived from a contradiction
    for a in conflicted:
        if a in facts:
            facts[a].conflict = True
    changed = True
    while changed:
        changed = False
        for f in facts.values():
            if not f.conflict and f.kind != "explicit" and any(e in facts and facts[e].conflict for e in f.evidence):
                f.conflict = True
                changed = True

    # ---- 4. inferences still backed by identical, uncontradicted evidence
    if with_inferences and getattr(M, "Inference", None) is not None:
        for inf in M.Inference.query.filter_by(user_id=user.id, status="inferred").all():
            canon = REGISTRY.resolve(inf.attr_id)
            if canon in facts:
                continue
            ev = _loads(inf.evidence_json) or []
            if not ev or any(e in facts and not facts[e].usable for e in ev):
                continue
            if evidence_fingerprint(facts, ev) != inf.fingerprint:
                continue
            facts[canon] = Fact(canon, _loads(inf.value_json), "inferred", f"inferred:{inf.provider or 'ai'}",
                                inf.created_at, inf.created_at, evidence=ev, explanation=inf.explanation or "")

    return Snapshot(user.id, facts, conflicts, int(getattr(user, "profile_version", 0) or 0))


def _differs(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(float(a) - float(b)) > 1e-9
        except (TypeError, ValueError):
            return True
    return a != b


def evidence_fingerprint(facts: dict, attr_ids: Iterable[str]) -> str:
    h = hashlib.sha256()
    for a in sorted(set(attr_ids)):
        f = facts.get(a)
        v = None if f is None else f.value
        if isinstance(v, Interval):
            v = ["interval", v.lo, v.hi]
        elif v is NOT_APPLICABLE:
            v = "__na__"
        h.update(json.dumps([a, v, None if f is None else f.usable], default=str).encode())
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Write path
# --------------------------------------------------------------------------- #
def validate_values(values: dict) -> tuple[dict, dict]:
    """Return (normalised values keyed by canonical id, errors)."""
    refresh_registry()
    out, errors = {}, {}
    for raw_id, raw in (values or {}).items():
        attr = REGISTRY.get(raw_id)
        if attr is None:
            errors[raw_id] = "unknown attribute"
            continue
        if attr.id in A.DERIVED_ONLY:
            errors[raw_id] = "this value is calculated automatically"
            continue
        try:
            out[attr.id] = normalize(attr, raw)
        except InvalidValue as e:
            errors[raw_id] = str(e)
    return out, errors


def set_attributes(user, values: dict, *, source: str, context: Optional[dict] = None,
                   confirm: Iterable[str] = (), verification: str = "self_reported") -> dict:
    """
    Persist attribute values for `user` in one transaction.

    `values` maps attribute id -> raw value (None clears the attribute).
    `confirm` lists attributes the user re-confirmed without changing them.
    Raises ProfileValidationError on invalid input (nothing is written).
    """
    if source not in SOURCES:
        raise ValueError(f"unknown source {source}")
    norm, errors = validate_values(values)
    if errors:
        raise ProfileValidationError(errors)

    for attempt in range(2):
        try:
            result = _apply(user, norm, source, context, set(confirm or ()), verification)
            M.db.session.commit()
            return result
        except IntegrityError:
            M.db.session.rollback()
            if attempt == 1:
                raise
        except Exception:
            M.db.session.rollback()
            raise


def _apply(user, norm: dict, source: str, context, confirm: set, verification: str) -> dict:
    now = datetime.utcnow()
    rows = {r.attr_id: r for r in M.UserAttribute.query.filter_by(user_id=user.id).all()}
    changed, cleared, confirmed, invalidated = [], [], [], []
    ctx_json = json.dumps(context) if context else None

    for attr_id, value in norm.items():
        attr = REGISTRY.get(attr_id)
        row = rows.get(attr_id)
        col = _col(attr) if not attr.dynamic else None
        if value is None:
            if row is not None:
                _archive(row, "cleared", context)
                M.db.session.delete(row)
                rows.pop(attr_id, None)
                cleared.append(attr_id)
            if col:
                setattr(user, col, None)
            continue
        vj = json.dumps(value)
        if row is None:
            row = M.UserAttribute(user_id=user.id, attr_id=attr_id, value_json=vj, data_type=attr.type,
                                  source=source, verification=verification, collected_at=now, updated_at=now,
                                  confirmed_at=now, context_json=ctx_json)
            M.db.session.add(row)
            rows[attr_id] = row
            changed.append(attr_id)
        elif row.value_json != vj:
            _archive(row, "updated", context)
            row.value_json, row.source, row.verification = vj, source, verification
            row.data_type = attr.type
            row.updated_at = row.confirmed_at = now
            row.context_json = ctx_json
            changed.append(attr_id)
        else:
            row.confirmed_at = now
            if source in USER_SOURCES and row.source not in USER_SOURCES:
                row.source = source
            confirmed.append(attr_id)
        if col:
            setattr(user, col, A.encode_column(attr, value))

    for attr_id in confirm:
        attr_id = REGISTRY.resolve(attr_id)
        row = rows.get(attr_id)
        if row is not None and attr_id not in norm:
            row.confirmed_at = now
            confirmed.append(attr_id)

    # ---- the date of birth supersedes a separately stored age
    if "date_of_birth" in changed and "age" in rows and "age" not in norm:
        _archive(rows["age"], "superseded_by_date_of_birth")
        M.db.session.delete(rows.pop("age"))
        invalidated.append("age")
    dob = _loads(rows["date_of_birth"].value_json) if "date_of_birth" in rows else None
    if dob and "age" in _MODEL_COLUMNS:
        user.age = A.age_from_dob(dob)

    # ---- invalidate dependants that no longer apply (parent value may be explicit OR derived)
    touched = set(changed) | set(cleared)
    current = {k: _loads(r.value_json) for k, r in rows.items()}

    def _parent_value(attr_id):
        if attr_id in current:
            return current[attr_id]
        from types import SimpleNamespace
        vals = {v for a, v, _, _ in _derive(lambda a: SimpleNamespace(value=current[a]) if a in current else None)
                if a == attr_id and not isinstance(v, Interval)}
        return next(iter(vals)) if len(vals) == 1 else None

    for _ in range(3):
        newly = []
        for attr in REGISTRY.all():
            if attr.id not in rows or attr.id in norm:
                continue
            reason = None
            rule = attr.applicable_if
            if rule and touched:
                pval = _parent_value(rule["attr"])
                if pval is not None and compare(REGISTRY.get(rule["attr"]), pval, rule.get("op", "eq"),
                                                rule.get("value")) is False:
                    reason = "no_longer_applicable"
            hide = attr.form_hidden_if
            if not reason and hide and hide["attr"] in touched and source == "profile" \
                    and rows[attr.id].source in ("profile", "legacy_profile"):
                pval = current.get(hide["attr"])
                if pval is not None and compare(REGISTRY.get(hide["attr"]), pval, hide.get("op", "eq"),
                                                hide.get("value")) is True:
                    reason = "hidden_by_profile_answer"
            if reason:
                row = rows.pop(attr.id)
                _archive(row, reason, {"trigger": sorted(touched)})
                M.db.session.delete(row)
                col = _col(attr) if not attr.dynamic else None
                if col:
                    setattr(user, col, None)
                current.pop(attr.id, None)
                newly.append(attr.id)
        if not newly:
            break
        invalidated.extend(newly)
        touched |= set(newly)

    if changed or cleared or invalidated:
        user.profile_version = int(getattr(user, "profile_version", 0) or 0) + 1
        for aid in changed:
            a = REGISTRY.get(aid)
            if a is not None and a.dynamic and getattr(M, "AttributeDefinition", None) is not None:
                d = M.AttributeDefinition.query.get(aid)
                if d is not None:
                    d.usage_count = (d.usage_count or 0) + 1
    return {"changed": changed, "cleared": cleared, "confirmed": confirmed, "invalidated": invalidated,
            "profile_version": int(getattr(user, "profile_version", 0) or 0)}


def history(user, limit: int = 200) -> list:
    H = M.UserAttributeHistory
    rows = H.query.filter_by(user_id=user.id).order_by(H.replaced_at.desc()).limit(limit).all()
    return [{"attribute": r.attr_id, "value": _loads(r.value_json), "source": r.source,
             "recorded_at": r.recorded_at.isoformat() + "Z" if r.recorded_at else None,
             "replaced_at": r.replaced_at.isoformat() + "Z", "reason": r.change_reason} for r in rows]
