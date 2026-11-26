"""
Evidence-checked contextual inference.

Given everything known about a user, the LLM may *establish* the value of an unknown
attribute only when it follows with certainty from specific facts (e.g. current_course =
"B.Tech Computer Science" establishes x_enrolled_in_technical_degree = true). Each
established value must cite the facts it relies on; the citation is verified, and the
result is cached against a fingerprint of exactly those facts, so it is automatically
discarded when any of them change. Inferred values are never stored as confirmed
attributes — they live in ym_inference and are shown to the user as "inferred".
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from . import attributes as A
from . import llm
from .attributes import REGISTRY, InvalidValue, normalize
from .logic import NOT_APPLICABLE, Interval
from .models import M
from .store import Snapshot, display_value, evidence_fingerprint

log = logging.getLogger("ymcore.inference")

MAX_TARGETS_PER_CALL = 35
MIN_FACTS = 3
# Facts that are personal and must never be guessed from other facts.
NEVER_INFER = {"date_of_birth", "age", "gender", "social_category", "religion", "annual_income",
               "annual_family_income", "is_citizen", "marital_status", "state", "is_disabled",
               "disability_percentage", "num_children", "num_daughters", "num_sons", "loan_default_history",
               "is_income_tax_payer", "family_member_income_tax_payer", "is_pregnant"}


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Item(_Base):
    attribute: str
    status: Literal["established", "unknown"]
    value: Any = None
    certainty: Literal["certain", "likely", "unknown"] = "unknown"
    evidence: List[str] = []
    reasoning: str = Field(default="", max_length=600)


class Out(_Base):
    results: List[Item]


class Check(_Base):
    attribute: str
    verdict: Literal["certain", "not_certain"] = "not_certain"


class CheckOut(_Base):
    verdicts: List[Check]


def _verify(claims: list, facts_text: str) -> set:
    """Independent second opinion: which claims NECESSARILY follow from the facts alone?"""
    lines = [f"- {c['attribute']}: \"{c['question']}\" -> {c['value']!r}  (claimed because: {c['reasoning']}; "
             f"based on: {', '.join(c['evidence'])})" for c in claims]
    prompt = ("KNOWN FACTS ABOUT A PERSON\n" + facts_text + "\n\nCLAIMS MADE FROM THESE FACTS\n" + "\n".join(lines) +
              "\n\nFor each claim answer \"certain\" ONLY if it necessarily follows from the listed facts alone — no "
              "assumptions about what is typical or likely. Otherwise answer \"not_certain\".\n"
              "Return JSON: {\"verdicts\": [{\"attribute\": id, \"verdict\": \"certain\"|\"not_certain\"}]}")
    try:
        res = llm.generate_json(system=SYSTEM, prompt=prompt, schema=CheckOut, purpose="inference_check",
                                max_tokens=1500, timeout=90)
    except llm.LLMUnavailable:
        return set()
    return {v.attribute for v in res.data.verdicts if v.verdict == "certain"}


SYSTEM = ("You determine facts about a person strictly from facts already known about them. You never guess, "
          "never use stereotypes, and never assume anything about gender, caste, religion, region or income. "
          "You answer with a single JSON object only.")


def _fact_lines(snap: Snapshot) -> list:
    lines = []
    for k, f in sorted(snap.facts.items()):
        if not f.usable or f.kind == "inferred":
            continue
        a = REGISTRY.get(k)
        if a is None:
            continue
        if f.value is NOT_APPLICABLE:
            disp = "not applicable"
        elif isinstance(f.value, Interval):
            disp = f"between ₹{int(f.value.lo):,} and " + (f"₹{int(f.value.hi):,}" if f.value.hi else "unbounded")
        else:
            disp = display_value(a, f.value)
        lines.append(f"{k} = {disp}   ({a.label}; {f.kind})")
    return lines


def candidates(snap: Snapshot, attr_ids) -> list:
    out = []
    for aid in attr_ids:
        a = REGISTRY.get(aid)
        if a is None or a.id in NEVER_INFER or a.category == "condition" or snap.get(a.id) is not None:
            continue
        # Only scheme-specific custom facts are inferred. Built-in facts (is_unemployed, is_farmer, ...)
        # have explicit, reviewed derivation rules; an LLM must not stretch them (live testing showed
        # "student => unemployed" being claimed as certain, which is not true for many schemes).
        if a.dynamic or a.inferable:
            out.append(a)
    return out


def _cached(user_id: int, attr_ids: list) -> dict:
    if not attr_ids:
        return {}
    rows = M.Inference.query.filter(M.Inference.user_id == user_id, M.Inference.attr_id.in_(attr_ids)).all()
    return {r.attr_id: r for r in rows}


def infer(user, snap: Snapshot, attr_ids, *, max_calls: int = 2) -> dict:
    """
    Try to establish unknown attributes. Returns {attr_id: value} for newly established values.
    Cached 'unknown' results are reused while the profile fingerprint is unchanged.
    """
    targets = candidates(snap, attr_ids)
    if not targets or len(_fact_lines(snap)) < MIN_FACTS:
        return {}
    cache = _cached(user.id, [a.id for a in targets])
    todo = []
    for a in targets:
        row = cache.get(a.id)
        if row is not None and row.status == "unknown" and row.fingerprint == snap.fingerprint:
            continue
        if row is not None and row.status == "inferred":
            ev = json.loads(row.evidence_json or "[]")
            if evidence_fingerprint(snap.facts, ev) == row.fingerprint:
                continue  # still valid (snapshot will already contain it)
        todo.append(a)
    if not todo or not llm.available():
        return {}

    facts_text = "\n".join(_fact_lines(snap))
    known_ids = {k for k, f in snap.facts.items() if f.usable and f.kind != "inferred"}
    established: dict = {}
    for i in range(0, min(len(todo), MAX_TARGETS_PER_CALL * max_calls), MAX_TARGETS_PER_CALL):
        batch = todo[i:i + MAX_TARGETS_PER_CALL]
        tlines = []
        for a in batch:
            opts = f" options: {', '.join(a.option_values())}" if a.options else ""
            tlines.append(f"- {a.id} ({a.type}{opts}): {a.question}")
        prompt = (
            "KNOWN FACTS ABOUT THE PERSON (attribute = value)\n" + facts_text +
            "\n\nUNKNOWN ATTRIBUTES\n" + "\n".join(tlines) +
            "\n\nFor each unknown attribute decide whether its value FOLLOWS WITH CERTAINTY from the known facts."
            "\n- status \"established\" only when the facts logically settle it (certainty \"certain\"). Example: "
            "current_course = B.Tech Computer Science establishes 'enrolled in an engineering/technical degree' = true;"
            " occupation = Student establishes 'works as a fisherman for a living' = false."
            "\n- If it is only likely, or the facts do not address it, use status \"unknown\"."
            "\n- evidence: the attribute ids of the known facts you relied on (must be from the list above)."
            "\n- value: true/false for bool; an option value for enum; a number for numeric types."
            "\nReturn JSON: {\"results\": [{\"attribute\": id, \"status\": \"established\"|\"unknown\", \"value\": ..., "
            "\"certainty\": \"certain\"|\"likely\"|\"unknown\", \"evidence\": [ids], \"reasoning\": \"one sentence\"}]}"
        )
        try:
            res = llm.generate_json(system=SYSTEM, prompt=prompt, schema=Out, purpose="contextual_inference",
                                    max_tokens=4000, timeout=90)
        except llm.LLMUnavailable as e:
            log.info("inference unavailable: %s", e)
            break
        by_id = {it.attribute: it for it in res.data.results}
        now = datetime.utcnow()
        proposals = {}
        for a in batch:
            it = by_id.get(a.id)
            if it is not None and it.status == "established" and it.certainty == "certain":
                ev = [REGISTRY.resolve(e) for e in it.evidence if REGISTRY.resolve(e) in known_ids]
                try:
                    value = normalize(a, it.value)
                except InvalidValue:
                    value = None
                if ev and value is not None and it.reasoning.strip():
                    proposals[a.id] = {"attribute": a.id, "question": a.question, "value": value,
                                       "evidence": ev, "reasoning": it.reasoning.strip()}
        confirmed = _verify(list(proposals.values()), facts_text) if proposals else set()
        for a in batch:
            status, value, ev, why = "unknown", None, [], ""
            p = proposals.get(a.id)
            if p is not None and a.id in confirmed:
                status, value, ev, why = "inferred", p["value"], p["evidence"], p["reasoning"]
            fp = evidence_fingerprint(snap.facts, ev) if status == "inferred" else snap.fingerprint
            row = cache.get(a.id) or M.Inference(user_id=user.id, attr_id=a.id)
            row.status, row.value_json = status, json.dumps(value) if status == "inferred" else None
            row.evidence_json, row.explanation = json.dumps(ev), why
            row.fingerprint, row.provider, row.created_at = fp, res.provider, now
            M.db.session.add(row)
            if status == "inferred":
                established[a.id] = value
        M.db.session.commit()
    return established
