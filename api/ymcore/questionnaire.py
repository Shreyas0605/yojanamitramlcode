"""
Unified, context-aware questionnaire generation.

Input: the unresolved requirements of every *Possibly Eligible* scheme (only those whose
answer could change the scheme's classification) and the user's complete snapshot.

A question is generated only if it
  1. corresponds to an unresolved, relevant scheme requirement,
  2. is not already answered (and still fresh) in the profile,
  3. cannot be derived or inferred from existing facts,
  4. applies to the user (dependencies on other answers are honoured),
  5. could change the classification of at least one scheme,
  6. maps to a clear, plain-language question.

Questions are keyed by the underlying attribute, so one answer resolves the requirement
across every scheme that needs it. Derived attributes are asked through their source
(e.g. "Are you a senior citizen?" becomes the date-of-birth question). Stale values become
"confirm" questions and contradictions become "clarify" questions.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from datetime import datetime
from typing import Iterable, List, Literal, Optional

from pydantic import BaseModel, ConfigDict

# Questions that cannot decide eligibility: post-award acknowledgements, submission
# mechanics, and facts only an institution can state. Reviewed line by line on the
# live questionnaire (user 23) before being added here.
_NON_ELIGIBILITY = re.compile(
    r"^\s*(do you agree|do you understand|do you accept|will you|are you willing|"
    r"do you consent|do you acknowledge)\b"
    r"|prescribed format|submission mode|before the stipulated deadline|"
    r"how many proposals will your institute|will the host institute|"
    r"will your institute",
    re.I,
)

# Reviewed rewrites of eligibility conditions that had no question written for them.
# One applicant fact per sentence; thresholds, numbers, names and qualifiers unchanged.
# Keys are the normalized condition text (A.condition_text). See
# deliverables/decisive_questions/CONDITION_AUDIT.md for the per-row decision ledger.
_CONDITION_QUESTIONS: Optional[dict] = None


_AUX_LEAD = re.compile(
    r"(?i)^(is|are|was|were|does|do|did|has|have|had|will|would|can|could|should|must|"
    r"how|what|which|who|when|where|why|has|in|if)\b")


def _is_label_only(text: str) -> bool:
    t = str(text or "")
    words = re.findall(r"[\w'/-]+", t)
    return len(words) <= 9 and not _AUX_LEAD.match(t.strip())


_POST_AWARD = re.compile(
    r"(?i)\b(refrain|adhere|relinquish|conversion of the account|"
    r"free without charging|invitation cards|maintain|submit a certified copy|"
    r"comply with|undertake to|will you opt|will you take the project|"
    r"ensure the commitment|jointly prepared|complete your visits|intimate)\b")
_READINESS = re.compile(r"(?i)\b(upload|uploading|documentation|e-?kyc)\b")


def _strip_label_tail(text: str) -> str:
    """Drop a trailing "— Attribute Label" only when the tail is a label, not prose."""
    t = str(text or "")
    if "—" not in t:
        return t
    head, _, tail = t.rpartition("—")
    if "?" in tail or len(tail.strip()) < 2:
        return t
    return head.rstrip()


def _answer_role(text: str) -> str:
    """What a Yes/No answer to this question means for the scheme.

    eligibility        — a present fact about the applicant that gates the scheme
    readiness          — something the applicant must already hold to apply (document, registration)
    post_award         — an obligation the applicant accepts if selected
    """
    t = str(text or "")
    if _POST_AWARD.search(t):
        return "post_award"
    if _READINESS.search(t):
        return "readiness"
    return "eligibility"


def _repaired_condition_question(quote: str) -> Optional[str]:
    global _CONDITION_QUESTIONS
    if _CONDITION_QUESTIONS is None:
        path = Path(__file__).with_name("condition_questions.json")
        try:
            _CONDITION_QUESTIONS = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _CONDITION_QUESTIONS = {}
    return _CONDITION_QUESTIONS.get(str(quote or "").strip())


# Line-by-line review of the live questionnaire. A null value means the sentence cannot
# decide eligibility (a rule, a future obligation, or a judgement) and is not asked; a
# string replaces the question text after review. Keys are the exact question text.
_QUESTION_REVIEW: Optional[dict] = None


def _reviewed_question(text: str):
    """None = not reviewed; "" = reviewed and not asked; str = reviewed replacement."""
    global _QUESTION_REVIEW
    if _QUESTION_REVIEW is None:
        path = Path(__file__).with_name("question_review.json")
        try:
            _QUESTION_REVIEW = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _QUESTION_REVIEW = {}
    key = str(text or "")
    if key in _QUESTION_REVIEW:
        value = _QUESTION_REVIEW[key]
        return "" if value is None else str(value)
    return None



from . import attributes as A
from . import llm
from .attributes import REGISTRY
from .logic import compare
from .models import M
from .store import Snapshot, display_value

log = logging.getLogger("ymcore.questionnaire")

INPUT_TYPES = {A.BOOL: "yesno", A.ENUM: "choice", A.MULTI: "multi", A.INT: "number", A.FLOAT: "number",
               A.DATE: "date", A.TEXT: "text"}


def question_for(attr: A.Attr, *, kind: str = "ask", snap: Optional[Snapshot] = None, note: str = "") -> dict:
    q = {
        "id": f"q_{attr.id}", "attribute": attr.id, "kind": kind, "text": attr.question,
        "input": INPUT_TYPES.get(attr.type, "text"), "help": attr.help or "", "note": note,
        "unit": attr.unit, "min": attr.min, "max": attr.max, "show_if": None,
        "options": [{"value": o.value, "label": o.label} for o in attr.options] if attr.options else None,
        "allow_skip": True, "schemes": [], "scheme_count": 0, "reasons": [],
    }
    if attr.type == A.BOOL:
        q["options"] = [{"value": True, "label": "Yes"}, {"value": False, "label": "No"}]
    elif attr.type in (A.ENUM, A.MULTI) and not attr.options:
        q["input"], q["options"] = "text", None      # free-form enum: ask as text
    if snap is not None:
        f = snap.get(attr.id)
        if f is not None and f.kind == "explicit":
            q["current_value"] = f.value
            q["current_display"] = display_value(attr, f.value)
            if kind == "confirm":
                q["text"] = f"Is this still correct? {attr.label}: {display_value(attr, f.value)}"
    return q


def _target_for(attr_id: str, snap: Snapshot) -> list:
    """Map an unknown attribute to the (attr, kind, note) questions that can resolve it."""
    attr = REGISTRY.get(attr_id)
    if attr is None:
        return []
    fact = snap.get(attr.id)
    # Never ask about a dependent fact once its parent says it does not apply. Check
    # this before stale/conflict handling: an obsolete answer must not resurrect it.
    for rule, hidden in ((attr.applicable_if, False), (attr.form_hidden_if, True)):
        if not rule:
            continue
        parent = REGISTRY.get(rule["attr"])
        pf = snap.get(rule["attr"])
        if parent is None or pf is None or not pf.usable:
            continue
        result = compare(parent, pf.value, rule.get("op", "eq"), rule.get("value"))
        if result is not None and ((hidden and result is True) or (not hidden and result is False)):
            return []
    # stale values -> confirm the stale source(s)
    if fact is not None and fact.stale:
        if fact.kind == "explicit":
            return [(attr, "confirm", "We last confirmed this a while ago.")]
        out = []
        for e in fact.evidence:
            ef = snap.get(e)
            ea = REGISTRY.get(e)
            if ea is not None and ef is not None and ef.stale and ef.kind == "explicit":
                out.append((ea, "confirm", "We last confirmed this a while ago."))
        return out
    # conflicts -> clarify every explicit attribute involved
    if fact is not None and fact.conflict:
        out = []
        for c in snap.conflicts:
            if attr.id in c.attrs:
                for e in c.attrs:
                    ea, ef = REGISTRY.get(e), snap.get(e)
                    if ea is not None and ea.askable and ea.id not in A.DERIVED_ONLY and (ef is None or ef.kind == "explicit"):
                        out.append((ea, "clarify", c.message))
        return out
    # already answered (or derived/inferred) and still valid: never ask again. If such a fact can't
    # settle a requirement (e.g. free-text district vs a named place), that requirement needs review.
    if fact is not None and fact.usable:
        return []
    if attr.ask_via:
        via = REGISTRY.get(attr.ask_via)
        if via is not None and not snap.known(via.id):
            return _target_for(via.id, snap) if snap.get(via.id) is not None else [(via, "ask", "")]
        # the source is known but doesn't settle it (e.g. "semi-urban" for "rural?"): ask directly
        if attr.id not in A.DERIVED_ONLY and attr.askable:
            return [(attr, "ask", "")]
        return []
    if attr.id in A.DERIVED_ONLY or not attr.askable:
        return []
    return [(attr, "ask", "")]


def build(unresolved: Iterable[dict], snap: Snapshot, *, exclude: Iterable[str] = (), limit: Optional[int] = None,
          include_non_eligibility: bool = False) -> dict:
    """
    `unresolved`: dicts {scheme_id, scheme_name, requirement, attribute} for relevant unknowns.
    Returns {"questions": [...], "total_candidates": n, "deferred": n}.
    """
    exclude = {REGISTRY.resolve(e) for e in exclude}
    by_attr: dict[str, dict] = {}
    for u in unresolved:
        req = u["requirement"]
        if req.get('audience_deferred'):
            for parent, kind, note in _target_for('applies_as_organisation', snap):
                if parent.id in exclude:
                    continue
                slot = by_attr.setdefault(parent.id, {
                    'attr': parent, 'kind': kind, 'note': note,
                    'schemes': {}, 'reasons': []})
                slot['schemes'][u['scheme_id']] = u['scheme_name']
            continue
        if (req.get("questionable") is False or
                (req.get("question_audience") == "organization" and
                 REGISTRY.resolve(u.get("attribute", "")) != "applies_as_organisation" and
                 snap.lookup("applies_as_organisation") != (True, True)) or
                not req.get("askable", True) or not req.get("user_answerable", True)):
            continue
        for attr, kind, note in _target_for(u["attribute"], snap):
            if attr.id in exclude:
                continue
            slot = by_attr.get(attr.id)
            if slot is None:
                slot = by_attr[attr.id] = {"attr": attr, "kind": kind, "note": note, "schemes": {}, "reasons": []}
            elif kind == "clarify" and slot["kind"] != "clarify":
                slot["kind"], slot["note"] = kind, note
            slot["schemes"][u["scheme_id"]] = u["scheme_name"]
            if req.get("exclusion_form"):
                slot["exclusion"] = True
            if req.get('condition_question_override'):
                slot.setdefault('condition_question_overrides', set()).add(req['condition_question_override'])
            if u.get("requirement", {}).get("subject") == "child":
                slot["child_requirement"] = True
            desc = req.get("description")
            if desc and desc not in slot["reasons"] and len(slot["reasons"]) < 4:
                slot["reasons"].append(desc)

    # Resolve dependencies in order. A dependent question stays in the list, gated by `show_if`,
    # and its parent is asked too (the client hides it until the parent answer makes it apply).
    def _gate(rule, hidden):
        op = rule.get("op", "eq")
        if hidden and op == "eq":        # hidden when parent == value -> shown when it differs
            op = "ne"
        return {"attribute": rule["attr"], "op": op, "value": rule.get("value")}

    for aid in list(by_attr):
        attr = by_attr[aid]["attr"]
        for rule, hidden in ((attr.applicable_if, False), (attr.form_hidden_if, True)):
            if not rule:
                continue
            parent_id = rule["attr"]
            if snap.known(parent_id):
                continue
            parent = REGISTRY.get(parent_id)
            if parent is None or parent_id in exclude:
                by_attr.pop(aid, None)
                break
            p = by_attr.setdefault(parent_id, {"attr": parent, "kind": "ask", "note": "", "schemes": {}, "reasons": []})
            p["schemes"].update(by_attr[aid]["schemes"])
            by_attr[aid]["show_if"] = _gate(rule, hidden)
            break

    # A child-specific condition needs a child-count answer first. The profile form already
    # records zero children for profiles where its child fields are hidden (e.g. Single).
    for aid, slot in list(by_attr.items()):
        if not slot.get("child_requirement") or aid == "num_children":
            continue
        attr = slot["attr"]
        prompt = f"{attr.id} {attr.label} {attr.question}".lower()
        # Questions that directly ask whether the applicant has a child already establish
        # child presence; don't ask a redundant count first.
        if any(term in prompt for term in ("has_child", "has_daughter", "has_son", "have a child",
                                            "have a daughter", "have a son")):
            continue
        fact = snap.get("num_children")
        if fact is not None and fact.usable:
            if fact.value == 0:
                by_attr.pop(aid, None)
            continue
        parent = REGISTRY.get("num_children")
        if parent is None or "num_children" in exclude:
            continue
        p = by_attr.setdefault("num_children", {"attr": parent, "kind": "ask", "note": "",
                                                  "schemes": {}, "reasons": []})
        p["schemes"].update(slot["schemes"])
        slot["show_if"] = {"attribute": "num_children", "op": "gt", "value": 0}

    def weight(slot):
        return (0 if slot["kind"] == "clarify" else 1, -len(slot["schemes"]))

    ordered = sorted(by_attr.values(), key=weight)
    chosen, chosen_ids = [], set()
    for slot in ordered:
        if limit is not None and len(chosen) >= limit:
            break
        sif = slot.get("show_if")
        if sif and sif["attribute"] not in chosen_ids:
            parent = by_attr.get(sif["attribute"])
            if parent is not None and parent['attr'].id not in chosen_ids:
                chosen.append(parent)
                chosen_ids.add(parent["attr"].id)
        if slot['attr'].id not in chosen_ids:
            chosen.append(slot)
            chosen_ids.add(slot["attr"].id)

    # `chosen` already places each parent before its dependent child
    final = chosen

    questions = []
    seen_texts = {}
    suppressed_non_eligibility = 0
    for slot in final:
        q = question_for(slot["attr"], kind=slot["kind"], snap=snap, note=slot["note"])
        if slot["attr"].category == "condition" and slot["reasons"] and not slot.get("exclusion"):
            existing = slot.get("condition_question_overrides") or set()
            if not existing or all(str(o or "").strip().lower().startswith("do you meet this requirement")
                                   for o in existing):
                repaired = _repaired_condition_question(A.condition_text(slot["reasons"][0]))
                if repaired:
                    slot["condition_question_overrides"] = {repaired}
        if slot["attr"].category == "condition" and slot["reasons"]:
            overrides = slot.get('condition_question_overrides') or set()
            # No written question exists for this condition: it is asked in the
            # scheme's own words below, so every scheme can resolve.
            quote = A.condition_text(slot["reasons"][0])
            if slot.get("exclusion"):
                # the scheme text describes who is EXCLUDED: "Yes" means the exclusion applies
                q["text"] = f"Does this apply to you? “{quote}”"
                q["help"] = ("This is an exclusion in the scheme rules: answer Yes if it describes you (the scheme "
                             "then does not apply to you). Your answer is saved and re-used for the same condition.")
            else:
                # a scheme condition asked directly, in the scheme's own words: "Yes" means the user meets it
                q["text"] = f"Do you meet this requirement? “{quote}”"
                q["help"] = ("Answer Yes only if this is true for you. Your answer is saved and re-used for every "
                             "scheme with the same condition.")
            overrides = slot.get('condition_question_overrides') or set()
            if len(overrides) == 1:
                q['text'] = next(iter(overrides))
            q['source_condition_text'] = quote
        q["show_if"] = slot.get("show_if")
        q["text"] = _strip_label_tail(q.get("text"))
        reviewed = _reviewed_question(q.get("text"))
        if reviewed == "":
            continue
        if reviewed:
            q["text"] = reviewed
        if _is_label_only(q.get("text")):
            continue
        q["answer_role"] = _answer_role(q.get("text"))
        if not include_non_eligibility and q["answer_role"] != "eligibility":
            # Only questions that can change a scheme's eligibility are asked by
            # default. Readiness / post-award items stay reachable with
            # include_non_eligibility=True and are counted, not silently dropped.
            suppressed_non_eligibility += 1
            continue
        if _NON_ELIGIBILITY.search(str(q.get("text") or "")):
            # Procedural, acknowledgement or institutional questions cannot decide
            # the applicant's eligibility: they are not asked.
            continue
        text_key = " ".join(str(q.get("text") or "").lower().split())
        if text_key and text_key in seen_texts:
            # The same question is already asked: fold this slot's schemes into it
            # instead of asking the applicant the identical question twice.
            kept, ids = seen_texts[text_key]
            for sid, name in slot["schemes"].items():
                if sid in ids:
                    continue
                ids.add(sid)
                if len(kept["schemes"]) < 8:
                    kept["schemes"].append({"id": sid, "name": name})
            kept["scheme_count"] = len(ids)
            continue
        q["schemes"] = [{"id": sid, "name": name} for sid, name in list(slot["schemes"].items())[:8]]
        q["scheme_count"] = len(slot["schemes"])
        q["reasons"] = slot["reasons"]
        questions.append(q)
        if text_key:
            seen_texts[text_key] = (q, set(slot["schemes"]))
    return {"questions": questions, "total_candidates": len(by_attr),
            "deferred": max(0, len(by_attr) - len(final)),
            "suppressed_non_eligibility": suppressed_non_eligibility}


# --------------------------------------------------------------------------- #
# Semantic consolidation of dynamic attributes
# --------------------------------------------------------------------------- #
class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


class PairVerdict(_Base):
    a: str
    b: str
    equivalent: bool
    reason: str = ""


class PairOut(_Base):
    verdicts: List[PairVerdict]


def _pair_key(a: str, b: str) -> str:
    x, y = sorted([a, b])
    return f"{x}|{y}"


def _tok(s: str) -> set:
    """Crude stems (first 5 letters) so that e.g. 'certificate' / 'certified' and 'hold' / 'holds' meet."""
    stop = {"the", "a", "an", "of", "you", "do", "are", "your", "in", "or", "and", "to", "is", "with", "have", "has",
            "any", "for", "from", "by", "as", "on", "at", "x", "their", "them", "this", "that", "valid", "currently",
            "been", "be", "who", "which", "what", "registered"}
    import re
    return {w[:5] for w in re.sub(r"[^a-z0-9]+", " ", s.lower()).split() if w not in stop and len(w) > 1}


def consolidate(attr_ids: Iterable[str], max_pairs: int = 20) -> dict:
    """
    Ask the LLM whether similar-looking dynamic attributes mean exactly the same thing and
    merge them when they do. Decisions are remembered. Returns {merged_id: canonical_id}.
    """
    attrs = [REGISTRY.get(a) for a in set(attr_ids)]
    attrs = [a for a in attrs if a is not None and a.dynamic]
    if len(attrs) < 2:
        return {}
    pairs = []
    for i in range(len(attrs)):
        for j in range(i + 1, len(attrs)):
            a, b = attrs[i], attrs[j]
            if a.type != b.type or a.id == b.id:
                continue
            ta, tb = _tok(a.label + " " + a.question), _tok(b.label + " " + b.question)
            # cheap candidate filter only — the actual equivalence decision is the LLM's, and is strict
            if not ta or not tb or len(ta & tb) / len(ta | tb) < 0.34:
                continue
            pairs.append((a, b))
    if not pairs:
        return {}
    keys = [_pair_key(a.id, b.id) for a, b in pairs]
    decided = {p.pair_key: p for p in M.AttributePair.query.filter(M.AttributePair.pair_key.in_(keys)).all()}
    todo = [(a, b) for (a, b), k in zip(pairs, keys) if k not in decided][:max_pairs]
    merges = {}
    if todo and llm.available():
        lines = [f"- a: {a.id} — \"{a.question}\"\n  b: {b.id} — \"{b.question}\"" for a, b in todo]
        prompt = ("Decide for each pair whether the two questions ask for EXACTLY the same fact about a person, so that "
                  "one answer is always valid for both. Similar but materially different facts (e.g. different "
                  "certificates, different trades, different time periods, different family members) are NOT equivalent.\n\n"
                  + "\n".join(lines) +
                  "\n\nReturn JSON: {\"verdicts\": [{\"a\": id, \"b\": id, \"equivalent\": true|false, \"reason\": \"...\"}]}")
        try:
            res = llm.generate_json(system="You are a careful data-modelling assistant. Answer with JSON only.",
                                    prompt=prompt, schema=PairOut, purpose="attribute_consolidation", max_tokens=2500)
            valid = {_pair_key(a.id, b.id) for a, b in todo}
            for v in res.data.verdicts:
                k = _pair_key(v.a, v.b)
                if k not in valid or k in decided:
                    continue
                row = M.AttributePair(pair_key=k, equivalent=bool(v.equivalent), reason=v.reason[:500],
                                      provider=res.provider, decided_at=datetime.utcnow())
                M.db.session.add(row)
                decided[k] = row
            M.db.session.commit()
        except llm.LLMUnavailable as e:
            log.info("consolidation skipped: %s", e)
    for (a, b), k in zip(pairs, keys):
        p = decided.get(k)
        if p is None or not p.equivalent:
            continue
        ra, rb = REGISTRY.resolve(a.id), REGISTRY.resolve(b.id)
        if ra == rb:
            continue
        canonical, member = sorted([ra, rb])  # deterministic choice
        d = M.AttributeDefinition.query.get(member)
        if d is not None and not d.merged_into:
            d.merged_into = canonical
            REGISTRY.set_alias(member, canonical)
            merges[member] = canonical
    if merges:
        M.db.session.commit()
    return merges
