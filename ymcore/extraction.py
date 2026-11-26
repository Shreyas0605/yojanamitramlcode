"""
LLM requirement extraction from the complete scheme text.

For each scheme the model reads name, description, eligibility, exclusions, benefits,
documents and application process together with the legacy structured conditions, and
returns individually identifiable requirements (attribute + operator + value + evidence),
a logic tree (all/any), a documents list and a verdict on every structured condition.

Safety rails
  * strict pydantic schema + semantic validation (attribute ids, operators, option values),
    with the problems fed back to the model on retry;
  * every requirement must quote the scheme text; quotes are verified against the actual
    text and unsupported requirements are dropped (and the set marked incomplete);
  * a structured condition is overridden only when the model's verdict is backed by a
    verified quote, or the condition's own source quote does not exist in the text;
  * structured conditions the model neither linked nor validly overrode stay in force.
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
from typing import Any, List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import attributes as A
from . import llm
from .attributes import REGISTRY, STATIC, InvalidValue, normalize, slugify
from .logic import OPERATORS, prune_tree, tree_requirement_ids
from .models import M

log = logging.getLogger("ymcore.extraction")

EXTRACTION_VERSION = "ym-req-v2"
FIELD_LIMITS = {"description": 8000, "eligibility": 20000, "exclusions": 6000, "benefits": 2000,
                "documents_required": 2500, "application_process": 2500, "target_audience": 500}
# Fields whose truncation could hide an eligibility condition (truncation => review incomplete)
CRITICAL_FIELDS = ("description", "eligibility", "exclusions")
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
    label: str = Field(min_length=3, max_length=160)
    data_type: Literal["bool", "int", "float", "enum", "multi_enum", "date", "text"] = "bool"
    question: str = Field(min_length=8, max_length=300)
    options: List[dict] = []
    unit: Optional[str] = None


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


class Requirement(_Base):
    id: str = Field(min_length=1, max_length=20)
    description: str = Field(min_length=3)
    category: str = "other"
    kind: Literal["inclusion", "exclusion"] = "inclusion"   # display label only
    rule: Literal["must", "must_not"] = "must"
    subject: Literal["applicant", "child", "spouse", "parent", "household", "other"] = "applicant"
    mandatory: bool = True
    attribute: str = Field(min_length=2, max_length=120)
    new_attribute: Optional[NewAttribute] = None
    operator: str
    value: Any = None
    applies_when: Optional[Cond] = None
    evidence: str = Field(min_length=3)
    structured_condition_ids: List[str] = []
    user_answerable: bool = True
    acquirable: bool = False

    # Cosmetic normalisation only (spellings / synonyms / length); semantics are validated separately.
    @field_validator("description", mode="before")
    @classmethod
    def _desc(cls, v):
        return str(v or "").strip()[:300]

    @field_validator("evidence", mode="before")
    @classmethod
    def _ev(cls, v):
        # a trimmed quote is still a verbatim quote (a prefix of the original)
        return str(v or "").strip()[:500]

    @field_validator("operator", mode="before")
    @classmethod
    def _op(cls, v):
        return _norm_op(v)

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

    @field_validator("structured_condition_ids", mode="before")
    @classmethod
    def _sids(cls, v):
        if v is None:
            return []
        if isinstance(v, (str, int)):
            return [str(v)]
        return [str(x) for x in v]


class Node(_Base):
    op: Literal["all", "any"]
    items: List[Union[str, "Node"]]

    @model_validator(mode="before")
    @classmethod
    def _shape(cls, data):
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

    @field_validator("condition_id", mode="before")
    @classmethod
    def _cid(cls, v):
        return str(v).strip()
    verdict: Literal["supported", "partially_supported", "incorrect", "not_applicable"]
    evidence: str = ""
    note: str = ""


class Document(_Base):
    name: str = Field(min_length=2, max_length=200)
    mandatory: bool = True
    evidence: str = ""


class Extraction(_Base):
    beneficiary_type: Literal["individual", "family", "organisation", "mixed"] = "individual"
    requirements: List[Requirement]
    logic: Node
    structured_review: List[Review] = []
    documents: List[Document] = []
    administrative_notes: List[str] = []
    open_to_all: bool = False
    summary: str = Field(default="", max_length=2000)

    @field_validator("summary", mode="before")
    @classmethod
    def _summary(cls, v):
        return str(v or "").strip()[:600]

    @field_validator("administrative_notes", mode="before")
    @classmethod
    def _notes(cls, v):
        return [str(x)[:200] for x in (v or [])][:5]

    @field_validator("documents", mode="before")
    @classmethod
    def _docs(cls, v):
        return list(v or [])[:20]


# --------------------------------------------------------------------------- #
# Text helpers
# --------------------------------------------------------------------------- #
def _clean(s: Any) -> str:
    if not s:
        return ""
    s = str(s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def scheme_sections(scheme) -> dict:
    out = {"name": _clean(scheme.name), "category": _clean(getattr(scheme, "category", ""))}
    for f, lim in FIELD_LIMITS.items():
        out[f] = _clean(getattr(scheme, f, ""))[:lim]
    return out


def truncated_fields(scheme) -> list:
    return [f for f in CRITICAL_FIELDS if len(_clean(getattr(scheme, f, ""))) > FIELD_LIMITS[f]]


def text_hash(scheme, conditions: list) -> str:
    h = hashlib.sha256(EXTRACTION_VERSION.encode())
    for k, v in scheme_sections(scheme).items():
        h.update(f"{k}={v}\n".encode())
    for c in sorted(conditions, key=lambda c: str(c.id)):
        h.update(f"{c.id}|{c.field}|{c.operator}|{c.value}|{c.condition_type}\n".encode())
    return h.hexdigest()


def _norm_text(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[^a-z0-9₹%]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


class Corpus:
    def __init__(self, sections: dict):
        self.text = _norm_text(" \n ".join(v for v in sections.values() if v))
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
            return all(x in self.words for x in w) and len(w) > 0 and q in self.text
        tris = [" ".join(w[i:i + 3]) for i in range(len(w) - 2)]
        hit = sum(1 for t in tris if t in self.trigrams)
        return hit / len(tris) >= 0.8


# --------------------------------------------------------------------------- #
# Prompt
# --------------------------------------------------------------------------- #
SYSTEM = ("You are an expert analyst of Indian government welfare schemes. You convert scheme text into "
          "precise, machine-checkable eligibility requirements for individual citizens. You never invent "
          "requirements that the text does not state. You answer with a single JSON object only.")

_SCHEMA_HINT = """{
  "beneficiary_type": "individual | family | organisation | mixed",
  "requirements": [
    {"id": "R1", "description": "Applicant must be between 18 and 40 years old", "category": "age",
     "kind": "inclusion", "rule": "must", "subject": "applicant", "mandatory": true, "attribute": "age",
     "operator": "between", "value": [18, 40], "applies_when": null, "evidence": "<exact quote>",
     "structured_condition_ids": ["C1"], "user_answerable": true, "acquirable": false, "new_attribute": null},
    {"id": "R2", "description": "Applicant must not be a government employee", "category": "occupation",
     "kind": "exclusion", "rule": "must_not", "subject": "applicant", "mandatory": true,
     "attribute": "is_government_employee", "operator": "is_true", "value": null, "evidence": "<exact quote>"},
    {"id": "R3", "description": "Must hold a valid registration with the State Khadi Board", "category": "certification",
     "kind": "inclusion", "rule": "must", "subject": "applicant", "mandatory": true,
     "attribute": "x_registered_with_khadi_board", "operator": "is_true", "value": null, "evidence": "<exact quote>",
     "new_attribute": {"label": "Registered with the State Khadi & Village Industries Board", "data_type": "bool",
                       "question": "Are you registered with your State Khadi and Village Industries Board?"}},
    {"id": "R4", "description": "The account is opened for a girl child below 10 years of age", "category": "family",
     "kind": "inclusion", "rule": "must", "subject": "child", "mandatory": true,
     "attribute": "x_has_daughter_below_10_years", "operator": "is_true", "value": null, "evidence": "<exact quote>",
     "new_attribute": {"label": "Has a daughter below 10 years of age", "data_type": "bool",
                       "question": "Do you have a daughter who is below 10 years of age?"}}
  ],
  "logic": {"op": "all", "items": ["R1", "R2", {"op": "any", "items": ["R3", "R4"]}]},
  "structured_review": [{"condition_id": "C1", "verdict": "supported | partially_supported | incorrect | not_applicable",
                         "evidence": "<exact quote>", "note": "short reason"}],
  "documents": [{"name": "Income certificate", "mandatory": true}],
  "administrative_notes": ["selection is by a district committee"],
  "open_to_all": false,
  "summary": "one short sentence: who the scheme is for"
}"""

_RULES = """RULES
1. Use ONLY the scheme text. Every requirement needs "evidence": an exact quote (3-40 words) copied verbatim from the scheme text.
2. "attribute": use an id from the ATTRIBUTE CATALOGUE whenever one captures the meaning. Only when none fits, create a new attribute: id starting with "x_" plus "new_attribute" (label, data_type, a simple question). New attributes must be reusable facts about a person (e.g. "x_registered_with_khadi_board"), never scheme-specific. Prefer data_type "bool". Reuse an EXISTING CUSTOM ATTRIBUTE when it means exactly the same thing.
3. "operator": eq, in, gt, gte, lt, lte, between ([min, max]), is_true, contains_any, contains_all (prefer these positive operators; neq, not_in, is_false, not_contains exist but must never be combined with rule "must_not"). Enum values must be option values from the catalogue.
4. "rule": "must" = the applicant must be in the state described by attribute+operator+value; "must_not" = the applicant must NOT be in that state (use it for exclusions, e.g. "not a government employee" -> attribute is_government_employee, operator is_true, rule must_not). Never write double negatives. "kind" is only a label: "exclusion" for exclusion clauses, otherwise "inclusion".
4b. "subject": who the condition is about — "applicant", "child", "spouse", "parent", "household" or "other". When it is NOT about the applicant (e.g. the girl child an account is opened for, or the student's father), do NOT use the applicant's own attributes such as age, gender, date_of_birth, marital_status, education_level, occupation or is_disabled. Instead use or create an attribute describing the applicant's situation, e.g. "x_has_daughter_below_10_years", "x_father_is_construction_worker". Family-level income or ration-card conditions use subject "household" with the normal catalogue attributes. A person's own profile facts must never be substituted for a different beneficiary: an adult/UG student's education or age does NOT establish the class, age or status of their child. Before creating a question, verify that its wording asks about the same person described by the scheme requirement. If the subject cannot be represented faithfully, flag for review instead of asking a misleading question.
5. "logic": combine ALL mandatory requirement ids with {"op": "all"|"any", "items": [...]}. Use "any" for alternatives (e.g. "SC or ST", separate beneficiary categories such as "employees OR general residents").
6. "applies_when": for conditional requirements only (e.g. an income limit that applies only to General category applicants; "if married ...").
7. mandatory=false for preferences, priority or weightage. user_answerable=false for things an applicant cannot know or control (selection by committee, availability of funds, quotas, deadlines). acquirable=true when the applicant could easily obtain it (e.g. open a bank account).
8. Income: use annual_family_income unless the text clearly means the applicant's own income (annual_income). Convert to rupees per year (1 lakh = 100000; monthly limits x 12, mention it in the description).
9. Ages are completed years. Use the education_level ordinal values for education (e.g. gte "higher_secondary").
10. Put required documents in "documents". Treat a certificate or registration as a requirement only when the text makes holding it a condition of eligibility.
11. Review EVERY structured condition by id: "supported", "partially_supported", "incorrect" (the text contradicts it or it misreads the text) or "not_applicable" (not a condition on the applicant). Quote the text as evidence. Reference supported conditions from the requirement that represents them via "structured_condition_ids".
12. BE CONCISE — the whole JSON must stay well under 1500 words: descriptions at most 15 words, evidence quotes at most 25 words, at most 15 requirements, administrative_notes at most 5 short items, summary one sentence (written last). Simple English an ordinary citizen understands; never repeat a requirement.
13. If the scheme is for organisations/companies/institutions, set beneficiary_type accordingly and still describe what an individual applicant would need.
14. Set "open_to_all": true ONLY if the text explicitly says anyone/every citizen can benefit with no conditions at all; then requirements may be empty. Otherwise list the conditions."""


def _relevant_dynamic(sections: dict, limit: int = 40) -> list:
    words = set(_norm_text(" ".join(sections.values())).split())
    scored = []
    for a in REGISTRY.dynamic():
        aw = set(_norm_text(a.label + " " + a.question).split()) - {"the", "a", "of", "you", "do", "are", "your", "in", "or", "and", "to"}
        if not aw:
            continue
        s = len(aw & words) / len(aw)
        if s >= 0.4:
            scored.append((s, a))
    scored.sort(key=lambda x: -x[0])
    return [a for _, a in scored[:limit]]


def build_prompt(scheme, conditions: list, sections: dict) -> str:
    static = [a for a in STATIC.values() if a.id not in A.DERIVED_ONLY or a.id in ("is_widow", "is_rural", "is_urban", "is_senior_citizen")]
    dyn = _relevant_dynamic(sections)
    cond_lines = []
    for i, c in enumerate(conditions):
        cond_lines.append(f"C{i + 1} | {c.field} | {c.operator} | {str(c.value)[:160]} | {(c.condition_type or 'hard')} | "
                          f"\"{(c.source_fragment or '')[:160]}\"")
    parts = [
        "TASK\nList every eligibility requirement and exclusion of the scheme below as structured requirements.",
        _RULES,
        "OUTPUT FORMAT (JSON)\n" + _SCHEMA_HINT,
        "ATTRIBUTE CATALOGUE (id (type: options) — meaning)\n" + A.catalog_for_prompt(static),
        "EXISTING CUSTOM ATTRIBUTES\n" + (A.catalog_for_prompt(dyn) if dyn else "(none)"),
        "STRUCTURED CONDITIONS (id | field | operator | value | type | source quote) — produced earlier by an automatic "
        "extractor and may contain errors\n" + ("\n".join(cond_lines) if cond_lines else "(none)"),
        "SCHEME\n" + "\n".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in sections.items() if v),
    ]
    return "\n\n".join(parts)


# --------------------------------------------------------------------------- #
# Semantic validation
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
_NEGATIVE_OPS = {"is_false", "neq", "not_in", "not_contains"}
# Facts about the applicant that must not be used for conditions about another person.
APPLICANT_PERSONAL = {"age", "date_of_birth", "gender", "marital_status", "education_level", "education_status",
                      "occupation", "employment_status", "is_disabled", "disability_percentage", "disability_type",
                      "is_student", "is_widow", "is_single_woman", "is_senior_citizen", "is_minor", "is_pregnant",
                      "is_lactating_mother", "current_course", "exam_percentage", "year_of_study", "is_orphan",
                      "is_transgender", "institution_type", "is_farmer", "is_government_employee",
                      "is_construction_worker", "is_unemployed", "is_self_employed"}
# Attributes describing the same underlying aspect (used to recognise structured conditions the
# reviewed requirement set already represents with a different attribute).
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


def make_validator(structured_ids: set):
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
            attr = _attr_for(r.attribute, r.new_attribute or defined.get(r.attribute))
            if attr is None:
                problems.append(f"{r.id}: unknown attribute '{r.attribute}' — use a catalogue id, or an id starting "
                                f"with x_ together with new_attribute")
                continue
            _check_condition(attr, r.operator, r.value, r.id, problems)
            if r.new_attribute and r.new_attribute.data_type in ("enum", "multi_enum") and len(r.new_attribute.options) < 2:
                problems.append(f"{r.id}: new_attribute of type {r.new_attribute.data_type} must list its options "
                                f"([{{\"value\": ..., \"label\": ...}}, ...]) — or use data_type bool")
            if r.rule == "must_not" and r.operator in _NEGATIVE_OPS:
                problems.append(f"{r.id}: double negative — rule 'must_not' with operator '{r.operator}'. "
                                f"Use rule 'must' with '{r.operator}', or 'must_not' with the positive operator.")
            if r.subject not in ("applicant", "household") and REGISTRY.resolve(r.attribute) in APPLICANT_PERSONAL:
                problems.append(f"{r.id}: the condition is about the {r.subject}, but '{r.attribute}' describes the "
                                f"applicant. Use or create an x_ attribute describing the applicant's situation "
                                f"(e.g. x_has_daughter_below_10_years).")
            if r.applies_when:
                aw = REGISTRY.get(r.applies_when.attribute)
                if aw is None:
                    problems.append(f"{r.id}.applies_when: attribute must be a catalogue id")
                else:
                    _check_condition(aw, r.applies_when.operator, r.applies_when.value, f"{r.id}.applies_when", problems)
            if r.category not in CATEGORIES:
                r.category = "other"
        if problems:
            raise ValueError("\n".join(problems[:20]))
    return validate


# --------------------------------------------------------------------------- #
# Persistence of dynamic attributes
# --------------------------------------------------------------------------- #
def _tokens(s: str) -> set:
    stop = {"the", "a", "an", "of", "you", "do", "are", "your", "in", "or", "and", "to", "is", "with", "have", "has", "x"}
    return {w for w in _norm_text(s).replace("_", " ").split() if w not in stop}


def register_dynamic_attribute(proposed_id: str, new: NewAttribute, scheme_id: Optional[int]) -> str:
    """Create (or reuse an equivalent) dynamic attribute definition; returns the id to use."""
    AD = M.AttributeDefinition
    aid = proposed_id if _X_ID.match(proposed_id) else "x_" + slugify(new.label, 80)
    existing = AD.query.get(aid)
    if existing is not None:
        if existing.data_type == new.data_type:
            return existing.merged_into or existing.id
        aid = (aid[:84] + "_" + new.data_type)[:90]
        existing = AD.query.get(aid)
        if existing is not None:
            return existing.merged_into or existing.id
    lt = _tokens(new.label)
    for a in REGISTRY.dynamic():
        if a.type != new.data_type:
            continue
        at = _tokens(a.label)
        if lt and at and len(lt & at) / len(lt | at) >= 0.8:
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


# --------------------------------------------------------------------------- #
# Extraction
# --------------------------------------------------------------------------- #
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


def run_extraction(scheme, conditions: list, *, release_db: bool = False) -> "M.SchemeRequirementSet":
    """Call the LLM, validate, verify evidence and persist a requirement set (status ok|failed)."""
    sections = scheme_sections(scheme)
    corpus = Corpus(sections)
    sids = {str(c.id) for c in conditions}
    cond_by_id = {str(c.id): c for c in conditions}
    alias = {f"C{i + 1}": str(c.id) for i, c in enumerate(conditions)}       # short ids used in the prompt
    unalias = lambda x: alias.get(str(x).strip().upper(), str(x).strip())
    thash = text_hash(scheme, conditions)
    prompt = build_prompt(scheme, conditions, sections)
    validator = make_validator(sids)
    RS = M.SchemeRequirementSet

    def _call(p):
        with _llm_sem:
            return llm.generate_json(system=SYSTEM, prompt=p, schema=Extraction, purpose="requirement_extraction",
                                     max_tokens=12000, timeout=240, extra_validate=validator)

    try:
        if release_db:
            # background workers: don't hold a pooled DB connection during a 10-60 s AI call
            # (everything needed is already in memory; later writes open a fresh connection)
            M.db.session.close()
        res = _call(prompt)
        ex: Extraction = res.data
        bad = [r for r in ex.requirements if not corpus.supports(r.evidence)]
        if bad:
            fb = "\n".join(f"- {r.id}: \"{r.evidence[:200]}\"" for r in bad[:10])
            try:
                res2 = _call(prompt + "\n\nSome evidence quotes were not found word-for-word in the scheme text:\n" + fb +
                             "\nCopy evidence exactly from the scheme text, or remove a requirement the text does not state."
                             " Return the complete corrected JSON.")
                ex, res = res2.data, res2
            except llm.LLMUnavailable:
                pass
    except llm.LLMUnavailable as e:
        msg = str(e)
        if "invalid output" not in msg and "produced invalid output" not in msg:
            # the provider was unreachable/paused — not a failed analysis; the caller retries later
            log.warning("extraction for scheme %s deferred: %s", scheme.id, msg[:200])
            return None
        row = RS(scheme_id=scheme.id, text_hash=thash, status="failed", error=msg[:2000])
        M.db.session.add(row)
        M.db.session.commit()
        return row

    notes = {"dropped": [], "admin": ex.administrative_notes[:20], "beneficiary_type": ex.beneficiary_type,
             "complete": True, "overrides_rejected": [], "incomplete_reasons": []}

    def _incomplete(reason):
        notes["complete"] = False
        if reason not in notes["incomplete_reasons"]:
            notes["incomplete_reasons"].append(reason)

    def _placeholder(r, reason):
        """A requirement we could not verify stays in the logic as an open, non-askable condition:
        it can never be silently dropped from an OR group (which could create a wrong rejection)
        nor from an AND group (which could create a wrong 'eligible')."""
        notes["dropped"].append({"id": r.id, "description": r.description, "reason": reason})
        if r.mandatory:
            _incomplete("some conditions could not be verified automatically")
            reqs[r.id] = {"id": r.id, "description": r.description.strip(), "category": r.category,
                          "kind": r.kind, "negate": False, "subject": r.subject, "mandatory": True,
                          "attribute": "__unverified__", "operator": "is_true", "value": None, "applies_when": None,
                          "evidence": "", "source": "ai", "structured_ids": [], "user_answerable": True,
                          "acquirable": False, "askable": False, "needs_review": True}

    reqs: dict[str, dict] = {}
    for r in ex.requirements:
        if not corpus.supports(r.evidence):
            _placeholder(r, "evidence not found in scheme text")
            continue
        attr_id = REGISTRY.resolve(r.attribute)
        if REGISTRY.get(attr_id) is None:
            new_def = r.new_attribute or next((x.new_attribute for x in ex.requirements
                                                if x.attribute == r.attribute and x.new_attribute), None)
            attr_id = register_dynamic_attribute(r.attribute, new_def, scheme.id)
        attr = REGISTRY.get(attr_id)
        try:
            value = _normalise_value(attr, r.operator, r.value)
        except (InvalidValue, TypeError, ValueError) as e:
            _placeholder(r, f"invalid value: {e}")
            continue
        aw = None
        if r.applies_when:
            aw_attr = REGISTRY.get(r.applies_when.attribute)
            try:
                aw = {"attribute": aw_attr.id, "operator": r.applies_when.operator,
                      "value": _normalise_value(aw_attr, r.applies_when.operator, r.applies_when.value)}
            except (InvalidValue, TypeError, ValueError):
                _placeholder(r, "invalid applies_when")
                continue
        reqs[r.id] = {
            "id": r.id, "description": r.description.strip(), "category": r.category, "kind": r.kind,
            "negate": r.rule == "must_not", "subject": r.subject,
            "mandatory": r.mandatory, "attribute": attr_id, "operator": r.operator, "value": value,
            "applies_when": aw, "evidence": r.evidence.strip(), "source": "ai",
            "structured_ids": [unalias(x) for x in r.structured_condition_ids if unalias(x) in sids],
            "user_answerable": r.user_answerable, "acquirable": r.acquirable, "askable": True,
        }

    logic = prune_tree(ex.logic.model_dump(), set(reqs)) or {"op": "all", "items": []}
    in_tree = set(tree_requirement_ids(logic))
    missing = [rid for rid, rq in reqs.items() if rq["mandatory"] and rid not in in_tree]
    if missing:
        logic = {"op": "all", "items": [logic] + missing}

    # completeness: a reviewed set may only confirm eligibility when it really captured conditions
    if not any(rq["mandatory"] and rq.get("user_answerable", True) for rq in reqs.values()) and not ex.open_to_all:
        # an empty result is far more likely an extraction miss than a scheme without conditions:
        # record it as a failed attempt (retried later) instead of declaring everyone eligible
        row = RS(scheme_id=scheme.id, text_hash=thash, status="failed",
                 error="no eligibility conditions were extracted (and the scheme was not marked open to all)")
        M.db.session.add(row)
        M.db.session.commit()
        return row
    if ex.beneficiary_type == "organisation":
        _incomplete("the scheme is meant for organisations")
    if truncated_fields(scheme):
        _incomplete("the scheme text was too long to analyse completely")

    review = []
    for rv in ex.structured_review:
        rv.condition_id = unalias(rv.condition_id)
        c = cond_by_id.get(rv.condition_id)
        if c is None:
            continue                                  # an id the model invented: ignore the entry
        accepted = False
        if rv.verdict in ("incorrect", "not_applicable"):
            # an override needs a verbatim quote that is actually about this condition
            if c is not None and corpus.supports(rv.evidence) and _evidence_concerns(rv.evidence, c):
                accepted = True
            else:
                notes["overrides_rejected"].append(rv.condition_id)
        review.append({"condition_id": rv.condition_id, "verdict": rv.verdict, "evidence": rv.evidence[:400],
                       "note": rv.note[:300], "override_accepted": accepted})
    documents = [{"name": d.name, "mandatory": d.mandatory, "evidence": d.evidence[:300]} for d in ex.documents[:30]]

    row = RS(scheme_id=scheme.id, text_hash=thash, status="ok", requirements_json=json.dumps(reqs),
             logic_json=json.dumps(logic), documents_json=json.dumps(documents), review_json=json.dumps(review),
             notes_json=json.dumps(notes), summary=ex.summary[:1200], provider=res.provider, model=res.model)
    M.db.session.add(row)
    M.db.session.commit()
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


def latest_set(scheme_id: int):
    RS = M.SchemeRequirementSet
    return RS.query.filter_by(scheme_id=scheme_id).order_by(RS.id.desc()).first()


def ensure_requirement_set(scheme, conditions: Optional[list] = None, *, force: bool = False,
                           release_db: bool = False):
    """Return a current requirement set for `scheme`, extracting one if needed (may return a failed row)."""
    if conditions is None:
        conditions = list(M.Condition.query.filter_by(scheme_id=scheme.id).all())
    thash = text_hash(scheme, conditions)
    row = latest_set(scheme.id)
    if row is not None and row.text_hash == thash and not force:
        if row.status == "ok":
            return row
        if row.created_at and row.created_at > datetime.utcnow() - timedelta(hours=6):
            return row  # failed recently: don't hammer the provider
    if not llm.available():
        return row if (row is not None and row.text_hash == thash) else None
    return run_extraction(scheme, conditions, release_db=release_db)


# --------------------------------------------------------------------------- #
# Combining structured conditions with a reviewed requirement set
# --------------------------------------------------------------------------- #
def parse_set(row) -> Optional[dict]:
    if row is None or row.status != "ok":
        return None
    try:
        return {"requirements": json.loads(row.requirements_json or "{}"), "logic": json.loads(row.logic_json or "{}"),
                "documents": json.loads(row.documents_json or "[]"), "review": json.loads(row.review_json or "[]"),
                "notes": json.loads(row.notes_json or "{}"), "summary": row.summary or "", "set_id": row.id,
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
      * replaced  if an AI requirement explicitly links it AND is about the same fact (same
                  attribute family, e.g. legacy is_government_employee vs AI occupation in [...]);
      * enforced  otherwise, as an additional mandatory condition (a deterministic rejection
                  is never dropped without evidence).
    Organisation-only schemes get the shared question "applying for an organisation?".
    """
    if not aiset:
        return {"requirements": structured["requirements"], "logic": structured["logic"], "structured_logic": None,
                "contested": set(), "reviewed": False, "complete": False, "documents": [], "summary": "",
                "notes": {}, "set_id": None}
    review = {r["condition_id"]: r for r in aiset["review"]}
    link_attr = {}       # structured condition id -> canonical attributes of the AI requirements linking it
    for rq in aiset["requirements"].values():
        for sid in rq.get("structured_ids", []):
            link_attr.setdefault(sid, set()).add(REGISTRY.resolve(rq["attribute"]))

    reqs = dict(aiset["requirements"])
    logic = aiset["logic"]
    if aiset["notes"].get("beneficiary_type") == "organisation":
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
                continue                                   # verified as wrong: removed
            if any(a in fam for s in sids for a in link_attr.get(s, ())):
                continue                                   # re-expressed by an AI requirement on the same fact
            keep_rids.append(rid)
        if not keep_rids:
            continue
        for rid in keep_rids:
            reqs[rid] = structured["requirements"][rid]
        if len(keep_rids) == len(rids):
            kept_items.append(item)
        else:  # keep the surviving members individually, preserving the group's operator
            kept_items.append({"op": item.get("op", "all"), "items": [{"req": r} for r in keep_rids]}
                              if "items" in item else {"req": keep_rids[0]})
    for rid, rq in structured["requirements"].items():  # optional structured items, shown for information
        if not rq["mandatory"] and rid not in reqs:
            reqs[rid] = rq
    # Every open point of a reviewed set is now resolvable by a question (organisation question,
    # condition questions for unverifiable/unclear conditions), so a reviewed set is decisive.
    return {"requirements": reqs, "logic": logic,
            "structured_logic": {"op": "all", "items": kept_items} if kept_items else None,
            "contested": set(), "reviewed": True, "complete": True, "documents": aiset["documents"],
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
        self._force: set = set()          # schemes to re-analyse even after a recent failure
        self._workers = int(os.getenv("YM_EXTRACTION_WORKERS", "4"))

    def init_app(self, app):
        self._app = app

    def _ensure_executor(self):
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=self._workers, thread_name_prefix="ym-extract")
        if self._priority_executor is None:
            # a separate lane so a user waiting on one scheme never queues behind bulk/background work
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
            if sid in self._running:          # already being analysed via the other lane
                return
            self._queued.discard(sid)
            self._running.add(sid)
        try:
            # A provider pause (circuit open after a burst of errors) must not discard queued work:
            # wait for it to recover (up to 30 minutes) before attempting this scheme.
            waited = 0
            while not llm.available() and waited < 1800:
                time.sleep(10)
                waited += 10
            with self._app.app_context():
                try:
                    scheme = M.Scheme.query.get(sid)
                    row = None
                    for attempt in range(3):             # provider outages: wait and try again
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
