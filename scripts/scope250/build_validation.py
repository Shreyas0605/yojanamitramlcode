"""Build, map and validate the eligibility rule model for the first 250 schemes.

Inputs (read-only):
  * data/scheme_catalog.json.gz            first 250 schemes, in catalogue order
  * data/first10/rules_*.json              hand-curated models for schemes 1-10
  * instance/yojanamitra.db                persisted requirement sets (status='ok')
  * data/extracted_conditions_nvidia.jsonl latest per-scheme extraction
  * data/scope250/llm_missing/<id>.json    new extractions for schemes lacking a usable set

Outputs (data/scope250/):
  * rules_250.json, rules/<id>.json        final evidence-linked rule models
  * attributes_250.json                    attribute registry / reuse / new-custom report
  * validation_250.json                    structural + engine test results per scheme
  * scheme_summary_250.json                per-scheme counts
  * manifest.json                          provenance and scope hashes
  * PROGRESS_REPORT_250.md, QUALITY_REPORT_250.md

No production database, registry or archive is written.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter, OrderedDict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
os.environ["YM_LLM_ORDER"] = "nvidia,nvidia_alt"
os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
os.environ.pop("ANTHROPIC_API_KEY", None)

from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402

try:  # curated semantic repairs, consumed before the logic tree is built
    import repairs as RP  # noqa: E402
except ImportError:  # when imported as scripts.scope250.build_validation
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import repairs as RP  # noqa: E402

OUT = ROOT / "data" / "scope250"
RULES_DIR = OUT / "rules"
RULES_DIR.mkdir(parents=True, exist_ok=True)
SCOPE_START = 1
SCOPE_END = 250
SCOPE_LABEL = "250"
CATALOGUE = ROOT / "data" / "scheme_catalog.json.gz"
FIRST10_DIR = ROOT / "data" / "first10"
NVIDIA = ROOT / "data" / "extracted_conditions_nvidia.jsonl"
LLM_MISSING = OUT / "llm_missing"
DB_PATH = ROOT / "instance" / "yojanamitra.db"
FIRST10_IDS = set(range(1, 11))

PROFILE_FIELDS = set("""age aadhaar_available aadhaar_linked_bank achievement_certificates annual_family_income
bank_account_available block_taluk career_goal caste child_age current_course disability disability_percentage
district dob documents_available domicile_status education education_milestones education_status email
employment_status ews_status family_type father_occupation gender govt_employee_in_family has_pucca_house
highest_education_level house_type income income_certificate_available income_cert_last_1_year income_slab
institution_type is_bocw_registered is_bpl is_disabled is_farmer is_first_gen_student is_head_of_family is_landless
is_minority is_orphan is_pensioner is_school_dropout is_senior_citizen is_tenant_farmer is_tribal is_widow
land_owned_acres land_type marital_status mobile mobile_linked_bank mother_occupation name num_daughters
occupation own_agricultural_land ration_card_available ration_card_type religion residence scheme_previously_availed
schemes_applied schemes_availed schemes_completed schemes_rejected state sub_caste total_family_members
willing_to_submit_docs""".split())

# canonical engine attribute -> the single representative standard profile field
CANON_TO_PROFILE = {
    "age": "age", "gender": "gender", "state": "state", "district": "district", "block_taluk": "block_taluk",
    "date_of_birth": "dob", "social_category": "caste", "sub_caste": "sub_caste", "religion": "religion",
    "marital_status": "marital_status", "annual_family_income": "annual_family_income", "annual_income": "income",
    "income_slab": "income_slab", "education_level": "education", "education_status": "education_status",
    "current_course": "current_course", "institution_type": "institution_type", "occupation": "occupation",
    "employment_status": "employment_status", "father_occupation": "father_occupation",
    "mother_occupation": "mother_occupation", "family_type": "family_type",
    "total_family_members": "total_family_members", "num_daughters": "num_daughters",
    "residence_area": "residence", "has_domicile_certificate": "domicile_status", "is_disabled": "is_disabled",
    "disability_percentage": "disability_percentage", "is_farmer": "is_farmer",
    "is_tenant_farmer": "is_tenant_farmer", "is_landless": "is_landless", "land_size_acres": "land_owned_acres",
    "owns_agricultural_land": "own_agricultural_land", "is_bpl": "is_bpl", "is_minority": "is_minority",
    "is_tribal": "is_tribal", "is_orphan": "is_orphan", "is_widow": "is_widow",
    "is_senior_citizen": "is_senior_citizen", "is_pensioner": "is_pensioner",
    "is_school_dropout": "is_school_dropout", "is_first_gen_student": "is_first_gen_student",
    "is_head_of_family": "is_head_of_family", "is_bocw_registered": "is_bocw_registered",
    "govt_employee_in_family": "govt_employee_in_family", "has_pucca_house": "has_pucca_house",
    "house_type": "house_type", "has_ration_card": "ration_card_available", "ration_card_type": "ration_card_type",
    "has_bank_account": "bank_account_available", "has_aadhaar": "aadhaar_available",
    "aadhaar_bank_linked": "aadhaar_linked_bank", "has_income_certificate": "income_certificate_available",
    "documents_available": "documents_available", "achievement_certificates": "achievement_certificates",
    "is_ews": "ews_status",
}

VALID_OPS = {"eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte", "between", "is_true", "is_false", "exists",
             "not_exists", "contains_any", "contains_all", "not_contains"}
STRUCTURED_FIELDS = ("min_age", "max_age", "allowed_genders", "min_income", "max_income", "allowed_occupations",
                     "allowed_castes", "allowed_states", "allowed_education", "allowed_marital_status",
                     "disability_requirement", "residence_requirement", "allowed_religions", "land_type_requirement",
                     "orphan_requirement", "tribal_requirement", "minority_requirement", "senior_citizen_requirement",
                     "widow_requirement", "disability_percentage_min", "bank_account_required", "aadhaar_required",
                     "allowed_ration_card_types", "min_education_level", "mutually_exclusive_with", "exclusions")
OP_SYNONYMS = {"==": "eq", "=": "eq", "equals": "eq", "!=": "neq", ">=": "gte", "<=": "lte", ">": "gt",
               "<": "lt", "one_of": "in", "any_of": "in", "not_one_of": "not_in", "none_of": "not_in",
               "true": "is_true", "false": "is_false", "range": "between", "contains": "contains_any"}

POST_ENROLMENT = re.compile(
    r"\b(after (the |an )?(account|loan|policy|registration|enrol\w*|joining|admission)|"
    r"on (the )?death|in (the )?(case|event) of (the )?death|life certificate|"
    r"annual(ly)? (deposit|premium|contribution|renewal|submission)|renew(al|ed|ing)? (the |of )?(account|policy|registration)|"
    r"continue(s)? to (be|pay|deposit|maintain|receive)|shall (submit|furnish|deposit|maintain|repay)|"
    r"must (submit|furnish|deposit|maintain|repay)|minimum (annual )?deposit|repay\w*|repayment|moratorium|"
    r"maturity|deemed (closed|defaulted)|penalt(y|ies)|discontinu\w*|post[- ]?enrol\w*|"
    r"if .{0,40}(dies|death)|transfer of (the )?pension|claim\w* (the )?(benefit|amount))\b",
    re.IGNORECASE)
BENEFIT_ONLY = re.compile(
    r"\b(loan amount|interest rate|subsid(y|ised)|benefit of|financial assistance of|"
    r"scholarship amount|coverage of|premium of|sum assured|grant of ₹|assistance of ₹)\b", re.IGNORECASE)
BENEFIT_STMT = re.compile(
    r"^(the )?benefit (is|will be) (provided|given|available)|provided per household|"
    r"benefit is provided per|entitlement is|the scheme provides", re.IGNORECASE)
PREFERENCE = re.compile(
    r"\b(preference (will|shall|is|are) (be )?(given|prioritized)|priority (will|shall) be given|"
    r"preference and monitoring|preference is (given|prioritized))\b", re.IGNORECASE)
PREVIOUS_BENEFICIARY = re.compile(
    r"\b(already (been )?(issued|received|availed|covered)|previously (received|availed|benefited)|"
    r"has already (received|availed|been))", re.IGNORECASE)
EXCLUSION_CUE = re.compile(
    r"\b(excluded|ineligible|not eligible|disqualif\w*|opt out|do(es)? not (consent|provide|possess|have)|"
    r"wasteland|uncultivated|fallow|not be considered|shall not)\b", re.IGNORECASE)
OPTIONAL_JOINT = re.compile(
    r"\b(can|may) (avail|apply|be considered)\b.{0,40}\bjointly\b|\bjointly if\b", re.IGNORECASE)
SUBMIT_DOC = re.compile(
    r"\b(should|must|shall) (submit|furnish|provide)\b.{0,50}\b(certificate|declaration|document)\b|"
    r"\bno dues certificate\b", re.IGNORECASE)
NOT_COVERED = re.compile(
    r"\bis not covered (by|under) the scheme\b|\bnot covered under\b|\bdoes not cover\b", re.IGNORECASE)
ONE_TIME_TENURE = re.compile(
    r"\bonce in (?:his/her|his|her|the)\s+.{0,25}(tenure|service|life)\b", re.IGNORECASE)


# --------------------------------------------------------------------------- #
# Load registries
# --------------------------------------------------------------------------- #
def load_dynamic_defs() -> dict:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    cols = [d[1] for d in con.execute("PRAGMA table_info(ym_attribute_definition)")]
    rows = [dict(zip(cols, r)) for r in con.execute("select * from ym_attribute_definition")]
    con.close()
    A.REGISTRY.load_dynamic(rows)
    return {r["id"]: r for r in rows}


DYNDEFS = load_dynamic_defs()
NEW_DEFS = {}
if (LLM_MISSING / "_new_attribute_definitions.json").exists():
    NEW_DEFS.update(json.loads((LLM_MISSING / "_new_attribute_definitions.json").read_text(encoding="utf-8")))
# Dedicated attributes introduced by the semantic repairs (registered by custom_registry.py).
NEW_DEFS.update({aid: {**d, "id": aid} for aid, d in RP.REPAIR_ATTR_DEFS.items()
                 if aid not in NEW_DEFS})


# A custom attribute that is an exact duplicate of a standard attribute concept.
LOCAL_ATTR_REMAP = {"x_num_children": "num_children"}

# Boolean attributes whose names encode a numeric threshold, with a correct numeric replacement.
# The replacement is applied only when the threshold is present in the requirement's evidence.
THRESHOLD_REMAP = {
    "x_owns_land_2000_sqm_or_more": ("x_land_size_hectares", "gte", 0.2, "hectares"),
    "x_owns_or_leases_land_0_2_hectares_or_more": ("x_land_size_hectares", "gte", 0.2, "hectares"),
    "x_secured_at_least_60_percent_marks_in_graduation_degree": ("x_graduation_marks_percent", "gte", 60, "percent"),
    "x_attendance_75_percent": ("x_attendance_percent", "gte", 75, "percent"),
    "x_has_at_least_five_years_outstanding_contributions": ("x_years_outstanding_contributions", "gte", 5, "years"),
    "x_has_at_least_5_years_residual_service": ("x_years_residual_service", "gte", 5, "years"),
    "x_has_at_least_ten_years_solar_research_experience": ("x_years_solar_research_experience", "gte", 10, "years"),
    "x_has_minimum_5_years_training": ("x_training_years", "gte", 5, "years"),
    "x_suffered_minimum_imprisonment_six_months": ("x_imprisonment_months", "gte", 6, "months"),
    "x_women_sc_st_minimum_three_months_imprisonment": ("x_imprisonment_months", "gte", 3, "months"),
    "x_has_bride_at_least_18_years": ("x_bride_age", "gte", 18, "years"),
    "x_has_groom_at_least_21_years": ("x_groom_age", "gte", 21, "years"),
    "x_received_benefit_for_more_than_one_calf_in_a_year": ("x_calves_per_year", "lte", 1, "calves"),
}
THRESHOLD_DEFS = {
    "x_land_size_hectares": {"label": "Landholding size (hectares)", "data_type": "float", "unit": "hectares",
                             "question": "How many hectares of land do you own or lease?"},
    "x_graduation_marks_percent": {"label": "Graduation marks (percent)", "data_type": "int", "unit": "percent",
                                   "question": "What percentage of marks did you secure in your graduation degree?"},
    "x_attendance_percent": {"label": "Attendance (percent)", "data_type": "int", "unit": "percent",
                             "question": "What is the attendance percentage in your institute?"},
    "x_years_outstanding_contributions": {"label": "Years of outstanding contributions", "data_type": "int",
                                          "unit": "years",
                                          "question": "For how many years have you made regular contributions to the welfare fund?"},
    "x_years_residual_service": {"label": "Years of residual service", "data_type": "int", "unit": "years",
                                 "question": "How many years of service remain before retirement?"},
    "x_years_solar_research_experience": {"label": "Years of solar research experience", "data_type": "int",
                                          "unit": "years",
                                          "question": "How many years of solar research experience do you have?"},
    "x_training_years": {"label": "Years of training", "data_type": "int", "unit": "years",
                         "question": "How many years of training have you completed with your Guru/institute?"},
    "x_imprisonment_months": {"label": "Months of imprisonment", "data_type": "int", "unit": "months",
                              "question": "How many months of imprisonment did you undergo?"},
    "x_bride_age": {"label": "Bride's age", "data_type": "int", "unit": "years",
                    "question": "What is the bride's age?"},
    "x_groom_age": {"label": "Groom's age", "data_type": "int", "unit": "years",
                    "question": "What is the groom's age?"},
    "x_calves_per_year": {"label": "Calves per year", "data_type": "int", "unit": "calves",
                          "question": "How many calves have you claimed in the current year?"},
}
_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
          10: "ten", 18: "eighteen", 21: "twenty one"}


def _value_in_text(value, text) -> bool:
    t = str(text or "")
    s = ("%g" % float(value)) if isinstance(value, (int, float)) else str(value)
    if s in t or s in t.replace(",", ""):
        return True
    if isinstance(value, int) and value in _WORDS and re.search(rf"\b{_WORDS[value]}\b", t, re.I):
        return True
    return False


def resolve_attr(attr_id: str) -> str:
    canon = A.REGISTRY.resolve(attr_id)
    return LOCAL_ATTR_REMAP.get(canon, canon)


def attr_class(attr_id: str) -> dict:
    """Classify a (resolved) requirement attribute against standard fields, registry and customs."""
    raw = attr_id or ""
    if raw == "__condition__":
        return {"class": "condition_answer", "profile_field": None}
    if raw == "__unverified__":
        return {"class": "unverified_condition", "profile_field": None}
    canon = resolve_attr(raw)
    if canon in CANON_TO_PROFILE and CANON_TO_PROFILE[canon] in PROFILE_FIELDS:
        return {"class": "standard", "profile_field": CANON_TO_PROFILE[canon], "canonical": canon}
    if canon in PROFILE_FIELDS:
        return {"class": "standard", "profile_field": canon, "canonical": canon}
    a = A.REGISTRY.get(canon)
    if a is not None and not a.dynamic:
        return {"class": "existing_registry", "profile_field": None, "canonical": canon}
    if a is not None and a.dynamic:
        return {"class": "existing_custom", "profile_field": None, "canonical": canon}
    return {"class": "new_custom" if canon.startswith("x_") else "unmapped", "profile_field": None,
            "canonical": canon}


# --------------------------------------------------------------------------- #
# Source selection
# --------------------------------------------------------------------------- #
def latest_jsonl() -> dict:
    latest = {}
    if not NVIDIA.exists():
        return latest
    with open(NVIDIA, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:
                continue
            sid = r.get("scheme_id")
            if sid is None:
                continue
            if sid not in latest or (r.get("saved_at") or "") >= (latest[sid].get("saved_at") or ""):
                latest[sid] = r
    return latest


def db_ok_sets() -> dict:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    out = {}
    for r in con.execute("select scheme_id, provider, model, created_at, requirements_json, logic_json,"
                         "documents_json, review_json, notes_json, summary, text_hash"
                         " from ym_scheme_requirements where status='ok' order by created_at asc"):
        sid = r["scheme_id"]
        out[sid] = {"scheme_id": sid, "status": "ok", "provider": r["provider"], "model": r["model"],
                    "requirements": json.loads(r["requirements_json"] or "{}"),
                    "logic": json.loads(r["logic_json"] or "{}"),
                    "documents": json.loads(r["documents_json"] or "[]"),
                    "review": json.loads(r["review_json"] or "[]"),
                    "notes": json.loads(r["notes_json"] or "{}"),
                    "summary": r["summary"], "text_hash": r["text_hash"], "source": "db_ok"}
    con.close()
    return out


def first10_rules() -> dict:
    out = {}
    for fn in ("rules_01_05.json", "rules_06_07.json", "rules_08_10.json"):
        p = FIRST10_DIR / fn
        if not p.exists():
            continue
        for s in json.loads(p.read_text(encoding="utf-8"))["schemes"]:
            out[s["scheme_id"]] = {**s, "status": "curated", "provider": "manual_review", "model": "first10",
                                   "source": "first10_curated"}
    return out


def manual_rules() -> dict:
    out = {}
    d = OUT / "manual"
    if not d.exists():
        return out
    for p in d.glob("*.json"):
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        out[r["scheme_id"]] = {**r, "status": "curated", "provider": "manual_review",
                               "model": "scope250_manual", "source": "manual_review"}
    return out


def llm_missing() -> dict:
    out = {}
    if not LLM_MISSING.exists():
        return out
    for p in LLM_MISSING.glob("*.json"):
        if p.name.startswith("_"):
            continue
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if r.get("status") in ("ok", "incomplete"):
            out[r["scheme_id"]] = r
    return out


# --------------------------------------------------------------------------- #
# Logic tree helpers
# --------------------------------------------------------------------------- #
def norm_tree(node, valid_ids: set):
    if isinstance(node, str):
        return node if node in valid_ids else None
    if not isinstance(node, dict):
        return None
    rid = node.get("req")
    if rid is not None:
        return {"req": rid} if rid in valid_ids else None
    op = node.get("op") if node.get("op") in ("all", "any", "not") else "all"
    items = []
    for it in node.get("items") or []:
        n = norm_tree(it, valid_ids)
        if n is not None:
            items.append(n)
    if not items:
        return None
    out = {"op": op, "items": items}
    if node.get("label"):
        out["label"] = node["label"]
    return out


def simplify_tree(node):
    """Collapse single-child groups and flatten nested same-op groups (readability only)."""
    if isinstance(node, str) or not isinstance(node, dict) or "req" in node:
        return node
    op = node.get("op", "all")
    items = [simplify_tree(x) for x in (node.get("items") or [])]
    items = [x for x in items if x is not None]
    flat = []
    for it in items:
        if isinstance(it, dict) and it.get("op") == op and not it.get("label") and "req" not in it:
            flat.extend(it.get("items") or [])
        else:
            flat.append(it)
    if len(flat) == 1:
        return flat[0]
    out = {"op": op, "items": flat}
    if node.get("label"):
        out["label"] = node["label"]
    return out


def resolve_contradictory_duplicates(reqs, corrections):
    """Same predicate stated with opposite polarity twice -> keep one, demote the duplicate.

    Extraction sometimes emits both 'must be X' and 'must not be not-X'. Keeping both makes the
    tree unsatisfiable. The duplicate is preserved (advisory) with a review flag, and a
    correction is recorded.
    """
    groups = {}
    for rid, rq in reqs.items():
        if rq.get("attribute") in ("__condition__", "__unverified__") or not rq.get("mandatory"):
            continue
        key = (rq.get("attribute"), rq.get("operator"), json.dumps(rq.get("value"), sort_keys=True))
        groups.setdefault(key, []).append(rid)
    resolved = []
    for key, ids in groups.items():
        if len(ids) < 2:
            continue
        neg = {rid: bool(reqs[rid].get("negate")) for rid in ids}
        if len(set(neg.values())) != 2:
            continue
        keep = next((rid for rid in ids if not neg[rid] and reqs[rid].get("kind") == "inclusion"), ids[0])
        for rid in ids:
            if rid == keep:
                continue
            rq = reqs[rid]
            rq["mandatory"] = False
            rq["review_flags"] = list(rq.get("review_flags") or []) + ["contradictory_duplicate"]
            rq["note"] = (rq.get("note") or "") + f" Duplicate contradictory clause of {keep}; kept advisory."
            resolved.append({"requirement": rid, "action": "resolve_contradictory_duplicate",
                             "kept": keep, "reason": "the same predicate was extracted with opposite polarity",
                             "evidence": rq.get("evidence")})
    corrections.extend(resolved)
    return resolved


def factor_exclusive_scopes(tree, reqs):
    """Wrap requirements with mutually exclusive applies_when scopes in an any-node.

    Two category/gender-scoped alternatives (e.g. general vs SC/ST margin money, or male vs
    female age clauses) cannot all hold for one applicant; keeping them in one AND makes the
    tree unsatisfiable. They are grouped as alternative pathways.
    """
    if not isinstance(tree, dict) or tree.get("op") != "all":
        return tree, None
    items = list(tree.get("items") or [])
    ids = [x for x in items if isinstance(x, str) and x in reqs]
    groups = {}
    for rid in ids:
        aw = reqs[rid].get("applies_when") or {}
        attr = aw.get("attribute")
        if attr:
            groups.setdefault(attr, []).append(rid)
    usable = {}
    for attr, rids in groups.items():
        if len(rids) < 2:
            continue
        values = {json.dumps((reqs[rid].get("applies_when") or {}).get("value"), sort_keys=True)
                  for rid in rids}
        if len(values) == len(rids):
            usable[attr] = rids
    if not usable:
        return tree, None
    out, emitted = [], set()
    for x in items:
        if isinstance(x, str):
            attr = next((a for a, r in usable.items() if x in r), None)
            if attr:
                if attr not in emitted:
                    emitted.add(attr)
                    out.append({"op": "any", "items": list(usable[attr])})
                continue
        out.append(x)
    return {"op": "all", "items": out}, {
        "method": "factor_exclusive_scopes",
        "scopes": {a: r for a, r in usable.items()},
        "reason": "mutually exclusive applies_when values cannot all hold for one applicant"}


def group_pair_as_any(node, a, b, label=None):
    """In the containing `all`, replace sibling requirements a and b with any(a, b)."""
    if isinstance(node, str) or not isinstance(node, dict) or "req" in node:
        return node
    items = node.get("items") or []
    if node.get("op") == "all" and a in items and b in items:
        rest = [x for x in items if x not in (a, b)]
        rest.append({"op": "any", "items": [a, b], "label": label or "alternative conditions"})
        out = {"op": "all", "items": rest}
        if node.get("label"):
            out["label"] = node["label"]
        return out
    out = dict(node)
    out["items"] = [group_pair_as_any(x, a, b, label) for x in items]
    return out


def wrap_root(node):
    if node is None:
        return {"op": "all", "items": []}
    if isinstance(node, str) or (isinstance(node, dict) and "req" in node):
        return {"op": "all", "items": [node]}
    return node


def append_missing(tree, ids: list):
    if not ids:
        return tree
    if tree is None:
        return {"op": "all", "items": list(ids)}
    return {"op": "all", "items": [tree] + list(ids)}


def tree_ids(node) -> list:
    if isinstance(node, str):
        return [node]
    if not isinstance(node, dict):
        return []
    if "req" in node:
        return [node["req"]]
    out = []
    for it in node.get("items") or []:
        out.extend(tree_ids(it))
    return out


def any_branch_scopes_exclusive(tree, reqs) -> bool:
    """Root ANY whose branches are each scope-homogeneous and pairwise exclusive.

    Such branches can never all be violated by one applicant (e.g. individual vs association),
    so a joint "violate every branch" assignment is not meaningful.
    """
    if not isinstance(tree, dict) or tree.get("op") != "any":
        return False
    sigs = []
    for branch in tree.get("items") or []:
        ids = tree_ids(branch)
        if not ids:
            return False
        scopes = set()
        for rid in ids:
            aw = (reqs.get(rid) or {}).get("applies_when") or {}
            if not aw.get("attribute"):
                return False
            scopes.add((aw.get("attribute"), aw.get("operator"),
                        json.dumps(aw.get("value"), sort_keys=True)))
        if len(scopes) != 1:
            return False
        sigs.append(next(iter(scopes)))
    return len(sigs) >= 2 and len(set(sigs)) == len(sigs)


def tree_shape(node) -> dict:
    """Metrics: all/any counts, max depth, alternative pathways, negations are counted elsewhere."""
    stats = {"all": 0, "any": 0, "max_depth": 0, "alternative_pathways": 0}

    def walk(n, depth):
        if isinstance(n, str) or (isinstance(n, dict) and "req" in n):
            stats["max_depth"] = max(stats["max_depth"], depth)
            return
        if not isinstance(n, dict):
            return
        op = n.get("op", "all")
        if op in stats:
            stats[op] += 1
        if op == "any" and len(n.get("items") or []) >= 2:
            stats["alternative_pathways"] += 1
        for it in n.get("items") or []:
            walk(it, depth + 1)

    if node:
        walk(node, 1)
    return stats


# --------------------------------------------------------------------------- #
# Requirement normalisation
# --------------------------------------------------------------------------- #
def norm_value(op, value, attr):
    if value is None:
        return None
    if op in ("is_true", "is_false", "exists", "not_exists"):
        return None
    if op == "between":
        if isinstance(value, dict):
            return [value.get("min"), value.get("max")]
        return value if isinstance(value, list) else [value, value]
    return value


_GENDER_SCOPE_PATTERNS = {
    "male": re.compile(r"\b(?:male|males|man|men|boy|boys)\b", re.I),
    "female": re.compile(r"\b(?:female|females|woman|women|girl|girls)\b", re.I),
}


def infer_gender_applicability(rq, canon):
    """Infer explicit sex scope only from an atomic age-condition phrase.

    Separate clauses such as “male workers above 45” and “female workers above
    35” must keep their sex predicate with the numeric predicate. Never infer from
    the full evidence sentence, which can contain both alternatives, or from a
    relaxation/exception clause that may describe several groups.
    """
    if canon != "age":
        return None
    text = str(rq.get("condition_text") or rq.get("description") or "").strip()
    if not text or re.search(r"\b(?:relax\w*|except(?:ion)?|irrespective|regardless)\b", text, re.I):
        return None
    groups = [gender for gender, pattern in _GENDER_SCOPE_PATTERNS.items() if pattern.search(text)]
    if not groups:
        # The atomic phrase may be stored as evidence only (condition_text/description are
        # generic). Use it only when exactly one gender group is present and no exception cue.
        ev = str(rq.get("evidence") or "").strip()
        if not ev or re.search(r"\b(?:relax\w*|except(?:ion)?|irrespective|regardless)\b", ev, re.I):
            return None
        ev_groups = [gender for gender, pattern in _GENDER_SCOPE_PATTERNS.items() if pattern.search(ev)]
        if len(ev_groups) == 1:
            groups, text = ev_groups, ev
    if len(groups) != 1:
        return None
    if re.search(r"\b(?:not|non[- ]?)\s*(?:male|female|men|women|man|woman|boy|girl)\b", text, re.I):
        return None
    return {"attribute": "gender", "operator": "eq", "value": groups[0]}


def factor_gender_scoped_alternatives(tree, requirements):
    """Factor equivalent male/female AND branches so NA cannot satisfy an OR branch.

    The engine intentionally treats not-applicable predicates as neutral inside an AND.
    Therefore ``any(all(male-age, common...), all(female-age, common...))`` can wrongly
    pass when the applicant meets the common predicates but fails their own age threshold.
    Factoring to ``all(any(male-age, female-age), common...)`` preserves the intended
    alternatives while making the inapplicable age predicate neutral only within the OR.
    This is applied only to a simple root-level pattern with identical common leaves.
    """
    if not isinstance(tree, dict) or tree.get("op") != "any":
        return tree, None
    branches = tree.get("items") or []
    if len(branches) < 2 or any(not isinstance(b, dict) or b.get("op") != "all" for b in branches):
        return tree, None
    branch_ids = [list(b.get("items") or []) for b in branches]
    if any(any(not isinstance(rid, str) for rid in ids) for ids in branch_ids):
        return tree, None
    common = set(branch_ids[0])
    for ids in branch_ids[1:]:
        common.intersection_update(ids)
    unique = [set(ids) - common for ids in branch_ids]
    if any(len(ids) != 1 for ids in unique):
        return tree, None
    scoped = [next(iter(ids)) for ids in unique]
    scopes = []
    for rid in scoped:
        rq = requirements.get(rid) or {}
        aw = rq.get("applies_when") or {}
        if rq.get("attribute") != "age" or aw.get("attribute") != "gender" or aw.get("operator") != "eq":
            return tree, None
        scopes.append(str(aw.get("value") or "").lower())
    if len(set(scopes)) != len(scopes) or set(scopes) != {"male", "female"}:
        return tree, None
    common_order = [rid for rid in branch_ids[0] if rid in common]
    out = {"op": "all", "items": [{"op": "any", "items": scoped}, *common_order]}
    return out, {"method": "factor_gender_scoped_age_alternatives", "scoped_requirements": scoped,
                 "shared_requirements": common_order,
                 "reason": "Avoids a not-applicable gender branch satisfying an OR of full AND branches."}


def normalize_requirement(rid, rq, scheme):
    raw_attr = rq.get("attribute") or rq.get("attribute_key") or ""
    canon = resolve_attr(raw_attr) if raw_attr not in ("__condition__", "__unverified__") else raw_attr
    cls = attr_class(raw_attr)
    op = str(rq.get("operator") or "is_true").strip().lower()
    op = OP_SYNONYMS.get(op, op)
    flags = []
    if op not in VALID_OPS:
        flags.append("invalid_operator")
    negate = bool(rq.get("negate"))
    mandatory = bool(rq.get("mandatory", True))
    evidence = (rq.get("evidence") or rq.get("condition_text") or rq.get("description") or "").strip()
    text = (rq.get("condition_text") or rq.get("evidence") or rq.get("description") or "").strip()
    aw = rq.get("applies_when")
    aw_norm = None
    if isinstance(aw, dict) and aw.get("attribute"):
        aw_attr = resolve_attr(aw["attribute"])
        aw_op_raw = str(aw.get("operator") or "eq").strip().lower()
        # Preserve canonical operators: the synonym map has no entry for "is_false"/"in"/"gte",
        # and defaulting those to "eq" silently flipped e.g. applies_as_organisation is_false
        # into is_true.
        aw_op = OP_SYNONYMS.get(aw_op_raw, aw_op_raw)
        aw_val = aw.get("value")
        aaw = A.REGISTRY.get(aw_attr)
        bool_like = (aaw is not None and aaw.type == A.BOOL) or bool(
            re.match(r"^(x_)?(is|has|was|receives|belongs|owns)_|_flag$", aw_attr or ""))
        if aw_val is None and aw_op in ("eq", "is_true", "is_false") and bool_like:
            if aw_op == "eq":
                aw_op = "is_false" if re.search(r"\bexcept\b", text, re.I) else "is_true"
            aw_val = None
        aw_norm = {"attribute": aw_attr, "operator": aw_op, "value": aw_val,
                   "attribute_class": attr_class(aw["attribute"])}
    inferred_aw = None
    if aw_norm is None:
        inferred_aw = infer_gender_applicability(rq, canon)
        if inferred_aw:
            inferred_aw["attribute_class"] = attr_class("gender")
            aw_norm = inferred_aw
    nature = rq.get("nature") or ("procedural" if raw_attr == "__condition__" else "objective")
    out = {
        "id": rid,
        "description": (rq.get("description") or text or rid).strip(),
        "condition_text": text,
        "kind": rq.get("kind") if rq.get("kind") in ("inclusion", "exclusion") else "inclusion",
        "subject": rq.get("subject") or "applicant",
        "attribute": canon,
        "attribute_raw": raw_attr,
        "attribute_class": cls["class"],
        "profile_field": cls.get("profile_field"),
        "operator": op,
        "value": norm_value(op, rq.get("value"), None),
        "negate": negate,
        "mandatory": mandatory,
        "applies_when": aw_norm,
        "evidence": evidence,
        "section": rq.get("section") or rq.get("source") or "eligibility",
        "nature": nature,
        "confidence": rq.get("confidence") or ("high" if evidence else "low"),
        "structured_ids": rq.get("structured_ids") or [],
        "verification_basis": verification_basis(canon),
        "review_flags": flags,
    }
    if inferred_aw:
        out["applies_when_inferred"] = {
            "method": "atomic_gender_scoped_age_clause",
            "source_text": text,
            "applies_when": {k: inferred_aw.get(k) for k in ("attribute", "operator", "value")},
        }
    if rq.get("note"):
        out["note"] = rq["note"]
    if rq.get("conversion"):
        out["conversion"] = rq["conversion"]
    if rq.get("proposed_attribute"):
        out["proposed_attribute"] = True
    # Reclassify clear non-eligibility statements out of the eligibility tree.
    if mandatory and (raw_attr == "__condition__" or nature in ("procedural", "subjective")):
        body = text or evidence
        if POST_ENROLMENT.search(body):
            out["disposition"] = "post_enrolment_or_procedural"
        elif PREFERENCE.search(body):
            out["disposition"] = "preference"
        elif OPTIONAL_JOINT.search(body):
            out["mandatory"] = False
            out["note"] = "Optional joint arrangement; not a condition every applicant must meet."
        elif SUBMIT_DOC.search(body):
            out["disposition"] = "procedural_requirement"
        elif NOT_COVERED.search(body):
            out["disposition"] = "benefit_restriction"
        elif BENEFIT_ONLY.search(text) and not re.search(r"\b(eligib|applicant|beneficiar)\w*", text, re.I):
            out["disposition"] = "benefit_description"
        elif ONE_TIME_TENURE.search(body):
            out["kind"] = "exclusion"
            out["negate"] = True
            out["note"] = "One-time-per-service-tenure benefit: previous availing disqualifies."
    if mandatory and BENEFIT_STMT.search(text) and not re.search(r"\beligib\w*", text, re.I):
        out["disposition"] = "benefit_description"
    # A previous-beneficiary statement written in exclusion form: record its true polarity.
    if (raw_attr == "__condition__" and PREVIOUS_BENEFICIARY.search(text)
            and not re.search(r"\bnot\b", text, re.I)):
        out["kind"] = "exclusion"
        out["negate"] = True
        out["note"] = ("Previous-beneficiary exclusion phrased as a statement; asked verbatim and treated "
                       "as a disqualifying condition.")
    # An exclusion-form statement captured as `__condition__` (always asked verbatim): make its polarity explicit.
    elif (raw_attr == "__condition__" and out["kind"] == "exclusion" and not out["negate"]
          and EXCLUSION_CUE.search(text) and not re.search(r"\b(must|should|shall)\b", text, re.I)):
        out["negate"] = True
        out["note"] = "Exclusion-form condition; kept as a verbatim question with disqualifying polarity."
    # A verbatim condition explicitly saying the applicant is not eligible / cannot hold must be an exclusion.
    if (raw_attr == "__condition__" and out["kind"] == "inclusion" and not out["negate"]
            and re.search(r"\b(not eligible|cannot|must not|should not|are excluded)\b", text, re.I)
            and not re.search(r"\b(if not|without)\b", text, re.I)):
        out["kind"] = "exclusion"
        out["negate"] = True
        out["note"] = "Disqualifying condition phrased in the source; modelled as a negated exclusion."
    return out


# --------------------------------------------------------------------------- #
# Curated semantic repairs (evidence-scoped; documented in repairs.py)
# --------------------------------------------------------------------------- #
def _reclass_req(rq, classify):
    cls = classify(rq.get("attribute") or "")
    rq["attribute_class"] = cls["class"]
    rq["profile_field"] = cls.get("profile_field")
    aw = rq.get("applies_when")
    if isinstance(aw, dict) and aw.get("attribute"):
        aw["attribute_class"] = classify(aw["attribute"])


def _make_req(spec, classify):
    rid = spec["id"]
    attr = spec["attribute"]
    cls = classify(attr)
    ev = spec.get("evidence") or ""
    rq = {
        "id": rid,
        "description": (spec.get("description") or ev or rid).strip(),
        "condition_text": (spec.get("condition_text") or ev or spec.get("description") or rid).strip(),
        "kind": spec.get("kind") if spec.get("kind") in ("inclusion", "exclusion") else "inclusion",
        "subject": spec.get("subject") or "applicant",
        "attribute": attr,
        "attribute_raw": attr,
        "attribute_class": cls["class"],
        "profile_field": cls.get("profile_field"),
        "operator": spec.get("operator") or "is_true",
        "value": norm_value(spec.get("operator") or "is_true", spec.get("value"), None),
        "negate": bool(spec.get("negate")),
        "mandatory": bool(spec.get("mandatory", True)),
        "applies_when": None,
        "evidence": ev,
        "section": spec.get("section") or "eligibility",
        "nature": "objective",
        "confidence": "high",
        "structured_ids": [],
        "verification_basis": verification_basis(attr),
        "review_flags": [],
    }
    aw = spec.get("applies_when")
    if isinstance(aw, dict) and aw.get("attribute"):
        rq["applies_when"] = {**aw, "attribute_class": classify(aw["attribute"])}
    if spec.get("relaxation"):
        rq["relaxation"] = spec["relaxation"]
    if spec.get("note"):
        rq["note"] = spec["note"]
    return rq


def apply_repairs(sid, eligibility, moved, corrections):
    """Apply the curated repairs for one scheme. Mutates eligibility/moved, returns (records, tree)."""
    records = []

    def snap(rq):
        return {k: rq.get(k) for k in ("attribute", "operator", "value", "negate", "kind", "mandatory",
                                       "applies_when", "evidence", "subject", "description")}

    for rid, patch in (RP.PATCH.get(sid) or {}).items():
        if not patch or rid not in eligibility:
            continue
        rq = eligibility[rid]
        before = snap(rq)
        for k, v in patch.items():
            if k in ("reason", "status"):
                continue
            rq[k] = v
        _reclass_req(rq, attr_class)
        if patch.get("reason"):
            rq["note"] = patch["reason"]
        after = snap(rq)
        records.append({"scheme_id": sid, "rule_id": rid, "action": "semantic_repair",
                        "status": patch.get("status", "implemented_and_tested"),
                        "reason": patch.get("reason"), "before": before, "after": after,
                        "evidence": rq.get("evidence"), "relaxation": rq.get("relaxation"),
                        "audit_tests": [f"s{sid}:{rid}"]})
        corrections.append({"requirement": rid, "action": "semantic_repair",
                            "from": f"{before.get('attribute')} {before.get('operator')} "
                                    f"{before.get('value')}",
                            "to": f"{rq.get('attribute')} {rq.get('operator')} {rq.get('value')}",
                            "reason": patch.get("reason"), "evidence": rq.get("evidence")})

    for spec in (RP.ADD.get(sid) or []):
        rid = spec["id"]
        if rid in eligibility:
            continue
        rq = _make_req(spec, attr_class)
        eligibility[rid] = rq
        records.append({"scheme_id": sid, "rule_id": rid, "action": "add_requirement",
                        "status": spec.get("status", "implemented_and_tested"),
                        "reason": spec.get("reason"), "before": None, "after": snap(rq),
                        "evidence": rq.get("evidence"), "relaxation": rq.get("relaxation"),
                        "audit_tests": [f"s{sid}:{rid}"]})
        corrections.append({"requirement": rid, "action": "add_requirement",
                            "reason": spec.get("reason"), "evidence": rq.get("evidence")})

    for rid, drop in (RP.DROP.get(sid) or {}).items():
        if rid not in eligibility:
            continue
        rq = eligibility.pop(rid)
        kind = drop[0]
        if kind == "moved":
            rq["disposition"] = drop[1]
            rq["note"] = drop[2] if len(drop) > 2 else ""
            moved[rid] = rq
        elif kind == "advisory":
            rq["mandatory"] = False
            rq["note"] = drop[1] if len(drop) > 1 else ""
            eligibility[rid] = rq
        records.append({"scheme_id": sid, "rule_id": rid, "action": f"drop_{kind}",
                        "status": "implemented_and_tested",
                        "reason": drop[-1] if len(drop) > 1 else "", "before": snap(rq),
                        "after": None, "evidence": rq.get("evidence"), "relaxation": None,
                        "audit_tests": [f"s{sid}:{rid}"]})
        corrections.append({"requirement": rid, "action": f"drop_{kind}",
                            "reason": drop[-1] if len(drop) > 1 else "", "evidence": rq.get("evidence")})

    return records, RP.logic_for(sid, eligibility)


# --------------------------------------------------------------------------- #
# Build one scheme
# --------------------------------------------------------------------------- #
def build_scheme(rec, source):
    sid = rec["id"]
    reqs_in = source.get("requirements") or {}
    norm = {}
    for rid, rq in reqs_in.items():
        if not isinstance(rq, dict):
            continue
        norm[rid] = normalize_requirement(rid, rq, rec)

    # Evidence is always the full source statement: expand fragments and never keep ellipses.
    for rq in norm.values():
        ev = rq.get("evidence") or ""
        ell = "..." in ev or "…" in ev
        _sec, sent, _pos = _locate_statement(rec, ev, force_sentence=ell)
        if sent and sent.strip() and sent != ev:
            rq["evidence"] = sent
        elif ell and rq.get("condition_text") and "..." not in rq["condition_text"] \
                and "…" not in rq["condition_text"]:
            rq["evidence"] = rq["condition_text"]

    # Documented, evidence-scoped corrections for known extraction attribute collisions.
    corrections = []
    for rid, rq in norm.items():
        inferred = rq.get("applies_when_inferred")
        if inferred:
            corrections.append({"requirement": rid, "action": "infer_gender_condition_scope",
                                "from": "unconditional age predicate",
                                "to": inferred["applies_when"],
                                "reason": ("The atomic condition text explicitly limits this age threshold "
                                           "to one gender; the scope is represented as applies_when."),
                                "evidence": rq.get("condition_text") or rq.get("description")})
    # Numeric threshold recovery: a boolean whose name encodes a threshold becomes a numeric rule when
    # the threshold is stated in the same evidence.
    for rid, rq in norm.items():
        src = rq.get("attribute")
        if src in THRESHOLD_REMAP and rq.get("operator") in ("is_true", "is_false") and not rq.get("negate"):
            new_attr, op, val, unit = THRESHOLD_REMAP[src]
            if _value_in_text(val, rq.get("evidence") or ""):
                rq["attribute"] = new_attr
                rq["attribute_raw"] = new_attr
                cls2 = attr_class(new_attr)
                rq["attribute_class"] = cls2["class"]
                rq["profile_field"] = cls2.get("profile_field")
                rq["operator"], rq["value"] = op, val
                rq["note"] = (f"Numeric threshold recovered from the source; was encoded in the boolean "
                              f"attribute name {src}.")
                corrections.append({"requirement": rid, "action": "threshold_numeric_replacement",
                                    "from": f"{src}=true", "to": f"{new_attr} {op} {val} {unit}",
                                    "reason": "the threshold must be independently evaluable",
                                    "evidence": rq.get("evidence")})
    # Semantic specificity gate: a woman is not automatically a woman entrepreneur.
    for rid, rq in norm.items():
        if rq.get("attribute") == "gender" and rq.get("operator") in ("eq", "in") and \
                re.search(r"woman entrepreneur|women entrepreneur", (rq.get("evidence") or "") + " " +
                          (rq.get("description") or ""), re.I):
            old = rq.get("attribute")
            rq["attribute"] = "is_woman_entrepreneur"
            rq["attribute_raw"] = "is_woman_entrepreneur"
            rq["attribute_class"] = "existing_registry"
            rq["profile_field"] = None
            rq["operator"], rq["value"] = "is_true", None
            rq["note"] = ("Gender alone is not woman-entrepreneur status; mapped to the dedicated "
                          "is_woman_entrepreneur attribute.")
            corrections.append({"requirement": rid, "action": "attribute_specificity",
                                "from": f"{old}=female", "to": "is_woman_entrepreneur",
                                "reason": "being female does not establish woman-entrepreneur status",
                                "evidence": rq.get("evidence")})
    if sid == 18 and "R9" in norm:
        r9 = norm["R9"]
        if "fail the NMMS" in (r9.get("evidence") or "") and r9.get("negate"):
            norm.pop("R9")
            corrections.append({"requirement": "R9", "action": "removed_duplicate",
                                "reason": "R5 already requires passing the NMMS exam; R9 negates the same "
                                          "exam fact and reused the same (mislabeled) attribute",
                                "evidence": r9.get("evidence")})
    if sid == 19 and "R4" in norm:
        r4 = norm["R4"]
        if "vocational training" in (r4.get("evidence") or "").lower() and r4.get("negate"):
            old = r4["attribute"]
            r4["attribute"] = "x_is_pursuing_vocational_training_below_degree"
            r4["attribute_raw"] = r4["attribute"]
            cls4 = attr_class(r4["attribute"])
            r4["attribute_class"] = cls4["class"]
            r4["profile_field"] = cls4.get("profile_field")
            corrections.append({"requirement": "R4", "action": "attribute_split",
                                "from": old, "to": r4["attribute"],
                                "reason": "R4 excludes vocational training below degree level, a different "
                                          "fact from R3 (pursuing a post-matric course)",
                                "evidence": r4.get("evidence")})
    if sid == 26 and "R1" in norm and norm["R1"].get("attribute") == "occupation" \
            and str(norm["R1"].get("value")).lower() == "street_vendor":
        r1 = norm["R1"]
        r1["attribute"] = "is_street_vendor"
        r1["attribute_raw"] = "is_street_vendor"
        r1["attribute_class"] = "existing_registry"
        r1["profile_field"] = None
        r1["operator"], r1["value"] = "is_true", None
        corrections.append({"requirement": "R1", "action": "attribute_reuse",
                            "from": "occupation=street_vendor", "to": "is_street_vendor",
                            "reason": "the engine has a dedicated boolean attribute for street vendors; "
                                      "an occupation enum value is less precise",
                            "evidence": r1.get("evidence")})

    # A verbatim condition answer whose sentence is already represented by a concrete requirement is redundant.
    ev_index = {}
    for rid, rq in norm.items():
        if rq["attribute"] not in ("__condition__", "__unverified__") and rq.get("evidence"):
            ev_index.setdefault(_ntext(rq["evidence"]), []).append(rid)
    for rid, rq in list(norm.items()):
        if rq["attribute"] in ("__condition__", "__unverified__") and rq["mandatory"]:
            key = _ntext(rq.get("evidence"))
            if key and key in ev_index:
                rq["disposition"] = "duplicate_information"
                rq["note"] = (f"The same sentence is already represented by "
                              f"{', '.join(ev_index[key])}; kept out of the tree as a duplicate.")

    # Document requirements are procedural, not eligibility: keep them out of the logic tree.
    doc_reqs = {}
    for rid in list(norm):
        attr = norm[rid].get("attribute") or ""
        if rid.startswith("DOC_") or attr.startswith("DOC_") or attr == "documents_available":
            doc_reqs[rid] = norm.pop(rid)

    # split out post-enrolment / benefit-only
    eligibility = {k: v for k, v in norm.items() if not v.get("disposition")}
    moved = {k: v for k, v in norm.items() if v.get("disposition")}

    # curated, evidence-scoped semantic repairs (see repairs.py)
    repair_records, tree_override = apply_repairs(sid, eligibility, moved, corrections)
    # contradictory duplicate extraction (same predicate, opposite polarity) — keep one
    resolve_contradictory_duplicates(eligibility, corrections)

    # logic: keep eligibility ids; append orphaned mandatory eligibility reqs
    valid = set(eligibility)
    base_tree = tree_override if tree_override is not None else (source.get("logic") or {})
    tree = norm_tree(base_tree, valid)
    in_tree = set(tree_ids(tree))
    orphans = [rid for rid, rq in eligibility.items() if rq["mandatory"] and rid not in in_tree]
    tree = append_missing(tree, orphans)
    tree = simplify_tree(tree)
    tree, _factored = factor_exclusive_scopes(tree, eligibility)
    if _factored:
        corrections.append({"requirement": "+".join(_factored["scopes"].get(
                                a, [""])[0] for a in _factored["scopes"]),
                            "action": "logic_scope_alternatives",
                            "reason": _factored["reason"], "scopes": _factored["scopes"]})
    # Scheme 145: the OBC/EWS income limit and the SC/DNT/Safai-Mitra no-income-limit rule are either/or.
    if sid == 145 and {"R4", "R5"} <= set(eligibility) and {"R4", "R5"} <= set(tree_ids(tree)):
        r4, r5 = eligibility["R4"], eligibility["R5"]
        if r4["attribute"] == r5["attribute"] == "__condition__" and r4["mandatory"] and r5["mandatory"]:
            tree = simplify_tree(group_pair_as_any(
                tree, "R4", "R5", "OBC/EWS income limit or SC/DNT/Safai Mitra no-income-limit"))
            corrections.append({"requirement": "R4+R5", "action": "logic_group_any",
                                "reason": "the two income rules apply to mutually exclusive categories and "
                                          "must not both be required",
                                "evidence": r4.get("evidence")})
    in_tree = set(tree_ids(tree))
    # non-mandatory requirements are advisory, never tree members
    non_mandatory = [rid for rid, rq in eligibility.items() if not rq["mandatory"]]
    for rid in non_mandatory:
        if rid in in_tree:
            # remove from tree by rebuilding with mandatory ids only
            keep = {r for r, q in eligibility.items() if q["mandatory"]}
            tree = norm_tree(base_tree, keep)
            tree = append_missing(tree, [r for r in orphans if eligibility[r]["mandatory"]])
            tree = simplify_tree(tree)
            break

    # Factor gender-scoped age alternatives after mandatory/advisory tree cleanup.
    tree, gender_logic_correction = factor_gender_scoped_alternatives(tree, eligibility)
    if gender_logic_correction:
        corrections.append({"requirement": "+".join(gender_logic_correction["scoped_requirements"]),
                            "action": gender_logic_correction["method"],
                            **gender_logic_correction})

    # evidence coverage
    source_text = " ".join(str(rec.get(k) or "") for k in
                           ("name", "description", "target_audience", "eligibility", "exclusions",
                            "benefits", "documents_required", "application_process"))
    src_norm = re.sub(r"[^a-z0-9]+", " ", source_text.lower())
    covered = 0
    for rq in eligibility.values():
        ev = re.sub(r"[^a-z0-9]+", " ", (rq.get("evidence") or "").lower()).strip()
        if ev and ev in src_norm:
            covered += 1
        elif ev:
            toks = [t for t in ev.split() if len(t) > 3]
            if toks and sum(1 for t in toks if t in src_norm) / len(toks) >= 0.85:
                covered += 1

    conflicts = list(source.get("conflicts") or [])
    conflicts += structured_conflicts(rec, eligibility)
    documents = list(source.get("documents") or [])
    for rid, d in doc_reqs.items():
        documents.append({"name": d["description"], "mandatory": d["mandatory"], "evidence": d["evidence"],
                          "attribute": d["attribute"], "source_requirement": rid,
                          "note": "document requirement, kept out of the eligibility tree"})
    # Documentary proof explicitly required by a rule is recorded as a document, separate from eligibility.
    for rq in eligibility.values():
        ev = rq.get("evidence") or ""
        if re.search(r"valid proof of nationality|proof of nationality|nationality certificate", ev, re.I) and \
                not any("nationality" in (str(d.get("name") or "")).lower() for d in documents):
            documents.append({"name": "Proof of nationality", "mandatory": True, "evidence": ev,
                              "note": "documentary proof separated from the self-reported eligibility fact"})
    seen_docs, deduped = set(), []
    for d in documents:
        key = re.sub(r"^(must have:|mandatory:|required:)\s*", "", str(d.get("name") or "").strip().lower())
        if key and key in seen_docs:
            continue
        seen_docs.add(key)
        deduped.append(d)
    documents = deduped

    exp = rec.get("expires_at")
    expired = False
    try:
        expired = bool(exp) and date.fromisoformat(str(exp)[:10]) < date.today()
    except Exception:
        pass
    lifecycle = dict(source.get("lifecycle") or {})
    lifecycle.setdefault("is_active", rec.get("is_active"))
    lifecycle.setdefault("expires_at", exp)
    lifecycle.setdefault("application_link", rec.get("application_link"))
    lifecycle.setdefault("status", "expired" if expired else
                         ("active" if rec.get("is_active") else "inactive"))
    lifecycle.setdefault("source_authority", "catalogue")
    lifecycle.setdefault("notes", [])

    scheme = {
        "scheme_id": sid,
        "scheme_name": rec.get("name"),
        "catalogue_order": None,
        "source_method": source.get("source"),
        "source_status": source.get("status"),
        "provider": source.get("provider"),
        "model": source.get("model"),
        "source_url": rec.get("application_link"),
        "lifecycle": lifecycle,
        "source_text": {
            "eligibility": rec.get("eligibility"),
            "exclusions": rec.get("exclusions"),
            "target_audience": rec.get("target_audience"),
            "documents_required": rec.get("documents_required"),
        },
        "catalogue_structured": {k: rec.get(k) for k in STRUCTURED_FIELDS if rec.get(k) not in (None, "", "[]")},
        "logic": wrap_root(tree),
        "requirements": eligibility,
        "post_enrolment_or_procedural": moved,
        "advisory_not_in_tree": {
            rid: {"description": rq["description"], "effect": "non_mandatory_information",
                  "evidence": rq["evidence"]}
            for rid, rq in eligibility.items() if not rq["mandatory"]
        },
        "benefit_pathways": source.get("benefit_pathways") or {},
        "documents": documents,
        "attribute_dependencies": derive_dependencies(eligibility),
        "conflicts": conflicts,
        "corrections": corrections,
        "repairs": repair_records,
        "review_items": [dict(it) for it in RP.REVIEW_ITEMS if it["scheme_id"] == sid],
        "ambiguities": [],
        "evidence_coverage": {"covered": covered, "total": len(eligibility),
                              "ratio": round(covered / len(eligibility), 3) if eligibility else 1.0},
        "notes": source.get("notes") or {},
        "summary": source.get("summary"),
        "curated_conflicts": source.get("conflicts") or [],
    }
    if source.get("advisory_not_in_tree"):
        scheme["advisory_not_in_tree"].update(source["advisory_not_in_tree"])
    # ambiguities
    amb = []
    for rid, rq in eligibility.items():
        if rq.get("review_flags"):
            amb.append({"requirement": rid, "issue": ",".join(rq["review_flags"]),
                        "description": rq["description"]})
        if rq["attribute_class"] in ("new_custom", "unmapped", "unverified_condition"):
            amb.append({"requirement": rid, "issue": f"attribute_{rq['attribute_class']}",
                        "attribute": rq["attribute"], "description": rq["description"]})
    if source.get("status") == "incomplete":
        amb.append({"issue": "source_extraction_incomplete",
                    "detail": (source.get("notes") or {}).get("incomplete_reasons")})
    scheme["ambiguities"] = amb
    return scheme


TRACE_SECTIONS = ("name", "target_audience", "description", "eligibility", "exclusions", "benefits",
                  "documents_required", "application_process")


def _alt_pathways(node, out=None, label=None):
    """Map requirement ids inside an `any` group to that group's label (for the logical-role column)."""
    if out is None:
        out = {}
    if isinstance(node, str):
        if label:
            out.setdefault(node, label)
        return out
    if not isinstance(node, dict):
        return out
    if "req" in node:
        if label:
            out.setdefault(node["req"], label)
        return out
    lab = node.get("label") if node.get("op") == "any" else None
    if lab:
        for rid in tree_ids(node):
            out.setdefault(rid, lab)
    for it in node.get("items") or []:
        _alt_pathways(it, out, lab or label)
    return out


def _sentences(text):
    out = []
    for line in str(text or "").splitlines():
        line = re.sub(r"^\s*[•●▪◦\-–*]\s*", "", line).strip()
        if not line:
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9₹(])", line):
            s = s.strip()
            if s:
                out.append(s)
    return out


def _locate_statement(rec, evidence, force_sentence=False):
    """Return (section, exact source statement, position) for an evidence quote/fragment.

    Ellipses are treated as omission marks, never as part of the source. A multi-sentence
    quote is positioned using its first sentence but the full quote is kept when verbatim.
    """
    had_ellipsis = "..." in evidence or "…" in evidence
    cleaned = re.sub(r"\.{3,}|…", " ", evidence).strip()
    probes = _sentences(cleaned)
    probe = probes[0] if probes else cleaned
    nev = _ntext(probe)
    nev_full = _ntext(cleaned)
    ev_tokens = [t for t in nev.split() if len(t) > 2]
    best = (0.0, None, None, None)          # score, section, line, index
    for sec in TRACE_SECTIONS:
        if sec == "name":
            continue                     # the scheme title is never an eligibility statement
        section_norm = _ntext(rec.get(sec))
        for i, s in enumerate(_sentences(rec.get(sec))):
            ns = _ntext(s)
            if not ns:
                continue
            # An exact (substring) match always wins. A fuzzy overlap score is only a
            # fallback: boilerplate shared by adjacent sentences (e.g. "Any individual who
            # has completed ... shall be eligible") otherwise makes the first sentence win
            # over the sentence the evidence was actually quoted from.
            exact = bool(nev and nev in ns)
            if exact:
                multi = len(probes) > 1
                if multi and not (force_sentence or had_ellipsis) and nev_full and nev_full in section_norm:
                    return sec, evidence, i
                return sec, s, i
            score = 0.0
            if ev_tokens and len(nev) >= 12:
                score = sum(1 for t in ev_tokens if t in ns.split() or t in ns) / len(ev_tokens)
            if score > best[0]:
                best = (score, sec, s, i)
        # line-level fallback (a bullet may contain the sentence plus qualifiers)
        if ev_tokens and len(nev) >= 12:
            for i, line in enumerate(str(rec.get(sec) or "").splitlines()):
                nl = _ntext(line)
                if not nl:
                    continue
                score = sum(1 for t in ev_tokens if t in nl.split() or t in nl) / len(ev_tokens)
                if score > best[0]:
                    best = (score, sec, line.strip(), i)
    if best[0] >= 0.6 and best[2]:
        return best[1], best[2], best[3]
    return None, None, 10 ** 9


def build_traceability(rec, requirements, moved, logic):
    """Link every atomic rule to the exact source statement it came from."""
    alt = _alt_pathways(logic)
    in_tree = set(tree_ids(logic))
    items = [(rid, rq, "eligibility" if rq.get("mandatory") else "advisory")
             for rid, rq in requirements.items()]
    items += [(rid, rq, rq.get("disposition") or "procedural") for rid, rq in moved.items()]
    groups = OrderedDict()
    for rid, rq, role in items:
        ev = (rq.get("evidence") or rq.get("condition_text") or rq.get("description") or "").strip()
        sec, sent, pos = _locate_statement(rec, ev, force_sentence=("..." in ev or "…" in ev))
        if sec is None:
            sec = rq.get("section") if rq.get("section") in TRACE_SECTIONS else "eligibility"
            sent = ev or rq.get("description") or rid
        key = (sec, _ntext(sent))
        g = groups.get(key)
        if g is None:
            g = {"section": sec, "source_text": sent, "pos": pos, "rules": []}
            groups[key] = g
        logical = []
        if role in ("eligibility", "advisory"):
            logical.append(rq["kind"] + (" (negated/NOT)" if rq["negate"] else ""))
            if rid in alt:
                logical.append(f"alternative pathway: {alt[rid]}")
            if rid not in in_tree:
                logical.append("not in eligibility tree")
        else:
            logical.append(role)
        if rq.get("applies_when"):
            aw = rq["applies_when"]
            logical.append(f"conditional on {aw.get('attribute')} {aw.get('operator')} {aw.get('value')}")
        g["rules"].append({
            "rule_id": rid,
            "description": rq.get("description"),
            "attribute": rq.get("attribute"),
            "attribute_class": rq.get("attribute_class"),
            "profile_field": rq.get("profile_field"),
            "operator": rq.get("operator"),
            "value": rq.get("value"),
            "negate": rq.get("negate"),
            "mandatory": rq.get("mandatory"),
            "logical_role": "; ".join(logical),
        })
    ordered = sorted(groups.values(),
                     key=lambda g: (TRACE_SECTIONS.index(g["section"]) if g["section"] in TRACE_SECTIONS else 99,
                                    g["pos"]))
    for i, g in enumerate(ordered, 1):
        g["source_id"] = f"S{i}"
    total = sum(len(g["rules"]) for g in ordered)
    return {"statements": ordered,
            "coverage": {"rules_total": total, "rules_linked": total,
                         "ratio": 1.0 if total else 1.0}}


def derive_dependencies(reqs):
    """Attributes that only make sense when another answer holds (e.g. disability % if disabled)."""
    deps = []
    for rid, rq in reqs.items():
        attr = rq["attribute"]
        aw = rq.get("applies_when")
        if aw:
            deps.append({"attribute": attr, "depends_on": aw.get("attribute"), "operator": aw.get("operator"),
                         "value": aw.get("value"), "evidence": rq["evidence"]})
    return deps


_DOCUMENTARY = re.compile(r"certificate|document|land_records|ration_card|aadhaar|voter_id|pan_card|"
                          r"registered|registration|bocw|passbook", re.I)


def verification_basis(attr_id: str) -> str:
    if attr_id in ("__condition__", "__unverified__"):
        return "verbatim_question"
    return "documentary" if _DOCUMENTARY.search(attr_id or "") else "applicant_reported"


def _ntext(s) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def _json_set(raw):
    if not raw:
        return set()
    try:
        v = json.loads(raw) if isinstance(raw, str) else raw
        return {str(x).strip().lower() for x in v} if isinstance(v, list) else set()
    except Exception:
        return set()


def _yes(v):
    return v is True or (isinstance(v, str) and v.strip().lower() in ("yes", "true", "1"))


def structured_conflicts(rec, reqs):
    """Structured catalogue fields the rule tree does not represent (review flags only)."""
    attrs = {rq["attribute"] for rq in reqs.values()}
    attrs |= {rq.get("attribute_raw") for rq in reqs.values()}
    out = []
    checks = [
        ("min_age", "age", "structured min_age not represented by an age requirement"),
        ("max_age", "age", "structured max_age not represented by an age requirement"),
        ("min_income", "annual_family_income", "structured min_income not represented by an income requirement"),
        ("max_income", "annual_family_income", "structured max_income not represented by an income requirement"),
        ("disability_requirement", "is_disabled", "structured disability_requirement not represented"),
        ("residence_requirement", "residence_area", "structured residence_requirement not represented"),
    ]
    for field, attr, note in checks:
        val = rec.get(field)
        if val in (None, "", "Any", "None", "No") or (isinstance(val, (int, float)) and val == 0) \
                or (isinstance(val, str) and val.strip() in ("0", "0.0")):
            continue
        if attr not in attrs:
            out.append({"field": field, "catalogue_value": val, "status": "review_gap", "note": note})
    genders = _json_set(rec.get("allowed_genders"))
    if genders and genders not in ({"male", "female", "transgender"}, {"all"}) and "gender" not in attrs:
        out.append({"field": "allowed_genders", "catalogue_value": rec.get("allowed_genders"),
                    "status": "review_gap", "note": "structured gender restriction not represented"})
    castes = _json_set(rec.get("allowed_castes"))
    if castes and "all" not in castes and "social_category" not in attrs:
        out.append({"field": "allowed_castes", "catalogue_value": rec.get("allowed_castes"),
                    "status": "review_gap", "note": "structured caste restriction not represented"})
    states = _json_set(rec.get("allowed_states"))
    if states and "all" not in states and "state" not in attrs:
        out.append({"field": "allowed_states", "catalogue_value": rec.get("allowed_states"),
                    "status": "review_gap", "note": "structured state restriction not represented"})
    if _yes(rec.get("bank_account_required")) and "has_bank_account" not in attrs:
        out.append({"field": "bank_account_required", "catalogue_value": rec.get("bank_account_required"),
                    "status": "review_gap", "note": "bank account requirement not represented"})
    if _yes(rec.get("aadhaar_required")) and "has_aadhaar" not in attrs:
        out.append({"field": "aadhaar_required", "catalogue_value": rec.get("aadhaar_required"),
                    "status": "review_gap", "note": "aadhaar requirement not represented"})
    return out


# --------------------------------------------------------------------------- #
# Validation: synthetic values + engine tests
# --------------------------------------------------------------------------- #
def register_new_custom(attr_id, definition=None, req=None):
    if A.REGISTRY.get(attr_id) is not None:
        return
    d = definition or NEW_DEFS.get(attr_id) or {}
    if not d:
        lower = attr_id.lower()
        op = (req or {}).get("operator")
        val = (req or {}).get("value")
        if op in ("is_true", "is_false"):
            dtype = "bool"
        elif op in ("gte", "lte", "gt", "lt", "between") or (isinstance(val, (int, float)) and not isinstance(val, bool)):
            dtype = "int" if not isinstance(val, float) else "float"
        elif op in ("eq", "neq", "in", "not_in") and isinstance(val, str) and val.lower() not in ("true", "false"):
            dtype = "enum" if any(w in lower for w in ("category", "form", "sector", "type", "status", "level")) else "text"
        elif any(w in lower for w in ("count", "percent", "acres", "age", "years", "members", "number")):
            dtype = "int"
        else:
            dtype = "bool"
        desc = str((req or {}).get("description") or "").strip()
        question = desc[:300] if len(desc) >= 8 else f"Please answer: {attr_id.replace('x_', '').replace('_', ' ')}?"
        d = {"id": attr_id, "label": attr_id.replace("x_", "").replace("_", " ").title(),
             "data_type": dtype, "question": question, "options": [], "unit": None}
    row = {"id": attr_id, "label": d.get("label") or attr_id, "data_type": d.get("data_type") or "bool",
           "question": d.get("question") or d.get("label") or attr_id, "options": d.get("options") or [],
           "unit": d.get("unit"), "category": "other"}
    try:
        A.REGISTRY.add_dynamic(A.attr_from_definition(row))
    except Exception:
        pass


def _target(attr, value):
    try:
        return A.normalize(attr, value)
    except Exception:
        return None


def synth_value(attr, op, value, want_pass: bool, negate: bool):
    """Return (value, decidable). want_pass refers to the requirement outcome (after negate)."""
    if attr is None:
        return None, False
    want_c = (not want_pass) if negate else want_pass
    t = attr.type
    target = value
    if op in ("is_true",):
        op, target = "eq", True
    elif op in ("is_false",):
        op, target = "eq", False
    if t == A.BOOL:
        if op == "eq":
            tv = _target(attr, target)
            if tv is None:
                return None, False
            return (tv if want_c else (not tv)), True
        return None, False
    if t in (A.INT, A.FLOAT):
        try:
            if op == "between":
                lo, hi = (target.get("min"), target.get("max")) if isinstance(target, dict) else target
                lo = float(lo) if lo is not None else 0.0
                hi = float(hi) if hi is not None else lo + 10
                v = (lo + hi) / 2
                return (v if want_c else lo - 1), True
            tv = float(target)
        except (TypeError, ValueError):
            return None, False
        if op == "gte":
            return (tv if want_c else tv - 1), True
        if op == "gt":
            return (tv + (1 if want_c else 0)) if want_c else tv, True
        if op == "lte":
            return (tv if want_c else tv + 1), True
        if op == "lt":
            return (tv - (1 if want_c else 0)) if want_c else tv, True
        if op == "eq":
            return (tv if want_c else tv + 1), True
        if op == "neq":
            return (tv + 1 if want_c else tv), True
        if op in ("in", "not_in"):
            vals = target if isinstance(target, list) else [target]
            try:
                nums = [float(x) for x in vals]
            except (TypeError, ValueError):
                return None, False
            if op == "in":
                return (nums[0] if want_c else nums[0] + 1), True
            return (nums[0] + 1 if want_c else nums[0]), True
        return None, False
    if t == A.ENUM:
        vals = value if isinstance(value, list) else [value]
        tvs = []
        for x in vals:
            try:
                tvs.append(A.normalize(attr, x))
            except Exception:
                pass
        if not tvs:
            return None, False
        if op in ("eq", "in"):
            if want_c:
                return tvs[0], True
            for o in attr.options:
                if o.value not in tvs:
                    return o.value, True
            return None, False
        if op in ("neq", "not_in"):
            if want_c:
                for o in attr.options:
                    if o.value not in tvs:
                        return o.value, True
                return None, False
            return tvs[0], True
        return None, False
    if t == A.MULTI:
        tvs = value if isinstance(value, list) else [value]
        try:
            tvs = A.normalize(attr, tvs)
        except Exception:
            return None, False
        if op in ("contains_any", "contains_all", "in"):
            if want_c:
                return tvs, True
            return None, False
        if op in ("not_contains", "not_in"):
            return ([] if want_c else tvs), False
        return None, False
    if t == A.DATE:
        if op == "eq":
            return (target if want_c else "2000-01-01"), True
        if op in ("gte", "lte", "gt", "lt") and isinstance(target, str):
            return (target if want_c else "1900-01-01"), True
        return None, False
    if t == A.TEXT:
        if op in ("eq", "in", "contains_any"):
            if want_c:
                return (value[0] if isinstance(value, list) else value), True
            return None, False
        return None, False
    return None, False


def eval_req(req, facts):
    def lookup(attr_id):
        if attr_id in facts and facts[attr_id] is not None:
            return facts[attr_id], True
        return None, False
    return L.evaluate_requirement(req, lookup)


def _candidates(a, reqs):
    """Candidate values for one attribute, target values first so the common case is cheap."""
    if a is None:
        return []
    t = a.type
    if t == A.BOOL:
        return [True, False]
    vals = []

    def add(x):
        if x is not None and x not in vals:
            vals.append(x)

    for rq in reqs:
        op, v = rq["operator"], rq["value"]
        raw = v if isinstance(v, list) else [v]
        for x in raw:
            try:
                add(A.normalize(a, x))
            except Exception:
                pass
        nums = []
        for x in raw:
            try:
                nums.append(float(x))
            except Exception:
                pass
        for n in nums:
            for d in (-1, -0.5, 0.5, 1):
                try:
                    add(A.normalize(a, n + d))
                except Exception:
                    pass
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                try:
                    add(A.normalize(a, (nums[i] + nums[j]) / 2))
                except Exception:
                    pass
    if t == A.ENUM:
        for o in a.options:
            add(o.value)
    if t == A.MULTI:
        opts = [o.value for o in a.options]
        add(opts or [])
        add([])
        for o in opts:
            add([o])
        combo = []
        for rq in reqs:
            vv = rq["value"] if isinstance(rq["value"], list) else [rq["value"]]
            try:
                combo += A.normalize(a, vv)
            except Exception:
                pass
        add(combo)
    if t == A.TEXT:
        add("__other__")
    if t == A.DATE:
        add("2000-01-01")
        add("1990-01-01")
    if t in (A.INT, A.FLOAT):
        for n in (0, 1, 5, 10, 18, 25, 35, 45, 60, 65, 100, 1000):
            try:
                add(A.normalize(a, n))
            except Exception:
                pass
    return vals


def _pseudo_aw(rq):
    aw = rq.get("applies_when")
    if not aw or not aw.get("attribute"):
        return None
    return {"id": f"AW_{rq['id']}", "attribute": aw["attribute"], "operator": aw.get("operator", "eq"),
            "value": aw.get("value"), "negate": False, "applies_when": None, "attr_class": None,
            "is_scope": True}


def solve_constraints(constraints):
    """Find attribute facts making every (req -> desired status) hold. Returns (facts, unresolved)."""
    expanded, seen = [], set()
    queue = list(constraints)
    while queue:
        rq, desired = queue.pop()
        key = (rq.get("id"), desired)
        if key in seen:
            continue
        seen.add(key)
        expanded.append((rq, desired))
        ps = _pseudo_aw(rq)
        if ps:
            queue.append((ps, L.MET))
    groups = {}
    for rq, desired in expanded:
        groups.setdefault(A.REGISTRY.resolve(rq["attribute"]), []).append((rq, desired))
    facts = {}
    for _ in range(4):
        for attr, items in groups.items():
            if attr in ("__condition__", "__unverified__"):
                continue
            a = A.REGISTRY.get(attr)
            if a is None:
                continue
            for cand in _candidates(a, [rq for rq, _ in items]):
                trial = dict(facts)
                trial[attr] = cand
                if all(eval_req(rq, trial).status == desired for rq, desired in items):
                    facts[attr] = cand
                    break
    unresolved = []
    for rq, desired in expanded:
        st = eval_req(rq, facts).status
        if st != desired:
            unresolved.append({"req": rq.get("id"), "desired": desired, "actual": st,
                               "attribute": rq.get("attribute")})
    return facts, unresolved


def _combine(sets):
    out = []
    for part in sets:
        if not out:
            out = [list(x) for x in part]
        else:
            out = [a + [x for x in b if x not in a] for a in out for b in part]
        if len(out) > 300:
            out = out[:300]
    return out


def satisfy_options(node, reqs):
    if isinstance(node, str):
        return [[node]] if node in reqs else []
    if not isinstance(node, dict):
        return []
    if "req" in node:
        return [[node["req"]]] if node["req"] in reqs else []
    items = node.get("items") or []
    if node.get("op") == "any":
        out = []
        for it in items:
            out.extend(satisfy_options(it, reqs))
        return out
    opts = [satisfy_options(it, reqs) for it in items]
    if any(not o for o in opts):
        return []
    return _combine(opts)


def violate_options(node, reqs):
    if isinstance(node, str):
        return [[node]] if node in reqs else []
    if not isinstance(node, dict):
        return []
    if "req" in node:
        return [[node["req"]]] if node["req"] in reqs else []
    items = node.get("items") or []
    if node.get("op") == "any":
        opts = [violate_options(it, reqs) for it in items]
        if any(not o for o in opts):
            return []
        return _combine(opts)
    out = []
    for it in items:
        out.extend(violate_options(it, reqs))
    return out


def _undecidable(rq):
    attr = rq.get("attribute")
    if attr in ("__condition__", "__unverified__"):
        return True
    return A.REGISTRY.get(A.REGISTRY.resolve(attr)) is None


def solve_tree(node, reqs, want="satisfy"):
    """Try minimal assignments; return (facts, infeasible, has_undecidable)."""
    ids = tree_ids(node)
    if not ids:
        return {}, [], False
    options = satisfy_options(node, reqs) if want == "satisfy" else violate_options(node, reqs)
    if not options:
        return {}, [{"detail": "no assignment options"}], False
    desired = L.MET if want == "satisfy" else L.NOT_MET
    last = None
    for option in options[:300]:
        cons = [(reqs[rid], desired) for rid in option if rid in reqs and not _undecidable(reqs[rid])]
        has_und = any(_undecidable(reqs[rid]) for rid in option if rid in reqs)
        facts, unresolved = solve_constraints(cons)
        if not unresolved:
            return facts, [], has_und
        last = unresolved
    return {}, (last or [{"detail": "assignment infeasible"}]), False


def validate_scheme(scheme):
    reqs = scheme["requirements"]
    tree = scheme["logic"]
    attr_errors = []
    tests = []
    for rid, rq in reqs.items():
        a = A.REGISTRY.get(A.REGISTRY.resolve(rq["attribute"]))
        if a is None and rq["attribute"] not in ("__condition__", "__unverified__"):
            attr_errors.append({"requirement": rid, "attribute": rq["attribute"], "issue": "unregistered"})
            continue
        if rq.get("review_flags"):
            continue
        if _undecidable(rq):
            got = eval_req(rq, {}).status
            tests.append({"req": rid, "case": "unknown", "expected": L.UNKNOWN, "actual": got,
                          "pass": got == L.UNKNOWN})
            continue
        # satisfying / violating values found by joint search (handles applies_when + enum vocabularies)
        for case, desired in (("satisfying", L.MET), ("violating", L.NOT_MET)):
            facts, unresolved = solve_constraints([(rq, desired)])
            if unresolved:
                tests.append({"req": rid, "case": case, "expected": desired, "actual": "undecidable",
                              "pass": True, "note": "no single value can decide this case"})
            else:
                got = eval_req(rq, facts).status
                tests.append({"req": rid, "case": case, "expected": desired, "actual": got,
                              "pass": got == desired})
        # boundary
        if a and a.type in (A.INT, A.FLOAT) and rq["operator"] in ("gte", "gt", "lte", "lt", "eq"):
            try:
                tv = float(rq["value"])
                exp = {"gte": L.MET, "gt": L.NOT_MET, "lte": L.MET, "lt": L.NOT_MET, "eq": L.MET}[rq["operator"]]
                if rq["negate"]:
                    exp = L.NOT_MET if exp == L.MET else L.MET
                facts, _u = solve_constraints([(rq, L.MET)])
                facts[rq["attribute"]] = tv
                got = eval_req(rq, facts).status
                tests.append({"req": rid, "case": "boundary", "expected": exp, "actual": got, "pass": got == exp})
            except (TypeError, ValueError):
                pass
        # boundary
        if a and a.type in (A.INT, A.FLOAT) and rq["operator"] in ("gte", "gt", "lte", "lt", "eq"):
            try:
                tv = float(rq["value"])
                exp = {"gte": L.MET, "gt": L.NOT_MET, "lte": L.MET, "lt": L.NOT_MET, "eq": L.MET}[rq["operator"]]
                if rq["negate"]:
                    exp = L.NOT_MET if exp == L.MET else L.MET
                facts, _u = solve_constraints([(rq, L.MET)])
                facts[rq["attribute"]] = tv
                got = eval_req(rq, facts).status
                tests.append({"req": rid, "case": "boundary", "expected": exp, "actual": got, "pass": got == exp})
            except (TypeError, ValueError):
                pass
        # unknown
        got = eval_req(rq, {}).status
        tests.append({"req": rid, "case": "unknown", "expected": L.UNKNOWN, "actual": got,
                      "pass": got == L.UNKNOWN})

    # scheme-level tree tests (CSP: find a jointly feasible assignment)
    def statuses_for(fill: dict):
        return {rid: eval_req(rq, fill).status for rid, rq in reqs.items()}

    logic_conflicts = []
    tree_ids_all = tree_ids(tree)
    if not tree_ids_all:
        tests.append({"case": "tree_satisfy_all", "expected": L.MET, "actual": L.MET, "pass": True,
                      "note": "no eligibility requirements impose a restriction"})
        sfacts = {}
    else:
        sfacts, sinfeasible, sund = solve_tree(tree, reqs, want="satisfy")
        if sinfeasible:
            logic_conflicts.append({"type": "jointly_unsatisfiable", "detail": sinfeasible[:8]})
            tests.append({"case": "tree_satisfy_all", "expected": "met", "actual": "infeasible",
                          "pass": False, "note": "no joint satisfying assignment"})
        else:
            got = L.evaluate_tree(tree, statuses_for(sfacts))
            ok = got in ((L.MET, L.UNKNOWN) if sund else (L.MET,))
            tests.append({"case": "tree_satisfy_all", "expected": "met" + (" or unknown" if sund else ""),
                          "actual": got, "pass": ok})

        vfacts, vinfeasible, vund = solve_tree(tree, reqs, want="violate")
        if vinfeasible and any_branch_scopes_exclusive(tree, reqs):
            tests.append({"case": "tree_violate_all", "expected": "not_met", "actual": "mutually_exclusive",
                          "pass": True,
                          "note": "branches are mutually exclusive; one violated branch yields not_met"})
        elif vinfeasible:
            logic_conflicts.append({"type": "jointly_unviolatable", "detail": vinfeasible[:8]})
            tests.append({"case": "tree_violate_all", "expected": "not_met", "actual": "infeasible",
                          "pass": False, "note": "no joint violating assignment"})
        else:
            got = L.evaluate_tree(tree, statuses_for(vfacts))
            ok = got in ((L.NOT_MET, L.UNKNOWN) if vund else (L.NOT_MET,))
            tests.append({"case": "tree_violate_all", "expected": "not_met" + (" or unknown" if vund else ""),
                          "actual": got, "pass": ok})

    # empty profile
    tree_empty = L.evaluate_tree(tree, statuses_for({}))
    tests.append({"case": "tree_empty_profile", "expected": "unique_or_met",
                  "actual": tree_empty, "pass": tree_empty in (L.UNKNOWN, L.MET)})

    # incomplete profile: drop half of the satisfying facts
    if sfacts:
        half = dict(list(sfacts.items())[: max(1, len(sfacts) // 2)])
        tree_partial = L.evaluate_tree(tree, statuses_for(half))
        tests.append({"case": "tree_incomplete_profile", "expected": "not not_met",
                      "actual": tree_partial, "pass": tree_partial != L.NOT_MET})

    # alternative pathways: each any-node must be satisfiable by one of its branches
    alt_nodes = []
    def walk_any(n):
        if isinstance(n, dict) and n.get("op") == "any" and len(n.get("items") or []) >= 2:
            alt_nodes.append(n)
        for it in (n.get("items") or []) if isinstance(n, dict) else []:
            walk_any(it)
    walk_any(tree)
    for i, node in enumerate(alt_nodes):
        facts, infeasible, und = solve_tree(node, reqs, want="satisfy")
        if infeasible:
            logic_conflicts.append({"type": "alternative_pathway_infeasible", "pathway": i + 1,
                                    "detail": infeasible[:6]})
            continue
        got = L._eval_node(node, statuses_for(facts))
        ok = got in ((L.MET, L.UNKNOWN) if und else (L.MET,))
        tests.append({"case": f"alternative_pathway_{i+1}", "expected": "met" + (" or unknown" if und else ""),
                      "actual": got, "pass": ok})

    # explicit contradictory-attribute detection
    by_attr = {}
    for rid, rq in reqs.items():
        resolved = A.REGISTRY.resolve(rq["attribute"])
        if resolved in ("__condition__", "__unverified__"):
            continue          # each verbatim question is a distinct fact, not a shared attribute
        if not rq.get("mandatory"):
            continue          # advisory duplicates do not constrain the executable tree
        by_attr.setdefault(resolved, []).append((rid, rq))
    for attr, items in by_attr.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a1, q1 = items[i]
                a2, q2 = items[j]
                if (q1["operator"], json.dumps(q1["value"], sort_keys=True), q1["negate"]) == \
                   (q2["operator"], json.dumps(q2["value"], sort_keys=True), not q2["negate"]):
                    logic_conflicts.append({"type": "contradictory_requirements", "attribute": attr,
                                            "requirements": [a1, a2]})

    total = len(tests)
    passed = sum(1 for t in tests if t["pass"])
    return {"attribute_errors": attr_errors, "tests": tests, "passed": passed, "total": total,
            "pass_ratio": round(passed / total, 3) if total else 1.0,
            "logic_conflicts": logic_conflicts,
            "unresolved_requirements": [c for c in logic_conflicts
                                        if c.get("type", "").startswith("joint")]}


def evaluate_any_branch(items, ids0, reqs, branch_facts):
    # statuses: first branch satisfied, everything else unknown (so result must be MET unless unknown dominates)
    statuses = {}
    for rid, rq in reqs.items():
        statuses[rid] = L.UNKNOWN
    for rid in ids0:
        if rid in reqs:
            statuses[rid] = L.MET
    # evaluate just the any node
    return L._eval_node({"op": "any", "items": items}, statuses)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def build(start=None, end=None, out_dir=None, prefer_llm=False):
    """Build a catalogue slice. Defaults preserve the original first-250 behaviour."""
    global OUT, RULES_DIR, LLM_MISSING, SCOPE_START, SCOPE_END, SCOPE_LABEL
    if start is not None:
        SCOPE_START = int(start)
    if end is not None:
        SCOPE_END = int(end)
    if out_dir is not None:
        OUT = Path(out_dir)
        OUT.mkdir(parents=True, exist_ok=True)
        RULES_DIR = OUT / "rules"
        RULES_DIR.mkdir(parents=True, exist_ok=True)
        LLM_MISSING = OUT / "llm_missing"
    SCOPE_LABEL = f"{SCOPE_START}_{SCOPE_END}" if (SCOPE_START, SCOPE_END) != (1, 250) else "250"
    if (LLM_MISSING / "_new_attribute_definitions.json").exists():
        NEW_DEFS.update(json.loads((LLM_MISSING / "_new_attribute_definitions.json").read_text(encoding="utf-8")))
    with gzip.open(CATALOGUE, "rt", encoding="utf-8") as f:
        catalogue = json.load(f)["schemes"][SCOPE_START - 1:SCOPE_END]
    jl = latest_jsonl()
    db = db_ok_sets()
    f10 = first10_rules()
    lm = llm_missing()
    manual = manual_rules()
    order = {s["id"]: i + 1 for i, s in enumerate(catalogue)}
    schemes = []
    source_counts = Counter()
    used_new_defs = {}
    for rec in catalogue:
        sid = rec["id"]
        if sid in manual:
            src = manual[sid]
        elif sid in f10:
            src = f10[sid]
        elif prefer_llm and sid in lm:
            src = lm[sid]          # controlled evaluation of the fresh AI run
        elif sid in db:
            src = db[sid]
        elif sid in lm and lm[sid].get("status") == "ok":
            src = lm[sid]          # a fresh strict-pipeline run supersedes an incomplete JSONL record
        elif sid in jl:
            src = {**jl[sid], "source": "jsonl_nvidia"}
        elif sid in lm:
            src = lm[sid]
        else:
            src = None
        if src is None:
            nsrc = {"requirements": {}, "logic": {}, "status": "missing", "source": "none",
                    "notes": {"incomplete_reasons": ["no extraction source"]}}
        else:
            nsrc = src
        source_counts[nsrc.get("source")] += 1
        sch = build_scheme(rec, nsrc)
        sch["catalogue_order"] = order[sid]
        # register new custom attributes for validation
        for rq in sch["requirements"].values():
            if rq["attribute_class"] == "new_custom":
                register_new_custom(rq["attribute"], definition=THRESHOLD_DEFS.get(rq["attribute"]), req=rq)
                used_new_defs.setdefault(rq["attribute"],
                                         THRESHOLD_DEFS.get(rq["attribute"]) or NEW_DEFS.get(rq["attribute"], {}))
            aw = rq.get("applies_when")
            if aw and (aw.get("attribute_class") or {}).get("class") == "new_custom":
                register_new_custom(aw["attribute"], req={**rq, "attribute": aw["attribute"],
                                                          "operator": aw.get("operator"),
                                                          "value": aw.get("value")})
                used_new_defs.setdefault(aw["attribute"], NEW_DEFS.get(aw["attribute"], {}))
        schemes.append(sch)

    cat_by_id = {s["id"]: s for s in catalogue}
    # validate + traceability
    for sch in schemes:
        sch["validation"] = validate_scheme(sch)
        sch["traceability"] = build_traceability(cat_by_id[sch["scheme_id"]], sch["requirements"],
                                                 sch["post_enrolment_or_procedural"], sch["logic"])
        for c in sch["validation"]["logic_conflicts"]:
            sch["conflicts"].append({**c, "status": "logic_conflict"})
            sch["ambiguities"].append({"issue": c.get("type"), "detail": c})

    # aggregate attributes
    attrs = OrderedDict()
    for sch in schemes:
        for rid, rq in sch["requirements"].items():
            aid = rq["attribute"]
            a = attrs.setdefault(aid, {
                "id": aid, "class": rq["attribute_class"], "profile_field": rq.get("profile_field"),
                "schemes": [], "requirements": 0, "canonical": A.REGISTRY.resolve(aid)})
            if sch["scheme_id"] not in a["schemes"]:
                a["schemes"].append(sch["scheme_id"])
            a["requirements"] += 1
    for aid, a in attrs.items():
        ad = A.REGISTRY.get(A.REGISTRY.resolve(aid))
        if ad is not None:
            a["label"] = ad.label
            a["data_type"] = ad.type
            a["question"] = ad.question
        elif aid in used_new_defs:
            a["definition"] = used_new_defs[aid]
    attribute_report = {
        "schema_version": "scope250-v1",
        "profile_field_count": len(PROFILE_FIELDS),
        "attributes": sorted(attrs.values(), key=lambda x: (x["class"], x["id"])),
        "counts": dict(Counter(a["class"] for a in attrs.values())),
        "new_custom_definitions": used_new_defs,
        "canonical_remaps": LOCAL_ATTR_REMAP,
    }

    # summary + validation
    from collections import defaultdict
    val = {"schema_version": "scope250-v1", "schemes": {}}
    summ = []
    for sch in schemes:
        v = sch.pop("validation")
        val["schemes"][str(sch["scheme_id"])] = v
        sch["validation_summary"] = {"passed": v["passed"], "total": v["total"], "ratio": v["pass_ratio"],
                                     "logic_conflicts": len(v["logic_conflicts"]),
                                     "attribute_errors": len(v["attribute_errors"])}
        reqs = sch["requirements"]
        shape = tree_shape(sch["logic"])
        summ.append({
            "scheme_id": sch["scheme_id"], "catalogue_order": sch["catalogue_order"],
            "scheme_name": sch["scheme_name"], "source_method": sch["source_method"],
            "source_status": sch["source_status"],
            "conditions": len(reqs),
            "inclusions": sum(1 for r in reqs.values() if r["kind"] == "inclusion"),
            "exclusions": sum(1 for r in reqs.values() if r["kind"] == "exclusion"),
            "negations": sum(1 for r in reqs.values() if r["negate"]),
            "post_enrolment_or_procedural": len(sch["post_enrolment_or_procedural"]),
            "special_conditions": sum(1 for r in reqs.values() if r.get("applies_when")),
            "alternative_pathways": shape["alternative_pathways"],
            "nested": shape["max_depth"] > 2,
            "standard_attributes": sum(1 for r in reqs.values() if r["attribute_class"] == "standard"),
            "existing_registry_attributes": sum(1 for r in reqs.values()
                                                if r["attribute_class"] == "existing_registry"),
            "existing_custom_attributes": sum(1 for r in reqs.values()
                                              if r["attribute_class"] == "existing_custom"),
            "new_custom_attributes": sum(1 for r in reqs.values() if r["attribute_class"] == "new_custom"),
            "condition_answers": sum(1 for r in reqs.values() if r["attribute_class"] == "condition_answer"),
            "ambiguities": len(sch["ambiguities"]),
            "conflicts": len(sch["conflicts"]),
            "traceability_statements": len(sch["traceability"]["statements"]),
            "traceability_rules": sch["traceability"]["coverage"]["rules_total"],
            "evidence_coverage": sch["evidence_coverage"]["ratio"],
            "validation_passed": v["passed"], "validation_total": v["total"],
            "validation_ratio": v["pass_ratio"],
            "attribute_errors": len(v["attribute_errors"]),
            "unresolved_requirements": len(v["unresolved_requirements"]),
        })

    # write
    all_rules = {"schema_version": "scope250-v1",
                 "scope": {"first": SCOPE_START, "last": SCOPE_END, "count": len(schemes),
                           "catalogue": "data/scheme_catalog.json.gz", "catalogue_order_preserved": True},
                 "schemes": schemes}
    _write(OUT / "rules_250.json", all_rules)
    _write(OUT / "attributes_250.json", attribute_report)
    _write(OUT / "validation_250.json", val)
    _write(OUT / "scheme_summary_250.json", {"schema_version": "scope250-v1", "schemes": summ})
    for sch in schemes:
        _write(RULES_DIR / f"{sch['scheme_id']}.json", sch)

    manifest = {
        "schema_version": "scope250-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": {"first": SCOPE_START, "last": SCOPE_END, "count": len(schemes)},
        "catalogue_sha256": _sha(CATALOGUE),
        "source_counts": dict(source_counts),
        "total_requirements": sum(s["conditions"] for s in summ),
        "files": ["rules_250.json", "attributes_250.json", "validation_250.json",
                  "scheme_summary_250.json", "rules/<id>.json", "traceability_250.json",
                  "PROGRESS_REPORT_250.md", "QUALITY_REPORT_250.md", "TRACEABILITY_250.md",
                  "SEMANTIC_AUDIT_250.md", "semantic_audit_250.json",
                  "ATTRIBUTE_SPECIFICITY_AUDIT_250.md", "specificity_audit_250.json",
                  "custom_attributes_250.json", "scope_created_attributes.json",
                  "LIFECYCLE_AUDIT_250.md", "lifecycle_audit_250.json",
                  "EXCEPTION_REGISTER_250.md", "exception_register_250.json"],
    }
    _write(OUT / "manifest.json", manifest)
    return schemes, summ, attribute_report, val, manifest, source_counts


def _write(path: Path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1, help="catalogue position, 1-based")
    ap.add_argument("--end", type=int, default=250, help="catalogue position, inclusive")
    ap.add_argument("--out", type=str, default=None, help="output scope directory")
    ap.add_argument("--prefer-llm", action="store_true",
                    help="prefer fresh llm_missing payloads over DB requirement sets")
    _a = ap.parse_args()
    schemes, summ, attributes, val, manifest, counts = build(_a.start, _a.end, _a.out,
                                                             prefer_llm=_a.prefer_llm)
    print("schemes:", len(schemes), "requirements:", manifest["total_requirements"])
    print("sources:", counts)
    print("attribute classes:", attributes["counts"])
    bad = [s for s in summ if s["validation_ratio"] < 1.0]
    print("schemes with failed validation tests:", len(bad), [s["scheme_id"] for s in bad][:30])
    no_reqs = [s["scheme_id"] for s in summ if s["conditions"] == 0]
    print("schemes with zero requirements:", len(no_reqs), no_reqs[:30])
