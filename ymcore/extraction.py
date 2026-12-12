"""
Multi-pass requirement extraction from the COMPLETE scheme text (ym-req-v3).

    1. segment   the full text (no truncation) into numbered units S1..Sn; units that may hold
                 a condition are "candidates"; long schemes are split into chunks of whole units
    2. extract   (LLM) every condition -> requirement (attribute + operator + value), each citing
                 its source unit(s) with a verbatim quote; every candidate unit gets a status.
                 There is no limit on the number of requirements.
       hard validation inside the retry loop: schema, catalogue attributes, operator/value types,
                 negation (must_not only with positive operators), unit ids, unit accounting
    3. guards    deterministic checks (numeric direction & strictness, geography, document
                 qualifiers, subjective wording, look-alike attribute reuse, evidence location)
                 -> one correction round with the precise problems
    4. verify    (LLM, independent prompt) reads every requirement back in plain language
                 ("PASSES when land <= 4.94 acres") against the source units, lists wrong
                 requirements, missing conditions and logic problems -> up to two repair rounds
    5. settle    anything still disputed is asked VERBATIM as a condition question (a faithful,
                 safe representation); missing conditions found by the verifier are added the
                 same way; a broken logic tree or unaccounted text keeps the set INCOMPLETE.

Rules that cannot be broken by any model output:
  * no silent truncation, no requirement cap;
  * an incomplete or failed extraction is never stored or treated as complete;
  * a mandatory condition is never "not applicable" because the applicant cannot answer it;
  * every requirement carries traceable evidence (verbatim quote + unit ids + section);
  * every candidate unit carries an explicit processing status.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import attributes as A
from . import guards as G
from . import llm
from . import segment as SEG
from .attributes import REGISTRY, STATIC, InvalidValue, normalize, slugify
from .logic import OPERATORS, prune_tree, tree_requirement_ids
from .models import M

log = logging.getLogger("ymcore.extraction")

EXTRACTION_VERSION = "ym-req-v3"
CHUNK_CHARS = int(os.getenv("YM_EXTRACTION_CHUNK_CHARS", "20000"))
VERIFY_ROUNDS = int(os.getenv("YM_VERIFY_ROUNDS", "2"))
CONDITION_ATTR = "__condition__"          # asked verbatim ("Do you meet this requirement?")
_llm_sem = threading.BoundedSemaphore(int(os.getenv("YM_LLM_CONCURRENCY", "4")))

CATEGORIES = ["age", "income", "social_category", "gender", "marital_status", "citizenship", "domicile",
              "residence", "education", "occupation", "employment", "disability", "health", "family",
              "land_property", "financial", "documents", "certification", "training_experience", "religion",
              "other"]


# --------------------------------------------------------------------------- #
# Output schema
# --------------------------------------------------------------------------- #
class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


class NewAttribute(_Base):
    label: str = Field(min_length=3, max_length=200)
    data_type: Literal["bool", "int", "float", "enum", "multi_enum", "date", "text"] = "bool"
    question: str = Field(min_length=8, max_length=300)
    options: List[dict] = []
    unit: Optional[str] = None

    @field_validator("data_type", mode="before")
    @classmethod
    def _dt(cls, v):
        s = str(v or "bool").strip().lower()
        return {"boolean": "bool", "integer": "int", "number": "float", "numeric": "float", "string": "text",
                "multi": "multi_enum", "multiselect": "multi_enum", "list": "multi_enum"}.get(s, s)


_OP_SYNONYMS = {"==": "eq", "=": "eq", "equals": "eq", "equal": "eq", "is": "eq", "!=": "neq", "not_equals": "neq",
                "not_equal": "neq", ">=": "gte", "<=": "lte", ">": "gt", "<": "lt", "greater_than": "gt",
                "less_than": "lt", "greater_than_or_equal": "gte", "less_than_or_equal": "lte", "at_least": "gte",
                "at_most": "lte", "one_of": "in", "any_of": "in", "not_one_of": "not_in", "none_of": "not_in",
                "true": "is_true", "is true": "is_true", "false": "is_false", "is false": "is_false",
                "contains": "contains_any", "range": "between"}


def _norm_op(v):
    if not isinstance(v, str):
        return v
    k = v.strip().lower()
    return _OP_SYNONYMS.get(k, k.replace(" ", "_"))


class Cond(_Base):
    attribute: str
    operator: str = "eq"
    value: Any = None

    @field_validator("operator", mode="before")
    @classmethod
    def _op(cls, v):
        return _norm_op(v)


def _as_id_list(v) -> list:
    if v is None:
        return []
    if isinstance(v, (str, int)):
        return [x for x in re.split(r"[\s,;]+", str(v)) if x]
    return [str(x).strip() for x in v if str(x).strip()]


class Requirement(_Base):
    id: str = Field(min_length=1, max_length=24)
    units: List[str] = []
    evidence: str = Field(min_length=3)
    condition_text: str = ""
    description: str = Field(min_length=3)
    nature: Literal["objective", "subjective", "procedural"] = "objective"
    category: str = "other"
    kind: Literal["inclusion", "exclusion"] = "inclusion"   # display label only
    rule: Literal["must", "must_not"] = "must"
    subject: Literal["applicant", "child", "spouse", "parent", "household", "other"] = "applicant"
    mandatory: bool = True
    attribute: str = Field(default=CONDITION_ATTR, min_length=2, max_length=120)
    new_attribute: Optional[NewAttribute] = None
    operator: str = "is_true"
    value: Any = None
    applies_when: Optional[Cond] = None
    structured_condition_ids: List[str] = []
    acquirable: bool = False

    @field_validator("units", "structured_condition_ids", mode="before")
    @classmethod
    def _ids(cls, v):
        return [x.upper() if re.match(r"^[sScC]\d+$", x) else x for x in _as_id_list(v)]

    @field_validator("description", mode="before")
    @classmethod
    def _desc(cls, v):
        return str(v or "").strip()[:300]

    @field_validator("evidence", "condition_text", mode="before")
    @classmethod
    def _ev(cls, v):
        return str(v or "").strip()[:600]

    @field_validator("operator", mode="before")
    @classmethod
    def _op(cls, v):
        return _norm_op(v) or "is_true"

    @field_validator("attribute", mode="before")
    @classmethod
    def _attr(cls, v):
        s = str(v or "").strip()
        return s or CONDITION_ATTR

    @field_validator("nature", mode="before")
    @classmethod
    def _nature(cls, v):
        s = str(v or "objective").strip().lower()
        if s.startswith(("subj", "discre", "judg", "qualit")):
            return "subjective"
        if s.startswith(("proced", "process", "approv", "select", "official", "admin")):
            return "procedural"
        return "objective"

    @field_validator("kind", mode="before")
    @classmethod
    def _kind(cls, v):
        return "exclusion" if isinstance(v, str) and "excl" in v.lower() else "inclusion"

    @field_validator("rule", mode="before")
    @classmethod
    def _rule(cls, v):
        s = str(v or "must").strip().lower().replace(" ", "_").replace("-", "_")
        return "must_not" if s in ("must_not", "mustnot", "not", "must_not_be", "should_not") else "must"

    @field_validator("subject", mode="before")
    @classmethod
    def _subject(cls, v):
        s = str(v or "applicant").strip().lower()
        if s in ("applicant", "self", "beneficiary", "individual", "person", "candidate", "student"):
            return "applicant"
        if s in ("family", "household", "parents_household"):
            return "household"
        if any(w in s for w in ("child", "daughter", "son", "girl", "ward")):
            return "child"
        if any(w in s for w in ("spouse", "husband", "wife")):
            return "spouse"
        if any(w in s for w in ("parent", "father", "mother", "guardian")):
            return "parent"
        return "other"

    @field_validator("new_attribute", mode="before")
    @classmethod
    def _new(cls, v):
        if v in (None, "", {}, "null"):
            return None
        if isinstance(v, str):
            label = v.strip()
            q = label if label.endswith("?") else f"Is this true for you: {label.rstrip('.')}?"
            return {"label": label[:200], "data_type": "bool", "question": q[:300]}
        return v

    @field_validator("applies_when", mode="before")
    @classmethod
    def _aw(cls, v):
        if v in (None, "", {}, [], "null", "none"):
            return None
        if isinstance(v, list):
            v = v[0] if v else None
        if isinstance(v, dict) and "attribute" not in v:
            for k in ("attr", "field", "name"):
                if k in v:
                    v = {**v, "attribute": v[k]}
                    break
        if isinstance(v, dict) and not v.get("attribute"):
            return None
        return v


class Node(_Base):
    op: Literal["all", "any"]
    items: List[Union[str, "Node"]]

    @model_validator(mode="before")
    @classmethod
    def _shape(cls, data):
        if isinstance(data, list):
            data = {"op": "all", "items": data}
        if isinstance(data, dict):
            op = str(data.get("op") or data.get("operator") or "all").lower()
            op = {"and": "all", "or": "any", "every": "all", "either": "any", "one_of": "any"}.get(op, op)
            items = []
            for it in data.get("items") or data.get("children") or []:
                if isinstance(it, dict) and not ("items" in it or "children" in it):
                    rid = it.get("req") or it.get("id") or it.get("requirement")
                    if rid:
                        it = str(rid)
                items.append(it)
            return {"op": op, "items": items}
        return data


Node.model_rebuild()


class Review(_Base):
    condition_id: str
    verdict: Literal["supported", "partially_supported", "incorrect", "not_applicable"]
    evidence: str = ""
    note: str = ""

    @field_validator("condition_id", mode="before")
    @classmethod
    def _cid(cls, v):
        return str(v).strip()


class Document(_Base):
    name: str = Field(min_length=2, max_length=200)
    mandatory: bool = True
    evidence: str = ""


class Extraction(_Base):
    beneficiary_type: Literal["individual", "family", "organisation", "mixed"] = "individual"
    requirements: List[Requirement]
    logic: Node
    unit_status: Dict[str, str] = {}
    structured_review: List[Review] = []
    documents: List[Document] = []
    administrative_notes: List[str] = []
    open_to_all: bool = False
    summary: str = Field(default="", max_length=2000)

    @field_validator("unit_status", mode="before")
    @classmethod
    def _us(cls, v):
        out = {}
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict) and (it.get("id") or it.get("unit")):
                    out[str(it.get("id") or it.get("unit"))] = it.get("status", "")
            v = out
        res = {}
        for k, s in (v or {}).items():
            st = str(s or "").strip().lower().replace(" ", "_").replace("-", "_")
            st = {"condition": "requirement", "requirements": "requirement", "eligibility": "requirement",
                  "exclusion": "requirement", "benefits": "benefit", "procedure": "process", "documents": "document",
                  "info": "background", "information": "background", "context": "background",
                  "none": "not_a_condition", "other": "not_a_condition", "irrelevant": "not_a_condition",
                  "not_condition": "not_a_condition"}.get(st, st)
            res[str(k).strip().upper()] = st
        return res

    @field_validator("summary", mode="before")
    @classmethod
    def _summary(cls, v):
        return str(v or "").strip()[:600]

    @field_validator("administrative_notes", mode="before")
    @classmethod
    def _notes(cls, v):
        return [str(x)[:300] for x in (v or [])][:12]

    @field_validator("documents", mode="before")
    @classmethod
    def _docs(cls, v):
        return list(v or [])[:40]


# Independent verification
class Finding(_Base):
    id: str
    verdict: Literal["ok", "wrong"] = "ok"
    problem: str = ""

    @field_validator("verdict", mode="before")
    @classmethod
    def _v(cls, v):
        s = str(v or "ok").strip().lower()
        return "ok" if s in ("ok", "correct", "fine", "faithful", "yes", "true", "valid") else "wrong"


class Missing(_Base):
    quote: str = Field(min_length=3)
    relation: Literal["and", "or"] = "and"
    with_id: Optional[str] = None

    @field_validator("relation", mode="before")
    @classmethod
    def _rel(cls, v):
        return "or" if str(v or "and").strip().lower() in ("or", "any", "alternative", "either") else "and"


class Verification(_Base):
    findings: List[Finding] = []
    missing: List[Missing] = []
    logic_ok: bool = True
    logic_problem: str = ""

    @model_validator(mode="before")
    @classmethod
    def _drop_empty(cls, data):
        # an empty or one-word "missing" quote carries no information: ignore it instead of failing
        if isinstance(data, dict):
            miss = data.get("missing") or []
            data = {**data, "missing": [m for m in miss if isinstance(m, dict) and len(str(m.get("quote") or "").strip()) >= 3]}
            data["findings"] = [f for f in (data.get("findings") or []) if isinstance(f, dict) and f.get("id")]
        return data


# --------------------------------------------------------------------------- #
# Text helpers
# --------------------------------------------------------------------------- #
def _clean(s: Any) -> str:
    return SEG.clean(s)


def scheme_sections(scheme) -> dict:
    """Every section of the scheme, complete (no limits)."""
    return SEG.scheme_sections(scheme)


def truncated_fields(scheme) -> list:
    """Kept for API compatibility: nothing is ever truncated any more."""
    return []


def text_hash(scheme, conditions: list) -> str:
    h = hashlib.sha256(EXTRACTION_VERSION.encode())
    h.update(SEG.text_fingerprint(scheme_sections(scheme)).encode())
    for c in sorted(conditions, key=lambda c: str(c.id)):
        h.update(f"{c.id}|{c.field}|{c.operator}|{c.value}|{c.condition_type}\n".encode())
    return h.hexdigest()


def _norm_text(s: str) -> str:
    import html as _html
    s = _html.unescape(s or "").lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[^a-z0-9₹%]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


class Corpus:
    def __init__(self, texts):
        if isinstance(texts, dict):
            texts = list(texts.values())
        self.text = _norm_text(" \n ".join(v for v in texts if v))
        words = self.text.split()
        self.trigrams = {" ".join(words[i:i + 3]) for i in range(max(0, len(words) - 2))}
        self.words = set(words)

    def supports(self, quote: str) -> bool:
        q = _norm_text(quote or "")
        if not q:
            return False
        if q in self.text:
            return True
        w = q.split()
        if len(w) < 3:
            return False
        tris = [" ".join(w[i:i + 3]) for i in range(len(w) - 2)]
        hit = sum(1 for t in tris if t in self.trigrams)
        return hit / len(tris) >= 0.8


def locate_units(quote: str, units: list) -> list:
    """Ids of the units that contain a quote (a quote may span adjacent units)."""
    q = _norm_text(quote)
    if not q:
        return []
    hits = [u.id for u in units if q in _norm_text(u.text)]
    if hits:
        return hits[:1]
    for i, u in enumerate(units):
        if Corpus([u.text]).supports(quote):
            return [u.id]
        if i + 1 < len(units) and Corpus([u.text, units[i + 1].text]).supports(quote):
            return [u.id, units[i + 1].id]
    return []


# --------------------------------------------------------------------------- #
# Prompt
# --------------------------------------------------------------------------- #
SYSTEM = ("You are an expert analyst of Indian government welfare schemes. You convert scheme text into "
          "precise, machine-checkable eligibility requirements. You never invent requirements, never drop one, "
          "and never change a limit, a direction or a qualifier. You answer with a single JSON object only.")

_SCHEMA_HINT = """{
  "beneficiary_type": "individual | family | organisation | mixed",
  "unit_status": {"S2": "background", "S3": "requirement", "S4": "requirement", "S5": "benefit"},
  "requirements": [
    {"id": "R1", "units": ["S3"], "evidence": "<exact quote>", "condition_text": "<exact words of just this condition>",
     "description": "Applicant must be between 18 and 40 years old", "nature": "objective", "category": "age",
     "kind": "inclusion", "rule": "must", "subject": "applicant", "mandatory": true, "attribute": "age",
     "operator": "between", "value": [18, 40], "applies_when": null, "structured_condition_ids": ["C1"],
     "acquirable": false, "new_attribute": null},
    {"id": "R2", "units": ["S4"], "evidence": "<exact quote>", "condition_text": "must not own agricultural land exceeding 2 hectares",
     "description": "Agricultural land must be at most 2 hectares (4.94 acres)", "nature": "objective",
     "category": "land_property", "kind": "exclusion", "rule": "must", "subject": "applicant", "mandatory": true,
     "attribute": "land_size_acres", "operator": "lte", "value": 4.94},
    {"id": "R3", "units": ["S4"], "evidence": "<exact quote>", "condition_text": "Government employees are not eligible",
     "description": "Applicant must not be a government employee", "nature": "objective", "category": "occupation",
     "kind": "exclusion", "rule": "must_not", "subject": "applicant", "mandatory": true,
     "attribute": "is_government_employee", "operator": "is_true", "value": null},
    {"id": "R4", "units": ["S6"], "evidence": "<exact quote>", "condition_text": "hold a valid marine fishing licence",
     "description": "Must hold a valid marine fishing licence", "nature": "objective", "category": "certification",
     "kind": "inclusion", "rule": "must", "subject": "applicant", "mandatory": true,
     "attribute": "x_has_valid_marine_fishing_licence", "operator": "is_true", "value": null,
     "new_attribute": {"label": "Holds a valid marine fishing licence", "data_type": "bool",
                       "question": "Do you hold a valid marine fishing licence?"}},
    {"id": "R5", "units": ["S7"], "evidence": "<exact quote>", "condition_text": "genuine commitment to rural development",
     "description": "Must show genuine commitment to rural development", "nature": "subjective",
     "category": "other", "kind": "inclusion", "rule": "must", "subject": "applicant", "mandatory": true,
     "attribute": "__condition__", "operator": "is_true", "value": null}
  ],
  "logic": {"op": "all", "items": ["R1", "R2", "R3", {"op": "any", "items": ["R4", "R5"]}]},
  "structured_review": [{"condition_id": "C1", "verdict": "supported | partially_supported | incorrect | not_applicable",
                         "evidence": "<exact quote>", "note": "short reason"}],
  "documents": [{"name": "Income certificate", "mandatory": true}],
  "administrative_notes": ["selection is by a district committee"],
  "open_to_all": false,
  "summary": "one short sentence: who the scheme is for"
}"""

_RULES = """RULES
1. Use ONLY the scheme text. List EVERY eligibility condition and exclusion — there is NO limit on the number of requirements. Never drop a condition to save space; keep wording short instead.
2. Traceability: "units" = the id(s) of the unit(s) the condition comes from; "evidence" = an exact quote (3-40 words) copied verbatim from those units; "condition_text" = the exact words of just this one condition, copied verbatim.
3. "unit_status": give EVERY unit marked * one status: "requirement" (it states at least one condition — then some requirement must cite it), "benefit", "process" (application steps/timelines), "document" (a plain list of papers to submit), "background", "not_a_condition".
4. "nature": "objective" = a fact the applicant can state (age, income, caste, residence, land, a membership, a certificate, an experience, a past benefit). "subjective" = a judgement (genuine, commitment, sufficient, satisfactory, significant, viable, deserving, indigent, demonstrate, "as may be prescribed", discretion of an authority) -> attribute "__condition__" (it is asked verbatim; NEVER create an attribute for it). "procedural" = a selection/approval step done by an authority (selected/approved/recommended/verified by ...) -> attribute "__condition__" unless it is a plain fact the applicant already has.
5. "attribute": use an id from the ATTRIBUTE CATALOGUE whenever one captures the FULL meaning. Otherwise create a new attribute: id starting with "x_" plus "new_attribute" (label, data_type, a simple question). The label and question must name the exact fact with every qualifier: the activity and object ("sea fishing" is not "agriculture"; an "LPG connection" is not an "electricity connection"), numbers, durations, recency ("issued within the last 6 months"), account type ("current account"). Reuse an EXISTING CUSTOM ATTRIBUTE only if its question asks about exactly the same fact; when in doubt, create a new one. Prefer data_type "bool" (put the threshold in the question) or a number with a unit.
6. "operator": eq, in, gt, gte, lt, lte, between ([min, max], inclusive), is_true, contains_any, contains_all (also neq, not_in, is_false, not_contains). Enum values must be option values from the catalogue.
7. NEGATION: "rule" is "must" or "must_not". "must_not" may ONLY be used with is_true, eq, in, contains_any (e.g. "not a government employee" -> is_government_employee, is_true, must_not). Numeric limits ALWAYS use rule "must" with the ALLOWED range: "must not own land exceeding 2 hectares" -> land_size_acres lte 4.94; "below Rs 2,50,000" -> lt 250000; "up to"/"not exceeding"/"not more than" -> lte; "at least"/"not less than"/"minimum" -> gte; "above"/"more than" -> gt. "kind" is only a display label ("exclusion" for exclusion clauses).
8. "subject": who the condition is about: "applicant", "child", "spouse", "parent", "household" or "other". For a condition about another person never use the applicant's own attributes (age, gender, date_of_birth, marital_status, education_level, occupation, is_disabled ...); create an x_ attribute describing the applicant's situation (e.g. "x_has_daughter_below_10_years"). Family income / ration card use subject "household" with the catalogue attributes.
9. ALTERNATIVES: every alternative joined by "or"/"either" becomes its own requirement inside {"op": "any"} (or one "in" list when all alternatives are values of one attribute). Never drop an alternative.
10. CONDITIONS AND EXCEPTIONS: a rule that applies only to some applicants gets "applies_when" (catalogue attribute only), e.g. income limit for General category -> applies_when {"attribute": "social_category", "operator": "eq", "value": "general"}. A relaxation ("for SC/ST the upper age limit is 50") makes TWO requirements: the general rule with applies_when social_category not_in [sc, st] and the relaxed rule with applies_when social_category in [sc, st]. "If married, the spouse must ..." -> applies_when marital_status eq married. "This condition shall not apply where X" / "except where X" / "unless X": X is an ALTERNATIVE to that condition -> {"op": "any", "items": [<the condition>, <X with rule "must">]} (or applies_when with X on the condition). NEVER write X as a separate "must_not" requirement. applies_when may use a custom x_ attribute defined by another requirement in your answer.
10b. Selection or quota rules about other people ("only one applicant per family", "not more than two children of the same parents") become a fact about the applicant's family with rule "must_not", e.g. "x_another_family_member_already_selected_under_scheme" or "x_two_siblings_already_receive_this_scholarship"; never a question the applicant cannot answer.
11. GEOGRAPHY: when a condition names a state (or several), add attribute "state" with eq/in, e.g. "resident of Karnataka" -> state eq karnataka; only "permanent resident"/"domicile"/"native" ALSO needs is_domicile_of_state is_true (never add domicile when the text just says "resident"). A scheme of one state government ("introduced by the Government of Kerala", "implemented in the North Eastern States of ...") is for residents of that state/those states: add state eq/in even when the state appears only in the description. A residence condition about ANOTHER person (the father's domicile at enrolment) is a custom fact about that person, never the applicant's state. Districts/blocks: use district/block_taluk or an x_ attribute.
12. DOCUMENTS: a bank account linked/seeded with Aadhaar -> "aadhaar_bank_linked" is_true. A document with a qualifier (issued within N months, valid for N days, current account) needs an x_ attribute that includes the qualifier. A plain list of papers to submit goes to "documents" (status "document"); a paper is a requirement only when the text makes holding it a condition.
12b. WHO THE SCHEME IS FOR: when the eligibility section does not address an aspect at all (e.g. it never names the occupation), the beneficiary group stated in the description or target audience ("to enhance incomes of marine fishers in the coastal districts of Odisha") is a condition - represent it. Never add a stricter or different variant of something the eligibility section already states (e.g. "school-going children" when the eligibility says "a dependent child below 18").
13. "mandatory": false only for preference, priority or weightage ("priority will be given to ..."). A step that can only be completed if the applicant has something ("only if you have a family ID can you register") IS a condition. "No member of the household, including the applicant, ..." covers the applicant AND the family (two requirements, or one attribute that clearly includes the applicant). "acquirable": true when the applicant could easily obtain it (e.g. open a bank account).
14. Income: annual_family_income unless the text clearly means the applicant's own income (annual_income). Convert to rupees per year (1 lakh = 100000; monthly x 12). Land: acres (1 hectare = 2.47105 acres). Ages in completed years. Education: education_level is the highest level already COMPLETED (ordinal values, e.g. gte "higher_secondary"); "currently studying/enrolled in <a course or level>" needs an x_ attribute that names it (e.g. "Currently enrolled in a postgraduate course"), never just education_status or is_student.
14b. Name custom attributes as POSITIVE facts ("Convicted of financial fraud", not "Not convicted ...") and express negation with rule "must_not".
15. "logic": combine ALL mandatory requirement ids with {"op": "all"|"any", "items": [...]}.
16. Review EVERY structured condition by id: "supported", "partially_supported", "incorrect" (the text contradicts it) or "not_applicable"; quote the text as evidence; reference supported ones via "structured_condition_ids".
17. Organisation schemes: set beneficiary_type "organisation" and still list the conditions. "open_to_all": true ONLY if the text explicitly says anyone can benefit without conditions.
18. Keep text short: description <= 15 words, evidence <= 30 words, summary one sentence (written last)."""


def _relevant_dynamic(text: str, limit: int = 30) -> list:
    words = set(_norm_text(text).split())
    scored = []
    for a in REGISTRY.dynamic():
        if a.id.startswith(A.COND_PREFIX):
            continue
        aw = set(_norm_text(a.label + " " + (a.question or "")).split()) - {
            "the", "a", "of", "you", "do", "are", "your", "in", "or", "and", "to", "have", "has", "is", "any"}
        if not aw:
            continue
        s = len(aw & words) / len(aw)
        if s >= 0.5:
            scored.append((s, a))
    scored.sort(key=lambda x: -x[0])
    return [a for _, a in scored[:limit]]


def build_prompt(scheme, conditions: list, units: list, part: tuple = (1, 1)) -> str:
    static = [a for a in STATIC.values() if a.id not in A.DERIVED_ONLY or a.id in ("is_widow", "is_senior_citizen")]
    body = SEG.render_units(units)
    dyn = _relevant_dynamic(body)
    cond_lines = []
    for i, c in enumerate(conditions):
        cond_lines.append(f"C{i + 1} | {c.field} | {c.operator} | {str(c.value)[:160]} | {(c.condition_type or 'hard')} | "
                          f"\"{(c.source_fragment or '')[:160]}\"")
    k, n = part
    head = ("TASK\nRead every numbered unit of the scheme below (units marked * may contain conditions). "
            "Give every * unit a status and turn EVERY eligibility condition into a requirement.")
    if n > 1:
        head += (f"\nThis is PART {k} OF {n} of a long scheme (scheme: {_clean(scheme.name)}). The other parts are "
                 f"analysed separately: list the conditions stated in THIS part only.")
    parts = [
        head, _RULES,
        "OUTPUT FORMAT (JSON)\n" + _SCHEMA_HINT,
        "ATTRIBUTE CATALOGUE (id (type: options) — meaning)\n" + A.catalog_for_prompt(static),
        "EXISTING CUSTOM ATTRIBUTES (reuse only for exactly the same fact)\n" +
        (A.catalog_for_prompt(dyn) if dyn else "(none)"),
        "STRUCTURED CONDITIONS (id | field | operator | value | type | source quote) — produced earlier by an "
        "automatic extractor and may contain errors\n" + ("\n".join(cond_lines) if cond_lines else "(none)"),
        "SCHEME UNITS\n" + body,
    ]
    return "\n\n".join(parts)


# --------------------------------------------------------------------------- #
# Hard (schema-level) validation — inside the LLM retry loop
# --------------------------------------------------------------------------- #
_OPS_BY_TYPE = {
    A.BOOL: {"is_true", "is_false", "eq", "neq"},
    A.INT: {"eq", "neq", "gt", "gte", "lt", "lte", "between", "in", "not_in"},
    A.FLOAT: {"eq", "neq", "gt", "gte", "lt", "lte", "between"},
    A.ENUM: {"eq", "neq", "in", "not_in"},
    A.MULTI: {"contains_any", "contains_all", "not_contains"},
    A.TEXT: {"eq", "neq", "in", "not_in"},
    A.DATE: {"eq", "gt", "gte", "lt", "lte"},
}
_X_ID = re.compile(r"^x_[a-z0-9_]{3,90}$")
APPLICANT_PERSONAL = {"age", "date_of_birth", "gender", "marital_status", "education_level", "education_status",
                      "occupation", "employment_status", "is_disabled", "disability_percentage", "disability_type",
                      "is_student", "is_widow", "is_single_woman", "is_senior_citizen", "is_minor", "is_pregnant",
                      "is_lactating_mother", "current_course", "exam_percentage", "year_of_study", "is_orphan",
                      "is_transgender", "institution_type", "is_farmer", "is_government_employee",
                      "is_construction_worker", "is_unemployed", "is_self_employed"}
FAMILIES = [
    {"occupation", "employment_status", "is_farmer", "is_government_employee", "is_unemployed", "is_self_employed",
     "is_construction_worker", "is_bocw_registered", "is_fisherman", "is_artisan", "is_weaver", "is_street_vendor",
     "is_daily_wage_worker", "is_agricultural_labourer", "is_industrial_worker", "is_artist", "is_pensioner",
     "is_student", "is_tenant_farmer", "is_migrant_worker"},
    {"social_category", "is_ews", "is_tribal", "is_minority", "religion"},
    {"residence_area", "is_rural", "is_urban"},
    {"state", "is_domicile_of_state", "has_domicile_certificate", "years_in_state"},
    {"annual_family_income", "annual_income", "income_slab", "is_bpl", "ration_card_type", "has_ration_card"},
    {"age", "date_of_birth", "is_senior_citizen", "is_minor"},
    {"marital_status", "is_widow", "is_single_woman"},
    {"education_level", "education_status", "current_course", "is_student", "is_school_dropout", "exam_percentage"},
    {"is_disabled", "disability_percentage", "disability_type", "has_disability_certificate"},
    {"gender", "is_transgender", "is_woman_entrepreneur", "is_pregnant", "is_lactating_mother"},
    {"owns_agricultural_land", "land_size_acres", "is_landless", "has_land_records"},
    {"num_children", "num_daughters", "num_sons", "has_girl_child"},
    {"has_bank_account", "aadhaar_bank_linked"},
]


def family_of(attr_id: str) -> set:
    out = {attr_id}
    for fam in FAMILIES:
        if attr_id in fam:
            out |= fam
    return out


def _attr_for(req_attr: str, new: Optional[NewAttribute]) -> Optional[A.Attr]:
    a = REGISTRY.get(req_attr)
    if a is not None:
        return a
    if new is not None and _X_ID.match(req_attr or ""):
        return A.Attr(id=req_attr, label=new.label, type=new.data_type, question=new.question,
                      options=tuple(A.Option(str(o.get("value")), str(o.get("label") or o.get("value")))
                                    for o in new.options if isinstance(o, dict) and o.get("value") is not None),
                      unit=new.unit, dynamic=True)
    return None


def _check_condition(attr: A.Attr, op: str, value: Any, where: str, problems: list):
    if op not in OPERATORS:
        problems.append(f"{where}: unknown operator '{op}'")
        return
    allowed = set(_OPS_BY_TYPE.get(attr.type, set()))
    if attr.ordinal:
        allowed |= {"gt", "gte", "lt", "lte", "between"}
    if op not in allowed:
        problems.append(f"{where}: operator '{op}' cannot be used with {attr.type} attribute '{attr.id}' "
                        f"(allowed: {', '.join(sorted(allowed))})")
        return
    if op in ("is_true", "is_false"):
        return
    if value is None:
        problems.append(f"{where}: operator '{op}' needs a value")
        return
    vals = value if isinstance(value, list) else [value]
    if op == "between":
        if not isinstance(value, list) or len(value) != 2:
            problems.append(f"{where}: 'between' needs [min, max]")
            return
        vals = [v for v in value if v is not None]
    for v in vals:
        try:
            if attr.type == A.MULTI:
                normalize(attr, [v])
            elif attr.type in (A.ENUM,) and attr.options:
                normalize(attr, v)
            elif attr.type in (A.INT, A.FLOAT):
                float(v)
            elif attr.type == A.BOOL:
                normalize(attr, v)
        except (InvalidValue, TypeError, ValueError):
            opts = ", ".join(attr.option_values()[:40])
            problems.append(f"{where}: value {v!r} is not valid for '{attr.id}'" + (f" (options: {opts})" if opts else ""))


def is_condition_req(r) -> bool:
    attr = r.attribute if hasattr(r, "attribute") else r.get("attribute")
    nature = r.nature if hasattr(r, "nature") else r.get("nature", "objective")
    return attr == CONDITION_ATTR or nature == "subjective" or (nature == "procedural" and not str(attr).startswith("x_")
                                                               and REGISTRY.get(attr) is None)


def make_validator(unit_ids: set, candidate_ids: set):
    def validate(ex: Extraction):
        problems = []
        ids = [r.id for r in ex.requirements]
        if len(ids) != len(set(ids)):
            problems.append("requirement ids must be unique")
        known = set(ids)
        for rid in tree_requirement_ids(ex.logic.model_dump()):
            if rid not in known:
                problems.append(f"logic references unknown requirement id '{rid}'")
        defined = {r.attribute: r.new_attribute for r in ex.requirements if r.new_attribute is not None}
        for r in ex.requirements:
            bad_units = [u for u in r.units if u not in unit_ids]
            if bad_units:
                problems.append(f"{r.id}: unknown unit id(s) {bad_units} — cite ids from the SCHEME UNITS")
            if r.category not in CATEGORIES:
                r.category = "other"
            if is_condition_req(r):
                continue
            attr = _attr_for(r.attribute, r.new_attribute or defined.get(r.attribute))
            if attr is None:
                problems.append(f"{r.id}: unknown attribute '{r.attribute}' — use a catalogue id, an id starting "
                                f"with x_ together with new_attribute, or \"__condition__\" for subjective/procedural")
                continue
            _check_condition(attr, r.operator, r.value, r.id, problems)
            if r.new_attribute and r.new_attribute.data_type in ("enum", "multi_enum") and len(r.new_attribute.options) < 2:
                problems.append(f"{r.id}: new_attribute of type {r.new_attribute.data_type} must list its options "
                                f"([{{\"value\": ..., \"label\": ...}}, ...]) — or use data_type bool")
            neg = G.negation_problem({"rule": r.rule, "operator": r.operator})
            if neg:
                problems.append(f"{r.id}: {neg}")
            if r.subject not in ("applicant", "household") and REGISTRY.resolve(r.attribute) in APPLICANT_PERSONAL:
                problems.append(f"{r.id}: the condition is about the {r.subject}, but '{r.attribute}' describes the "
                                f"applicant. Use or create an x_ attribute describing the applicant's situation "
                                f"(e.g. x_has_daughter_below_10_years).")
            if r.applies_when:
                aw = _attr_for(r.applies_when.attribute, defined.get(r.applies_when.attribute))
                if aw is None:
                    problems.append(f"{r.id}.applies_when: attribute must be a catalogue id or an x_ attribute "
                                    f"defined (with new_attribute) by another requirement of this answer")
                else:
                    _check_condition(aw, r.applies_when.operator, r.applies_when.value, f"{r.id}.applies_when", problems)
        missing_status = sorted((candidate_ids - set(ex.unit_status)), key=lambda x: int(x[1:]))
        if missing_status:
            problems.append("unit_status is missing for units: " + ", ".join(missing_status[:60]) +
                            " — give every unit marked * a status")
        bad_status = [k for k, v in ex.unit_status.items() if k in unit_ids and v not in SEG.STATUSES]
        if bad_status:
            problems.append(f"invalid unit_status values for {bad_status[:10]} (allowed: {', '.join(SEG.STATUSES)})")
        if problems:
            raise ValueError("\n".join(problems[:25]))
    return validate


# --------------------------------------------------------------------------- #
# Dynamic attributes
# --------------------------------------------------------------------------- #
def _same_fact(a_label: str, b_label: str) -> bool:
    """Exact-same-fact test for merging definitions: identical salient words and numbers."""
    return G.salient(a_label) == G.salient(b_label) and G.numbers_mentioned(a_label) == G.numbers_mentioned(b_label)


def _same_attribute_definition(attr: A.Attr, new: NewAttribute) -> bool:
    """Automatic reuse requires matching question polarity, units and options.

    Shared labels such as 'Institution type' alone do not establish that two
    fields collect the same fact. Broader semantic merging has its own review.
    """
    options = {(A._key(o.get('value')), A._key(o.get('label') or o.get('value')))
               for o in new.options if o.get('value') is not None}
    existing_options = {(A._key(o.value), A._key(o.label)) for o in attr.options}
    return (attr.type == new.data_type and attr.unit == new.unit and
            _same_fact(attr.label, new.label) and A._key(attr.question) == A._key(new.question) and
            options == existing_options)


def register_dynamic_attribute(proposed_id: str, new: NewAttribute, scheme_id: Optional[int]) -> str:
    """Create (or reuse an identical) dynamic attribute definition; returns the id to use."""
    AD = M.AttributeDefinition
    aid = proposed_id if _X_ID.match(proposed_id or "") else "x_" + slugify(new.label, 80)
    existing = AD.query.get(aid)
    if existing is not None:
        if _same_attribute_definition(A.attr_from_definition(existing.as_row()), new):
            return existing.merged_into or existing.id
        # same id, different meaning: never overwrite — make the id unique
        base = aid[:80]
        n = 2
        while AD.query.get(f"{base}_{n}") is not None:
            n += 1
        aid = f"{base}_{n}"
    for a in REGISTRY.dynamic():
        if not a.id.startswith(A.COND_PREFIX) and _same_attribute_definition(a, new):
            # Reusing an offline mapping attribute must keep the proposed ID
            # usable too. Otherwise new extraction references/previous callers
            # lose their field when the registry is refreshed from the DB.
            # Persist the canonical definition before creating a durable alias.
            opts = [{"value": o.value, "label": o.label, "synonyms": list(o.synonyms)} for o in a.options]
            if AD.query.get(a.id) is None:
                M.db.session.add(AD(id=a.id, label=a.label, data_type=a.type, question=a.question,
                    category=a.category, options_json=json.dumps(opts), unit=a.unit,
                    min_value=a.min, max_value=a.max, ttl_days=a.ttl_days, help=a.help,
                    created_from_scheme_id=scheme_id))
            if aid != a.id:
                alias = AD(id=aid, label=new.label[:300], data_type=a.type,
                    question=new.question.strip(), category=a.category, options_json=json.dumps(opts),
                    unit=a.unit, merged_into=a.id, created_from_scheme_id=scheme_id)
                M.db.session.add(alias)
                M.db.session.flush()
                REGISTRY.set_alias(aid, a.id)
            return a.id
    opts = []
    for o in new.options:
        if isinstance(o, dict) and o.get("value") is not None:
            opts.append({"value": slugify(o["value"], 60) or str(o["value"]), "label": str(o.get("label") or o["value"])[:120]})
    d = AD(id=aid, label=new.label[:300], data_type=new.data_type, question=new.question.strip(),
           category="other", options_json=json.dumps(opts), unit=new.unit, ttl_days=730,
           created_from_scheme_id=scheme_id)
    M.db.session.add(d)
    M.db.session.flush()
    REGISTRY.add_dynamic(A.attr_from_definition(d.as_row()))
    return aid


def _normalise_value(attr: A.Attr, op: str, value: Any) -> Any:
    if op in ("is_true", "is_false") or value is None:
        return None
    if op == "between":
        return [None if v is None else float(v) for v in value]
    vals = value if isinstance(value, list) else [value]
    out = []
    for v in vals:
        if attr.type == A.ENUM and attr.options:
            out.append(normalize(attr, v))
        elif attr.type == A.MULTI:
            out.extend(normalize(attr, [v]))
        elif attr.type in (A.INT, A.FLOAT):
            out.append(float(v))
        elif attr.type == A.BOOL:
            out.append(normalize(attr, v))
        else:
            out.append(v)
    if op in ("in", "not_in", "contains_any", "contains_all", "not_contains"):
        return out
    return out[0] if len(out) == 1 else out


# --------------------------------------------------------------------------- #
# Soft (semantic) guards
# --------------------------------------------------------------------------- #
_EXCLUSION_FORM = re.compile(r"\b(excluded|not eligible|ineligible|disqualified|debarred|shall not be eligible|"
                             r"will not be eligible|cannot apply|can not apply|not be considered)\b", re.IGNORECASE)


def _section_of(unit_ids: list, units_by_id: dict) -> str:
    for u in unit_ids:
        if u in units_by_id:
            return units_by_id[u].section
    return ""


def _req_text(r) -> str:
    return (r.condition_text or r.evidence or "").strip()


def _parent_ops(node, parent="all", out=None) -> dict:
    """requirement id -> operator of the group that directly contains it."""
    out = {} if out is None else out
    if isinstance(node, str):
        out[node] = parent
        return out
    if isinstance(node, dict) and "req" in node:
        out[node["req"]] = parent
        return out
    for it in (node or {}).get("items") or []:
        _parent_ops(it, node.get("op", "all"), out)
    return out


def soft_problems(ex: Extraction, units: list, scheme_id: Optional[int]) -> dict:
    """{requirement id (or '*'): [problem, ...]} from the deterministic guards. Also re-locates
    evidence to the units that really contain it (traceability)."""
    units_by_id = {u.id: u for u in units}
    corpus = Corpus([u.text for u in units])
    defined = {r.attribute for r in ex.requirements if r.new_attribute is not None}
    out: dict = {}

    def add(rid, msg):
        out.setdefault(rid, []).append(msg)

    constrained_states = set()
    for r in ex.requirements:
        if REGISTRY.resolve(r.attribute) == "state" and r.operator in ("eq", "in") and r.rule == "must":
            vals = r.value if isinstance(r.value, list) else [r.value]
            for v in vals:
                try:
                    constrained_states.add(normalize(STATIC["state"], v))
                except Exception:
                    pass
    cited = set()
    for r in ex.requirements:
        ev_ok = corpus.supports(r.evidence)
        ct_ok = (not r.condition_text) or corpus.supports(r.condition_text)
        if not ev_ok:
            add(r.id, f"evidence \"{r.evidence[:120]}\" is not an exact quote from the scheme units — copy it word for word")
        if r.condition_text and not ct_ok:
            add(r.id, f"condition_text \"{r.condition_text[:120]}\" is not copied word for word from the scheme units")
        loc = locate_units(r.evidence if ev_ok else r.condition_text, units)
        if loc:
            r.units = loc
        cited |= set(r.units)
        if is_condition_req(r):
            continue
        text = _req_text(r)
        section = _section_of(r.units, units_by_id)
        aid = REGISTRY.resolve(r.attribute)
        attr = REGISTRY.get(aid) or _attr_for(r.attribute, r.new_attribute)
        p = G.numeric_direction_problem({"operator": r.operator, "value": r.value}, text,
                                        negative_context=(section == "exclusions"))
        if p:
            add(r.id, p)
        missing_states = None if (r.subject not in ("applicant", "household") or G.about_other_person(text)) else \
            G.geography_problem({"attribute": aid}, text, constrained_states)
        if missing_states:
            add(r.id, f"the condition names {', '.join(sorted(missing_states))} but no requirement restricts "
                      f"\"state\" to it — add attribute state eq/in {sorted(missing_states)}")
        q = G.qualifier_problem({"attribute": aid}, text, attr)
        if q:
            add(r.id, q)
        org = G.organisation_problem(aid, text)
        if org:
            add(r.id, org)
        lvl = G.education_level_problem({"attribute": aid}, text)
        if lvl:
            add(r.id, lvl)
        if r.new_attribute is not None:
            nl = G.negative_label_problem(r.new_attribute.label, r.new_attribute.question)
            if nl:
                add(r.id, nl)
        if r.mandatory and G.preference_only(text):
            add(r.id, "this is a preference/priority, not an eligibility condition: set mandatory false")
        if G.undertaking(text) and (str(r.attribute).startswith("x_") or r.new_attribute is not None):
            add(r.id, "this is a future undertaking or an application formality: set nature \"procedural\" and "
                      "attribute \"__condition__\" (it will be asked verbatim) instead of creating an attribute")
        subj = G.subjective_words(text)
        if subj and (str(r.attribute).startswith("x_") or r.new_attribute is not None):
            add(r.id, f"the condition is a judgement ({', '.join(subj)}): set nature \"subjective\" and attribute "
                      f"\"__condition__\" (it will be asked verbatim) instead of creating an attribute")
        if str(r.attribute).startswith("x_") and r.attribute not in defined and attr is not None and attr.dynamic:
            rp = G.reuse_problem(attr, text + " " + r.description)
            if rp:
                add(r.id, rp)
    parent = _parent_ops(ex.logic.model_dump())
    aw_used = {r.applies_when.attribute for r in ex.requirements if r.applies_when}
    for r in ex.requirements:
        if r.mandatory and r.id in parent and r.attribute in aw_used and parent.get(r.id) == "all" \
                and r.rule == "must" and r.operator == "is_true":
            add(r.id, f"'{r.attribute}' is used by another rule's applies_when (a rule that applies only to some "
                      f"applicants) AND is required here for everyone. If the text only uses it to select a rule "
                      f"(e.g. 'for FPOs in hilly areas the minimum is 100'), keep it out of the logic tree.")
        if r.mandatory and r.id not in parent and r.attribute not in aw_used:
            add(r.id, "this requirement is not in the logic tree — put it where it belongs (ALL / ANY group); "
                      "only a requirement that merely defines a fact used by applies_when may stay outside")
    for r in ex.requirements:
        text = _req_text(r)
        if G.exception_clause(text):
            pr = parent.get(r.id, "all")
            if r.rule == "must_not" or (pr == "all" and r.applies_when is None):
                add(r.id, "this sentence is an EXCEPTION to another condition (it removes that condition for some "
                          "applicants) — it is not a condition of its own. Represent it as an alternative: put the "
                          "exception fact (rule 'must') in an {\"op\": \"any\"} group together with the condition it "
                          "relaxes, or give that condition applies_when with the exception fact. Never 'must_not'.")
    for uid, st in ex.unit_status.items():
        u = units_by_id.get(uid)
        if u is not None and st in ("process", "background", "benefit", "not_a_condition") and \
                u.section not in ("benefits", "name") and G.strong_condition_wording(u.text) and uid not in cited:
            add("*", f"unit {uid} is marked \"{st}\" but reads like a condition (\"{u.text[:140]}\") — if it "
                     f"restricts who can benefit (e.g. 'only those with a family ID can register', 'a minimum of 90 "
                     f"days of work'), add it as a requirement; otherwise keep the status")
    for uid, st in ex.unit_status.items():
        if st == "requirement" and uid not in cited and uid in units_by_id:
            add("*", f"unit {uid} is marked \"requirement\" but no requirement cites it — add its condition(s) "
                     f"or correct its status")
    return out


# --------------------------------------------------------------------------- #
# Verification (independent reading-back)
# --------------------------------------------------------------------------- #
SYSTEM_VERIFY = ("You are a meticulous auditor. You compare machine-readable eligibility rules with the official "
                 "scheme text and report every place where an applicant would be classified differently from what "
                 "the text says. You answer with a single JSON object only.")

_OP_WORDS = {"eq": "is", "neq": "is not", "in": "is one of", "not_in": "is none of", "gt": ">", "gte": "≥",
             "lt": "<", "lte": "≤", "between": "is between (inclusive)", "contains_any": "includes any of",
             "contains_all": "includes all of", "not_contains": "includes none of"}


def _value_words(attr: Optional[A.Attr], value) -> str:
    if value is None:
        return ""
    vals = value if isinstance(value, list) else [value]
    out = []
    for v in vals:
        if attr is not None and attr.options:
            out.append(attr.option_label(v) if hasattr(attr, "option_label") else str(v))
        else:
            out.append(f"{v:g}" if isinstance(v, float) else str(v))
    unit = f" {attr.unit}" if attr is not None and attr.unit else ""
    return (" and ".join(out) if isinstance(value, list) and len(out) == 2 and len(vals) == 2 else ", ".join(out)) + unit


def render_requirement(rid: str, rq: dict, attr_objs: Optional[dict] = None) -> str:
    attr_objs = attr_objs or {}
    units = ",".join(rq.get("units") or [])
    if rq.get("attribute") == CONDITION_ATTR:
        form = "Does this apply to you? (Yes = EXCLUDED)" if rq.get("exclusion_form") else \
            "Do you meet this requirement? (Yes = meets it)"
        line = f"{rid} [{units}] asked verbatim: {form} “{rq.get('condition_text') or rq.get('evidence')}”"
    else:
        attr = attr_objs.get(rq["attribute"]) or REGISTRY.get(rq["attribute"])
        label = attr.label if attr else rq["attribute"]
        op = rq.get("operator")
        if op in ("is_true", "is_false"):
            want = (op == "is_true") != bool(rq.get("negate"))
            cond = f"'{label}' is {'YES' if want else 'NO'}"
        else:
            cond = f"'{label}' {_OP_WORDS.get(op, op)} {_value_words(attr, rq.get('value'))}"
            if rq.get("negate"):
                cond = f"NOT ({cond})"
        line = f"{rid} [{units}] PASSES when {cond}."
        if attr is not None and attr.question:
            line += f" Question shown to the applicant: \"{attr.question}\""
    aw = rq.get("applies_when")
    if aw:
        a2 = REGISTRY.get(aw.get("attribute"))
        line += (f" ONLY APPLIES when '{a2.label if a2 else aw.get('attribute')}' {_OP_WORDS.get(aw.get('operator'), aw.get('operator'))} "
                 f"{_value_words(a2, aw.get('value'))}; otherwise ignored.")
    if not rq.get("mandatory", True):
        line += " (preference only — not required)"
    if rq.get("subject") not in (None, "applicant"):
        line += f" (about the {rq.get('subject')})"
    line += f" Quote: \"{(rq.get('evidence') or '')[:200]}\""
    return line


def render_logic(node) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, dict) and "req" in node:
        return node["req"]
    items = [render_logic(i) for i in node.get("items") or []]
    return ("ALL of [" if node.get("op", "all") == "all" else "ANY of [") + ", ".join(items) + "]"


def build_verify_prompt(units: list, reqs: dict, logic: dict, flags: dict, attr_objs: Optional[dict] = None) -> str:
    lines = [render_requirement(rid, rq, attr_objs) for rid, rq in reqs.items()]
    logic = prune_tree(logic, {k for k, rq in reqs.items() if rq.get("mandatory", True)}) or {"op": "all", "items": []}
    flag_lines = [f"- {k}: {'; '.join(v)}" for k, v in flags.items()]
    return "\n\n".join([
        "TASK\nCheck the machine-readable requirements below against the scheme units. Judge the requirements "
        "TOGETHER: a condition may be expressed by several requirements combined with ALL (e.g. 'permanent resident of "
        "Karnataka' = 'State is Karnataka' AND 'permanent resident of the state'), and that is correct. For EACH "
        "requirement decide \"ok\" or \"wrong\". It is wrong ONLY when an applicant could be classified differently "
        "from the text: a different person (applicant vs child/spouse/household); a different fact or domain (sea "
        "fishing vs agriculture, LPG vs electricity); a reversed direction or a different threshold or strictness "
        "(below = strictly less; up to / not exceeding = at most; at least = minimum); a qualifier lost by the whole set "
        "(a named state or district, duration, recency, Aadhaar linkage, account type); a lost alternative ('or') or "
        "condition ('if', 'unless', 'except', relaxations); an invented condition; a preference made mandatory or the "
        "reverse. Unit conversions are CORRECT and expected: amounts are in rupees per year (monthly x 12, 1 lakh = "
        "100000), land in acres (1 hectare = 2.47105 acres, so '2 hectares' = 4.94 acres), age in years. A yes/no "
        "attribute that already contains the threshold in its question is correct. Questions asked verbatim are ok when "
        "the quote is the right condition. Do not object to wording that does not change who qualifies.\n"
        "Then list every condition in the units marked * that NO requirement represents (\"missing\"). Before listing "
        "one, check every requirement: if any requirement (alone or together with others) already covers it, it is NOT "
        "missing. A plain list of documents to submit, a benefit, or an application step is not a missing condition. "
        "Copy the exact words of the missing condition only; relation \"or\" + with_id when it is an alternative to an "
        "existing requirement, otherwise \"and\".\n"
        "Finally check the logic tree (ALL = every item needed, ANY = one is enough) against the text; several "
        "requirements for one condition under ALL are fine.",
        "OUTPUT FORMAT (JSON)\n{\"findings\": [{\"id\": \"R1\", \"verdict\": \"ok\"}, {\"id\": \"R2\", \"verdict\": \"wrong\", "
        "\"problem\": \"text says at most 2 hectares; rule passes above 4.94 acres\"}], \"missing\": [{\"quote\": "
        "\"<exact words>\", \"relation\": \"or\", \"with_id\": \"R3\"}], \"logic_ok\": true, \"logic_problem\": \"\"}",
        "SCHEME UNITS\n" + SEG.render_units(units),
        "REQUIREMENTS\n" + "\n".join(lines),
        "LOGIC\n" + render_logic(logic),
        "AUTOMATIC CHECKS FLAGGED (decide whether they are real)\n" + ("\n".join(flag_lines) if flag_lines else "(none)"),
    ])


# --------------------------------------------------------------------------- #
# Building the stored requirement dicts from a validated extraction
# --------------------------------------------------------------------------- #
def _condition_dict(rid, *, description, condition_text, evidence, units, units_by_id, nature="objective",
                    category="other", kind="inclusion", subject="applicant", mandatory=True, source="ai",
                    structured_ids=(), reason=None, converted_from=None, acquirable=False):
    text = (condition_text or evidence or description).strip()
    section = _section_of(units, units_by_id)
    exclusion = bool(_EXCLUSION_FORM.search(text)) or (section == "exclusions" and not re.search(
        r"\b(must|should|shall)\b", text, re.IGNORECASE))
    d = {"id": rid, "description": description.strip(), "condition_text": text, "category": category,
         "kind": kind, "negate": False, "subject": subject, "mandatory": mandatory, "attribute": CONDITION_ATTR,
         "operator": "is_true", "value": None, "applies_when": None, "evidence": evidence.strip(),
         "units": list(units), "section": section, "nature": nature, "source": source,
         "structured_ids": list(structured_ids), "user_answerable": nature == "objective",
         "acquirable": acquirable, "askable": True, "condition": True, "exclusion_form": exclusion}
    if reason:
        d["conversion_reason"] = reason
    if converted_from:
        d["converted_from"] = converted_from
    return d


def _materialise(ex: Extraction, units: list, scheme_id: Optional[int], unalias, sids: set, prefix: str = "",
                 register: bool = True, attr_objs: Optional[dict] = None) -> tuple:
    """-> (requirements dict, logic, problems list). Registers new dynamic attributes only when
    `register` (the final settled set); verification rounds use in-memory definitions (`attr_objs`)."""
    units_by_id = {u.id: u for u in units}
    reqs: dict = {}
    problems = []
    defined = {r.attribute: r.new_attribute for r in ex.requirements if r.new_attribute is not None}
    for r in ex.requirements:
        rid = prefix + r.id
        st_ids = [unalias(x) for x in r.structured_condition_ids if unalias(x) in sids]
        if is_condition_req(r):
            reqs[rid] = _condition_dict(rid, description=r.description, condition_text=r.condition_text,
                                        evidence=r.evidence, units=r.units, units_by_id=units_by_id,
                                        nature=r.nature if r.nature != "objective" else "procedural",
                                        category=r.category, kind=r.kind, subject=r.subject, mandatory=r.mandatory,
                                        structured_ids=st_ids, acquirable=r.acquirable)
            continue
        attr_id = REGISTRY.resolve(r.attribute)
        attr = REGISTRY.get(attr_id)
        if attr is None:
            new_def = r.new_attribute or defined.get(r.attribute)
            if new_def is None:
                problems.append(f"{rid}: unknown attribute")
                continue
            if register:
                attr_id = register_dynamic_attribute(r.attribute, new_def, scheme_id)
                attr = REGISTRY.get(attr_id)
            else:
                attr = _attr_for(r.attribute, new_def)
            if attr_objs is not None and attr is not None:
                attr_objs[attr_id] = attr
        try:
            value = _normalise_value(attr, r.operator, r.value)
        except (InvalidValue, TypeError, ValueError) as e:
            problems.append(f"{rid}: invalid value ({e})")
            reqs[rid] = _condition_dict(rid, description=r.description, condition_text=r.condition_text,
                                        evidence=r.evidence, units=r.units, units_by_id=units_by_id,
                                        category=r.category, kind=r.kind, subject=r.subject, mandatory=r.mandatory,
                                        structured_ids=st_ids, reason="invalid value", converted_from=attr_id)
            continue
        aw = None
        if r.applies_when:
            aw_attr = REGISTRY.get(REGISTRY.resolve(r.applies_when.attribute))
            if aw_attr is None and defined.get(r.applies_when.attribute) is not None:
                if register:
                    aw_id = register_dynamic_attribute(r.applies_when.attribute, defined[r.applies_when.attribute],
                                                       scheme_id)
                    aw_attr = REGISTRY.get(aw_id)
                else:
                    aw_attr = _attr_for(r.applies_when.attribute, defined[r.applies_when.attribute])
                    if attr_objs is not None and aw_attr is not None:
                        attr_objs[aw_attr.id] = aw_attr
            try:
                aw = {"attribute": aw_attr.id, "operator": r.applies_when.operator,
                      "value": _normalise_value(aw_attr, r.applies_when.operator, r.applies_when.value)}
            except (InvalidValue, TypeError, ValueError, AttributeError) as e:
                problems.append(f"{rid}: invalid applies_when ({e})")
                reqs[rid] = _condition_dict(rid, description=r.description, condition_text=r.condition_text,
                                            evidence=r.evidence, units=r.units, units_by_id=units_by_id,
                                            category=r.category, kind=r.kind, subject=r.subject, mandatory=r.mandatory,
                                            structured_ids=st_ids, reason="invalid applies_when", converted_from=attr_id)
                continue
        reqs[rid] = {
            "id": rid, "description": r.description.strip(), "condition_text": _req_text(r), "category": r.category,
            "kind": r.kind, "negate": r.rule == "must_not", "subject": r.subject, "mandatory": r.mandatory,
            "attribute": attr_id, "operator": r.operator, "value": value, "applies_when": aw,
            "evidence": r.evidence.strip(), "units": list(r.units), "section": _section_of(r.units, units_by_id),
            "nature": r.nature, "source": "ai", "structured_ids": st_ids, "user_answerable": True,
            "acquirable": r.acquirable, "askable": True,
        }
    logic = ex.logic.model_dump()
    if prefix:
        logic = _prefix_tree(logic, prefix)
    return reqs, logic, problems


def _prefix_tree(node, prefix):
    if isinstance(node, str):
        return prefix + node
    if isinstance(node, dict) and "req" in node:
        return {"req": prefix + node["req"]}
    return {"op": node.get("op", "all"), "items": [_prefix_tree(i, prefix) for i in node.get("items") or []]}


def _replace_in_tree(node, rid, new_node):
    if isinstance(node, str):
        return new_node if node == rid else node
    if isinstance(node, dict) and "req" in node:
        return new_node if node["req"] == rid else node
    return {"op": node.get("op", "all"), "items": [_replace_in_tree(i, rid, new_node) for i in node.get("items") or []]}


# --------------------------------------------------------------------------- #
# The multi-pass extraction of one chunk
# --------------------------------------------------------------------------- #
class _Trace:
    def __init__(self):
        self.calls = []

    def add(self, stage, res: Optional["llm.LLMResult"], ok=True, error=None, chunk=1):
        self.calls.append({"stage": stage, "chunk": chunk, "ok": ok,
                           "provider": getattr(res, "provider", None), "model": getattr(res, "model", None),
                           "attempts": getattr(res, "attempts", None),
                           "latency_s": round(getattr(res, "latency_s", 0.0) or 0.0, 2),
                           "errors": (getattr(res, "errors", None) or [])[:6] if res else ([str(error)[:300]] if error else [])})


def _call(prompt: str, schema, validator, purpose: str, *, max_tokens=16000, timeout=300, system=SYSTEM, order=None):
    # Batch operators may cap a stalled provider request without changing defaults.
    timeout_cap = float(os.environ.get("YM_LLM_TIMEOUT_CAP_SECONDS", "0") or 0)
    if timeout_cap > 0:
        timeout = min(float(timeout), timeout_cap)
    validation_attempts = max(1, int(os.environ.get("YM_LLM_VALIDATION_ATTEMPTS", "3")))
    with _llm_sem:
        return llm.generate_json(system=system, prompt=prompt, schema=schema, purpose=purpose,
                                 max_tokens=max_tokens, timeout=timeout, extra_validate=validator,
                                 max_attempts=validation_attempts,
                                 order=order)


def _salvage(ex: Extraction, validator, notes: dict, units: list) -> None:
    """Turn requirements that break hard rules into verbatim questions. A conditional rule or an
    exception cannot be asked verbatim safely (it would be put to applicants it does not apply to),
    so those keep the set unresolved instead."""
    try:
        validator(ex)
        return
    except ValueError as e:
        msgs = str(e).splitlines()
    bad = {m.split(":", 1)[0].split(".")[0].strip() for m in msgs if re.match(r"^\s*[A-Za-z0-9_]+(\.applies_when)?:", m)}
    known = {r.id for r in ex.requirements}
    salvaged, unsafe = [], []
    for r in ex.requirements:
        if r.id not in bad:
            continue
        if r.applies_when is not None or G.exception_clause(_req_text(r)):
            unsafe.append(r.id)
        r.attribute, r.new_attribute, r.operator, r.value = CONDITION_ATTR, None, "is_true", None
        r.rule, r.applies_when = "must", None
        if r.nature == "objective":
            r.nature = "procedural"
        salvaged.append(r.id)
    # logic references to unknown ids are dropped
    pruned = prune_tree(ex.logic.model_dump(), known) or {"op": "all", "items": []}
    ex.logic = Node.model_validate(pruned)
    notes.setdefault("salvaged", []).extend(salvaged)
    if unsafe:
        notes["complete"] = False
        notes.setdefault("incomplete_reasons", []).append(
            "a conditional rule could not be represented safely (" + ", ".join(unsafe) + ")")


def _extract_chunk(scheme, conditions, units, part, trace: _Trace, notes: dict) -> Optional[tuple]:
    """-> (Extraction, soft problems dict, verifier findings) or None when the provider is unavailable.
    Raises llm.LLMUnavailable('invalid output ...') when no valid extraction could be produced."""
    unit_ids = {u.id for u in units}
    candidate_ids = {u.id for u in units if u.candidate}
    validator = make_validator(unit_ids, candidate_ids)
    prompt = build_prompt(scheme, conditions, units, part)
    try:
        res = _call(prompt, Extraction, validator, "requirement_extraction")
        trace.add("extract", res, chunk=part[0])
    except llm.LLMUnavailable as e:
        if "invalid output" not in str(e):
            raise
        # The model keeps breaking a hard rule in some requirements. Rather than failing the whole
        # scheme, accept a schema-valid answer and settle exactly the offending requirements.
        trace.add("extract", None, ok=False, error=e, chunk=part[0])
        res = _call(prompt, Extraction, None, "requirement_extraction_salvage")
        trace.add("salvage", res, chunk=part[0])
        _salvage(res.data, validator, notes, units)
    ex: Extraction = res.data
    soft = soft_problems(ex, units, scheme.id)
    if soft:
        fb = "\n".join(f"- {k}: {m}" for k, ms in soft.items() for m in ms)
        try:
            res2 = _call(prompt + "\n\nYOUR PREVIOUS JSON:\n" + res.raw[:30000] +
                         "\n\nAUTOMATIC CHECKS FOUND THESE PROBLEMS:\n" + fb[:6000] +
                         "\nFix exactly these problems (keep everything else unchanged) and return the complete "
                         "corrected JSON.", Extraction, validator, "requirement_correction")
            trace.add("correct", res2, chunk=part[0])
            ex, res = res2.data, res2
            soft = soft_problems(ex, units, scheme.id)
        except llm.LLMUnavailable as e:
            trace.add("correct", None, ok=False, error=e, chunk=part[0])
    return ex, soft, res


def _verify_and_repair(scheme, conditions, units, part, ex, soft, res, trace, notes, unalias, sids, prefix):
    """Verification rounds; returns (reqs, logic, settled info)."""
    unit_ids = {u.id for u in units}
    candidate_ids = {u.id for u in units if u.candidate}
    units_by_id = {u.id: u for u in units}
    corpus = Corpus([u.text for u in units])
    validator = make_validator(unit_ids, candidate_ids)
    prompt = build_prompt(scheme, conditions, units, part)
    info = {"rounds": 0, "initial_wrong": [], "final_wrong": [], "missing_added": [], "converted": [],
            "logic_problem": "", "verified": False}
    ver = None
    for rnd in range(VERIFY_ROUNDS + 1):
        attr_objs: dict = {}
        reqs, logic, mat_problems = _materialise(ex, units, scheme.id, unalias, sids, register=False,
                                                 attr_objs=attr_objs)
        flags = {k: v for k, v in soft.items()}
        for p in mat_problems:
            flags.setdefault("*", []).append(p)
        try:
            vres = _call(build_verify_prompt(units, reqs, logic, flags, attr_objs), Verification, None,
                         "requirement_verification", order=os.getenv("YM_VERIFY_ORDER") or None,
                         max_tokens=6000, timeout=240, system=SYSTEM_VERIFY)
            trace.add("verify", vres, chunk=part[0])
            ver = vres.data
        except llm.LLMUnavailable as e:
            trace.add("verify", None, ok=False, error=e, chunk=part[0])
            ver = None
            break
        info["rounds"] = rnd + 1
        wrong = [f for f in ver.findings if f.verdict == "wrong" and f.id in reqs]
        missing = [m for m in ver.missing if corpus.supports(m.quote) and
                   _really_missing(m, reqs, units, ex.unit_status)]
        if rnd == 0:
            info["initial_wrong"] = [{"id": f.id, "problem": f.problem[:300]} for f in wrong]
        if not wrong and not missing and ver.logic_ok:
            info["verified"] = True
            break
        if rnd == VERIFY_ROUNDS:
            break
        fb = [f"- {f.id}: {f.problem}" for f in wrong]
        fb += [f"- MISSING condition (relation {m.relation}{' with ' + m.with_id if m.with_id else ''}): \"{m.quote}\""
               for m in missing]
        if not ver.logic_ok:
            fb.append(f"- LOGIC: {ver.logic_problem}")
        try:
            rres = _call(prompt + "\n\nYOUR PREVIOUS JSON:\n" + res.raw[:30000] +
                         "\n\nAN INDEPENDENT REVIEW FOUND THESE PROBLEMS:\n" + "\n".join(fb)[:6000] +
                         "\nFix the real problems (add every condition that is truly missing, keep everything that "
                         "is correct). If a finding is mistaken — e.g. it objects to a correct unit conversion or to a "
                         "condition split over several requirements — keep your requirement unchanged. Return the "
                         "complete corrected JSON.", Extraction, validator, "requirement_repair")
            trace.add("repair", rres, chunk=part[0])
            ex, res = rres.data, rres
            soft = soft_problems(ex, units, scheme.id)
        except llm.LLMUnavailable as e:
            trace.add("repair", None, ok=False, error=e, chunk=part[0])
            break

    final_attrs: dict = {}
    reqs, logic, mat_problems = _materialise(ex, units, scheme.id, unalias, sids, prefix, register=False,
                                             attr_objs=final_attrs)
    if ver is None:
        info["unverified_reason"] = "verification unavailable"
        _register_kept(reqs, ex, prefix, scheme.id)
        return ex, reqs, logic, info, soft
    # settle: requirements still judged wrong (or still failing a guard the verifier upheld) -> verbatim question
    wrong_ids = {prefix + f.id for f in ver.findings if f.verdict == "wrong"}
    guard_ids = {prefix + k for k in soft if k != "*"}
    for rid in sorted((wrong_ids | guard_ids) & set(reqs)):
        rq = reqs[rid]
        if rq.get("attribute") == CONDITION_ATTR:
            continue
        why = next((f.problem for f in ver.findings if prefix + f.id == rid and f.verdict == "wrong"), "") or \
            "; ".join(soft.get(rid[len(prefix):], []))
        # a guard flag the verifier explicitly accepted as ok is kept — except unverifiable evidence
        if rid not in wrong_ids and not any("not an exact quote" in m or "not copied" in m
                                            for m in soft.get(rid[len(prefix):], [])) \
                and not _hard_guard(soft.get(rid[len(prefix):], [])):
            continue
        reqs[rid] = _condition_dict(rid, description=rq["description"], condition_text=rq.get("condition_text") or "",
                                    evidence=rq.get("evidence", ""), units=rq.get("units", []), units_by_id=units_by_id,
                                    category=rq.get("category", "other"), kind=rq.get("kind", "inclusion"),
                                    subject=rq.get("subject", "applicant"), mandatory=rq.get("mandatory", True),
                                    structured_ids=rq.get("structured_ids", []), reason=why[:300],
                                    converted_from=rq.get("attribute"))
        info["converted"].append({"id": rid, "reason": why[:300]})
    info["final_wrong"] = [{"id": prefix + f.id, "problem": f.problem[:300]} for f in ver.findings if f.verdict == "wrong"]
    # Units the extractor itself marked "requirement" but no requirement cites:
    #   * an introductory line ("... the following conditions:") is cleared;
    #   * a unit that may hold an ALTERNATIVE ("alternatively", "either", "also eligible") stays
    #     unaccounted (the set becomes incomplete: adding it with AND could wrongly reject);
    #   * any other unit is asked VERBATIM (never silently dropped).
    # only verifier items that will really be added count as covering a unit (an item rejected below
    # must not also stop the unit from being asked verbatim)
    flagged = {loc for m in ver.missing if corpus.supports(m.quote) and _really_missing(m, reqs, units, ex.unit_status)
               for loc in locate_units(m.quote, units)}
    cited_now = {x for rq in reqs.values() for x in rq.get("units", [])}
    info["uncited_cleared"], info["unit_coverage_added"] = [], []
    k = 0
    for u, st in ex.unit_status.items():
        if u in flagged or u in cited_now or u not in units_by_id:
            continue
        in_conditions = units_by_id[u].section in SEG.CONDITION_SECTIONS - {"target_audience"}
        if not (st == "requirement" or (st == "document" and in_conditions)):
            continue
        text = units_by_id[u].text.strip()
        if len(re.findall(r"[A-Za-z]{2,}", text)) < 3:
            info["uncited_cleared"].append(u)          # a list marker or fragment, not a condition
            continue
        if text.endswith(":") or _INTRO.search(text):
            info["uncited_cleared"].append(u)
            continue
        if _ALTERNATIVE.search(text):
            continue
        k += 1
        rid = f"{prefix}U{k}"
        reqs[rid] = _condition_dict(rid, description=text[:200], condition_text=text, evidence=text, units=[u],
                                    units_by_id=units_by_id, source="unit_coverage",
                                    reason="a condition unit that no requirement represented")
        logic = {"op": "all", "items": [logic, rid]}
        info["unit_coverage_added"].append({"id": rid, "unit": u})
    # missing conditions the verifier found (verbatim quotes) are added as verbatim questions
    n = 0
    for m in ver.missing:
        if not corpus.supports(m.quote) or not _really_missing(m, reqs, units, ex.unit_status):
            continue
        loc = locate_units(m.quote, units)
        # A verifier "missing condition" counts only when it comes from a condition-bearing
        # section. Benefit descriptions, objectives and application steps are not eligibility.
        if not quote_in_condition_sections(m.quote, units, units_by_id):
            continue
        n += 1
        rid = f"{prefix}V{n}"
        reqs[rid] = _condition_dict(rid, description=m.quote[:200], condition_text=m.quote, evidence=m.quote,
                                    units=loc, units_by_id=units_by_id, source="verifier",
                                    reason="condition found missing by verification")
        target = prefix + m.with_id if m.with_id else None
        if m.relation == "or" and target and target in reqs:
            logic = _replace_in_tree(logic, target, {"op": "any", "items": [target, rid]})
        else:
            logic = {"op": "all", "items": [logic, rid]}
        info["missing_added"].append({"id": rid, "quote": m.quote[:300], "relation": m.relation, "with": m.with_id})
    if not ver.logic_ok:
        info["logic_problem"] = ver.logic_problem[:500]
    exc = [k for k, ms in soft.items() if any("is an EXCEPTION" in m for m in ms)]
    if exc:
        info["exception_unresolved"] = [prefix + k for k in exc]
    _register_kept(reqs, ex, prefix, scheme.id)
    return ex, reqs, logic, info, soft


def _register_kept(reqs: dict, ex: Extraction, prefix: str, scheme_id) -> None:
    """Persist the new custom attributes of the requirements that survived settling (a requirement
    converted to a verbatim question never leaves an orphan attribute definition behind)."""
    defs = {r.attribute: r.new_attribute for r in ex.requirements if r.new_attribute is not None}
    for rid, rq in reqs.items():
        aid = rq.get("attribute")
        if not aid or aid == CONDITION_ATTR or REGISTRY.get(aid) is not None:
            continue
        new_def = defs.get(aid)
        if new_def is None:
            continue
        rq["attribute"] = register_dynamic_attribute(aid, new_def, scheme_id)


def _content_tokens(s: str) -> set:
    stop = {"the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "by", "with", "be", "is", "are", "must",
            "should", "shall", "have", "has", "applicant", "applicants", "their", "any", "who", "as", "at", "from",
            "not", "no", "also", "will", "may", "it", "such", "per", "rs", "only", "either", "if", "than", "his", "her"}
    return {w for w in _norm_text(s).split() if w not in stop and len(w) > 1}


def _really_missing(m, reqs: dict, units: list, unit_status: dict) -> bool:
    """A verifier 'missing' item counts only if no requirement's own condition words already cover it
    and it is not part of a plain document list."""
    loc = locate_units(m.quote, units)
    if loc and all(unit_status.get(u) == "document" for u in loc):
        return False
    units_by_id = {u.id: u for u in units}
    if loc and all(units_by_id[u].section == "documents_required" for u in loc if u in units_by_id):
        return False
    q = _content_tokens(m.quote)
    if not q:
        return False
    for rq in reqs.values():
        ct = _content_tokens(rq.get("condition_text") or "")
        if ct and len(q & ct) / len(q) >= 0.75 and len(q & ct) / len(ct) >= 0.5:
            return False
    return True


_INTRO = re.compile(r"\b(the following|as follows|as under|given below|as below|listed below|following (conditions|"
                    r"criteria|eligibility))\b", re.IGNORECASE)
_ALTERNATIVE = re.compile(r"\b(alternatively|either|also eligible|or else|in the alternative)\b|^\s*or\b",
                          re.IGNORECASE)


def _hard_guard(msgs: list) -> bool:
    """Guard problems that are decided by the words alone (kept even if the verifier disagrees)."""
    return any(("direction is inverted" in m) or ("qualifier" in m and "lost" in m) or ("is a judgement" in m)
               or ("Do not reuse it" in m) or ("cannot express it — anyone" in m)
               or ("only means applying for an organisation" in m) or ("future undertaking" in m)
               for m in msgs)


# --------------------------------------------------------------------------- #
# Deterministic geography repair (after the model rounds)
# --------------------------------------------------------------------------- #
_GEO_NEG = re.compile(r"\b(except|other than|outside|excluding|not from|not a resident|non[- ]resident|migrant)\b",
                      re.IGNORECASE)


def _geo_repair(reqs: dict, logic: dict, notes: dict) -> dict:
    constrained = set()
    for rq in reqs.values():
        if rq.get("attribute") == "state" and rq.get("operator") in ("eq", "in") and not rq.get("negate"):
            vals = rq["value"] if isinstance(rq["value"], list) else [rq["value"]]
            constrained |= set(vals)
    added = 0
    for rid, rq in list(reqs.items()):
        if rq.get("attribute") in (CONDITION_ATTR, "state") or rq.get("negate"):
            continue
        text = rq.get("condition_text") or rq.get("evidence") or ""
        missing = G.geography_problem({"attribute": rq.get("attribute")}, text, constrained)
        if not missing or _GEO_NEG.search(text) or G.about_other_person(text) or \
                rq.get("subject", "applicant") not in ("applicant", "household"):
            continue
        added += 1
        gid = f"{rid}_STATE"
        reqs[gid] = {"id": gid, "description": "Applicant must live in " + ", ".join(
                        STATIC["state"].option_label(s) for s in sorted(missing)),
                     "condition_text": text, "category": "residence", "kind": "inclusion", "negate": False,
                     "subject": rq.get("subject", "applicant"), "mandatory": rq.get("mandatory", True),
                     "attribute": "state", "operator": "in", "value": sorted(missing), "applies_when": rq.get("applies_when"),
                     "evidence": rq.get("evidence", ""), "units": rq.get("units", []), "section": rq.get("section", ""),
                     "nature": "objective", "source": "geo_guard", "structured_ids": [], "user_answerable": True,
                     "acquirable": False, "askable": True}
        logic = _replace_in_tree(logic, rid, {"op": "all", "items": [rid, gid]})
        constrained |= missing
        notes.setdefault("guard_repairs", []).append({"id": gid, "states": sorted(missing), "from": rid})
    return logic


_HECTARE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:hectares?|ha\b)", re.IGNORECASE)
HECTARE_TO_ACRE = 2.47105


def _unit_repair(reqs: dict, notes: dict) -> None:
    """Exact unit conversion: a limit stated in hectares is recomputed in acres from the source number
    (a model rounding 2 ha to 4.94 acres would reject an applicant who owns exactly 2 hectares)."""
    for rid, rq in reqs.items():
        if rq.get("attribute") != "land_size_acres" or rq.get("operator") not in ("lt", "lte", "gt", "gte", "between"):
            continue
        text = (rq.get("condition_text") or "") + " " + (rq.get("evidence") or "")
        hectares = {float(m.group(1)) for m in _HECTARE.finditer(text)}
        if not hectares:
            continue
        vals = rq["value"] if isinstance(rq["value"], list) else [rq["value"]]
        new = []
        changed = False
        for v in vals:
            fixed = v
            if isinstance(v, (int, float)):
                for h in hectares:
                    exact = round(h * HECTARE_TO_ACRE, 5)
                    if exact and abs(v - exact) / exact <= 0.01 and v != exact:
                        fixed, changed = exact, True
            new.append(fixed)
        if changed:
            rq["value"] = new if isinstance(rq["value"], list) else new[0]
            notes.setdefault("guard_repairs", []).append({"id": rid, "unit": "hectare->acre", "value": rq["value"]})


_AGE_BETWEEN = re.compile(r"\bbetween\s+(\d{1,2})\s*(?:and|to|-)\s*(\d{1,2})\s*(?:years?|yrs?)\b", re.I)
_AGE_AT_LEAST = re.compile(r"\b(?:at least|not less than|no less than|minimum(?: age)?(?: of)?)\s*(\d{1,3})\s*(?:years?|yrs?)", re.I)
_AGE_ABOVE = re.compile(r"\b(?:above|over|older than|more than)\s*(\d{1,3})\s*(?:years?|yrs?)", re.I)
_AGE_BELOW = re.compile(r"\b(?:below|under|younger than|less than)\s*(\d{1,3})\s*(?:years?|yrs?)", re.I)
_AGE_AT_MOST = re.compile(r"\b(?:at most|not more than|maximum(?: age)?(?: of)?|up to)\s*(\d{1,3})\s*(?:years?|yrs?)", re.I)


def _age_bound_from_text(text: str):
    """Return (operator, value) only when one atomic field states exactly one age bound."""
    t = str(text or "")
    m = _AGE_BETWEEN.search(t)
    if m:
        return "between", [int(m.group(1)), int(m.group(2))]
    lower = []
    for pat, op in ((_AGE_AT_LEAST, "gte"), (_AGE_ABOVE, "gt")):
        mm = pat.search(t)
        if mm:
            lower.append((op, int(mm.group(1))))
    upper = []
    for pat, op in ((_AGE_AT_MOST, "lte"), (_AGE_BELOW, "lt")):
        mm = pat.search(t)
        if mm:
            upper.append((op, int(mm.group(1))))
    if len(lower) == 1 and not upper:
        return lower[0]
    if len(upper) == 1 and not lower:
        return upper[0]
    return None


def _recover_age_from_verbatim(reqs: dict, notes: dict) -> int:
    """Recover a numeric age predicate from one *atomic* field.

    Never combine fields: a shared evidence sentence can contain both bounds and would otherwise
    copy the lower bound into the upper-bound requirement.
    """
    changed = 0
    for rid, rq in reqs.items():
        if rq.get("attribute") != CONDITION_ATTR:
            continue
        if re.search(r"\b(?:relax\w*|except(?:ion)?)\b",
                     " ".join(str(rq.get(k) or "") for k in ("condition_text", "description", "evidence")),
                     re.I):
            continue
        found = None
        for field in ("description", "condition_text", "evidence"):
            found = _age_bound_from_text(rq.get(field))
            if found:
                break
        if not found:
            continue
        op, val = found
        rq["attribute"] = "age"
        rq["operator"] = op
        rq["value"] = val
        rq["note"] = (rq.get("note") or "") + " Recovered a numeric age bound from one atomic field."
        changed += 1
        notes.setdefault("guard_repairs", []).append({"id": rid, "recovered": "age",
                                                      "operator": op, "value": val})
    return changed


_EXCEPTION_FAMILY = {
    "age": re.compile(r"\bage\b", re.I),
    "income": re.compile(r"\bincome\b", re.I),
    "marks": re.compile(r"\b(?:marks?|percentage|ogpa)\b", re.I),
}


def _tree_ids(node) -> set:
    if isinstance(node, str):
        return {node}
    if not isinstance(node, dict):
        return set()
    if "req" in node:
        return {node["req"]}
    out = set()
    for it in node.get("items") or []:
        out |= _tree_ids(it)
    return out


def _attach_exceptions(reqs: dict, logic: dict, notes: dict) -> tuple:
    """Attach a relaxation/exception clause as an alternative pathway to the condition it modifies.

    A relaxation extracted as a separate (usually non-mandatory) clause must not be left out of the
    tree: "age <= 60, relaxable for disabled artisans" becomes any(age<=60, relaxation fact).
    """
    in_tree = _tree_ids(logic)
    targets = []
    for rid, rq in reqs.items():
        if rid not in in_tree or not rq.get("mandatory", True):
            continue
        attr = rq.get("attribute") or ""
        for family, pat in _EXCEPTION_FAMILY.items():
            if (family == "age" and attr == "age") or \
               (family == "income" and attr in ("annual_income", "annual_family_income", "income")) or \
               (family == "marks" and attr == "exam_percentage"):
                targets.append((family, rid))
                break
    attached = []
    for rid, rq in list(reqs.items()):
        if rid in in_tree:
            continue
        text = " ".join(str(rq.get(k) or "") for k in ("condition_text", "evidence", "description"))
        if not re.search(r"\b(?:relax\w*|exception|except)\b", text, re.I):
            continue
        if rq.get("applies_when"):
            continue
        family = next((f for f, pat in _EXCEPTION_FAMILY.items() if pat.search(text)), None)
        if family is None:
            continue
        cands = [(len(_content_tokens(text) & _content_tokens(
                    (reqs[t].get("condition_text") or "") + " " + (reqs[t].get("evidence") or ""))), t)
                 for f, t in targets if f == family]
        if not cands:
            continue
        cands.sort(reverse=True)
        target = cands[0][1]
        if reqs[target].get("applies_when"):
            # Never let a generic relaxation broaden a base rule that already has its own scope.
            notes.setdefault("incomplete_reasons", []).append(
                "relaxation left unattached because the base rule already has an applies_when scope")
            notes["complete"] = False
            continue
        rq["mandatory"] = True
        rq["note"] = (rq.get("note") or "") + " Attached as an alternative relaxation pathway."
        logic = _replace_in_tree(logic, target, {"op": "any", "items": [target, rid]})
        in_tree.add(rid)
        targets = [(f, t) for f, t in targets if t != target]
        attached.append({"relaxation": rid, "target": target, "family": family})
        if not re.search(r"\d", text) and not re.search(r"\b(?:any age|no age limit|without age)\b", text, re.I):
            notes.setdefault("incomplete_reasons", []).append(
                f"{family} relaxation limit is not specified in the source; review required")
            notes["complete"] = False
    if attached:
        notes.setdefault("exception_repairs", []).extend(attached)
        kept = []
        for reason in notes.get("incomplete_reasons") or []:
            if reason.startswith("an exception clause is not attached"):
                continue
            if "verification disputes the logic" in reason and "exception/relaxation" in reason:
                continue
            kept.append(reason)
        notes["incomplete_reasons"] = kept
        if not kept:
            notes["complete"] = True
    return logic, attached


def _map_relaxation_facts(reqs: dict, notes: dict) -> int:
    """Map a verbatim disability-certificate relaxation to its dedicated registry attribute."""
    aid = "has_disability_certificate"
    if A.REGISTRY.get(aid) is None:
        return 0
    changed = 0
    for rq in reqs.values():
        if rq.get("attribute") != CONDITION_ATTR:
            continue
        text = _req_dict_text(rq)
        if re.search(r"\brelax\w*", text, re.I) and re.search(r"\b(?:disab\w*|handicap\w*)\b", text, re.I) \
                and re.search(r"\bcertificat\w*", text, re.I):
            rq["attribute"] = aid
            rq["operator"], rq["value"], rq["negate"] = "is_true", None, False
            if not rq.get("applies_when"):
                rq["applies_when"] = {"attribute": "is_disabled", "operator": "is_true", "value": None}
            rq["note"] = (rq.get("note") or "") + " Mapped to the dedicated disability-certificate attribute."
            notes.setdefault("guard_repairs", []).append({"id": rq.get("id"), "relaxation_attribute": aid})
            changed += 1
    return changed


def _place_branch_requirements(reqs: dict, logic: dict, notes: dict) -> int:
    """Move association-/individual-specific root requirements into their ANY branch."""
    assoc_re = re.compile(r"\b(?:association|organi[sz]ation|company|firm|cooperative|fpc|fpo|"
                          r"society)\b", re.I)
    indiv_re = re.compile(r"\b(?:individual|individuals|jlg|joint liability|shg|self[- ]help)\b", re.I)
    changed = 0

    def kind(ids):
        text = " ".join(_req_dict_text(reqs[r]) for r in ids if r in reqs)
        a, i = bool(assoc_re.search(text)), bool(indiv_re.search(text))
        return "association" if a and not i else ("individual" if i and not a else None)

    def walk(node):
        nonlocal changed
        if not isinstance(node, dict):
            return
        items = node.get("items") or []
        for anynode in [x for x in items if isinstance(x, dict) and x.get("op") == "any"]:
            branch_ids = [(_tree_ids(b), b) for b in anynode.get("items") or []]
            assoc = next((b for ids, b in branch_ids if kind(ids) == "association"), None)
            indiv = next((b for ids, b in branch_ids if kind(ids) == "individual"), None)
            nested = set().union(*[ids for ids, _ in branch_ids]) if branch_ids else set()
            if assoc is None:
                continue
            for it in list(items):
                if not isinstance(it, str) or it in nested or it not in reqs:
                    continue
                text = _req_dict_text(reqs[it])
                target = assoc if assoc_re.search(text) else (indiv if indiv_re.search(text) else None)
                if target is not None and isinstance(target, dict) and target.get("op") == "all":
                    items.remove(it)
                    target.setdefault("items", []).append(it)
                    notes.setdefault("guard_repairs", []).append(
                        {"id": it, "moved_into_branch": kind(_tree_ids(target))})
                    changed += 1
        for it in items:
            walk(it)

    walk(logic)
    return changed


def _age_bounds_from_text(text: str):
    lo = hi = None
    for pat, op in ((_AGE_AT_LEAST, "gte"), (_AGE_ABOVE, "gt")):
        m = pat.search(str(text or ""))
        if m and lo is None:
            lo = (op, int(m.group(1)))
    for pat, op in ((_AGE_AT_MOST, "lte"), (_AGE_BELOW, "lt")):
        m = pat.search(str(text or ""))
        if m and hi is None:
            hi = (op, int(m.group(1)))
    return lo, hi


def _split_compound_age_verbatim(reqs: dict, logic: dict, notes: dict) -> tuple:
    """Split one condition containing both age bounds into two atomic age rules."""
    changed = 0
    for rid, rq in list(reqs.items()):
        attr = str(rq.get("attribute") or "")
        is_verbatim = attr == CONDITION_ATTR
        is_boolean_age = attr.startswith("x_") and "age" in attr.lower() and rq.get("operator") in ("is_true", "is_false")
        if not (is_verbatim or is_boolean_age):
            continue
        if re.search(r"\b(?:relax\w*|except(?:ion)?)\b", _req_dict_text(rq), re.I):
            continue
        bounds = None
        candidates = [rq.get("description"), rq.get("condition_text"), rq.get("evidence"),
                      str(rq.get("attribute") or "").replace("_", " ")]
        for field in candidates:
            lo, hi = _age_bounds_from_text(field)
            if lo and hi:
                bounds = (field, lo, hi)
                break
        if not bounds:
            continue
        _field, lo, hi = bounds
        new_id = f"{rid}_UPPER"
        if new_id in reqs:
            continue
        rq["attribute"] = "age"
        rq["operator"], rq["value"] = lo
        rq["note"] = (rq.get("note") or "") + " Lower bound of a compound age sentence."
        upper = {**rq, "id": new_id, "operator": hi[0], "value": hi[1],
                 "description": f"Applicant must satisfy the upper age bound ({hi[0]} {hi[1]})",
                 "source": "ai_split"}
        upper["note"] = "Upper bound split from a compound age sentence."
        reqs[new_id] = upper
        logic = _replace_in_tree(logic, rid, {"op": "all", "items": [rid, new_id]})
        notes.setdefault("guard_repairs", []).append(
            {"id": rid, "split_age_bounds": {"lower": lo, "upper": hi}})
        changed += 1
    return logic, changed


def _demote_termination_conditions(reqs: dict, notes: dict) -> int:
    """Pension/benefit termination clauses are not applicant eligibility."""
    pat = re.compile(r"\b(?:pension|benefit|assistance|coverage)\b.{0,80}"
                     r"\b(?:stopped|terminate\w*|cease\w*|lapse\w*|not (?:be )?payable)\b", re.I)
    changed = 0
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True):
            continue
        if pat.search(_req_dict_text(rq)):
            rq["mandatory"] = False
            rq["nature"] = "procedural"
            rq["note"] = (rq.get("note") or "") + " Benefit termination clause, not eligibility."
            notes.setdefault("guard_repairs", []).append({"id": rid, "demoted": "benefit_termination"})
            changed += 1
    return changed


def _demote_scheme_description_requirements(reqs: dict, notes: dict) -> int:
    """Government/implementation statements from the description are not applicant eligibility."""
    pat = re.compile(r"\b(?:scheme|programme)\b.{0,60}\b(?:implemented|launched|initiative|run)\b"
                     r"|\b(?:government|govt\.?)\s+of\b", re.I)
    changed = 0
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True) or rq.get("attribute") != CONDITION_ATTR:
            continue
        if rq.get("section") == "description" and pat.search(_req_dict_text(rq)):
            rq["mandatory"] = False
            rq["nature"] = "procedural"
            rq["note"] = (rq.get("note") or "") + " Scheme-description metadata, not an eligibility condition."
            notes.setdefault("guard_repairs", []).append({"id": rid, "demoted": "scheme_description"})
            changed += 1
    return changed


def _flag_unspecified_relaxation_branch(reqs: dict, logic: dict, notes: dict) -> int:
    """An ANY pairing a base age rule with a disability relaxation and no numeric limit is review-required."""
    flagged = 0

    def walk(node):
        nonlocal flagged
        if not isinstance(node, dict):
            return
        if node.get("op") == "any":
            groups = [[rid for rid in _tree_ids(b) if rid in reqs] for b in node.get("items") or []]
            age_branch = any(any(reqs[r].get("attribute") == "age" and
                                 reqs[r].get("operator") in ("gt", "gte", "lt", "lte", "between")
                                 for r in g) for g in groups)
            for g in groups:
                if not g or any(reqs[r].get("attribute") == "age" for r in g):
                    continue
                text = " ".join(_req_dict_text(reqs[r]) for r in g)
                numeric_age_branch = any(
                    reqs[r].get("attribute") == "age" and
                    reqs[r].get("operator") in ("gt", "gte", "lt", "lte", "between")
                    for r in g)
                if age_branch and re.search(r"\b(?:disab\w*|handicap\w*)\b", text, re.I) \
                        and not numeric_age_branch:
                    reason = "age relaxation branch has no numeric relaxed limit; review required"
                    notes.setdefault("incomplete_reasons", [])
                    if reason not in notes["incomplete_reasons"]:
                        notes["incomplete_reasons"].append(reason)
                    notes["complete"] = False
                    flagged += 1
        for it in node.get("items") or []:
            walk(it)

    walk(logic)
    return flagged


def _flag_ambiguous_relaxations(reqs: dict, notes: dict) -> int:
    """A relaxation without a stated limit is discretionary and must stay review-required."""
    flagged = 0
    for rq in reqs.values():
        if not rq.get("mandatory", True):
            continue
        text = _req_dict_text(rq)
        if not re.search(r"\b(?:relax\w*|exception)\b", text, re.I):
            continue
        if re.search(r"\d", text) or re.search(r"\b(?:any age|no age limit|without age)\b", text, re.I):
            continue
        family = next((f for f, pat in _EXCEPTION_FAMILY.items() if pat.search(text)), None) or "relaxation"
        reason = f"{family} relaxation limit is not specified in the source; review required"
        notes.setdefault("incomplete_reasons", [])
        if reason not in notes["incomplete_reasons"]:
            notes["incomplete_reasons"].append(reason)
        notes["complete"] = False
        flagged += 1
    return flagged


def _demote_heading_fragments(reqs: dict, notes: dict) -> int:
    """Section headings such as 'Individual applicants:' are not eligibility questions."""
    changed = 0
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True) or rq.get("attribute") != CONDITION_ATTR:
            continue
        text = str(rq.get("condition_text") or rq.get("description") or "").strip()
        words = re.findall(r"[A-Za-z]{2,}", text)
        if not words or len(words) > 5:
            continue
        if text.endswith(":") or re.fullmatch(
                r"(?:individual applicants?|any registered farmer[’']?s? association|"
                r"association|applicants?|beneficiaries)", text.strip(" .:"), re.I):
            rq["mandatory"] = False
            rq["note"] = (rq.get("note") or "") + " Section heading, not an eligibility condition."
            notes.setdefault("guard_repairs", []).append({"id": rid, "demoted": "heading_fragment"})
            changed += 1
    return changed


def _flag_unresolved_target_audience(scheme, notes: dict) -> int:
    """Record catalogue audience tags without making them eligibility conditions.

    ``target_audience`` is catalogue taxonomy, not official eligibility prose. A tag
    absent from that prose is not evidence of a missing source condition and must
    not make an otherwise fully verified extraction incomplete. Applicant-type
    gates in source text remain covered by source-unit accounting and reconciliation.
    """
    raw = getattr(scheme, "target_audience", None)
    if not raw:
        return 0
    try:
        rows = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        return 0
    labels = [str(r.get("label") or r.get("value") or "").strip()
              for r in rows if isinstance(r, dict)]
    prose = " ".join(str(getattr(scheme, k, "") or "") for k in
                     ("eligibility", "exclusions", "description")).lower()
    unmentioned = []
    generic = {"individual", "individuals", "all", "any", "general", "applicant", "applicants",
               "beneficiary", "beneficiaries", "student", "students", "citizen", "citizens"}
    for label in labels:
        low = label.lower().strip(" .:")
        if not low or low in generic:
            continue
        tokens = [t for t in re.findall(r"[a-z]{3,}", low) if t not in ("the", "and")]
        if tokens and not any(t in prose for t in tokens):
            unmentioned.append(label)
    if unmentioned:
        reviews = notes.setdefault("audience_metadata_review", [])
        entry = {
            "labels_not_verbatim_in_eligibility_prose": list(dict.fromkeys(unmentioned)),
            "classification": "non_blocking_catalogue_metadata",
            "finding": (
                "Catalogue audience labels are metadata and are not independent eligibility "
                "conditions. Source-text unit accounting and verification determine completeness."
            ),
        }
        if entry not in reviews:
            reviews.append(entry)
        # An audience tag that cannot be reconciled to the source is a
        # completeness question, not an eligibility fact.  Keep the
        # extraction conservative so it cannot be treated as a complete set.
        notes["complete"] = False
        reasons = notes.setdefault("incomplete_reasons", [])
        reason = "catalogue target-audience labels require source reconciliation"
        if reason not in reasons:
            reasons.append(reason)
    return len(unmentioned)


def _req_dict_text(rq: dict) -> str:
    return " ".join(str(rq.get(k) or "") for k in ("condition_text", "description", "evidence"))


def _scope_supported(rq: dict, aw: dict) -> bool:
    """Is this applies_when scope actually stated by the requirement's own text?"""
    attr = str(aw.get("attribute") or "")
    op = str(aw.get("operator") or "")
    val = aw.get("value")
    text = _req_dict_text(rq).lower()
    if attr == "is_disabled":
        return bool(re.search(r"\b(?:disab\w*|handicap\w*|pwd|p\.h\.|physically challenged)\b", text))
    if attr == "applies_as_organisation":
        if op in ("is_false", "eq") and val is False:
            return bool(re.search(r"\b(?:individual|individuals|jlg|joint liability|shg|self[- ]help)\b", text))
        return bool(re.search(r"\b(?:organi[sz]ation|association|company|firm|enterprise|"
                              r"cooperative|society|institution|ngo)\b", text))
    if attr == "gender":
        vals = val if isinstance(val, list) else [val]
        words = {"female": r"\bfemale|woman|women|girl", "male": r"\bmale\b|\bman\b|\bmen\b|\bboy",
                 "transgender": r"transgender"}
        return any(re.search(words.get(str(v).lower(), re.escape(str(v))), text) for v in vals if v)
    if attr in ("district", "state", "residence_area"):
        vals = val if isinstance(val, list) else [val]
        return any(str(v).replace("_", " ").lower() in text.replace("_", " ") for v in vals if v)
    if attr == "social_category":
        m = {"sc": r"\bsc\b|scheduled caste", "st": r"\bst\b|scheduled tribe",
             "obc": r"\bobc\b|other backward", "ews": r"\bews\b|economically weaker",
             "general": r"\bgeneral\b|unreserved"}
        vals = val if isinstance(val, list) else [val]
        return any(re.search(m.get(str(v).lower(), re.escape(str(v))), text) for v in vals if v)
    if attr == "marital_status":
        vals = val if isinstance(val, list) else [val]
        return any(str(v).replace("_", " ").lower() in text for v in vals if v)
    return True   # unknown scope: preserve rather than strip a possibly valid constraint


def _prune_unsupported_scopes(reqs: dict, notes: dict) -> int:
    removed = 0
    for rid, rq in reqs.items():
        aw = rq.get("applies_when")
        if not isinstance(aw, dict) or not aw.get("attribute"):
            continue
        if not _scope_supported(rq, aw):
            rq["applies_when"] = None
            rq["note"] = (rq.get("note") or "") + " Removed a scope not supported by this condition's text."
            notes.setdefault("guard_repairs", []).append({"id": rid, "removed_unsupported_scope": aw})
            removed += 1
    return removed


def _fix_contrary_scopes(reqs: dict, notes: dict) -> int:
    fixed = 0
    for rid, rq in reqs.items():
        aw = rq.get("applies_when")
        if not isinstance(aw, dict) or aw.get("attribute") not in ("district", "state", "residence_area"):
            continue
        val = aw.get("value")
        vals = val if isinstance(val, list) else [val]
        text = _req_dict_text(rq)
        for v in vals:
            if not v:
                continue
            if re.search(rf"\b(?:other than|outside|not in|except)\s+{re.escape(str(v).replace('_',' '))}\b",
                         text, re.I):
                old = aw.get("operator")
                aw["operator"] = "not_in" if old == "in" else "neq"
                rq["note"] = (rq.get("note") or "") + " Corrected the district/state scope to its 'other than' form."
                notes.setdefault("guard_repairs", []).append(
                    {"id": rid, "contrary_scope": {"value": v, "operator": aw["operator"]}})
                fixed += 1
                break
    return fixed


def _attach_unit_conversions(reqs: dict, notes: dict) -> int:
    changed = 0
    for rid, rq in reqs.items():
        if rq.get("attribute") not in ("annual_income", "annual_family_income", "income"):
            continue
        ev = str(rq.get("evidence") or "")
        m = re.search(r"(?:\u20b9|rs\.?)\s*([\d,]+(?:\.\d+)?)\s*(?:/-)?\s*"
                      r"(?:per month|monthly|a month|/month)", ev, re.I)
        if not m:
            continue
        try:
            monthly = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        val = rq.get("value")
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            continue
        target = monthly * 12
        if abs(val - target) <= 1:
            pass
        elif abs(val - monthly) <= 1:
            rq["value"] = target
        else:
            continue
        rq["conversion"] = {"source_value": monthly, "source_unit": "per month",
                            "target_value": target, "target_unit": "per year", "factor": 12,
                            "basis": "monthly x 12"}
        rq["note"] = (rq.get("note") or "") + " Documented monthly-to-annual income conversion."
        notes.setdefault("guard_repairs", []).append(
            {"id": rid, "unit_conversion": {"monthly": monthly, "annual": target}})
        changed += 1
    return changed


def _demote_benefit_limits(reqs: dict, notes: dict) -> int:
    changed = 0
    pat = re.compile(r"\b(?:can stay|stay (?:up to|for|a maximum of|maximum)|tenure (?:of|is)|"
                     r"duration of stay)\b", re.I)
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True):
            continue
        text = _req_dict_text(rq)
        if pat.search(text) and re.search(r"\b(?:years?|months?|days?)\b", text, re.I) and \
                not re.search(r"\b(?:eligible|eligibility|must be|should be)\b", text, re.I):
            rq["mandatory"] = False
            rq["nature"] = "procedural"
            rq["note"] = (rq.get("note") or "") + " Benefit/stay duration, not an eligibility condition."
            notes.setdefault("guard_repairs", []).append({"id": rid, "demoted": "benefit_duration"})
            changed += 1
    return changed


def _demote_target_audience_requirements(reqs: dict, notes: dict) -> int:
    changed = 0
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True):
            continue
        ev = str(rq.get("evidence") or "").strip()
        ct = str(rq.get("condition_text") or "").strip().lower()
        json_audience = ev.startswith("[") and ('"value"' in ev or '"label"' in ev)
        if json_audience and (rq.get("attribute") in
                              ("x_is_individual", "is_individual", "applies_as_organisation",
                               "x_is_organisation", "x_applies_as_organisation") or
                              rq.get("attribute") == CONDITION_ATTR):
            rq["mandatory"] = False
            rq["note"] = (rq.get("note") or "") + " Target-audience metadata, not an eligibility question."
            notes.setdefault("guard_repairs", []).append({"id": rid, "demoted": "target_audience_metadata"})
            changed += 1
    return changed


def _dedupe_native_state_requirements(reqs: dict, notes: dict) -> int:
    """'Native of X' extracted as both state=X and domicile -> keep domicile, demote state."""
    groups = {}
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True):
            continue
        key = _norm_text(rq.get("evidence") or "")
        if key:
            groups.setdefault(key, []).append(rid)
    changed = 0
    for ev, ids in groups.items():
        attrs = {reqs[r].get("attribute") for r in ids}
        if "state" not in attrs or "is_domicile_of_state" not in attrs:
            continue
        if not re.search(r"\b(?:native|domicile|permanent resident)\b", ev, re.I):
            continue
        for rid in ids:
            if reqs[rid].get("attribute") == "state" and reqs[rid].get("source") == "ai":
                reqs[rid]["mandatory"] = False
                reqs[rid]["note"] = (reqs[rid].get("note") or "") + (
                    " Same 'native' sentence as the domicile requirement; state of residence is not "
                    "equivalent, so this duplicate is advisory.")
                notes.setdefault("guard_repairs", []).append(
                    {"id": rid, "duplicate_of": next(r for r in ids if r != rid)})
                changed += 1
    return changed


def _infer_scope_signature(rq: dict):
    aw = rq.get("applies_when")
    if isinstance(aw, dict) and aw.get("attribute"):
        if str(aw.get("attribute")) == "gender":
            return ("gender", json.dumps(aw.get("value"), sort_keys=True))
        return None
    text = _req_dict_text(rq).lower()
    female = bool(re.search(r"\bfemale\b|\bwomen\b|\bwoman\b|\bgirl\b", text))
    male = bool(re.search(r"\bmale\b|\bmen\b|\bman\b|\bboy\b", text))
    if female != male:
        return ("gender", "female" if female else "male")
    return None


def _any_groups_scope_safe(reqs: dict, node) -> bool:
    if not isinstance(node, dict):
        return True
    if node.get("op") == "any":
        items = node.get("items") or []
        if len(items) < 2:
            return False
        scopes = []
        for branch in items:
            ids = _tree_ids(branch)
            sigs = set()
            for rid in ids:
                rq = reqs.get(rid)
                if not rq:
                    return False
                sig = _infer_scope_signature(rq)
                if sig is None:
                    return False
                sigs.add(sig)
            if len(sigs) != 1:
                return False
            scopes.append(next(iter(sigs)))
        if len(set(scopes)) != len(scopes):
            return False
    for it in node.get("items") or []:
        if not _any_groups_scope_safe(reqs, it):
            return False
    return True


def _clear_scoped_any_false_positive(notes: dict, reqs: dict, logic: dict) -> int:
    problems = [info.get("logic_problem") for info in notes.get("verification") or []
                if info.get("logic_problem")]
    if not problems:
        return 0
    scope_related = all(("any" in p.lower() or "group" in p.lower()) and
                        ("gender" in p.lower() or "female" in p.lower() or "male" in p.lower())
                        for p in problems)
    if not scope_related or not _any_groups_scope_safe(reqs, logic):
        return 0
    kept = []
    for reason in notes.get("incomplete_reasons") or []:
        if reason.startswith("verification disputes the logic") and "any" in reason.lower() and \
                ("gender" in reason.lower() or "female" in reason.lower() or "male" in reason.lower()):
            continue
        kept.append(reason)
    notes["incomplete_reasons"] = kept
    if not kept:
        notes["complete"] = True
    notes.setdefault("guard_repairs", []).append(
        {"scope_aware_any": True, "reason": "mutually exclusive scopes make the ANY safe"})
    return 1


def _normalize_exclusive_scope_alternatives(reqs: dict, logic: dict, notes: dict) -> int:
    """Group same-predicate requirements with mutually exclusive applies_when scopes into ANY."""
    changed = 0

    def walk(node):
        nonlocal changed
        if not isinstance(node, dict):
            return
        items = node.get("items") or []
        if node.get("op") == "all":
            groups = {}
            for idx, it in enumerate(items):
                if not isinstance(it, str) or it not in reqs:
                    continue
                aw = reqs[it].get("applies_when") or {}
                if aw.get("attribute"):
                    groups.setdefault((reqs[it].get("attribute"), aw.get("attribute")), []).append(idx)
            for _key, idxs in groups.items():
                if len(idxs) < 2:
                    continue
                scopes = [(reqs[items[i]]["applies_when"].get("operator"),
                           json.dumps(reqs[items[i]]["applies_when"].get("value"), sort_keys=True))
                          for i in idxs]
                values = {v for _o, v in scopes}
                ops = {o for o, _v in scopes}
                if not (len(values) == len(scopes) or (len(values) == 1 and {"eq", "neq"} <= ops)):
                    continue
                anynode = {"op": "any", "items": [items[i] for i in idxs]}
                idxset = set(idxs)
                out, inserted = [], False
                for j, it in enumerate(items):
                    if j in idxset:
                        if not inserted:
                            out.append(anynode)
                            inserted = True
                        continue
                    out.append(it)
                items = out
                node["items"] = items
                changed += 1
        for it in items:
            walk(it)

    walk(logic)
    if changed:
        notes.setdefault("guard_repairs", []).append(
            {"exclusive_scope_alternatives": changed,
             "reason": "mutually exclusive scopes grouped as alternative pathways"})
    return changed


def _reconcile_applicant_type_scopes(reqs: dict, logic: dict, notes: dict) -> int:
    """Give the individual and association branches explicit, non-contradictory applicant scopes."""
    changed = 0

    def branch_kind(ids):
        text = " ".join(_req_dict_text(reqs[r]) for r in ids if r in reqs).lower()
        assoc = bool(re.search(r"\b(?:association|organi[sz]ation|company|firm|cooperative|"
                               r"fpc|fpo|society)\b", text))
        indiv = bool(re.search(r"\b(?:individual|individuals|jlg|joint liability|shg|self[- ]help)\b", text))
        if assoc and not indiv:
            return "association"
        if indiv and not assoc:
            return "individual"
        return None

    def walk(node):
        nonlocal changed
        if not isinstance(node, dict):
            return
        if node.get("op") == "any":
            branches = []
            for b in node.get("items") or []:
                ids = [x for x in _tree_ids(b) if x in reqs]
                branches.append((branch_kind(ids), ids))
            kinds = [k for k, _ in branches]
            # A two-branch ANY where one branch is explicitly an association is
            # individual-vs-association even when the individual heading is outside the branch.
            if len(branches) == 2 and "association" in kinds and None in kinds:
                branches = [("individual" if k is None else k, ids) for k, ids in branches]
            if {k for k, _ in branches} == {"individual", "association"}:
                for kind, ids in branches:
                    for rid in ids:
                        rq = reqs[rid]
                        aw = rq.get("applies_when")
                        if aw and aw.get("attribute") not in (None, "applies_as_organisation"):
                            continue
                        rq["applies_when"] = {"attribute": "applies_as_organisation",
                                              "operator": "is_false" if kind == "individual" else "is_true",
                                              "value": None}
                        changed += 1
        for it in node.get("items") or []:
            walk(it)

    walk(logic)
    if changed:
        notes.setdefault("guard_repairs", []).append(
            {"applicant_type_scopes": changed, "reason": "individual/association branch reconciliation"})
    return changed


_DOC_CONDITIONAL = re.compile(r"\(\s*if\b|\bif applicable\b|\bwhere applicable\b|\bwherever applicable\b|"
                              r"\bin case of\b|\bif any\b|\boptional\b|\bfor (?:sc|st|obc|ews|minority|pwd|disabled)\b|"
                              r"\bif (?:sc|st|obc|any|available|applicable|required)\b", re.IGNORECASE)


def document_flag(name: str) -> Optional[str]:
    """The yes/no profile fact for a named document ("Valid PAN card" -> has_pan_card)."""
    n = (name or "").lower()
    if "aadhaar" in n and re.search(r"\b(link|linked|seed|seeded)\b", n) and re.search(r"bank|passbook|account", n):
        return "aadhaar_bank_linked"
    docs = STATIC["documents_available"]
    k = A._key(name)
    for o in docs.options:
        words = [A._key(o.label)] + [A._key(s) for s in o.synonyms]
        if any(w and w in k for w in words):
            return A.DOCUMENT_FLAGS.get(o.value)
    return None


def _document_requirements(docs: list, units: list, reqs: dict, logic: dict, notes: dict) -> dict:
    """A mandatory document that maps to a profile fact becomes an (acquirable) requirement: an applicant
    without a required PAN card is not 'fully eligible'. Conditional documents ("caste certificate (if
    SC/ST)") and untraceable names stay on the readiness checklist only."""
    used = {rq.get("attribute") for rq in reqs.values()}
    added = []
    for d in docs:
        if not d.get("mandatory", True) or _DOC_CONDITIONAL.search(d.get("name", "")):
            continue
        if re.search(r"\bor\b|/|\beither\b", d.get("name", ""), re.IGNORECASE):
            continue        # "caste certificate or BPL card": alternatives stay a checklist item, never one gate
        flag = document_flag(d.get("name", ""))
        if not flag or flag in used or (flag == "has_bank_account" and "aadhaar_bank_linked" in used):
            continue
        quote = d.get("evidence") or d.get("name", "")
        loc = locate_units(quote, units) or locate_units(d.get("name", ""), units)
        if not loc:
            continue
        unit = next(u for u in units if u.id == loc[0])
        # a condition attached to THIS document in the source ("PAN card (if applicable)")
        name = d.get("name", "")
        pos = unit.text.lower().find(name.lower()[:20])
        if pos >= 0:
            tail = re.split(r"[,;\n]|\band\b", unit.text[pos + len(name):pos + len(name) + 40])[0]
            if _DOC_CONDITIONAL.search(unit.text[pos:pos + len(name)] + tail):
                continue
        rid = f"DOC_{flag}"
        reqs[rid] = {"id": rid, "description": f"Must have: {d['name']}", "condition_text": d["name"],
                     "category": "documents", "kind": "inclusion", "negate": False, "subject": "applicant",
                     "mandatory": True, "attribute": flag, "operator": "is_true", "value": None, "applies_when": None,
                     "evidence": quote[:300], "units": loc, "section": unit.section, "nature": "objective",
                     "source": "document", "structured_ids": [], "user_answerable": True, "acquirable": True,
                     "askable": True}
        used.add(flag)
        added.append(rid)
    if added:
        notes.setdefault("guard_repairs", []).append({"documents_as_requirements": added})
        logic = {"op": "all", "items": [logic] + added}
    return logic


def _scheme_geo(units: list, reqs: dict, logic: dict, notes: dict) -> dict:
    """A scheme of one state government (or one implemented only in named states) is for residents of
    that state/those states unless the text opens it to others. Added only when no requirement already
    restricts the state."""
    if any(rq.get("attribute") == "state" and not rq.get("negate") for rq in reqs.values()):
        return logic
    found, evidence, unit_ids = set(), "", []
    for u in units:
        if u.section not in ("name", "description", "target_audience"):
            continue
        st = G.scheme_states(u.text)
        if st:
            found |= st
            evidence = evidence or u.text
            unit_ids.append(u.id)
    if not found or G.open_to_all_states(" ".join(u.text for u in units)):
        return logic
    gid = "GEO_SCHEME"
    reqs[gid] = {"id": gid, "description": "Applicant must live in " + ", ".join(
                    STATIC["state"].option_label(x) for x in sorted(found)),
                 "condition_text": evidence[:300], "category": "residence", "kind": "inclusion", "negate": False,
                 "subject": "applicant", "mandatory": True, "attribute": "state", "operator": "in",
                 "value": sorted(found), "applies_when": None, "evidence": evidence[:300], "units": unit_ids[:3],
                 "section": next((u.section for u in units if u.id in unit_ids), ""), "nature": "objective",
                 "source": "geo_scheme", "structured_ids": [], "user_answerable": True, "acquirable": False,
                 "askable": True}
    notes.setdefault("guard_repairs", []).append({"id": gid, "states": sorted(found), "scheme_level": True})
    return {"op": "all", "items": [logic, gid]}


# --------------------------------------------------------------------------- #
# Whole-scheme extraction
# --------------------------------------------------------------------------- #
def run_extraction(scheme, conditions: list, *, release_db: bool = False) -> "M.SchemeRequirementSet":
    """Multi-pass extraction; persists a requirement set with status ok | incomplete | failed
    (returns None when the provider is unavailable — the caller retries later)."""
    sections = scheme_sections(scheme)
    units = SEG.segment(sections)
    parts = SEG.chunks(units, CHUNK_CHARS)
    corpus = Corpus([u.text for u in units])
    sids = {str(c.id) for c in conditions}
    cond_by_id = {str(c.id): c for c in conditions}
    alias = {f"C{i + 1}": str(c.id) for i, c in enumerate(conditions)}
    unalias = lambda x: alias.get(str(x).strip().upper(), str(x).strip())     # noqa: E731
    thash = text_hash(scheme, conditions)
    RS = M.SchemeRequirementSet
    trace = _Trace()

    def archive_committed(row):
        try:
            from .extraction_archive import archive_row
            archive_row(row)
        except Exception as archive_error:
            # The provider export is supplemental; database persistence remains authoritative.
            log.warning("could not update provider extraction export for scheme %s: %s",
                        scheme.id, archive_error)

    notes = {"version": EXTRACTION_VERSION, "dropped": [], "admin": [], "beneficiary_type": "individual",
             "complete": True, "overrides_rejected": [], "incomplete_reasons": [],
             "units_total": len(units), "units_candidate": sum(1 for u in units if u.candidate),
             "chunks": len(parts), "unit_status": {}, "unaccounted_units": [], "verification": [],
             "source_chars": sum(len(u.text) for u in units), "truncated": False}

    def _incomplete(reason):
        notes["complete"] = False
        if reason not in notes["incomplete_reasons"]:
            notes["incomplete_reasons"].append(reason)

    # Invariant: segmentation never loses text (every non-space character is inside some unit).
    full = SEG.full_text(sections)
    squash = lambda t: re.sub(r"\s+", "", t)                                  # noqa: E731
    notes["source_chars"] = len(full)
    notes["unit_chars"] = sum(len(u.text) for u in units)
    if len(squash("".join(u.text for u in units))) < len(squash(full)):
        _incomplete("part of the scheme text was not segmented")
        notes["truncated"] = True
    if release_db:
        # background workers: don't hold a pooled DB connection during the AI calls
        M.db.session.close()
    all_reqs: dict = {}
    logics = []
    reviews = []
    documents = []
    summaries = []
    benef = []
    open_all = []
    try:
        for k, chunk_units in enumerate(parts, start=1):
            part = (k, len(parts))
            prefix = f"P{k}_" if len(parts) > 1 else ""
            got = _extract_chunk(scheme, conditions, chunk_units, part, trace, notes)
            ex, soft, res = got
            ex, reqs, logic, info, soft = _verify_and_repair(scheme, conditions, chunk_units, part, ex, soft, res,
                                                             trace, notes, unalias, sids, prefix)
            info["chunk"] = k
            notes["verification"].append(info)
            if not info.get("verified") and info.get("unverified_reason"):
                _incomplete("independent verification could not be completed")
            if info.get("logic_problem"):
                _incomplete("verification disputes the logic: " + info["logic_problem"][:200])
            if info.get("exception_unresolved"):
                _incomplete("an exception clause is not attached to the condition it modifies")
            # an untraceable requirement (its quote is not in the scheme) is an invention: dropped and
            # recorded. Completeness is then decided by unit accounting alone — if it stood for a real
            # condition, that condition's unit is now uncited and the set stays incomplete.
            must_cover = set()
            for rid, rq in list(reqs.items()):
                if not (corpus.supports(rq.get("evidence") or "") or corpus.supports(rq.get("condition_text") or "")):
                    notes["dropped"].append({"id": rid, "description": rq.get("description"),
                                             "reason": "evidence not found in scheme text"})
                    reqs.pop(rid)
                    logic = prune_tree(logic, set(reqs)) or {"op": "all", "items": []}
                    # if it stood for a real condition, that unit must still be represented
                    must_cover |= set(rq.get("units") or [])
                    if not rq.get("units"):
                        variants = [w for w in (_content_tokens(rq.get("description") or ""),
                                                _content_tokens(rq.get("condition_text") or "")) if w]
                        best = max(((len(w & _content_tokens(u.text)) / len(w), u.id)
                                    for w in variants for u in chunk_units if u.candidate), default=(0, None))
                        if best[1] and best[0] >= 0.5:
                            must_cover.add(best[1])
            # unit accounting
            cand = [u.id for u in chunk_units if u.candidate]
            status = {u: ex.unit_status.get(u) for u in cand}
            for u in must_cover:
                if u in status:
                    status[u] = "requirement"
            cited = {x for rq in reqs.values() for x in rq.get("units", [])}
            for u in cited:
                status[u] = "requirement"
            notes["unit_status"].update({u: s_ for u, s_ in status.items() if s_})
            unacc = [u for u, s_ in status.items() if not s_]
            cleared = set(info.get("uncited_cleared") or [])
            uncited = [u for u, s_ in status.items() if s_ == "requirement" and u not in cited and u not in cleared]
            for u in cleared:
                if status.get(u) == "requirement" and u not in cited:
                    notes["unit_status"][u] = "not_a_condition (verified)"
            if unacc:
                notes["unaccounted_units"].extend(unacc)
                _incomplete("some text units were not accounted for")
            if uncited:
                notes["unaccounted_units"].extend(uncited)
                _incomplete("some condition units are not represented by a requirement")
            all_reqs.update(reqs)
            logics.append(logic)
            reviews.extend(ex.structured_review)
            documents.extend(ex.documents)
            notes["admin"].extend(ex.administrative_notes)
            summaries.append(ex.summary)
            benef.append(ex.beneficiary_type)
            open_all.append(ex.open_to_all)
    except llm.LLMUnavailable as e:
        msg = str(e)
        if "invalid output" not in msg:
            log.warning("extraction for scheme %s deferred: %s", scheme.id, msg[:200])
            return None
        last = next((c for c in reversed(trace.calls) if c.get("provider")), {})
        row = RS(scheme_id=scheme.id, text_hash=thash, status="failed", error=msg[:2000],
                 notes_json=json.dumps({"version": EXTRACTION_VERSION, "provenance": trace.calls}),
                 provider=last.get("provider"), model=last.get("model"))
        M.db.session.add(row)
        M.db.session.commit()
        archive_committed(row)
        return row

    logic = {"op": "all", "items": logics} if len(logics) > 1 else (logics[0] if logics else {"op": "all", "items": []})
    logic = prune_tree(logic, {k for k, rq in all_reqs.items() if rq.get("mandatory", True)}) or {"op": "all", "items": []}
    in_tree = set(tree_requirement_ids(logic))
    missing = [rid for rid, rq in all_reqs.items() if rq["mandatory"] and rid not in in_tree]
    # A requirement outside the tree whose fact is only used by another rule's applies_when is the
    # DEFINITION of that fact ("operates in hilly areas" for "100 members in hilly areas, else 300"),
    # not a condition for everyone: it is never appended.
    aw_attrs = {(rq.get("applies_when") or {}).get("attribute") for rq in all_reqs.values() if rq.get("applies_when")}
    carriers = [rid for rid in missing if all_reqs[rid].get("attribute") in aw_attrs]
    for rid in carriers:
        notes.setdefault("definitions", []).append({"id": rid, "attribute": all_reqs[rid]["attribute"]})
        all_reqs.pop(rid)
    missing = [rid for rid in missing if rid not in carriers]
    if missing:
        logic = {"op": "all", "items": [logic] + missing}
    logic = _geo_repair(all_reqs, logic, notes)
    logic = _scheme_geo(units, all_reqs, logic, notes)
    _unit_repair(all_reqs, notes)
    _prune_unsupported_scopes(all_reqs, notes)
    _fix_contrary_scopes(all_reqs, notes)
    _attach_unit_conversions(all_reqs, notes)
    _demote_benefit_limits(all_reqs, notes)
    _demote_termination_conditions(all_reqs, notes)
    _demote_target_audience_requirements(all_reqs, notes)
    _demote_heading_fragments(all_reqs, notes)
    _demote_scheme_description_requirements(all_reqs, notes)
    _dedupe_native_state_requirements(all_reqs, notes)
    _recover_age_from_verbatim(all_reqs, notes)
    logic, _ = _split_compound_age_verbatim(all_reqs, logic, notes)
    # settle the tree down to mandatory facts before attaching relaxed alternatives
    logic = prune_tree(logic, {k for k, rq in all_reqs.items() if rq.get("mandatory", True)}) or \
        {"op": "all", "items": []}
    logic, _attached_exceptions = _attach_exceptions(all_reqs, logic, notes)
    _map_relaxation_facts(all_reqs, notes)
    _reconcile_applicant_type_scopes(all_reqs, logic, notes)
    _place_branch_requirements(all_reqs, logic, notes)
    _normalize_exclusive_scope_alternatives(all_reqs, logic, notes)
    _clear_scoped_any_false_positive(notes, all_reqs, logic)
    _flag_unspecified_relaxation_branch(all_reqs, logic, notes)
    _flag_ambiguous_relaxations(all_reqs, notes)
    _flag_unresolved_target_audience(scheme, notes)
    for rid, rq in all_reqs.items():
        # a preference ("priority will be given to ...") never decides eligibility
        if rq.get("mandatory", True) and G.preference_only(rq.get("condition_text") or rq.get("evidence") or ""):
            rq["mandatory"] = False
            notes.setdefault("guard_repairs", []).append({"id": rid, "made_optional": "preference wording"})
    logic = prune_tree(logic, {k for k, rq in all_reqs.items() if rq.get("mandatory", True)}) or \
        {"op": "all", "items": []}

    beneficiary = "organisation" if "organisation" in benef else ("mixed" if "mixed" in benef else (benef[0] if benef else "individual"))
    notes["beneficiary_type"] = beneficiary
    if not any(rq["mandatory"] for rq in all_reqs.values()) and not any(open_all):
        last = next((c for c in reversed(trace.calls) if c.get("provider")), {})
        row = RS(scheme_id=scheme.id, text_hash=thash, status="failed",
                 error="no eligibility conditions were extracted (and the scheme was not marked open to all)",
                 notes_json=json.dumps({"version": EXTRACTION_VERSION, "provenance": trace.calls}),
                 provider=last.get("provider"), model=last.get("model"))
        M.db.session.add(row)
        M.db.session.commit()
        archive_committed(row)
        return row

    review_by: dict = {}
    for rv in reviews:
        cid = unalias(rv.condition_id)
        c = cond_by_id.get(cid)
        if c is None:
            continue
        accepted = False
        if rv.verdict in ("incorrect", "not_applicable"):
            accepted, why = _review_removes_condition(rv, c, corpus)
            if not accepted:
                notes["overrides_rejected"].append(cid)
            elif why == "unsupported_source":
                notes.setdefault("unsupported_conditions_removed", []).append(cid)
        prev = review_by.get(cid)
        if prev is not None and (prev["verdict"] in ("supported", "partially_supported") or not accepted):
            continue        # a chunk that supports the condition wins over one that rejects it
        review_by[cid] = {"condition_id": cid, "verdict": rv.verdict, "evidence": rv.evidence[:400],
                          "note": rv.note[:300], "override_accepted": accepted}
    docs, seen = [], set()
    for d in documents:
        k = _norm_text(d.name)
        if k in seen:
            continue
        seen.add(k)
        docs.append({"name": d.name, "mandatory": d.mandatory, "evidence": d.evidence[:300]})
    logic = _document_requirements(docs, units, all_reqs, logic, notes)
    notes["admin"] = notes["admin"][:20]
    notes["provenance"] = trace.calls
    if not notes["complete"] and not notes["incomplete_reasons"]:
        notes["incomplete_reasons"].append("completeness could not be established")
    status = "ok" if notes["complete"] else "incomplete"
    last = next((c for c in reversed(trace.calls) if c.get("provider")), {})
    row = RS(scheme_id=scheme.id, text_hash=thash, status=status, requirements_json=json.dumps(all_reqs),
             logic_json=json.dumps(logic), documents_json=json.dumps(docs), review_json=json.dumps(list(review_by.values())),
             notes_json=json.dumps(notes), summary=" ".join(s for s in summaries if s)[:1200],
             provider=last.get("provider"), model=last.get("model"))
    M.db.session.add(row)
    M.db.session.commit()
    archive_committed(row)
    return row


def _evidence_concerns(evidence: str, cond) -> bool:
    """Does a quote talk about this structured condition (its value, or the text it came from)?"""
    ev = _norm_text(evidence or "")
    if not ev:
        return False
    raw = cond.value
    try:
        raw = json.loads(raw)
    except Exception:
        pass
    vals = raw if isinstance(raw, list) else [raw]
    for v in vals:
        if isinstance(v, bool) or v is None:
            continue
        if isinstance(v, (int, float)):
            n = int(v) if float(v).is_integer() else v
            if str(n) in ev.replace(" ", "") or (isinstance(n, int) and n >= 100000 and f"{n / 100000:g} lakh" in ev):
                return True
            continue
        toks = [t for t in _norm_text(str(v)).split() if len(t) >= 3]
        if toks and all(t in ev.split() for t in toks):
            return True
    frag = _norm_text(cond.source_fragment or "")
    fw = frag.split()
    if len(fw) >= 3:
        tris = {" ".join(fw[i:i + 3]) for i in range(len(fw) - 2)}
        ew = ev.split()
        etris = {" ".join(ew[i:i + 3]) for i in range(len(ew) - 2)}
        if len(tris & etris) / len(tris) >= 0.5:
            return True
    return False


def _condition_source_supported(cond, corpus: "Corpus") -> bool:
    """True when the structured condition has a real source fragment in the scheme text."""
    frag = str(getattr(cond, "source_fragment", "") or "").strip()
    return bool(frag and frag.lower() not in ("title_inference", "none") and corpus.supports(frag))


def _review_removes_condition(rv, cond, corpus: "Corpus") -> tuple:
    """Decide whether a verification verdict should remove a structured condition.

    Accept when the verifier quotes source evidence that concerns the condition, or when the
    condition's only provenance is an inference (e.g. title) absent from the scheme text.
    """
    if corpus.supports(rv.evidence) and _evidence_concerns(rv.evidence, cond):
        return True, "verified_quote"
    if not _condition_source_supported(cond, corpus):
        return True, "unsupported_source"
    return False, "rejected"


def quote_in_condition_sections(quote: str, units: list, units_by_id: dict) -> bool:
    """A verifier-added condition must quote a unit from eligibility/exclusions.

    target_audience is audience metadata (Individual/JLG/SHG/association), not an eligibility
    question; converting it into mandatory conditions is the 282 defect.
    """
    loc = locate_units(quote, units)
    allowed = SEG.CONDITION_SECTIONS - {"target_audience"}
    return any(units_by_id.get(u) is not None and units_by_id[u].section in allowed
               for u in loc)


def latest_set(scheme_id: int):
    RS = M.SchemeRequirementSet
    return RS.query.filter_by(scheme_id=scheme_id).order_by(RS.id.desc()).first()


def ensure_requirement_set(scheme, conditions: Optional[list] = None, *, force: bool = False,
                           release_db: bool = False):
    """Return a current requirement set for `scheme`, extracting one if needed (may return a failed
    or incomplete row; those are retried after a back-off)."""
    if conditions is None:
        conditions = list(M.Condition.query.filter_by(scheme_id=scheme.id).all())
    thash = text_hash(scheme, conditions)
    row = latest_set(scheme.id)
    if row is not None and row.text_hash == thash and not force:
        if row.status == "ok":
            return row
        if row.created_at and row.created_at > datetime.utcnow() - timedelta(hours=6):
            return row  # failed/incomplete recently: don't hammer the provider
    if not llm.available():
        return row if (row is not None and row.text_hash == thash) else None
    return run_extraction(scheme, conditions, release_db=release_db)


# --------------------------------------------------------------------------- #
# Combining structured conditions with a reviewed requirement set
# --------------------------------------------------------------------------- #
def parse_set(row) -> Optional[dict]:
    if row is None or row.status not in ("ok", "incomplete"):
        return None
    try:
        notes = json.loads(row.notes_json or "{}")
        return {"requirements": json.loads(row.requirements_json or "{}"), "logic": json.loads(row.logic_json or "{}"),
                "documents": json.loads(row.documents_json or "[]"), "review": json.loads(row.review_json or "[]"),
                "notes": notes, "summary": row.summary or "", "set_id": row.id, "status": row.status,
                "complete": row.status == "ok" and notes.get("complete", True) is not False,
                "text_hash": row.text_hash, "provider": row.provider, "model": row.model,
                "created_at": row.created_at.isoformat() + "Z" if row.created_at else None}
    except Exception:
        return None


ORG_REQUIREMENT = {
    "id": "ORG", "description": "This scheme is meant for organisations (companies, NGOs, institutions, "
                                "government bodies), not for individuals",
    "category": "other", "kind": "inclusion", "negate": False, "subject": "applicant", "mandatory": True,
    "attribute": "applies_as_organisation", "operator": "is_true", "value": None, "applies_when": None,
    "evidence": "", "source": "ai", "structured_ids": [], "user_answerable": True, "acquirable": False,
    "askable": True,
}


def combine(structured: dict, aiset: Optional[dict]) -> dict:
    """
    Effective requirements for a scheme.

    Without a reviewed set: the structured (legacy) conditions alone — the scheme can't be
    confirmed eligible until its full text has been analysed.

    With a reviewed set, the AI requirements (each backed by a verified quote) form the logic,
    and every legacy structured condition is handled by one simple rule:
      * removed   if the reviewer rejected it with a verified, relevant quote (override_accepted);
      * replaced  if an AI requirement explicitly links it AND is about the same fact;
      * enforced  otherwise, as an additional mandatory condition.
    `complete` is True only when the extraction itself was complete (status ok, every unit
    accounted for, verification done) — an incomplete analysis is never decisive.
    """
    if not aiset:
        return {"requirements": structured["requirements"], "logic": structured["logic"], "structured_logic": None,
                "contested": set(), "reviewed": False, "complete": False, "documents": [], "summary": "",
                "notes": {}, "set_id": None}
    review = {r["condition_id"]: r for r in aiset["review"]}
    link_attr = {}
    for rq in aiset["requirements"].values():
        for sid in rq.get("structured_ids", []):
            link_attr.setdefault(sid, set()).add(REGISTRY.resolve(rq["attribute"]))

    reqs = dict(aiset["requirements"])
    logic = aiset["logic"]
    if aiset["notes"].get("beneficiary_type") == "organisation" and             not any(rq.get("attribute") == "applies_as_organisation" for rq in reqs.values()):
        # the shared organisation question — unless the requirements already decide who may apply
        reqs["ORG"] = dict(ORG_REQUIREMENT)
        logic = {"op": "all", "items": ([logic] if logic.get("items") else []) + ["ORG"]}

    kept_items = []
    for item in structured["logic"].get("items", []):
        rids = tree_requirement_ids(item)
        keep_rids = []
        for rid in rids:
            rq = structured["requirements"][rid]
            fam = family_of(REGISTRY.resolve(rq["attribute"]))
            sids = rq["structured_ids"]
            if any(review.get(s, {}).get("override_accepted") for s in sids):
                continue
            if any(a in fam for s in sids for a in link_attr.get(s, ())):
                continue
            keep_rids.append(rid)
        if not keep_rids:
            continue
        for rid in keep_rids:
            reqs[rid] = structured["requirements"][rid]
        if len(keep_rids) == len(rids):
            kept_items.append(item)
        else:
            kept_items.append({"op": item.get("op", "all"), "items": [{"req": r} for r in keep_rids]}
                              if "items" in item else {"req": keep_rids[0]})
    for rid, rq in structured["requirements"].items():
        if not rq["mandatory"] and rid not in reqs:
            reqs[rid] = rq
    complete = bool(aiset.get("complete", aiset.get("status", "ok") == "ok" and
                         aiset["notes"].get("complete", True) is not False))
    return {"requirements": reqs, "logic": logic,
            "structured_logic": {"op": "all", "items": kept_items} if kept_items else None,
            "contested": set(), "reviewed": True, "complete": complete, "documents": aiset["documents"],
            "summary": aiset["summary"], "notes": aiset["notes"], "set_id": aiset["set_id"]}


# --------------------------------------------------------------------------- #
# Background queue
# --------------------------------------------------------------------------- #
class ExtractionQueue:
    def __init__(self):
        self._lock = threading.Lock()
        self._pending: list = []
        self._queued: set = set()
        self._running: set = set()
        self._done = 0
        self._failed = 0
        self._app = None
        self._executor = None
        self._priority_executor = None
        self._force: set = set()
        self._workers = int(os.getenv("YM_EXTRACTION_WORKERS", "4"))

    def init_app(self, app):
        self._app = app

    def _ensure_executor(self):
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=self._workers, thread_name_prefix="ym-extract")
        if self._priority_executor is None:
            self._priority_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ym-extract-prio")

    def submit(self, scheme_ids, priority: bool = False, force: bool = False) -> int:
        if self._app is None or not llm.enabled() or os.getenv("YM_DISABLE_QUEUE") == "1":
            return 0
        added = 0
        with self._lock:
            self._ensure_executor()
            pool = self._priority_executor if priority else self._executor
            for sid in scheme_ids:
                if sid in self._running or (sid in self._queued and not priority):
                    continue
                if force:
                    self._force.add(sid)
                self._queued.add(sid)
                added += 1
                pool.submit(self._work, sid)
        return added

    def _work(self, sid: int):
        with self._lock:
            if sid in self._running:
                return
            self._queued.discard(sid)
            self._running.add(sid)
        try:
            waited = 0
            while not llm.available() and waited < 1800:
                time.sleep(10)
                waited += 10
            with self._app.app_context():
                try:
                    scheme = M.Scheme.query.get(sid)
                    row = None
                    for attempt in range(3):
                        if scheme is None:
                            break
                        row = ensure_requirement_set(scheme, force=sid in self._force, release_db=True)
                        if row is not None:
                            break
                        time.sleep(30 * (attempt + 1))
                    if scheme is not None:
                        with self._lock:
                            if row is not None and row.status == "ok":
                                self._done += 1
                            else:
                                self._failed += 1
                except Exception as e:
                    log.exception("extraction failed for scheme %s: %s", sid, e)
                    M.db.session.rollback()
                    with self._lock:
                        self._failed += 1
                finally:
                    M.db.session.remove()
        finally:
            with self._lock:
                self._running.discard(sid)
                self._force.discard(sid)

    def is_busy(self, sid: int) -> bool:
        with self._lock:
            return sid in self._queued or sid in self._running

    def status(self) -> dict:
        with self._lock:
            return {"queued": len(self._queued), "running": len(self._running), "done": self._done,
                    "failed": self._failed, "workers": self._workers}

    def pending_ids(self) -> set:
        with self._lock:
            return set(self._queued) | set(self._running)


QUEUE = ExtractionQueue()
