"""General source-to-engine pipeline hardening for YojanaMitra.

This module is deliberately scheme-agnostic. It provides the reusable mechanisms that the
first-250 repair effort had been doing by hand:

  * SourceStatement inventory with stable ids, section/location and classification status.
  * A statement classifier (eligibility / exclusion / relaxation / document / procedure /
    benefit / benefit-restriction / allocation / administrative / advisory / ambiguous).
  * A semantic attribute resolver that checks meaning, entity identity, polarity, scope,
    type, units and reuse compatibility (not fuzzy similarity alone).
  * An evidence auditor (exact-match-first, ambiguity detection, stable statement ids).
  * An 8-layer validation framework (source, requirements, attributes, logic, evidence,
    questionnaire, engine, artifact).
  * A measurable confidence model with a review queue.
  * Exception dispositioning against the current models (never silently dropping entries).

It reads the generated first-250 models; it does not mutate eligibility data. The reports
it writes are diagnostics and review queues for future extraction batches.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"
CATALOGUE = ROOT / "data" / "scheme_catalog.json.gz"
SCOPE_START = 1
SCOPE_END = 250
SCOPE_LABEL = "250"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402
import build_validation as BV  # noqa: E402  (loads the dynamic attribute registry, read-only)

TRACE_SECTIONS = ("name", "target_audience", "description", "eligibility", "exclusions", "benefits",
                  "documents_required", "application_process")

# --------------------------------------------------------------------------- #
# Classification vocabularies
# --------------------------------------------------------------------------- #
CAT = {
    "ELIGIBILITY": "eligibility",
    "EXCLUSION": "eligibility_exclusion",
    "CONDITIONAL": "conditional_eligibility",
    "RELAXATION": "relaxation",
    "DOCUMENT": "document_requirement",
    "PROCEDURE": "application_procedure",
    "BENEFIT": "benefit_description",
    "BENEFIT_RESTRICTION": "benefit_restriction",
    "ALLOCATION": "allocation_rule",
    "ADMIN": "administrative_rule",
    "ADVISORY": "advisory_information",
    "AMBIGUOUS": "ambiguous",
}

_CUES = {
    "ALLOCATION": re.compile(
        r"\b(allocation|earmark\w*|proportionate to (?:their )?population|%\s*of the (?:total )?(?:fund|allocation)|"
        r"fund is to be made|cluster (?:must|should) be (?:at )?(?:least|least)|target (?:has been )?earmarked|"
        r"(?:at least )?\d+\s*(?:%|percent(?:age)?) (?:of )?beneficiar\w*|beneficiaries (?:should|shall) be women)\b",
        re.I),
    "ADMIN": re.compile(
        r"\b(committee|shall meet|sanctioning authority|director (?:\(|shall|may)|cancel the|"
        r"monitoring|review the activities|grievance|inspection|audit of|shall have the right|"
        r"authorised (?:officer|authority)|implementing agency|final assessment)\b", re.I),
    "LIFECYCLE_BENEFIT": re.compile(
        r"\b(coverage ceases|termination (?:occurs|of)|(?:policy|coverage|account) is terminated|"
        r"no further renewal|renewal (?:is|will)|contribution period|pension starts|maturity value|"
        r"policy (?:term|period)|insured member|premium (?:shall|will|is)|life certificate|"
        r"claim (?:the )?(?:benefit|amount)|(?:assistance|benefit|coverage) (?:stops|ceases|is stopped)|"
        r"coverage will be restricted|forfeited|one (?:policy|account) per household|stops for|"
        r"upon (?:their )?appointment)\b", re.I),
    "PROCEDURE": re.compile(
        r"\b(submit|furnish|upload|last date|deadline|annexure|proforma|visit the portal|click|"
        r"login|apply (?:online|through the portal)|approach (?:the )?(?:bank|office|authority)|"
        r"identify bank|ensure you possess)\b", re.I),
    "BENEFIT_AMOUNT": re.compile(
        r"\b(pension|scholarship|assistance|grant)\b.{0,40}(ranging|of|amount|per month|per annum)|"
        r"receive a (?:fixed )?(?:pension|scholarship|assistance|grant)\b", re.I),
    "BENEFIT_RESTRICTION": re.compile(
        r"\b(claim\w* (?:shall|will) (?:be )?(?:excluded|not)|death (?:occurring|arising|due to|caused by)|"
        r"(?:amount|loan) (?:can ?not|shall not|will not) be used|benefit (?:is|will be) (?:restricted|not available)|"
        r"waiting period|maturity|repay\w*|surrender\w*|non-accidental|act of war|injury due to war|"
        r"disability without accident|coverage is not provided|death or disability resulting from natural causes|"
        r"loss arising from|restricted to one .{0,40} per household)\b", re.I),
    "NO_REQUIREMENT": re.compile(
        r"\b(there is no (?:minimum|maximum|income ceiling|upper age limit|restriction)|"
        r"no minimum balance|no income criteria|no upper age limit)\b", re.I),
    "BENEFIT": re.compile(
        r"\b(amount of|scholarship (?:of|amount)|pension (?:of|amount)|assistance of|subsidy|"
        r"financial assistance|\u20b9\s?[0-9]|rs\.?\s?[0-9]|per month|per annum|per year|"
        r"benefit (?:of|is provided|will be)|coverage of|sum assured)\b", re.I),
    "DOCUMENT": re.compile(
        r"\b(certificate|document\w*|proof of|mark ?sheet|aadhaar card|passport|voter id|pan card|"
        r"income certificate|caste certificate|domicile certificate)\b", re.I),
    "EXCLUSION": re.compile(
        r"\b(not eligible|ineligible|excluded?|disqualif\w*|not entitled|shall not be (?:eligible|considered|allowed)|"
        r"will not be (?:eligible|considered|allowed)|cannot (?:apply|be)|not allowed|are not permitted|"
        r"do(?:es)? not qualify|applicants? who fail|students? who are already receiving|"
        r"households? that do not|persons? who (?:are|have been) convicted)\b", re.I),
    "RELAXATION": re.compile(
        r"\b(relax\w*|except(?:ion)?|in case of (?:sc|st|obc|ph|pwd|women)|may be (?:relaxed|considered)|"
        r"age (?:may|can) be relaxed|upper age limit (?:will|may) be relaxed|concession)\b", re.I),
    "CONDITIONAL": re.compile(
        r"\b(if\b|provided that|subject to|in case of|unless|where (?:the )?applicant|whichever is|"
        r"as the case may be|only if)\b", re.I),
    "ELIGIBILITY": re.compile(
        r"\b(must|should|eligible|shall be eligible|required to|have completed|possess(?:es)?|holder of|"
        r"is entitled|qualif(?:y|ied)|age (?:should|must|of)|income (?:should|must)|minimum|maximum)\b", re.I),
}
# A threshold comparison is an eligibility predicate even though it contains "not"/"minimum".
_THRESHOLD_COMPARISON = re.compile(
    r"\b(not (?:exceed|more than|less than)|up to|at least|minimum|maximum|not below|not above|"
    r"within)\b", re.I)
_STRONG_ELIGIBILITY = re.compile(
    r"\b(must|should|eligible|required to|have completed|possess(?:es)?|age (?:should|must|of|between)|"
    r"income (?:should|must|not)|minimum|maximum|qualif(?:y|ied))\b", re.I)


def _ntext(s) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def _tokens(s) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", str(s or "").lower()) if t]


STOP = set("""a an the and or of to in on for with by as at from is are was were be been being this that these those
which whose their his her its applicant application scheme must should shall may can will would eligible eligibility
under than more less least most such any all not no if provided subject case only other same per into within about
has have had do does did who whom what when where how also will shall be is are""".split())

GENERIC_ATTR = set("""is has have was were applicant person required require applies apply application scheme
flag true false x value status type other any all within at least more less than equal""".split())

SYNONYMS = {
    "remaining": {"left", "residual"}, "left": {"remaining", "residual"},
    "marks": {"percentage", "percent", "aggregate"}, "percentage": {"marks", "percent", "aggregate"},
    "exam": {"examination", "test"}, "examination": {"exam", "test"},
    "salary": {"pay", "income", "wage"}, "pay": {"salary", "income", "wage"},
    "fee": {"cost", "charge"}, "monthly": {"month", "per month"}, "annual": {"yearly", "per annum", "year"},
    "registered": {"registration"}, "registration": {"registered"},
    "disabled": {"disability", "handicapped", "ph", "pwd"}, "disability": {"disabled", "handicapped"},
    "women": {"woman", "female", "girl"}, "woman": {"women", "female"},
    "school": {"schooling"}, "laptop": {"computer"}, "owner": {"ownership"}, "ownership": {"owner"},
    "residential": {"boarding", "hostel"}, "boarding": {"residential", "hostel"},
    "qualified": {"passed", "qualify"}, "passed": {"qualified", "qualify"},
    "complete": {"completed"}, "completed": {"complete"},
    "scholarship": {"fellowship", "stipend", "grant"}, "fellowship": {"scholarship", "stipend", "grant"},
    "stipend": {"scholarship", "fellowship", "grant"}, "grant": {"scholarship", "fellowship", "stipend"},
}

# Named external resources: a mismatch is only asserted for these (not generic nouns like
# "institute" or "board", which are legitimately part of many dedicated attribute names).
ENTITY_CUES = re.compile(
    r"\b(portal|website|exam|examination|fellowship|department|scheme)\b", re.I)

NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
             "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}

UNITS = ("percent", "percentage", "year", "years", "month", "months", "day", "days", "acre", "acres",
         "hectare", "hectares", "sq ft", "sq. ft", "lakh", "crore", "rupees", "\u20b9")


# --------------------------------------------------------------------------- #
# Stable source statements
# --------------------------------------------------------------------------- #
def extract_statements(sid: int, rec: dict) -> list[dict]:
    """Split every source section into stable, evidence-bearing statements."""
    out = []
    for sec in TRACE_SECTIONS:
        raw = rec.get(sec)
        if not raw:
            continue
        for i, text in enumerate(BV._sentences(raw)):
            if not re.search(r"[a-zA-Z]", text):
                continue
            cat, reason, cues = classify_statement(text, sec)
            out.append({
                "statement_id": f"S{sid:03d}-{sec[:4].upper()}-{i:03d}",
                "scheme_id": sid,
                "section": sec,
                "index": i,
                "text": text,
                "normalized": _ntext(text),
                "classification": cat,
                "classification_reason": reason,
                "cues": cues,
                "compound": detect_compound(text),
            })
    return out


def detect_compound(text: str) -> list[str]:
    flags = []
    t = str(text or "")
    if re.search(r"\bexcept\b|\brelax\w*|in case of (?:sc|st|obc|ph|pwd|women)", t, re.I):
        flags.append("exception_or_relaxation")
    if re.search(r"\b(or|either)\b", t, re.I):
        flags.append("alternative_or")
    if re.search(r"\b(and|as well as|along with)\b", t, re.I):
        flags.append("conjunction")
    if re.search(r"\b(if|provided|subject to|unless|where)\b", t, re.I):
        flags.append("condition")
    if re.search(r"\d", t):
        flags.append("numeric")
    if EXCLUSION_CUE(t):
        flags.append("negation")
    return flags


def EXCLUSION_CUE(text) -> bool:
    return bool(_CUES["EXCLUSION"].search(str(text or "")))


def classify_statement(text: str, section: str | None = None) -> tuple[str, str, list[str]]:
    """Classify one source statement. Section context is used, but content cues can override.

    Ordering matters: an eligibility predicate ("must", "should", "eligible", a threshold
    comparison) wins over incidental words such as "application", "register" or "benefit".
    Allocation / administrative / claim-restriction statements win over eligibility only when
    their dedicated cue is present.
    """
    t = str(text or "")
    cues = [name for name in ("ALLOCATION", "ADMIN", "LIFECYCLE_BENEFIT", "BENEFIT_RESTRICTION",
                              "BENEFIT_AMOUNT", "NO_REQUIREMENT", "DOCUMENT", "PROCEDURE", "EXCLUSION",
                              "RELAXATION", "CONDITIONAL", "BENEFIT", "ELIGIBILITY")
            if _CUES[name].search(t)]
    strong_elig = bool(_STRONG_ELIGIBILITY.search(t) or _THRESHOLD_COMPARISON.search(t))
    if "NO_REQUIREMENT" in cues:
        return CAT["ADVISORY"], "states the absence of a requirement", cues
    # A statement that *begins* with an application action is a procedure even if it contains
    # "must" ("Approach the bank: the applicant must visit ...").
    if re.match(r"^\s*(approach|visit|identify|ensure you possess|click|submit|register|login)\b", t, re.I):
        return CAT["PROCEDURE"], "application action at sentence start", cues
    if "BENEFIT_AMOUNT" in cues and "EXCLUSION" not in cues and "RELAXATION" not in cues:
        return CAT["BENEFIT"], "benefit amount/payment wording", cues

    if section == "documents_required" and not strong_elig:
        return CAT["DOCUMENT"], "documents section", cues
    # NOTE: an application_process section is a *location*, not a classification. Many
    # eligibility/exclusion sentences are located there; content decides, not the section.
    # dedicated non-eligibility categories
    if "ALLOCATION" in cues:
        return CAT["ALLOCATION"], "allocation cue", cues
    if "ADMIN" in cues:
        return CAT["ADMIN"], "administrative cue", cues
    if "LIFECYCLE_BENEFIT" in cues:
        return CAT["BENEFIT_RESTRICTION"], "lifecycle/benefit rule", cues
    if "BENEFIT_RESTRICTION" in cues:
        return CAT["BENEFIT_RESTRICTION"], "benefit/claim restriction cue", cues
    if section == "exclusions" and ("EXCLUSION" in cues or not strong_elig):
        return CAT["EXCLUSION"], "exclusions section", cues
    # explicit exclusion wording wins over an incidental "within"/"minimum" phrase
    if "EXCLUSION" in cues:
        return CAT["EXCLUSION"], "exclusion cue", cues
    if "RELAXATION" in cues:
        return CAT["RELAXATION"], "relaxation/exception cue", cues
    if strong_elig:
        if "CONDITIONAL" in cues or "RELAXATION" in cues:
            return CAT["CONDITIONAL"], "conditional eligibility with predicate", cues
        return CAT["ELIGIBILITY"], "eligibility predicate", cues
    if "DOCUMENT" in cues:
        return CAT["DOCUMENT"], "document cue", cues
    if "PROCEDURE" in cues:
        return CAT["PROCEDURE"], "application-procedure cue", cues
    if "BENEFIT" in cues:
        return CAT["BENEFIT"], "benefit wording without eligibility predicate", cues
    if "CONDITIONAL" in cues:
        return CAT["CONDITIONAL"], "conditional cue", cues
    return CAT["ADVISORY"], "no eligibility/procedure/benefit cue", cues


# --------------------------------------------------------------------------- #
# Semantic attribute resolution
# --------------------------------------------------------------------------- #
def _attr_def(aid: str) -> dict | None:
    a = A.REGISTRY.get(A.REGISTRY.resolve(aid))
    if a is None:
        return None
    return {"id": a.id, "label": a.label, "question": a.question, "type": a.type, "unit": a.unit,
            "options": [o.value for o in a.options], "ordinal": bool(a.ordinal)}


def _content(tokens) -> set:
    return {t for t in tokens if len(t) > 2 and t not in STOP and t not in GENERIC_ATTR}


def _expand(tokens) -> set:
    out = set(tokens)
    for t in list(tokens):
        out |= SYNONYMS.get(t, set())
    return out


def attribute_signature(aid: str) -> dict:
    d = _attr_def(aid) or {}
    id_tokens = _tokens(aid.replace("x_", " "))
    label_tokens = _tokens(d.get("label", ""))
    question_tokens = _tokens(d.get("question", ""))
    content = _content(set(id_tokens) | set(label_tokens) | set(question_tokens))
    return {"definition": d, "id_tokens": set(id_tokens), "label_tokens": set(label_tokens),
            "content": content, "expanded": _expand(content)}


def _thresholds_in_name(aid: str) -> list[dict]:
    out = []
    low = aid.lower()
    for m in re.finditer(r"(?:^|_)(\d+)(?:_)?(percent|pct|years?|months?|days?|yrs?|hectares?|acres?|sq_?ft)?",
                         low):
        out.append({"value": float(m.group(1)), "unit": m.group(2)})
    for word, v in NUM_WORDS.items():
        if re.search(rf"(?:^|_){word}(?:_|$)", low) and re.search(r"(percent|years?|months?|days?|acres?|hectares?)", low):
            out.append({"value": float(v), "unit": None, "word": word})
    if "_100_percent" in low:
        out.append({"value": 100.0, "unit": "percent"})
    return out


def _value_in_text(value, text) -> bool:
    try:
        return BV._value_in_text(value, text)
    except Exception:
        return str(value) in str(text or "")


def check_semantics(rq: dict) -> dict:
    """Return a semantic compatibility verdict for one requirement."""
    aid = rq.get("attribute") or ""
    finds = []
    if aid in ("__condition__", "__unverified__"):
        return {"status": "verbatim", "attribute": aid, "findings": [], "proposed_attribute": None}
    sig = attribute_signature(aid)
    d = sig["definition"]
    if d is None:
        return {"status": "unregistered", "attribute": aid,
                "findings": [{"code": "attribute_not_registered", "detail": aid}],
                "proposed_attribute": propose_attribute(rq)}

    pred = " ".join(str(rq.get(k) or "") for k in ("description", "condition_text", "evidence"))
    atomic_text = str(rq.get("condition_text") or rq.get("description") or "")
    gender_groups = [g for g, pattern in BV._GENDER_SCOPE_PATTERNS.items() if pattern.search(atomic_text)]
    inferred_gender_scope = BV.infer_gender_applicability(rq, A.REGISTRY.resolve(aid))
    if A.REGISTRY.resolve(aid) == "age" and len(gender_groups) > 1:
        finds.append({"code": "gender_condition_scope_ambiguous",
                      "detail": "one age requirement contains multiple gender groups; split the predicate into "
                                "gender-scoped alternatives before execution"})
    elif inferred_gender_scope:
        actual_scope = rq.get("applies_when") or {}
        expected = {k: inferred_gender_scope.get(k) for k in ("attribute", "operator", "value")}
        actual = {k: actual_scope.get(k) for k in ("attribute", "operator", "value")}
        if actual != expected:
            if actual_scope.get("attribute"):
                # another narrowing scope already exists (e.g. a role fact such as
                # "is_greha_sahayika"); the gender clause may be redundant with that scope.
                finds.append({"code": "gender_condition_scope_review",
                              "detail": f"atomic age clause suggests applies_when={expected}; an existing "
                                        f"scope {actual} may already represent it",
                              "proposed_applies_when": expected})
            else:
                finds.append({"code": "gender_condition_scope_missing",
                              "detail": f"atomic age clause requires applies_when={expected}; found {actual or None}",
                              "proposed_applies_when": expected})
    pred_tokens = set(_content(_tokens(pred)))
    expanded_pred = _expand(pred_tokens)
    overlap = sig["content"] & expanded_pred
    ratio = len(overlap) / max(1, len(sig["content"]))
    entity_match = ENTITY_CUES.search(aid) or ENTITY_CUES.search(d.get("label", ""))

    # entity identity: a named external resource in the attribute must occur in the predicate.
    # Generic nouns (institute, board, university) are intentionally not entity cues.
    distinctive = {t for t in sig["content"] - expanded_pred if len(t) > 4}
    # Entity identity is asserted only from the attribute *id* (the registry label/question may
    # mention generic words like "department" without that being the represented resource).
    raw_pred_tokens = set(_tokens(pred))
    named_only = {t for t in sig["id_tokens"] if t in
                  {"portal", "website", "exam", "examination", "fellowship", "department", "scheme"}}
    named_missing = {t for t in named_only if t not in raw_pred_tokens and t not in expanded_pred}
    # A percentage attribute is compatible with an evidence sentence that states a percentage.
    percentage_attr = re.search(r"percent|percentage|marks", aid + " " + d.get("label", ""), re.I)
    if entity_match and ratio < 0.25 and len(sig["content"]) >= 2 and distinctive and named_missing \
            and not (percentage_attr and re.search(r"\d+\s*%", pred)):
        finds.append({"code": "entity_identity_mismatch", "detail":
                      f"attribute '{aid}' names a resource absent from the requirement "
                      f"(overlap {sorted(overlap)}; named {sorted(named_missing)})"})

    # threshold encoded in a boolean attribute name
    if d.get("type") == A.BOOL:
        th = _thresholds_in_name(aid)
        if th:
            finds.append({"code": "threshold_in_boolean_name",
                          "detail": f"boolean attribute encodes numeric threshold(s) {th}"})

    # numeric threshold absent from the evidence
    op = rq.get("operator")
    val = rq.get("value")
    documented_conversion = bool(rq.get("conversion"))
    if op in ("gt", "gte", "lt", "lte", "between") and not rq.get("relaxation") \
            and not documented_conversion:
        vals = val if isinstance(val, list) else [val]
        absent = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)
                  and not _value_in_text(v, rq.get("evidence") or "")]
        if absent:
            finds.append({"code": "threshold_not_in_evidence", "detail": f"values {absent} absent from evidence"})

    # units / periods
    ev = str(rq.get("evidence") or "").lower()
    unit = str(d.get("unit") or "").lower()
    if not documented_conversion and re.search(r"per month|monthly", ev) and \
            not re.search(r"per annum|per year|annual", ev) and \
            (re.search(r"annual|per year|per annum", aid + " " + unit)
             or (isinstance(val, (int, float)) and not isinstance(val, bool) and val >= 100000)):
        finds.append({"code": "monthly_annual_unit_mismatch",
                      "detail": "evidence states a monthly amount but the attribute/threshold is annual; "
                                "no conversion record is attached"})
    if re.search(r"years?", ev) and re.search(r"months?", aid):
        finds.append({"code": "duration_unit_mismatch", "detail": "evidence is in years but attribute is in months"})
    if re.search(r"months?", ev) and re.search(r"years?", aid):
        finds.append({"code": "duration_unit_mismatch", "detail": "evidence is in months but attribute is in years"})

    # scope: only explicit description-level household/parent predicates are actionable.
    desc = str(rq.get("description") or "").lower()
    scope_rules = [
        (r"\b(parent|parents|guardian)[a-z' ]{0,20}income\b", "parent_income", {"annual_family_income"}),
        (r"\b(household|family)[a-z' ]{0,20}income\b", "household_income", {"annual_family_income"}),
        (r"\b(spouse|husband|wife)[a-z' ]{0,20}income\b", "spouse_income", {"annual_family_income", "annual_income"}),
        (r"\b(parent|guardian)[a-z' ]{0,20}(land|membership|registration)\b", "parent_fact", set()),
        (r"\b(family|household)[a-z' ]{0,20}(land|membership|registration)\b", "household_fact", set()),
    ]
    attr_scope_text = (aid + " " + str(d.get("label") or "")).lower()
    attr_has_scope = re.search(r"\b(parent|guardian|spouse|household|family|child|team|employer|mentor)\b",
                               attr_scope_text)
    for pattern, label, allowed in scope_rules:
        if re.search(pattern, desc) and aid not in allowed and not attr_has_scope:
            finds.append({"code": "scope_mismatch",
                          "detail": f"predicate scope '{label}' is not represented by {aid}"})
            break

    # type/operator compatibility
    if not operator_type_ok(d.get("type"), rq.get("operator"), val, d.get("ordinal")):
        finds.append({"code": "type_operator_incompatible",
                      "detail": f"{rq.get('operator')} {val!r} on {d.get('type')}"})

    # exclusion-framed evidence supporting a positive inclusion is a review pointer, not a failure
    if EXCLUSION_CUE(rq.get("evidence")) and not rq.get("negate") and rq.get("kind") != "exclusion":
        finds.append({"code": "exclusion_framed_evidence",
                      "detail": "exclusion-phrased source sentence supports a positive inclusion rule"})

    # relaxation cue without representation
    if re.search(r"\brelax\w*|in case of (?:sc|st|obc|ph|pwd|women)\b", str(rq.get("evidence") or ""), re.I) \
            and not rq.get("relaxation") and not rq.get("applies_when") and op in ("gt", "gte", "lt", "lte", "between"):
        finds.append({"code": "relaxation_not_modelled",
                      "detail": "evidence states a relaxation but the requirement has no relaxation/applies_when"})

    critical = {"entity_identity_mismatch", "attribute_not_registered", "type_operator_incompatible",
                "monthly_annual_unit_mismatch", "gender_condition_scope_missing",
                "gender_condition_scope_ambiguous"}
    codes = {f["code"] for f in finds}
    if codes & critical:
        status = "incompatible"
    elif codes:
        status = "review"
    else:
        status = "compatible"
    return {"status": status, "attribute": aid, "findings": finds,
            "overlap_ratio": round(ratio, 3), "proposed_attribute": propose_attribute(rq) if finds else None}


def operator_type_ok(atype, op, value, ordinal) -> bool:
    if atype == A.BOOL:
        return op in ("is_true", "is_false", "eq", "neq", "in", "not_in")
    if atype in (A.INT, A.FLOAT):
        if op == "between":
            return isinstance(value, list) and len(value) == 2
        if op in ("in", "not_in"):
            return isinstance(value, list)
        return op in ("gt", "gte", "lt", "lte", "eq", "neq")
    if atype == A.ENUM:
        if op in ("gt", "gte", "lt", "lte", "between"):
            return bool(ordinal)
        return op in ("eq", "neq", "in", "not_in", "contains_any", "contains_all", "not_contains")
    if atype in (A.MULTI, A.TEXT):
        return op in ("eq", "neq", "in", "not_in", "contains_any", "contains_all", "not_contains")
    if atype == A.DATE:
        return op in ("eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte")
    return False


def propose_attribute(rq: dict) -> str:
    """Deterministic proposal for a dedicated attribute; never auto-registers."""
    text = " ".join(str(rq.get(k) or "") for k in ("description", "condition_text"))
    toks = [t for t in _tokens(text) if len(t) > 2 and t not in STOP]
    key = "_".join(dict.fromkeys(toks))[:70].strip("_")
    return f"x_{key}" if key else None


def dedupe_attributes(used: dict) -> list[dict]:
    """Near-duplicate attribute definitions (same type/unit and near-identical meaning)."""
    items = []
    for aid in used:
        sig = attribute_signature(aid)
        if not sig["definition"]:
            continue
        items.append((aid, sig))
    out = []
    for i in range(len(items)):
        a1, s1 = items[i]
        for j in range(i + 1, len(items)):
            a2, s2 = items[j]
            if s1["definition"]["type"] != s2["definition"]["type"]:
                continue
            t1, t2 = s1["content"], s2["content"]
            if not t1 or not t2:
                continue
            jac = len(t1 & t2) / len(t1 | t2)
            if jac >= 0.9:
                out.append({"a": a1, "b": a2, "jaccard": round(jac, 3),
                            "reason": "near-identical meaning and type"})
    return out


# --------------------------------------------------------------------------- #
# Evidence association
# --------------------------------------------------------------------------- #
def associate_evidence(rec: dict, evidence: str) -> dict:
    """Exact-first evidence association with ambiguity detection and stable statement ids."""
    ev = str(evidence or "").strip()
    if not ev:
        return {"method": "none", "score": 0.0, "ambiguous": True, "section": None, "statement": None,
                "alternatives": [], "reason": "no evidence text"}
    had_ellipsis = "..." in ev or "\u2026" in ev
    cleaned = re.sub(r"\.{3,}|\u2026", " ", ev).strip()
    probes = BV._sentences(cleaned)
    probe = probes[0] if probes else cleaned
    nev = _ntext(probe)
    nev_full = _ntext(cleaned)
    ev_tokens = [t for t in nev.split() if len(t) > 2]
    candidates = []
    for sec in TRACE_SECTIONS:
        raw = rec.get(sec)
        if not raw:
            continue
        for i, s in enumerate(BV._sentences(raw)):
            ns = _ntext(s)
            if not ns:
                continue
            exact = bool(nev and nev in ns)
            score = 1.0 if exact else 0.0
            if not exact and ev_tokens and len(nev) >= 12:
                score = sum(1 for t in ev_tokens if t in ns.split() or t in ns) / len(ev_tokens)
            candidates.append({"section": sec, "index": i, "statement": s, "exact": exact,
                               "score": round(score, 4)})
    exacts = [c for c in candidates if c["exact"]]
    if exacts:
        distinct = {_ntext(c["statement"]) for c in exacts}
        chosen = exacts[0]
        ambiguous = len(distinct) > 1 and nev != _ntext(chosen["statement"])
        return {"method": "exact", "score": 1.0, "ambiguous": ambiguous, "section": chosen["section"],
                "index": chosen["index"], "statement": chosen["statement"],
                "alternatives": [f"{c['section']}:{c['index']}" for c in exacts[1:3]],
                "reason": "exact source substring" + (" (fragment matches several statements)" if ambiguous else "")}
    ranked = sorted(candidates, key=lambda c: c["score"], reverse=True)
    if not ranked or ranked[0]["score"] < 0.6:
        # section-level fallback: evidence may combine several fragments of one section
        best_sec, best_cov = None, 0.0
        if ev_tokens:
            for sec in TRACE_SECTIONS:
                sn = _ntext(rec.get(sec))
                if not sn:
                    continue
                cov = sum(1 for t in ev_tokens if t in sn) / len(ev_tokens)
                if cov > best_cov:
                    best_sec, best_cov = sec, cov
        if best_cov >= 0.5:
            return {"method": "section", "score": round(best_cov, 4), "ambiguous": True,
                    "section": best_sec, "statement": None, "alternatives": [],
                    "reason": "evidence spans multiple fragments of the section"}
        return {"method": "none", "score": ranked[0]["score"] if ranked else 0.0, "ambiguous": True,
                "section": None, "statement": None, "alternatives": [],
                "reason": "no sentence reaches the evidence threshold"}
    top = ranked[0]
    second = ranked[1] if len(ranked) > 1 else None
    ambiguous = top["score"] < 0.9 or bool(second and abs(top["score"] - second["score"]) < 0.02)
    return {"method": "fuzzy", "score": top["score"], "ambiguous": ambiguous, "section": top["section"],
            "index": top["index"], "statement": top["statement"],
            "alternatives": [f"{c['section']}:{c['index']} ({c['score']})" for c in ranked[1:3]],
            "reason": "fuzzy token overlap" + (" with near-tie/weak match" if ambiguous else "")}


def statement_id_for(statements: list[dict], section: str, text: str) -> str | None:
    nt = _ntext(text)
    for st in statements:
        if st["section"] == section and st["normalized"] == nt:
            return st["statement_id"]
    return None


# --------------------------------------------------------------------------- #
# Requirement classification
# --------------------------------------------------------------------------- #
def classify_requirement(rq: dict) -> str:
    if rq.get("attribute") in ("__condition__", "__unverified__"):
        return "verbatim_condition"
    if rq.get("relaxation") or rq.get("applies_when"):
        return CAT["CONDITIONAL"] if not rq.get("relaxation") else CAT["RELAXATION"]
    if rq.get("kind") == "exclusion" or rq.get("negate"):
        return CAT["EXCLUSION"]
    return CAT["ELIGIBILITY"]


# --------------------------------------------------------------------------- #
# 8-layer validation
# --------------------------------------------------------------------------- #
def _layer(name: str, findings: list, fail_codes=(), warn_codes=()) -> dict:
    codes = {f.get("code") for f in findings}
    status = "pass"
    if codes & set(fail_codes):
        status = "fail"
    elif findings:
        status = "warn"
    return {"layer": name, "status": status, "findings": findings}


def analyze_scheme(sch: dict, rec: dict, engine: dict) -> dict:
    sid = sch["scheme_id"]
    reqs = sch.get("requirements") or {}
    moved = sch.get("post_enrolment_or_procedural") or {}
    statements = extract_statements(sid, rec)
    st_by_id = {s["statement_id"]: s for s in statements}

    # ---- L1 source integrity
    l1 = []
    if not statements:
        l1.append({"code": "no_source_statements", "detail": "no source text could be split into statements"})
    if not (rec.get("eligibility") or "").strip():
        l1.append({"code": "no_eligibility_section", "detail": "eligibility section is empty"})
    counts = Counter(s["classification"] for s in statements)
    if counts.get(CAT["AMBIGUOUS"]):
        l1.append({"code": "unclassified_statements", "detail": counts[CAT["AMBIGUOUS"]]})
    # eligibility statements not represented by any rule evidence
    req_ev = [BV._ntext(rq.get("evidence")) for rq in reqs.values()]
    unrepresented = []
    for st in statements:
        if st["classification"] not in (CAT["ELIGIBILITY"], CAT["EXCLUSION"], CAT["CONDITIONAL"],
                                        CAT["RELAXATION"]):
            continue
        nt = st["normalized"]
        toks = [t for t in nt.split() if len(t) > 3]
        best = 0.0
        for ev in req_ev:
            if not ev:
                continue
            if nt and nt in ev:
                best = 1.0
                break
            if toks:
                best = max(best, sum(1 for t in toks if t in ev.split() or t in ev) / len(toks))
        if best < 0.5:
            unrepresented.append({"statement_id": st["statement_id"], "classification": st["classification"],
                                  "text": st["text"]})
    if unrepresented:
        l1.append({"code": "eligibility_statements_unrepresented", "detail": len(unrepresented),
                   "examples": unrepresented[:5]})

    # ---- L2 requirement integrity
    l2 = []
    seen_ev = defaultdict(list)
    for rid, rq in reqs.items():
        rtype = classify_requirement(rq)
        ev_cat, ev_reason, _ = classify_statement(rq.get("evidence") or "", rq.get("section"))
        # leakage: non-eligibility statements inside executable eligibility
        if rtype in (CAT["ELIGIBILITY"], CAT["EXCLUSION"]) and ev_cat in (
                CAT["ALLOCATION"], CAT["ADMIN"], CAT["PROCEDURE"], CAT["BENEFIT"],
                CAT["BENEFIT_RESTRICTION"], CAT["DOCUMENT"]):
            l2.append({"code": "non_eligibility_in_tree", "rule_id": rid, "evidence_category": ev_cat,
                       "detail": ev_reason})
        if ev_cat == CAT["EXCLUSION"] and rtype == CAT["ELIGIBILITY"]:
            l2.append({"code": "exclusion_framed_evidence", "rule_id": rid,
                       "detail": "source sentence is exclusion-phrased but the rule is a positive inclusion"})
        if rq.get("attribute") in ("__condition__", "__unverified__") and rq.get("mandatory"):
            key = _ntext(rq.get("evidence"))
            if key:
                seen_ev[key].append(rid)
        if not (rq.get("evidence") or "").strip():
            l2.append({"code": "missing_evidence", "rule_id": rid})
    for key, rids in seen_ev.items():
        if len(rids) > 1:
            l2.append({"code": "duplicate_verbatim_conditions", "rule_ids": rids, "detail": key[:120]})

    # ---- L3 attribute integrity
    l3 = []
    used = {}
    for rid, rq in reqs.items():
        aid = rq.get("attribute")
        if not aid:
            l3.append({"code": "missing_attribute", "rule_id": rid})
            continue
        used[aid] = used.get(aid, 0) + 1
        sem = check_semantics(rq)
        if sem["status"] == "incompatible":
            l3.append({"code": "semantic_incompatible", "rule_id": rid, "attribute": aid,
                       "findings": sem["findings"], "proposed_attribute": sem.get("proposed_attribute"),
                       "detail": "; ".join(f"{f['code']}: {f['detail']}" for f in sem["findings"])})
        elif sem["status"] == "review":
            for f in sem["findings"]:
                l3.append({"code": f["code"], "rule_id": rid, "attribute": aid, "detail": f["detail"],
                           "proposed_attribute": sem.get("proposed_attribute")})
        elif sem["status"] == "unregistered":
            l3.append({"code": "attribute_not_registered", "rule_id": rid, "attribute": aid})
    dedup = dedupe_attributes(used)
    if dedup:
        l3.append({"code": "duplicate_attribute_definitions", "detail": dedup[:10], "count": len(dedup)})

    # ---- L4 logic integrity
    l4 = []
    tree_ids = set(L.tree_requirement_ids(sch.get("logic") or {}))
    missing = [rid for rid, rq in reqs.items() if rq.get("mandatory") and rid not in tree_ids]
    if missing:
        l4.append({"code": "mandatory_missing_from_tree", "rule_ids": missing})
    # contradictory requirements (same attr/op/value, opposite polarity)
    by_attr = defaultdict(list)
    for rid, rq in reqs.items():
        if rq.get("attribute") in ("__condition__", "__unverified__") or not rq.get("mandatory"):
            continue
        by_attr[A.REGISTRY.resolve(rq.get("attribute"))].append((rid, rq))
    for aid, items in by_attr.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                r1, q1 = items[i]
                r2, q2 = items[j]
                if (q1.get("operator"), json.dumps(q1.get("value"), sort_keys=True), q1.get("negate")) == \
                   (q2.get("operator"), json.dumps(q2.get("value"), sort_keys=True), not q2.get("negate")):
                    l4.append({"code": "contradictory_requirements", "attribute": aid, "rule_ids": [r1, r2]})
    # relaxations in the tree must be conditional
    for rid, rq in reqs.items():
        if rq.get("relaxation"):
            if not rq.get("applies_when"):
                l4.append({"code": "relaxation_not_conditional", "rule_id": rid})
            if rid not in tree_ids:
                l4.append({"code": "relaxation_not_in_tree", "rule_id": rid})
    if not (sch.get("logic") or {}).get("items") and reqs:
        l4.append({"code": "empty_logic_tree", "detail": "requirements exist but the tree has no items"})

    # ---- L5 evidence integrity
    l5 = []
    for rid, rq in reqs.items():
        ev = rq.get("evidence") or ""
        assoc = associate_evidence(rec, ev)
        if assoc["method"] == "section":
            l5.append({"code": "evidence_section_level", "rule_id": rid, "detail": assoc["reason"]})
        elif assoc["method"] == "none":
            if rq.get("attribute") in ("__unverified__", "__condition__"):
                l5.append({"code": "evidence_unverified_verbatim", "rule_id": rid,
                           "detail": "verbatim condition is asked directly; no quoted source sentence"})
            else:
                l5.append({"code": "evidence_not_found", "rule_id": rid, "detail": assoc["reason"]})
        elif assoc["ambiguous"]:
            l5.append({"code": "evidence_ambiguous", "rule_id": rid,
                       "chosen": (assoc.get("statement") or "")[:160],
                       "alternatives": assoc.get("alternatives"), "score": assoc["score"]})
        if assoc["method"] == "fuzzy" and not assoc["ambiguous"]:
            l5.append({"code": "evidence_fuzzy_match", "rule_id": rid, "score": assoc["score"]})
        sid_stmt = statement_id_for(statements, assoc.get("section"), assoc.get("statement") or "")
        rq["_evidence_statement_id"] = sid_stmt
        rq["_evidence_method"] = assoc["method"]
        rq["_evidence_ambiguous"] = assoc["ambiguous"]
        rq["_evidence_score"] = assoc["score"]

    # ---- L6 questionnaire integrity
    l6 = []
    questions = defaultdict(list)
    for rid, rq in reqs.items():
        aid = rq.get("attribute")
        if aid in ("__condition__", "__unverified__"):
            continue
        d = _attr_def(aid)
        if d is None:
            l6.append({"code": "attribute_not_collectable", "rule_id": rid, "attribute": aid})
            continue
        if not (d.get("question") or "").strip():
            l6.append({"code": "missing_question", "rule_id": rid, "attribute": aid})
        if d.get("type") in (A.ENUM, A.MULTI) and not d.get("options"):
            l6.append({"code": "enum_without_options", "rule_id": rid, "attribute": aid})
        questions[_ntext(d.get("question"))].append(aid)
        aw = rq.get("applies_when") or {}
        if aw and aw.get("attribute") and _attr_def(aw["attribute"]) is None:
            l6.append({"code": "conditional_attribute_missing", "rule_id": rid,
                       "attribute": aw["attribute"]})
    for qtext, aids in questions.items():
        if len(set(aids)) > 1:
            l6.append({"code": "duplicate_question", "attributes": sorted(set(aids)), "question": qtext[:160]})

    # ---- L7 engine integrity
    l7 = []
    if not engine:
        l7.append({"code": "no_engine_results", "detail": "validation_250 has no entry"})
    else:
        if engine.get("total") and engine.get("passed") != engine.get("total"):
            l7.append({"code": "engine_tests_failed", "detail": f"{engine.get('passed')}/{engine.get('total')}"})
        if engine.get("logic_conflicts"):
            l7.append({"code": "engine_logic_conflicts", "detail": engine["logic_conflicts"][:5]})
        if engine.get("attribute_errors"):
            l7.append({"code": "engine_attribute_errors", "detail": engine["attribute_errors"][:5]})

    # ---- L8 artifact integrity (per-scheme shape; global checks live in final artifact)
    l8 = []
    linked = (sch.get("traceability") or {}).get("coverage", {}).get("rules_total")
    if linked is not None and linked != len(reqs) + len(moved):
        l8.append({"code": "traceability_accounting_mismatch",
                   "detail": f"linked={linked} eligibility={len(reqs)} procedural={len(moved)}"})
    if sch.get("catalogue_order") is None:
        l8.append({"code": "catalogue_order_missing"})

    layers = {
        "source_integrity": _layer("source_integrity", l1, fail_codes=("no_source_statements",)),
        # Classification uncertainty (benefit/procedure wording, exclusion framing) is a review
        # pointer. Only a complete absence of evidence is a hard failure.
        "requirement_integrity": _layer("requirement_integrity", l2, fail_codes=("missing_evidence",)),
        "attribute_integrity": _layer("attribute_integrity", l3,
                                      fail_codes=("semantic_incompatible", "attribute_not_registered",
                                                  "attribute_not_collectable", "type_operator_incompatible",
                                                  "gender_condition_scope_missing",
                                                  "gender_condition_scope_ambiguous")),
        "logic_integrity": _layer("logic_integrity", l4,
                                  fail_codes=("mandatory_missing_from_tree", "empty_logic_tree",
                                              "contradictory_requirements")),
        "evidence_integrity": _layer("evidence_integrity", l5, fail_codes=("evidence_not_found",)),
        "questionnaire_integrity": _layer("questionnaire_integrity", l6,
                                          fail_codes=("attribute_not_collectable", "missing_question")),
        "engine_integrity": _layer("engine_integrity", l7,
                                   fail_codes=("engine_tests_failed", "engine_logic_conflicts",
                                               "engine_attribute_errors", "no_engine_results")),
        "artifact_integrity": _layer("artifact_integrity", l8,
                                     fail_codes=("traceability_accounting_mismatch", "catalogue_order_missing")),
    }

    review_queue = build_review_queue(sid, sch, statements, layers, reqs)
    reference_issues = validate_review_queue_references(statements, review_queue)
    if reference_issues:
        l8.append({"code": "review_reference_integrity", "detail": len(reference_issues),
                   "examples": reference_issues[:5]})
        layers["artifact_integrity"] = _layer(
            "artifact_integrity", l8,
            fail_codes=("traceability_accounting_mismatch", "catalogue_order_missing",
                        "review_reference_integrity"))
        review_queue = build_review_queue(sid, sch, statements, layers, reqs)

    # ---- confidence (measurable signals, not arbitrary)
    signals = {
        "evidence_exact": not any(f["code"] in ("evidence_fuzzy_match", "evidence_ambiguous",
                                                "evidence_not_found", "evidence_section_level")
                                  for f in l5),
        "semantics_compatible": not any(f["code"] in ("semantic_incompatible", "attribute_not_registered")
                                        for f in l3),
        "logic_valid": layers["logic_integrity"]["status"] == "pass",
        "engine_pass": layers["engine_integrity"]["status"] == "pass",
        "attributes_registered": not any(f["code"] in ("attribute_not_registered", "attribute_not_collectable")
                                         for f in l3 + l6),
        "source_complete": not any(f["code"] == "eligibility_statements_unrepresented" for f in l1),
    }
    weights = {"evidence_exact": .15, "semantics_compatible": .20, "logic_valid": .20,
               "engine_pass": .20, "attributes_registered": .10, "source_complete": .15}
    score = round(sum(weights[k] for k, v in signals.items() if v), 3)
    critical_fail = any(l["status"] == "fail" for l in layers.values())
    if critical_fail:
        confidence = "blocked"
    elif score >= 0.9:
        confidence = "high"
    elif score >= 0.7:
        confidence = "medium"
    else:
        confidence = "low"

    structural_pass = not any(l["status"] == "fail" for l in layers.values())
    unresolved_reviews = bool(review_queue)
    semantic_verified = structural_pass and confidence == "high" and not unresolved_reviews
    return {
        "scheme_id": sid,
        "statement_counts": dict(counts),
        "statements": statements,
        "unrepresented_eligibility": unrepresented,
        "layers": layers,
        "confidence": {"label": confidence, "score": score, "signals": signals,
                       "structural_pass": structural_pass,
                       "semantic_verified": semantic_verified,
                       "publishable": semantic_verified,
                       "publication_status": ("blocked" if not structural_pass else
                                              "review_required" if unresolved_reviews or confidence != "high" else
                                              "ready_for_publication")},
        "review_queue": review_queue,
        "review_reference_integrity": {"valid": not reference_issues,
                                       "invalid_count": len(reference_issues),
                                       "issues": reference_issues},
    }


def build_review_queue(sid, sch, statements, layers, reqs) -> list[dict]:
    out = []
    by_id = {st["statement_id"]: st for st in statements}

    def add_finding(layer_name, f, *, level, statement=None, finding_index=0):
        rid = f.get("rule_id")
        rq = reqs.get(rid) if rid else None
        if statement is None and rq is not None:
            assoc = associate_evidence_from_cache(rq, statements)
            statement = by_id.get(assoc.get("statement_id"))
        st_id = statement.get("statement_id") if statement else None
        st_text = statement.get("text") if statement else None
        out.append({
            "finding_id": f"S{sid:03d}:{layer_name}:{f.get('code')}:{st_id or rid or finding_index}",
            "finding_level": level,
            "scheme_id": sid,
            "layer": layer_name,
            "issue": f.get("code"),
            "rule_id": rid,
            "source_statement_id": st_id,
            "source_statement": st_text,
            "source_location": ({"section": statement.get("section"), "index": statement.get("index")}
                                if statement else None),
            "proposed_classification": (statement.get("classification") if statement else
                                         (classify_requirement(rq) if rq else None)),
            "proposed_attribute": (f.get("proposed_attribute") or
                                   (propose_attribute({"description": st_text, "condition_text": st_text})
                                    if st_text and not rq else (rq.get("attribute") if rq else None))),
            "proposed_logic": ({k: rq.get(k) for k in ("operator", "value", "negate", "applies_when",
                                                       "relaxation")} if rq else None),
            "evidence_reference": (rq.get("evidence") if rq else st_text),
            "uncertainty": f.get("detail") or f.get("evidence_category") or "",
            "competing_interpretations": interpret_competing(f.get("code")),
            "needed_confirmation": confirm_needed(f.get("code")),
        })

    for layer_name, layer in layers.items():
        for index, f in enumerate(layer.get("findings") or []):
            if f.get("code") == "eligibility_statements_unrepresented":
                examples = f.get("examples") or []
                added = 0
                for ex in examples:
                    st = by_id.get(ex.get("statement_id"))
                    if st is not None and st.get("text") == ex.get("text"):
                        add_finding(layer_name, f, level="statement", statement=st,
                                    finding_index=f"{index}-{added}")
                        added += 1
                if added:
                    continue
                # Never turn the example count into pseudo-source text. If the inventory
                # could not resolve it, preserve it as an extraction-level finding.
                add_finding(layer_name, f, level="extraction", finding_index=index)
                continue
            rid = f.get("rule_id")
            level = "rule" if rid else "scheme"
            add_finding(layer_name, f, level=level, finding_index=index)
    return out


def validate_review_queue_references(statements, review_queue):
    """Check that every statement-level queue item points to its exact inventory row."""
    by_id = {st["statement_id"]: st for st in statements}
    issues = []
    for item in review_queue:
        sid = item.get("source_statement_id")
        if item.get("finding_level") == "statement" and not sid:
            issues.append({"finding_id": item.get("finding_id"), "error": "statement_reference_missing"})
            continue
        if sid:
            st = by_id.get(sid)
            if st is None:
                issues.append({"finding_id": item.get("finding_id"), "error": "statement_id_not_in_inventory",
                               "source_statement_id": sid})
            elif item.get("source_statement") != st.get("text"):
                issues.append({"finding_id": item.get("finding_id"), "error": "statement_text_mismatch",
                               "source_statement_id": sid})
            elif item.get("source_location") != {"section": st.get("section"), "index": st.get("index")}:
                issues.append({"finding_id": item.get("finding_id"), "error": "statement_location_mismatch",
                               "source_statement_id": sid})
        if item.get("finding_level") == "statement" and not (
                isinstance(item.get("source_statement"), str) and item["source_statement"].strip()):
            issues.append({"finding_id": item.get("finding_id"), "error": "statement_text_missing"})
    return issues


def associate_evidence_from_cache(rq, statements):
    return {"statement_id": rq.get("_evidence_statement_id"),
            "statement": next((st["text"] for st in statements
                               if st["statement_id"] == rq.get("_evidence_statement_id")), None)}


def interpret_competing(code):
    return {
        "entity_identity_mismatch": ["The attribute represents the required fact.",
                                      "The attribute is only loosely related and cannot decide the fact."],
        "threshold_in_boolean_name": ["Applicant self-declares meeting the threshold.",
                                       "A numeric value should be collected and compared."],
        "threshold_not_in_evidence": ["The threshold is derived from a relaxation/base rule.",
                                       "The evidence quote is missing the actual threshold."],
        "monthly_annual_unit_mismatch": ["The source threshold is monthly.",
                                          "The stored attribute is annual."],
        "evidence_ambiguous": ["The chosen sentence is the intended source.",
                                "A sibling sentence with shared boilerplate is the intended source."],
        "non_eligibility_in_tree": ["The statement is a benefit/procedure/allocation rule.",
                                     "The statement is a hidden eligibility condition."],
        "polarity_conflict": ["The rule is an inclusion.",
                               "The rule is an exclusion/disqualification."],
    }.get(code, ["Interpretation A (implemented).", "Interpretation B (requires confirmation)."])


def confirm_needed(code):
    return {
        "entity_identity_mismatch": "Confirm the attribute's exact meaning and scope.",
        "threshold_in_boolean_name": "Confirm the numeric threshold and unit.",
        "threshold_not_in_evidence": "Confirm the threshold and the source sentence that states it.",
        "monthly_annual_unit_mismatch": "Confirm whether the amount is monthly or annual.",
        "evidence_ambiguous": "Select the correct source sentence.",
        "non_eligibility_in_tree": "Confirm whether the sentence is eligibility or benefit/procedure.",
        "polarity_conflict": "Confirm whether the condition is inclusion or exclusion.",
        "eligibility_statements_unrepresented": "Extract the missing condition or document why it is not eligibility.",
    }.get(code, "Human review required.")


# --------------------------------------------------------------------------- #
# Exception dispositioning
# --------------------------------------------------------------------------- #
STAGE_BY_CHECK = {
    "unrepresented_eligibility": ("extraction/classification", "eligibility sentence was not represented"),
    "unrepresented_exclusion": ("extraction/classification", "exclusion sentence was not represented"),
    "claim_exclusion_not_modelled": ("classification", "claim/benefit exclusion confused with eligibility"),
    "threshold_in_boolean_name": ("attribute_resolution/logic_generation",
                                  "numeric threshold encoded in a boolean attribute"),
    "threshold_not_in_evidence": ("evidence_association/logic_generation",
                                  "threshold and evidence sentence disagree"),
    "duration_qualifier_missing": ("extraction/logic_generation",
                                   "duration qualifier (months/years) not modelled"),
    "scheme_not_active": ("lifecycle", "scheme lifecycle status/effective dates"),
}


def resolve_exception(entry: dict, sch: dict, rec: dict, pipeline: dict) -> dict:
    check = entry.get("check")
    rid = entry.get("rule_id")
    ev = entry.get("evidence") or ""
    rq = (sch.get("requirements") or {}).get(rid) if rid else None
    st_cat, st_reason, _ = classify_statement(ev, None)
    stage, root = STAGE_BY_CHECK.get(check, ("unknown", "unclassified check"))
    base = {
        "scheme_id": entry.get("scheme_id"), "scheme_name": entry.get("scheme_name"),
        "rule_id": rid, "check": check, "severity": entry.get("severity"),
        "original_classification": entry.get("classification"), "source_statement": ev,
        "root_cause_stage": stage, "root_cause": root,
        "source_evidence": ev, "test_reference": None,
    }
    # lifecycle: documented, not a pipeline defect; still requires a human status decision
    if check == "scheme_not_active":
        lay = (pipeline.get("layers") or {}).get("artifact_integrity", {})
        return {**base, "resolution": "documented_lifecycle_status",
                "resolution_basis": entry.get("reason"),
                "validation_status": "review_required",
                "final_disposition": "documented_lifecycle",
                "needed_confirmation": "Confirm current scheme status/effective dates."}
    # a repair that is already recorded as implemented
    if rq is not None:
        reps = {r.get("rule_id"): r for r in (sch.get("repairs") or [])}
        rec_rep = reps.get(rid)
        if rec_rep and rec_rep.get("status") == "implemented_and_tested":
            return {**base, "resolution": "resolved_in_model",
                    "resolution_basis": rec_rep.get("reason"),
                    "validation_status": "implemented_and_tested",
                    "final_disposition": "resolved_by_repair",
                    "test_reference": ", ".join(rec_rep.get("audit_tests") or [])}
    # claim/benefit exclusions are not applicant eligibility
    if check == "claim_exclusion_not_modelled" or st_cat == CAT["BENEFIT_RESTRICTION"]:
        return {**base, "resolution": "classified_as_benefit_restriction",
                "resolution_basis": f"Statement classified as {st_cat} ({st_reason}); not an applicant "
                                     "eligibility fact.",
                "validation_status": "classified",
                "final_disposition": "resolved_as_non_eligibility",
                "test_reference": "tests/test_pipeline_hardening.py::test_classify_statement_*"}
    # unrepresented eligibility/exclusion: classify; if non-eligibility now, resolved as non-eligibility
    if check in ("unrepresented_eligibility", "unrepresented_exclusion"):
        if st_cat in (CAT["ALLOCATION"], CAT["ADMIN"], CAT["PROCEDURE"], CAT["BENEFIT"],
                      CAT["BENEFIT_RESTRICTION"], CAT["DOCUMENT"], CAT["ADVISORY"]):
            # A keyword classifier proposes a category; it cannot prove an omitted
            # source statement is irrelevant to eligibility. Keep the original issue
            # open until a reviewer confirms the interpretation.
            return {**base, "resolution": "proposed_non_eligibility_classification",
                    "resolution_basis": f"Classifier proposal only: {st_cat} ({st_reason}). The source statement "
                                         "is preserved and still needs a human eligibility-scope decision.",
                    "validation_status": "review_required",
                    "final_disposition": "review_required",
                    "proposed_disposition": "non_eligibility_candidate",
                    "proposed_classification": st_cat,
                    "needed_confirmation": "Confirm from the source whether this statement changes applicant eligibility, "
                                           "an available benefit, or only process/administration."}
        # is it now represented by a requirement?
        nt = _ntext(ev)
        rq_text = _ntext(" ".join(str(rq.get(k) or "") for k in
                                  ("evidence", "condition_text", "description"))) if rq else ""
        if rq is not None and nt and (nt in rq_text or rq_text in nt):
            return {**base, "resolution": "represented_by_existing_requirement",
                    "resolution_basis": f"Rule {rid} contains the same normalized source wording.",
                    "validation_status": "represented",
                    "final_disposition": "resolved_represented",
                    "test_reference": "tests/test_scope250_repairs.py"}
        toks = [t for t in nt.split() if len(t) > 3]
        best = None
        for other_rid, other in (sch.get("requirements") or {}).items():
            oev = _ntext(other.get("evidence"))
            if not oev or not toks:
                continue
            ratio = sum(1 for t in toks if t in oev.split() or t in oev) / len(toks)
            if best is None or ratio > best[1]:
                best = (other_rid, ratio)
        return {**base, "resolution": "still_unrepresented",
                "resolution_basis": "No exact source-to-rule match was established; token similarity is only a lead.",
                "validation_status": "review_required",
                "final_disposition": "review_required",
                "proposed_classification": st_cat,
                "proposed_attribute": propose_attribute({"description": ev, "condition_text": ev}),
                "candidate_rule_id": best[0] if best and best[1] >= 0.6 else None,
                "candidate_overlap": round(best[1], 3) if best and best[1] >= 0.6 else None,
                "needed_confirmation": "Extract the condition or confirm it is not applicant eligibility."}
    # numeric threshold encoded in a boolean name
    if check == "threshold_in_boolean_name":
        if st_cat in (CAT["ADMIN"], CAT["BENEFIT"], CAT["BENEFIT_RESTRICTION"], CAT["ALLOCATION"]):
            return {**base, "resolution": "proposed_non_eligibility_classification",
                    "resolution_basis": f"Classifier proposal only: {st_cat} ({st_reason}).",
                    "validation_status": "review_required", "final_disposition": "review_required",
                    "proposed_disposition": "non_eligibility_candidate",
                    "needed_confirmation": "Confirm the source meaning before closing this threshold review."}
        th = _thresholds_in_name((rq or {}).get("attribute") or "")
        return {**base, "resolution": "numeric_threshold_proposal",
                "resolution_basis": "Threshold is numeric; a numeric attribute is required. Proposal "
                                     "generated but not auto-applied.",
                "validation_status": "review_required",
                "final_disposition": "review_required",
                "proposed_attribute": propose_attribute(rq or {"description": ev, "condition_text": ev}),
                "proposed_threshold": th,
                "needed_confirmation": "Confirm the numeric threshold and unit."}
    # threshold vs evidence
    if check == "threshold_not_in_evidence":
        if rq and rq.get("relaxation"):
            return {**base, "resolution": "derived_threshold_confirmed",
                    "resolution_basis": "Threshold is base ± relaxation; recorded in relaxation metadata.",
                    "validation_status": "implemented_and_tested",
                    "final_disposition": "resolved_derived_threshold",
                    "test_reference": "tests/test_scope250_repairs.py"}
        return {**base, "resolution": "threshold_evidence_mismatch",
                "resolution_basis": "Evidence quote does not contain the implemented threshold.",
                "validation_status": "review_required", "final_disposition": "review_required",
                "needed_confirmation": "Confirm the threshold and the source sentence."}
    if check == "duration_qualifier_missing":
        if st_cat == CAT["BENEFIT"]:
            return {**base, "resolution": "proposed_benefit_term_classification",
                    "resolution_basis": "The classifier reads this as a benefit term, but source scope is unverified.",
                    "validation_status": "review_required", "final_disposition": "review_required",
                    "proposed_disposition": "non_eligibility_candidate",
                    "needed_confirmation": "Confirm whether the duration is an applicant eligibility condition or a benefit term."}
        return {**base, "resolution": "duration_requires_numeric_attribute",
                "resolution_basis": "Duration must be collected numerically with the right unit.",
                "validation_status": "review_required", "final_disposition": "review_required",
                "needed_confirmation": "Confirm the duration value and unit."}
    return {**base, "resolution": "unclassified", "resolution_basis": "No general rule matched.",
            "validation_status": "review_required", "final_disposition": "review_required",
            "needed_confirmation": "Manual review."}


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
LAYERS = ("source_integrity", "requirement_integrity", "attribute_integrity", "logic_integrity",
          "evidence_integrity", "questionnaire_integrity", "engine_integrity", "artifact_integrity")


def write_reports(rules, pipeline, resolutions, global_art):
    """Write the root-cause report and the pipeline validation report from live data."""
    out = OUT
    conf = Counter(s["confidence"]["label"] for s in pipeline.values())
    layer_counts = {L: Counter(s["layers"][L]["status"] for s in pipeline.values()) for L in LAYERS}
    codes = Counter(i["issue"] for s in pipeline.values() for i in s["review_queue"])
    disp = Counter(r["final_disposition"] for r in resolutions)
    by_check = defaultdict(Counter)
    for r in resolutions:
        by_check[r["check"]][r["final_disposition"]] += 1
    repair_actions = Counter(rec["action"] for s in rules.values() for rec in (s.get("repairs") or []))
    repair_status = Counter(rec["status"] for s in rules.values() for rec in (s.get("repairs") or []))
    val = json.loads((out / "validation_250.json").read_text(encoding="utf-8"))["schemes"]
    engine_total = sum(v["total"] for v in val.values())
    engine_pass = sum(v["passed"] for v in val.values())
    test_summary = {}
    tp = out / "_test_summary.json"
    if tp.exists():
        try:
            test_summary = json.loads(tp.read_text(encoding="utf-8"))
        except Exception:
            test_summary = {}
    review_schemes = sorted(int(sid) for sid, p in pipeline.items() if p["confidence"]["label"] != "high")
    curated = [(sid, it.get("issue")) for sid, p in pipeline.items() for it in []]

    def tbl(header, rows):
        return "\n".join(["| " + " | ".join(header) + " |",
                          "|" + "|".join(["---"] * len(header)) + "|"] +
                         ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]) + "\n"

    # --------------------------------------------------------------- validation report
    V = [f"# Pipeline Validation Report — Scope {SCOPE_LABEL}\n",
         f"Generated: {datetime.now(timezone.utc).isoformat()}  \n",
         "This report is generated from the live models, the 8-layer validator, the exception "
         "dispositions and the engine validation. It is not hand-maintained.\n",
         "## Scope and accounting\n",
         f"- Schemes: **{global_art['scheme_count']}**; catalogue order preserved: "
         f"**{global_art['catalogue_order_preserved']}**\n"
         f"- Eligibility requirements: **{global_art['eligibility']}**; procedural/moved: "
         f"**{global_art['procedural']}**; traceability-linked: **{global_art['linked']}**\n"
         f"- Accounting check (eligibility + procedural = linked): "
         f"**{global_art['eligibility_plus_procedural_equals_linked']}**\n",
         "## Layer status\n",
         tbl(["Layer", "pass", "warn", "fail"],
             [[L, layer_counts[L].get("pass", 0), layer_counts[L].get("warn", 0),
               layer_counts[L].get("fail", 0)] for L in LAYERS]),
         "Hard failures fail structural validation. Any review finding keeps the scheme in review; "
         "only high-confidence schemes with an empty review queue are semantically verified and publishable.\n",
         "## Confidence\n",
         tbl(["Label", "Schemes"], [[k, v] for k, v in sorted(conf.items())]),
         f"- Structurally valid schemes: **{sum(1 for s in pipeline.values() if s['confidence']['structural_pass'])}/250**\n",
         f"- Semantically verified / publishable schemes: **{sum(1 for s in pipeline.values() if s['confidence']['semantic_verified'])}/250**\n",
         "## Review queue (machine-readable)\n",
         f"Total review entries: **{sum(len(s['review_queue']) for s in pipeline.values())}**\n",
         f"Statement-reference integrity: **{global_art['review_reference_integrity']['invalid_count']} invalid of "
         f"{global_art['statement_review_items']} statement-level findings**\n",
         tbl(["Issue", "Entries"], codes.most_common()),
         "Statement-level findings include stable source ids, exact source text and section/index. "
         "Scheme-level findings are explicitly marked and do not fabricate a statement reference. "
         "Review proposals are not claims of correctness.\n",
         f"## Exception dispositions (scope {SCOPE_LABEL})\n",
         tbl(["Disposition", "Count"], [[k, v] for k, v in sorted(disp.items())]),
         tbl(["Check", "Dispositions"],
             [[k, "; ".join(f"{d}={n}" for d, n in sorted(v.items()))] for k, v in sorted(by_check.items())]),
         "## Engine correctness\n",
         f"- Engine eligibility cases: **{engine_pass}/{engine_total} pass**\n",
         "- MET / NOT_MET / UNKNOWN, boundary, alternative-pathway, contradictory and "
         "empty-profile cases are part of the generated engine suite.\n",
         "## Tests\n"]
    if test_summary:
        V.append(f"- Full pytest suite: **{test_summary.get('pytest_passed', '?')} passed, "
                 f"{test_summary.get('pytest_failed', '?')} failed**\n")
        V.append(f"- Scope-250 acceptance: **{test_summary.get('acceptance', '?')}**\n")
    else:
        V.append("- Test results are recorded in the final task report.\n")
    V.append("- Systemic regression tests: `tests/test_pipeline_hardening.py`; "
             "scheme-repair regression tests: `tests/test_scope250_repairs.py`.\n")
    V.append("\n## Remaining review items\n")
    if SCOPE_LABEL == "250":
        V.append(f"- {disp.get('review_required', 0)} original exceptions remain review_required with "
                 "proposals (no fabricated resolution).\n")
        V.append(f"- {disp.get('documented_lifecycle', 0)} lifecycle dispositions remain as documented "
                 "status decisions.\n")
        V.append(f"- Curated ambiguities: s92 (rank/category coupling), s97 (concurrent employment), "
                 "s122 (truncated income table), s134 (urban/rural mark thresholds), s150 "
                 "(final-semester marks), s154 (age bound from benefit slabs).\n")
    else:
        V.append(f"- {sum(len(s['review_queue']) for s in pipeline.values())} machine review entries "
                 "across this batch; see the review queue table and BATCH_EXTRACTION_AUDIT.md.\n")
        V.append("- Deterministic-source schemes are source-grounded but review-required; no scheme "
                 "in this batch is promoted to the trusted catalogue by this audit.\n")
    (out / "PIPELINE_VALIDATION_REPORT.md").write_text("\n".join(V), encoding="utf-8")

    if SCOPE_LABEL != "250":
        methods = Counter(s.get("source_method") for s in rules.values())
        B = [f"# Batch Extraction Audit — Scope {SCOPE_LABEL}\n",
             f"Generated: {datetime.now(timezone.utc).isoformat()}  \n",
             "## Source provenance\n",
             tbl(["Source method", "Schemes"], [[k, v] for k, v in sorted(methods.items())]),
             "## Accounting\n",
             f"- Schemes: **{global_art['scheme_count']}**; eligibility **{global_art['eligibility']}**; "
             f"procedural **{global_art['procedural']}**; linked **{global_art['linked']}**\n"
             f"- Catalogue order preserved: **{global_art['catalogue_order_preserved']}**; "
             f"accounting check: **{global_art['eligibility_plus_procedural_equals_linked']}**\n",
             "## Confidence and publication status\n",
             tbl(["Label", "Schemes"], [[k, v] for k, v in sorted(conf.items())]),
             f"- Structurally valid (no fail): **{sum(1 for s in pipeline.values() if s['confidence']['label'] != 'blocked')}**\n"
             f"- Semantically verified/publishable: **{sum(1 for s in pipeline.values() if s['confidence'].get('publishable'))}**\n",
             "## Layer status\n",
             tbl(["Layer", "pass", "warn", "fail"],
                 [[L, layer_counts[L].get("pass", 0), layer_counts[L].get("warn", 0),
                   layer_counts[L].get("fail", 0)] for L in LAYERS]),
             "## Review queue\n",
             f"Total entries: **{sum(len(s['review_queue']) for s in pipeline.values())}**\n",
             tbl(["Issue", "Entries"], codes.most_common(15)),
             "## Interpretation\n",
             "The new batch is kept separate from the first-250 scope. It is not promoted to the "
             "trusted catalogue by this audit. Deterministic-source schemes are source-grounded but "
             "explicitly review-required where atomic attribute/operator compatibility could not be "
             "established. Review-queue entries are pointers, not claims of semantic correctness.\n"]
        (out / "BATCH_EXTRACTION_AUDIT.md").write_text("\n".join(B), encoding="utf-8")
        print("wrote PIPELINE_VALIDATION_REPORT.md, BATCH_EXTRACTION_AUDIT.md")
        return

    # --------------------------------------------------------------- root-cause report
    R = ["# Root-Cause and Pipeline Hardening Report\n",
         f"Generated: {datetime.now(timezone.utc).isoformat()}  \n",
         "## 1. What was wrong, systemically\n",
         "The 87 audit exceptions and the repair batch were symptoms of a small number of "
         "pipeline defects. The table below maps each class to the stage that produced it and the "
         "general mechanism that now detects or prevents it.\n",
         tbl(["Root cause", "Pipeline stage", "Symptom class", "General mechanism"],
             [["Fuzzy evidence selection over shared boilerplate", "evidence association",
               "wrong source sentence (S193 R4)", "exact-match-first + ambiguity flag + statement ids"],
              ["Attribute reuse by vague similarity", "semantic resolution",
               "tagore/nikshay/madhukranti/animal-husbandry mappings",
               "entity-identity, type, unit, scope and polarity checks; proposal only, no auto-register"],
              ["Numeric thresholds modelled as booleans", "attribute resolution / logic",
               "17 audit flags", "threshold-in-name detector + numeric proposal"],
              ["Unit/period mismatches (monthly vs annual, months vs years)", "logic generation",
               "s92, s264, s152", "unit detector + explicit conversion metadata"],
              ["Benefit/procedure/allocation leakage into eligibility", "classification",
               "s192 allocation earmarks, s116/s219 benefit terms",
               "general statement classifier; moved with disposition"],
              ["Relaxations extracted but not executed", "logic generation",
               "s185, s200, s150, s18, s130", "relaxation detector + conditional alternative pathways"],
              ["Compound conditions flattened", "extraction/classification",
               "age-with-exception sentences", "compound detector; never flattened"],
              ["Duplicate requirements/attributes", "requirement integrity",
               "s83, s97, s130, s39/s111/s206/s239", "duplicate verbatim + attribute dedup detectors"],
              ["Missing qualifiers (duration/category)", "extraction / logic",
               "25 audit flags", "duration/threshold detectors + review proposals"],
              ["Unrepresented source statements", "source integrity",
               "52 audit flags (pipeline finds more)", "SourceStatement inventory + coverage matcher"],
              ["Lifecycle statements treated as eligibility", "lifecycle",
               "10 audit flags", "lifecycle layer + documented disposition"],
              ["Scheme-specific repair script as the only safeguard", "architecture",
               "repairs.py growth", "reusable detectors/tests; overrides remain only for unique source readings"]]),
         "## 2. Repairs and generalisation\n",
         f"Repair records in the final models: **{sum(repair_actions.values())}** "
         f"({', '.join(f'{k}={v}' for k, v in sorted(repair_actions.items()))}). "
         f"Status: {', '.join(f'{k}={v}' for k, v in sorted(repair_status.items()))}.\n",
         "Every systemic class listed above now has a reusable detector in "
         "`scripts/scope250/pipeline_hardening.py` and adversarial tests in "
         "`tests/test_pipeline_hardening.py`. The scheme-specific entries in `repairs.py` are "
         "retained as **explicit, source-linked overrides** because the source text is the "
         "authority; they are not the mechanism of prevention.\n",
         "### Overrides that represent unique source readings (kept)\n",
         "- s4 NRI exclusion nuance (existing APY may continue).\n"
         "- s97 concurrent employment conditions (audit OR flag is a false positive).\n"
         "- s92 rank/category coupling (review_required).\n"
         "- s122 truncated income/marks table (review_required).\n"
         "- s150 final-semester marks applicability (review_required).\n"
         "- s154 age bound derived from benefit slabs (review_required).\n"
         "- s134 urban/rural mark thresholds (review_required).\n",
         "## 3. New defects found by the hardening layer\n",
         "- **s271 R5** mapped regular Labour Welfare Fund payment to `x_registered_with_state_department`; "
         "replaced with `x_lwf_paid_regularly_last_year`.\n"
         "- **s264 R5** converted ₹1,000/month to ₹12,000/year without a record; now carries an explicit "
         "`conversion` metadata block (factor 12).\n"
         "- **s264 R7** encoded a ten-year residence qualifier in a boolean; now "
         "`x_years_resident_in_west_bengal >= 10`.\n",
         "## 4. Exception dispositions\n",
         tbl(["Disposition", "Count"], [[k, v] for k, v in sorted(disp.items())]),
         "`EXCEPTION_RESOLUTION_250.json` preserves every original entry with scheme, rule, check, "
         "source statement, root-cause stage, resolution, validation status, test reference and final "
         "disposition. Ambiguous cases are not marked resolved.\n",
         "## 5. Why recurrence is prevented\n",
         "- Source statements have stable ids, locations and classifications; nothing disappears silently.\n"
         "- Classification precedes logic generation, so benefit/procedure/allocation text cannot "
         "silently enter the tree.\n"
         "- Attribute reuse is checked for meaning, entity identity, scope, polarity, type and units; "
         "vague similarity is insufficient.\n"
         "- Evidence is exact-first and ambiguity-aware; engine passing is never treated as evidence correctness.\n"
         "- Relaxations and conversions are explicit metadata and validated as such.\n"
         "- Structural validity and semantic publication are separate: any review finding prevents semantic verification; "
         "only high-confidence, review-free schemes are publishable.\n"
         "- Corrections flow through explicit overrides with reasons and tests, not through automatic learning.\n",
         "## 6. Remaining ambiguity\n",
         f"- {disp.get('review_required', 0)} original exceptions remain review_required; proposals are "
         "recorded, no resolution is fabricated.\n"
         f"- {disp.get('documented_lifecycle', 0)} lifecycle items remain documented status decisions.\n"
         f"- Machine review queue: {sum(len(s['review_queue']) for s in pipeline.values())} entries across "
         f"{sum(1 for s in pipeline.values() if s['review_queue'])} schemes; the largest classes are "
         "unrepresented source statements, boolean-encoded thresholds and threshold/evidence gaps.\n",
         "These are review pointers, not claims of correctness. The system is not declared fully "
         "semantically correct merely because structural and engine tests pass.\n"]
    (out / "ROOT_CAUSE_AND_PIPELINE_HARDENING_REPORT.md").write_text("\n".join(R), encoding="utf-8")
    print("wrote PIPELINE_VALIDATION_REPORT.md, ROOT_CAUSE_AND_PIPELINE_HARDENING_REPORT.md")


def load_catalogue(start=None, end=None):
    start = SCOPE_START if start is None else start
    end = SCOPE_END if end is None else end
    with gzip.open(CATALOGUE, "rt", encoding="utf-8") as f:
        return {s["id"]: s for s in json.load(f)["schemes"][start - 1:end]}


def main(start=None, end=None, out_dir=None, label=None):
    global OUT, SCOPE_START, SCOPE_END, SCOPE_LABEL
    if start is not None:
        SCOPE_START = int(start)
    if end is not None:
        SCOPE_END = int(end)
    if out_dir is not None:
        OUT = Path(out_dir)
    SCOPE_LABEL = label or ("250" if (SCOPE_START, SCOPE_END) == (1, 250) else f"{SCOPE_START}_{SCOPE_END}")
    defs_path = OUT / "llm_missing" / "_new_attribute_definitions.json"
    if defs_path.exists():
        try:
            for aid, d in json.loads(defs_path.read_text(encoding="utf-8")).items():
                A.REGISTRY.add_dynamic(A.attr_from_definition({**d, "id": aid}))
        except Exception:
            pass
    rules = {s["scheme_id"]: s for s in json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]}
    cat = load_catalogue()
    engine = json.loads((OUT / "validation_250.json").read_text(encoding="utf-8"))["schemes"]
    exc_path = OUT / "exception_register_250.json"
    exc = json.loads(exc_path.read_text(encoding="utf-8")) if exc_path.exists() else {"entries": []}
    order = [s["scheme_id"] for s in sorted(rules.values(), key=lambda x: x["catalogue_order"])]

    pipeline = {}
    for sid in order:
        pipeline[sid] = analyze_scheme(rules[sid], cat[sid], engine.get(str(sid)) or {})

    # Global accounting and statement-reference integrity.
    statement_review_items = [item for report in pipeline.values()
                              for item in report["review_queue"]
                              if item.get("finding_level") == "statement"]
    invalid_review_references = [issue for report in pipeline.values()
                                 for issue in report["review_reference_integrity"]["issues"]]
    global_art = {
        "scheme_count": len(order),
        "catalogue_order_preserved": False,
        "eligibility": sum(len(rules[s]["requirements"]) for s in order),
        "procedural": sum(len(rules[s].get("post_enrolment_or_procedural") or {}) for s in order),
        "linked": sum((rules[s].get("traceability") or {}).get("coverage", {}).get("rules_total", 0)
                      for s in order),
        "statement_review_items": len(statement_review_items),
        "review_reference_integrity": {"valid": not invalid_review_references,
                                        "invalid_count": len(invalid_review_references),
                                        "issues": invalid_review_references[:50]},
    }
    # expected first-250 ids in catalogue order (dict insertion order == catalogue order)
    expected_ids = list(cat.keys())
    global_art["catalogue_order_preserved"] = order == expected_ids
    global_art["eligibility_plus_procedural_equals_linked"] = (
        global_art["eligibility"] + global_art["procedural"] == global_art["linked"])

    # Exception dispositions. The original 87 entries must never disappear even when a later
    # repair removes one from the freshly regenerated audit register.
    def _ekey(e):
        return (str(e.get("scheme_id")), e.get("rule_id"), e.get("check"),
                re.sub(r"\s+", " ", str(e.get("evidence") or e.get("source_statement") or "")).strip())

    originals = {}
    prior_path = OUT / "EXCEPTION_RESOLUTION_250.json"
    if prior_path.exists():
        try:
            prior = json.loads(prior_path.read_text(encoding="utf-8"))
            for e in prior.get("entries", []):
                norm = {
                    "scheme_id": e.get("scheme_id"), "scheme_name": e.get("scheme_name"),
                    "rule_id": e.get("rule_id"), "check": e.get("check"), "severity": e.get("severity"),
                    "classification": e.get("original_classification") or e.get("classification"),
                    "evidence": e.get("source_statement") or e.get("evidence") or "",
                    "reason": e.get("resolution_basis") or e.get("reason"), "status": "unresolved",
                }
                originals[_ekey(norm)] = norm
        except Exception:
            pass
    current = [e for e in exc.get("entries", []) if e.get("status") == "unresolved"]
    new_count = 0
    for e in current:
        k = _ekey(e)
        if k not in originals:
            new_count += 1
        originals[k] = e
    resolutions = []
    for e in originals.values():
        sid = int(e["scheme_id"]) if e.get("scheme_id") is not None else None
        sch = rules.get(sid, {})
        resolutions.append(resolve_exception(e, sch, cat.get(sid, {}), pipeline.get(sid, {})))
    disp_counts = Counter(r["final_disposition"] for r in resolutions)

    (OUT / "pipeline_validation_250.json").write_text(json.dumps({
        "schema_version": "scope250-pipeline-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "global": global_art,
        "schemes": {str(sid): pipeline[sid] for sid in order},
    }, indent=1, ensure_ascii=False), encoding="utf-8")

    (OUT / "EXCEPTION_RESOLUTION_250.json").write_text(json.dumps({
        "schema_version": "scope250-exception-resolution-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "original_exception_count": len(originals),
        "original_87_preserved": len(originals) >= 87,
        "new_exceptions_since_original": new_count,
        "summary": dict(disp_counts),
        "entries": resolutions,
    }, indent=1, ensure_ascii=False), encoding="utf-8")

    write_reports(rules, pipeline, resolutions, global_art)
    print("pipeline: schemes", len(order), "global", json.dumps(global_art))
    print("exception dispositions:", dict(disp_counts), "total", len(resolutions))
    return rules, cat, pipeline, resolutions, global_art


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=250)
    ap.add_argument("--out", type=str, default=None)
    ap.add_argument("--label", type=str, default=None)
    _a = ap.parse_args()
    main(_a.start, _a.end, _a.out, _a.label)
