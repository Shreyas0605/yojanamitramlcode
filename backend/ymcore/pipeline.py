"""
Orchestration of the complete eligibility pipeline.

    snapshot (latest persisted attributes)
      -> deterministic evaluation of every active scheme (structured + reviewed requirements)
      -> full-text requirement extraction for candidate schemes (cached per scheme text)
      -> evidence-checked inference for unknown attributes
      -> classification: eligible / possible / ineligible
      -> unified questionnaire for the possible schemes
      -> persisted MatchRun (re-used only while profile + requirement fingerprints match)

Find My Matches, scheme details, and the Instant Strict Audit all run through this module,
so there is exactly one source of truth for user information and eligibility.
"""
from __future__ import annotations

import difflib
import html
import hashlib
import json
import logging
import os
import re
import threading
import time
from html.parser import HTMLParser
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Iterable, Optional

from . import attributes as A
from . import decisiveness as D
from . import deepseek_archive, extraction, inference, llm, questionnaire, segment, store
from .attributes import REGISTRY, STATIC
from .logic import (MET, NA, NOT_MET, UNKNOWN, ReqOutcome, evaluate_requirement, evaluate_tree,
                    failing_requirements, relevant_unknowns, NOT_APPLICABLE, Interval)
from .models import M
from .structured import build_structured

log = logging.getLogger("ymcore.pipeline")

# Unparsed rules surface as "Do you meet this requirement? “<guideline text>”".
# That is the rule quoted back, not an answerable fact about the applicant.
_UNPARSED_RULE = re.compile(r"^\s*do you meet this requirement\?", re.I)

ELIGIBLE, POSSIBLE, INELIGIBLE = "eligible", "possible", "ineligible"
NOISY_FIELDS = {"occupation", "social_category", "education_level", "residence_area", "marital_status",
                "is_student", "state", "gender"}
NOISY_FLAGS = {"is_farmer", "is_government_employee", "is_unemployed", "is_self_employed", "is_construction_worker",
               "is_fisherman", "is_artisan", "is_weaver", "is_daily_wage_worker", "is_ews", "is_artist"}


# --------------------------------------------------------------------------- #
# Scheme index
# --------------------------------------------------------------------------- #
@dataclass
class Entry:
    id: int
    name: str
    category: str
    description: str
    benefits: str
    link: str
    states: set
    structured: dict
    text_hash: str
    aiset: Optional[dict]
    effective: dict
    review_failed: bool = False


class SchemeIndex:
    def __init__(self):
        self._lock = threading.RLock()
        self._entries: dict[int, Entry] = {}
        self._sig = None
        self._built_at = 0.0

    @staticmethod
    def _signature():
        S, C, RS = M.Scheme, M.Condition, M.SchemeRequirementSet
        q = M.db.session.query
        return (q(M.db.func.count(S.id)).filter(S.is_active.is_(True)).scalar(),
                q(M.db.func.max(S.id)).scalar(), q(M.db.func.count(C.id)).scalar(),
                q(M.db.func.max(RS.id)).scalar(), q(M.db.func.count(RS.id)).scalar(),
                deepseek_archive.signature())

    def signature(self) -> str:
        """Content fingerprint of everything that decides eligibility (scheme texts, conditions,
        requirement sets, merged attributes). Stored with each MatchRun so a stale run is never
        served as current."""
        return getattr(self, "_content_sig", "") or "empty"

    def _recompute_content_sig(self):
        h = hashlib.sha256()
        h.update(b'ymcore-effective-rules-v2;')
        referenced_attributes = set()

        def remember(req):
            if not isinstance(req, dict):
                return
            if req.get('attribute'):
                referenced_attributes.add(req['attribute'])
            remember(req.get('applies_when'))
            for component in ((req.get('profile_components') or []) +
                              (req.get('sufficient_profile_conditions') or []) + (req.get('fallback_met_if') or [])):
                remember(component)

        for sid in sorted(self._entries):
            e = self._entries[sid]
            h.update(f"{sid}:{e.text_hash}:{e.effective.get('set_id')}:{int(e.review_failed)};".encode())
            effective = {key: e.effective.get(key) for key in
                         ('requirements', 'logic', 'structured_logic', 'complete', 'reviewed', 'notes')}
            effective['archive_review'] = {key: (e.aiset or {}).get(key) for key in
                                         ('review_only', 'review_required_ka', 'scope')}
            h.update(json.dumps(effective, sort_keys=True, default=str).encode())
            for req in e.effective.get('requirements', {}).values():
                remember(req)
        for aid in sorted(referenced_attributes):
            definition = REGISTRY.get(aid)
            if definition is not None:
                h.update(json.dumps(asdict(definition), sort_keys=True, default=str).encode())
        h.update(json.dumps(sorted(REGISTRY._alias_of.items())).encode())
        self._content_sig = h.hexdigest()[:32]

    def invalidate(self):
        with self._lock:
            self._sig = None

    def ensure(self) -> dict:
        sig = self._signature()
        with self._lock:
            fresh = self._entries and self._sig is not None and time.time() - self._built_at < 3600
            if fresh and sig == self._sig:
                return self._entries
            if (fresh and sig[:3] == self._sig[:3] and sig[5:] == self._sig[5:]
                    and (sig[3] or 0) >= (self._sig[3] or 0) and sig[4] >= self._sig[4]):
                # only new requirement sets: refresh just the affected schemes
                last = self._sig[3] or 0
                RS = M.SchemeRequirementSet
                ids = {r.scheme_id for r in RS.query.filter(RS.id > last).with_entities(RS.scheme_id).all()}
                self.refresh_schemes(ids)
                self._sig = sig
                return self._entries
            store.refresh_registry(force=True)
            self._entries = self._build()
            self._sig = sig
            self._built_at = time.time()
            self._recompute_content_sig()
            return self._entries

    def refresh_schemes(self, scheme_ids: Iterable[int]):
        """Rebuild specific entries (e.g. after an extraction finished)."""
        ids = [i for i in scheme_ids if i]
        if not ids:
            return
        store.refresh_registry(force=True)
        schemes = M.Scheme.query.filter(M.Scheme.id.in_(ids)).all()
        conds = {}
        for c in M.Condition.query.filter(M.Condition.scheme_id.in_(ids)).all():
            conds.setdefault(c.scheme_id, []).append(c)
        sets = {}
        for r in M.SchemeRequirementSet.query.filter(M.SchemeRequirementSet.scheme_id.in_(ids)).order_by(M.SchemeRequirementSet.id).all():
            sets.setdefault(r.scheme_id, []).append(r)
        fresh = {s.id: self._entry(s, conds.get(s.id, []), sets.get(s.id, [])) for s in schemes if s.is_active}
        with self._lock:
            entries = dict(self._entries)        # copy-on-write: readers iterate a stable dict
            for s in schemes:
                if s.id in fresh:
                    entries[s.id] = fresh[s.id]
                else:
                    entries.pop(s.id, None)
            self._entries = entries
            self._sig = self._signature()
            self._recompute_content_sig()

    def _entry(self, s, conds, rows) -> Entry:
        """`rows`: this scheme's requirement-set rows (oldest first)."""
        norm_name = lambda v: re.sub(r"[^a-z0-9]+", " ", v.lower()).strip()
        structured = build_structured(s.id, conds)
        th = extraction.text_hash(s, conds)
        current = [r for r in (rows or []) if r.text_hash == th]
        # A complete DeepSeek archive result is authoritative for this exact scheme
        # text. Otherwise keep the established DB rule-set selection unchanged.
        ok = None
        aiset = deepseek_archive.complete_for(s.id, th)
        # Test fixtures, imports, and manually-created schemes can reuse an ID
        # that exists in an offline package.  Never apply a package row to a
        # different live scheme merely because the numeric IDs collide.
        if aiset is not None:
            archived_name = str(aiset.get("scheme_name") or "").strip()
            live_name = str(s.name or "").strip()
            if archived_name and live_name and norm_name(archived_name) != norm_name(live_name):
                aiset = None
        if aiset is None:
            # the latest complete analysis wins; otherwise the latest incomplete one (shown, never decisive)
            ok = next((r for r in reversed(current) if r.status == "ok"), None) or \
                next((r for r in reversed(current) if r.status == "incomplete"), None)
            aiset = extraction.parse_set(ok) if ok is not None else None
        # analysis has failed repeatedly: labelled as such (summary data can reject, never confirm)
        failed = aiset is None and ok is None and sum(1 for r in current if r.status == "failed") >= 2
        eff = extraction.combine(structured, aiset)
        # Apply the same semantic/profile normalization to structured DB
        # requirements that do not have a corrected archive payload. This
        # prevents older batches from reintroducing duplicate profile prompts
        # or generic benefit/process statements.
        for rid, rq in list(eff.get("requirements", {}).items()):
            if isinstance(rq, dict):
                rq['_question_scheme_id'] = s.id
                rq.setdefault("description", rq.get("condition_text") or rq.get("evidence") or str(rid))
                eff["requirements"][rid] = deepseek_archive._normalize_profile_requirement(rq)
        _park_reviewed_expanded_headers(eff)
        if s.id == 975 and norm_name(s.name or '') == norm_name('AICTE-Margdarshan scheme'):
            reqs = eff.get('requirements', {})
            mentor = A.condition_text(reqs.get('R1', {}).get('description', '')).casefold()
            mentee = A.condition_text(reqs.get('R5', {}).get('description', '')).casefold()
            if (mentor == 'mi institution must be approved by aicte unless it is a central funded institution' and
                    mentee == 'mbi must be an aicte approved institute'):
                rid = '__reviewed_institution_applicant__'
                reqs[rid] = dict(extraction.ORG_REQUIREMENT, id=rid,
                                 description='Applicant must be a mentor or mentee institution',
                                 source='reviewed_applicant_context', evidence='R1: Mentor Institute; R5: Mentee Beneficiary Institute')
                eff['logic'] = {'op': 'all', 'items': [rid, eff['logic']]}
        _set_required_organization_context(eff)
        # Older/ML-produced packages sometimes placed document checklists and
        # application steps in the eligibility array.  Keep those records for
        # display, but never let them participate in deterministic eligibility
        # or become Yes/No questionnaire questions.
        parked = set()
        docs = list(eff.get("documents") or [])
        process = list(eff.get("application_process") or [])
        for rid, rq in eff.get("requirements", {}).items():
            kind = rq.get("non_eligibility_kind") if isinstance(rq, dict) else None
            if kind == "document":
                parked.add(rid)
                if not any(isinstance(d, dict) and d.get("id") == rid for d in docs):
                    docs.append({"id": rid, "name": rq.get("description", rid),
                                 "mandatory": bool(rq.get("mandatory_original", True))})
            elif kind == "process":
                parked.add(rid)
                process.append(rq.get("description", rid))
            elif kind in {"benefit", "information"}:
                parked.add(rid)
        if parked:
            keep = set(eff["requirements"]) - parked
            eff["logic"] = extraction.prune_tree(eff.get("logic"), keep) or {"op": "all", "items": []}
            if eff.get("structured_logic"):
                eff["structured_logic"] = extraction.prune_tree(eff["structured_logic"], keep)
            eff["documents"] = docs
            eff["application_process"] = process
        states = set()
        for rq in structured["requirements"].values():
            if rq["attribute"] == "state" and rq["operator"] in ("eq", "in") and rq.get("mandatory"):
                v = rq["value"]
                states |= set(v if isinstance(v, list) else [v])
        desc = segment.clean(s.description or "")
        return Entry(s.id, segment.clean(s.name or ""), segment.clean(s.category or ""), desc[:400], segment.html_to_text(s.benefits or "")[:300],
                     s.application_link or "", states, structured, th, aiset, eff, failed)

    def _build(self) -> dict:
        t0 = time.time()
        schemes = M.Scheme.query.filter(M.Scheme.is_active.is_(True)).all()
        conds: dict[int, list] = {}
        for c in M.Condition.query.all():
            conds.setdefault(c.scheme_id, []).append(c)
        sets: dict[int, list] = {}
        for r in M.SchemeRequirementSet.query.order_by(M.SchemeRequirementSet.id).all():
            sets.setdefault(r.scheme_id, []).append(r)
        out = {}
        for s in schemes:
            try:
                out[s.id] = self._entry(s, conds.get(s.id, []), sets.get(s.id, []))
            except Exception as e:  # a single bad scheme must never break matching
                log.warning("scheme %s skipped in index: %s", s.id, e)
        log.info("scheme index built: %d schemes in %.2fs", len(out), time.time() - t0)
        return out


INDEX = SchemeIndex()


def install_invalidation_hooks(db):
    """Invalidate the scheme index whenever schemes or their conditions change (admin edits, scraper approvals)."""
    from sqlalchemy import event

    def _before_flush(session, flush_context, instances):
        for obj in list(session.new) + list(session.dirty) + list(session.deleted):
            if isinstance(obj, (M.Scheme, M.Condition)):
                session.info["ym_schemes_changed"] = True
                return

    def _after_commit(session):
        if session.info.pop("ym_schemes_changed", False):
            INDEX.invalidate()

    sess = db.session
    target = sess.session_factory if hasattr(sess, "session_factory") else sess
    if not getattr(target, "_ym_hooks", False):
        event.listen(target, "before_flush", _before_flush)
        event.listen(target, "after_commit", _after_commit)
        target._ym_hooks = True


# --------------------------------------------------------------------------- #
# Evaluation
# --------------------------------------------------------------------------- #
def _fact_brief(snap: store.Snapshot, attr_id: str) -> Optional[dict]:
    f = snap.get(attr_id)
    if f is None:
        return None
    a = REGISTRY.get(f.attr)
    if f.value is NOT_APPLICABLE:
        disp = "Not applicable"
    elif isinstance(f.value, Interval):
        disp = f"₹{int(f.value.lo):,} – " + (f"₹{int(f.value.hi):,}" if f.value.hi else "above")
    else:
        disp = store.display_value(a, f.value)
    return {"attribute": f.attr, "label": a.label if a else f.attr, "display": disp, "kind": f.kind,
            "source": f.source, "stale": f.stale, "conflict": f.conflict, "explanation": f.explanation}


def _blocking_reason(req: dict, outcome: ReqOutcome, snap: store.Snapshot, description: str,
                     *, answered_condition: bool = False) -> str:
    # Keep every rejection explanation consistent and avoid exposing/echoing a
    # particular saved profile value. The requirement text remains the evidence.
    condition = description.rstrip(".").strip()
    return f"Your saved profile does not meet this eligibility requirement: “{condition}”."


def is_verbatim_condition(rq: dict) -> bool:
    """Requirements that are always asked verbatim (no profile fact can settle them)."""
    return (rq.get("attribute") in (extraction.CONDITION_ATTR, "__unverified__") or bool(rq.get("condition"))
            or rq.get("nature") == "subjective" or not rq.get("user_answerable", True))


def condition_key(rq: dict) -> str:
    text = rq.get("condition_text") or rq.get("description") or ""
    if (rq.get('_question_scheme_id') and
            (re.search(r'\b(?:this|the) scheme\b|\bsame purpose\b|\b(?:this|the same) course\b', text, re.I) or
             str(rq.get('applies_when_text') or '').strip().casefold() == 'claim')):
        text += '\n[scheme context: ' + str(rq['_question_scheme_id']) + ']'
    if rq.get('condition_answer_semantics'):
        text += '\n[answer contract: ' + rq['condition_answer_semantics'] + ']'
    return A.condition_attr_id(text, bool(rq.get("exclusion_form")))


def _set_required_organization_context(effective: dict):
    """Ask the shared role gateway before details of an organisation-only scheme.

    An identity nested in OR is not sufficient: an individual may qualify
    through another route. Only an unconditional identity required by AND
    establishes this context for the rest of the scheme's questions.
    """
    reqs = effective.get('requirements', {})

    def requires_organization(node):
        if isinstance(node, str) or (isinstance(node, dict) and 'req' in node):
            rid = node if isinstance(node, str) else node['req']
            req = reqs.get(rid, {})
            context = str(req.get('applies_when_text') or '').strip().casefold()
            return bool(req.get('mandatory', True) and not req.get('applies_when') and context in {'', 'any'} and
                        (req.get('requires_organization_applicant') or
                         (req.get('attribute') == 'applies_as_organisation' and req.get('operator') == 'is_true'
                          and not req.get('negate'))))
        if isinstance(node, dict) and node.get('op') == 'all':
            return any(requires_organization(child) for child in node.get('items') or [])
        return False

    if requires_organization(effective.get('logic')) or requires_organization(effective.get('structured_logic')):
        for req in reqs.values():
            if req.get('attribute') != 'applies_as_organisation':
                req['question_audience'] = 'organization'


def _park_reviewed_expanded_headers(effective: dict):
    """Keep the reviewed four-way entrepreneurship gate, not its repeated heading.

    This is an explicit source reconciliation, not a general permission to
    discard criteria headings whenever an unrelated OR happens to exist.
    """
    reqs = effective.get('requirements', {})
    expected = {
        'R2': 'training_or_experience_or_experts',
        'R3': 'sanctioned_loan_with_bank_guarantee_and_appraisal',
        'R4': 'land_ownership_or_lease',
        'R5': 'kyc_documents',
    }
    if not all(reqs.get(rid, {}).get('attribute') == aid for rid, aid in expected.items()):
        return

    def expanded(node):
        if not isinstance(node, dict):
            return False
        items = node.get('items') or []
        leaves = [item if isinstance(item, str) else item.get('req') if isinstance(item, dict) else None
                  for item in items]
        return (node.get('op') == 'any' and len(items) == 4 and set(leaves) == set(expected)) or any(
            expanded(item) for item in items)

    if not expanded(effective.get('logic')):
        return
    descriptions = {
        'Applicant must meet at least one of the four eligibility criteria',
        'Applicant must meet at least one of the specified eligibility criteria',
    }
    headings = [req for req in reqs.values()
                if req.get('attribute') == 'eligibility_criteria_met'
                and req.get('description', '').rstrip('.') in descriptions
                and not req.get('negate')]
    if not headings:
        return
    # In this package mandatory=False meant that each alternative is not
    # required individually. In the evaluator it means "ignore this leaf".
    # Each leaf must participate in the existing OR; this does NOT AND them.
    for rid in expected:
        req = reqs[rid]
        req.setdefault('mandatory_original', req.get('mandatory', True))
        req.update(mandatory=True, source_normalization='explicit_four_way_eligibility_alternative')
    for req in headings:
        req.setdefault('mandatory_original', req.get('mandatory', True))
        req.update(mandatory=False,
                   askable=False, user_answerable=False, questionable=False,
                   non_eligibility_kind='information',
                   source_normalization='four_explicit_alternatives_replace_criteria_heading')


def _needs_condition_question(rq: dict, o, snap: store.Snapshot) -> bool:
    """An UNKNOWN requirement that no profile question can settle: ask about the condition itself."""
    if o.status != UNKNOWN:
        return False
    if o.awaiting_scope:
        return False
    if rq.get('profile_components') or rq.get('age_reference_date'):
        return False
    if rq.get("questionable") is False:
        return False
    # The organization gateway itself is the question that determines whether
    # organization-only requirements should become visible. It must remain
    # askable while unknown; only downstream organization requirements are
    # suppressed until the gateway is answered Yes.
    if REGISTRY.resolve(rq.get("attribute", "")) == "applies_as_organisation":
        return True
    if rq.get("question_audience") == "organization":
        applies = snap.get("applies_as_organisation")
        # Do not present organization-level reporting/registration questions
        # to an individual profile. They remain unresolved and therefore
        # conservative, but are not misleading personal questions.
        if applies is None or not applies.usable or applies.value is not True:
            return False
    if rq.get("question_options_incomplete"):
        # The remaining alternatives cannot all be represented by the offered
        # dropdown. Ask the full source condition while it is unresolved.
        # A known fact that already proves a branch remains authoritative.
        return True
    mapped = REGISTRY.get(rq.get("attribute", ""))
    if (rq.get("nature") == "subjective" and rq.get("user_answerable", True) and
            not rq.get("needs_review") and mapped is not None and mapped.type == A.BOOL and
            rq.get("question") and rq["question"] == mapped.question and
            rq.get("operator") in {"is_true", "is_false"}):
        # A source-mapped, registered Yes/No question already asks this fact.
        # Keep its natural wording and reusable answer instead of manufacturing
        # a second condition attribute just because the source is subjective.
        return False
    if is_verbatim_condition(rq):
        return True
    if not rq.get("askable", True) or rq.get("needs_review"):
        return True                                    # unclear legacy value / condition the AI couldn't quote
    attr_id = o.blocking_attr or rq["attribute"]
    a = REGISTRY.get(attr_id)
    if a is None or (a.id in A.DERIVED_ONLY and not a.ask_via):
        return True
    f = snap.get(attr_id)
    return f is not None and f.usable                  # already answered, but the answer can't decide it


def _undecided_reason(entry: Entry) -> str:
    eff = entry.effective
    if eff["reviewed"] and not eff.get("complete"):
        return "review_required"          # analysed, but the analysis is incomplete: never decisive
    if entry.review_failed:
        return "analysis_failed"
    return "full_review_pending"


def evaluate_entry(entry: Entry, snap: store.Snapshot, *, detail: bool = False) -> dict:
    full = entry.effective
    # Only a COMPLETE analysis of the full guidelines can decide a scheme. A
    # corrected package marked for human review may still be evaluated for
    # known failures and unresolved questions, but can never make the
    # applicant eligible until that review is closed.
    decidable = bool(full.get("complete"))
    review_only = bool(full.get("reviewed") and not decidable and
                       not full.get("notes", {}).get("invalid_logic"))
    use_full_rules = decidable or review_only
    eff = full if use_full_rules else {"requirements": entry.structured["requirements"],
                                       "logic": entry.structured["logic"], "structured_logic": None}
    statuses, outcomes, cond_attr = {}, {}, {}
    # A dynamic attribute may be accidentally reused by extraction for distinct
    # conditions. Treating one saved answer as proof of both can prematurely
    # produce an eligible verdict (e.g. "first postgraduate degree" vs
    # "first year of postgraduate program"). In that case, ask each condition
    # in its own quoted wording instead of trusting the shared profile field.
    # Requirements that legitimately share the attribute but are distinguished by their own
    # `applies_when` (e.g. 300 members for plains FPOs, 100 for hilly FPOs) are variants of one
    # fact, not a collision. Only count a collision when the texts differ without such a
    # discriminator.
    dynamic_texts: dict[str, set[str]] = {}
    dynamic_variants: dict[str, set[str]] = {}
    for req in eff["requirements"].values():
        if not req.get("mandatory", True):
            continue
        if req.get('_verified_shared_measurement'):
            continue
        attr_id = REGISTRY.resolve(req.get("attribute", ""))
        if attr_id.startswith("x_"):
            text = A._key(req.get("condition_text") or req.get("description") or "")
            if text:
                dynamic_texts.setdefault(attr_id, set()).add(text)
                dynamic_variants.setdefault(attr_id, set()).add(
                    json.dumps(req.get("applies_when") or {}, sort_keys=True, default=str))
    ambiguous_dynamic_attrs = {attr for attr, texts in dynamic_texts.items()
                               if len(texts) > 1 and len(dynamic_variants.get(attr, ())) < len(texts)}
    children, children_known = snap.lookup("num_children")
    for rid, req in eff["requirements"].items():
        if (not req.get('mandatory', True) and
                req.get('non_eligibility_kind') in {'document', 'process', 'benefit', 'information'}):
            # These source records are retained for display/readiness, not
            # eligibility. Evaluating all their text/amount predicates wastes
            # work and misleadingly presents them as unresolved conditions.
            outcomes[rid] = ReqOutcome(NA, [])
            statuses[rid] = NA
            continue
        o = evaluate_requirement(req, snap.lookup)
        org_value, org_known = snap.lookup('applies_as_organisation')
        scoped = o.status != NA and not o.awaiting_scope
        organisation_failure = bool(scoped and req.get('requires_organization_applicant') and org_known and org_value is False)
        if organisation_failure:
            o = ReqOutcome(NOT_MET, ['applies_as_organisation'], blocking_attr='applies_as_organisation')
        elif scoped and req.get('requires_organization_applicant') and not org_known:
            o = ReqOutcome(UNKNOWN, ['applies_as_organisation'], blocking_attr='applies_as_organisation', awaiting_scope=True)
        elif scoped and req.get("subject", "applicant") == "child" and children_known and children == 0:
            o = ReqOutcome(NOT_MET, ["num_children"], blocking_attr="num_children")
        forced_condition = (use_full_rules and req.get("mandatory", True) and o.status != NA and not o.awaiting_scope and not organisation_failure and not req.get('requires_source_clarification') and not req.get('profile_components') and not req.get('age_reference_date') and
                            not (req.get('sufficient_profile_conditions') and o.status == MET) and
                            not (req.get('fallback_met_if') and o.status == MET) and
                            (req.get("mapping_requires_condition_confirmation") or
                             REGISTRY.resolve(req.get("attribute", "")) in ambiguous_dynamic_attrs))
        if forced_condition:
            cid = condition_key(req)
            cond_attr[rid] = cid
            v, usable = snap.lookup(cid)
            if usable and isinstance(v, bool):
                met = (not v) if req.get("exclusion_form") else v
                o = ReqOutcome(MET if met else NOT_MET, [cid])
            else:
                o = ReqOutcome(UNKNOWN, [cid], blocking_attr=cid)
        elif use_full_rules and req.get("mandatory", True) and _needs_condition_question(req, o, snap):
            # The organisation gateway is already a registered profile fact.
            # Do not replace it with a generated x_cond_* key: doing so makes
            # the questionnaire ask an unregistered synthetic question and
            # drops the shared gateway from the UI.  Scheme-specific unknown
            # conditions still receive their stable condition key.
            cid = ("applies_as_organisation"
                   if REGISTRY.resolve(req.get("attribute", "")) == "applies_as_organisation"
                   else condition_key(req))
            cond_attr[rid] = cid
            v, usable = snap.lookup(cid)
            if usable and isinstance(v, bool):        # the user told us whether they meet it
                met = (not v) if req.get("exclusion_form") else v   # exclusion form: Yes = excluded
                o = ReqOutcome(MET if met else NOT_MET, [cid])
            else:
                o = ReqOutcome(UNKNOWN, [cid], blocking_attr=cid)
        outcomes[rid] = o
        statuses[rid] = o.status if req.get("mandatory", True) else NA
    st_logic = eff.get("structured_logic")
    tree = {"op": "all", "items": [eff["logic"]] + ([st_logic] if st_logic else [])}
    root = evaluate_tree(tree, statuses)
    # Only requirements that can still change this scheme's verdict may be asked.
    # A scheme that cannot become Eligible (review-required / incomplete analysis)
    # has no eligibility certificates, so none of its questions are decisive.
    deciding = D.deciding_requirements(tree, statuses, can_be_eligible=decidable)

    def _text(rq):
        return A.condition_text(rq.get("condition_text") if rq.get("condition") and rq.get("condition_text")
                                else rq["description"])

    def _block(rid):
        rq = eff["requirements"][rid]
        description = _text(rq)
        return {"id": rid, "description": description, "attribute": rq["attribute"],
                "reason": _blocking_reason(rq, outcomes[rid], snap, description, answered_condition=rid in cond_attr),
                "acquirable": bool(rq.get("acquirable")), "source": rq.get("source"),
                "evidence": rq.get("evidence", "")[:300]}

    def _unres(rid):
        rq = eff["requirements"][rid]
        cond = rid in cond_attr
        is_org_gateway = (REGISTRY.resolve(rq.get("attribute", "")) == "applies_as_organisation" or
                          (outcomes[rid].awaiting_scope and outcomes[rid].blocking_attr == 'applies_as_organisation'))
        askable = (rq.get("questionable") is not False and
                   (cond or (bool(rq.get("askable", True)) and bool(rq.get("user_answerable", True)))))
        audience_deferred = False
        if is_org_gateway:
            # This registered gateway is the exception to the normal
            # organisation-audience suppression: it is how an individual
            # profile declares that the application is for an organisation.
            askable = rq.get("questionable") is not False
        elif rq.get("question_audience") == "organization":
            audience_deferred = askable and not snap.lookup('applies_as_organisation')[1]
            askable = askable and snap.lookup("applies_as_organisation") == (True, True)
        return {"id": rid, "decisive": rid in deciding,
                "description": (A.condition_text(rq.get("condition_text") or rq["description"])
                                           if cond else A.condition_text(rq["description"])),
                "attribute": outcomes[rid].blocking_attr or rq["attribute"],
                "subject": rq.get("subject", "applicant"),
                "question_audience": rq.get("question_audience"),
                "audience_deferred": audience_deferred,
                "condition_question_override": rq.get('condition_question_override') if cond else None,
                "askable": askable,
                "needs_review": (not cond) and bool(rq.get("needs_review")),
                "condition": cond, "exclusion_form": cond and bool(rq.get("exclusion_form"))}

    blocking, unresolved = [], []
    # An incomplete extraction may have lost an alternative branch.  A known
    # failure in the surviving branch must not become a false ineligible result
    # while the missing branch is unresolved; keep the conservative review
    # status until the extraction is completed.
    incomplete_branch = review_only and any(
        "condition units" in str(x).lower() or "alternative" in str(x).lower()
        for x in (full.get("notes", {}).get("incomplete_reasons") or full.get("unresolved") or [])
    )
    if incomplete_branch:
        status, reason_code = POSSIBLE, "review_required"
        unresolved = [_unres(rid) for rid in relevant_unknowns(tree, statuses)]
    elif root == NOT_MET:
        status, reason_code = INELIGIBLE, "requirement_not_met"
        blocking = [_block(rid) for rid in dict.fromkeys(failing_requirements(tree, statuses))]
    elif decidable and root == UNKNOWN:
        status, reason_code = POSSIBLE, "information_needed"
        unresolved = [_unres(rid) for rid in relevant_unknowns(tree, statuses)]
    elif decidable:
        status, reason_code = ELIGIBLE, "all_requirements_met"
    else:
        status, reason_code = POSSIBLE, _undecided_reason(entry)
        if root == UNKNOWN:
            unresolved = [_unres(rid) for rid in relevant_unknowns(tree, statuses)]
            if reason_code == "full_review_pending" and not all(u["needs_review"] for u in unresolved):
                reason_code = "information_needed"

    basis = "guidelines" if decidable else ("incomplete" if full["reviewed"] else
                                            ("summary" if entry.review_failed else "pending"))
    review_tag = "review_required_ka" if (review_only and
                                           (entry.aiset or {}).get("review_required_ka")) else None
    out = {"id": entry.id, "name": entry.name, "category": entry.category, "status": status,
           "reason_code": reason_code, "reviewed": decidable, "basis": basis, "blocking": blocking,
           "unresolved": unresolved, "state_specific": bool(entry.states)}
    if review_tag:
        out["review_tag"] = review_tag
        out["review_scope"] = (entry.aiset or {}).get("scope") or "central_or_karnataka"
    if detail:
        reqs = []
        for rid, rq in eff["requirements"].items():
            o = outcomes[rid]
            facts = [b for b in (_fact_brief(snap, a) for a in o.attrs) if b]
            reqs.append({"id": rid, "description": A.condition_text(rq["description"]),
                         "category": rq.get("category", "other"),
                         "kind": rq.get("kind", "inclusion"), "mandatory": rq.get("mandatory", True),
                         "status": o.status, "attribute": rq["attribute"], "evidence": rq.get("evidence", ""),
                         "subject": rq.get("subject", "applicant"),
                         "source": rq.get("source"), "needs_review": bool(rq.get("needs_review")) and rid not in cond_attr,
                         "acquirable": bool(rq.get("acquirable")), "user_answerable": rq.get("user_answerable", True),
                         "facts": facts})
        out.update({"requirements": reqs, "logic": tree, "summary": eff.get("summary", ""),
                    "documents": document_readiness(eff.get("documents", []), snap),
                    "notes": eff.get("notes", {}), "description": entry.description, "benefits": entry.benefits,
                    "application_link": entry.link, "requirement_set_id": eff.get("set_id")})
    return out


_DOC_ATTR = STATIC["documents_available"]


def document_readiness(docs: list, snap: store.Snapshot) -> list:
    out = []
    for d in docs:
        # Older/third-party condition packages may contain a bare document
        # name or requirement id instead of the normalized document object.
        # Keep the detail endpoint resilient even when such a package is
        # encountered outside the corrected archive adapter.
        if isinstance(d, str):
            name = d
            mandatory = True
        elif isinstance(d, dict):
            name = d.get("name", "")
            mandatory = d.get("mandatory", True)
        else:
            name = str(d or "")
            mandatory = True
        k = A._key(name)
        flag = None
        for o in _DOC_ATTR.options:
            words = [A._key(o.label)] + [A._key(s) for s in o.synonyms]
            if any(w and w in k for w in words):
                flag = A.DOCUMENT_FLAGS.get(o.value)
                break
        status = "unknown"
        if flag:
            v, usable = snap.lookup(flag)
            if usable and v is True:
                status = "available"
            elif usable and v is False:
                status = "missing"
        out.append({"name": name, "mandatory": mandatory, "status": status})
    return out


def _sort_key(r: dict, user_state):
    return (0 if r["state_specific"] else 1, r["name"].lower())


# Readiness-audit clarifications (scheme_clarifications) are stored by app.py for display only.
# They never override the engine's verdict: an AI verdict written from a 400-character excerpt
# cannot outrank the full requirement analysis in either direction.


def classify_all(snap: store.Snapshot, entries: dict) -> dict:
    res = {ELIGIBLE: [], POSSIBLE: [], INELIGIBLE: []}
    for e in list(entries.values()):          # iterate a snapshot: background refreshes may swap entries
        try:
            r = evaluate_entry(e, snap)
        except Exception as ex:               # one malformed scheme must never break everyone's matching
            log.warning("evaluation failed for scheme %s: %s", e.id, ex)
            r = {"id": e.id, "name": e.name, "category": e.category, "status": POSSIBLE,
                 "reason_code": "full_review_pending", "reviewed": False, "blocking": [], "unresolved": [],
                 "state_specific": bool(e.states)}
        res[r["status"]].append(r)
    return res


# --------------------------------------------------------------------------- #
# Find My Matches
# --------------------------------------------------------------------------- #
def _extraction_candidates(results: dict, entries: dict) -> tuple[list, list]:
    """(priority ids to analyse now, background ids) — unreviewed schemes that matter for this user."""
    now_ids, later = [], []
    for r in results[POSSIBLE]:
        e = entries.get(r["id"])
        if e is None or e.effective["reviewed"] or e.review_failed:
            continue
        now_ids.append((0 if r["reason_code"] == "full_review_pending" else 1, len(r["unresolved"]),
                        0 if e.states else 1, r["id"]))
    for r in results[INELIGIBLE]:
        e = entries.get(r["id"])
        if e is None or e.effective["reviewed"] or e.review_failed:
            continue
        # near-miss: rejected by a single structured condition on a field known to be noisy
        if len(r["blocking"]) == 1 and r["blocking"][0]["source"] == "structured" \
                and REGISTRY.resolve(r["blocking"][0]["attribute"]) in NOISY_FIELDS | NOISY_FLAGS:
            later.append(r["id"])
    now_ids.sort()
    cap = int(os.getenv("YM_MAX_EXTRACT_PER_RUN", "150"))
    return [x[-1] for x in now_ids][:cap], later[:40]


def _wait_for(ids: list, budget_s: float):
    if not ids or budget_s <= 0:
        return
    deadline = time.time() + budget_s
    pending = set(ids)
    while pending and time.time() < deadline:
        pending &= extraction.QUEUE.pending_ids()
        if pending:
            time.sleep(0.4)


def _unresolved_items(results: dict) -> list:
    items = []
    for r in results[POSSIBLE]:
        for u in r["unresolved"]:
            if u.get("decisive") is False:
                # Answering it cannot change this scheme's verdict: not a question.
                continue
            if _UNPARSED_RULE.match(u["description"] or ""):
                # The rule was never parsed into a fact question; its text is a
                # quotation of the guideline. Asking it would hand the rule back
                # to the applicant, so it is not asked at all.
                continue
            items.append({"scheme_id": r["id"], "scheme_name": r["name"], "attribute": u["attribute"],
                          "requirement": {"description": u["description"], "askable": u["askable"],
                                          "question_audience": u.get("question_audience"),
                                          "audience_deferred": u.get('audience_deferred', False),
                                          "condition_question_override": u.get('condition_question_override'),
                                          "user_answerable": True, "exclusion_form": u.get("exclusion_form", False),
                                          "subject": u.get("subject", "applicant")}})
    return items


def _public_result(r: dict, entries: dict) -> dict:
    e = entries.get(r["id"])
    out = dict(r)
    if e is not None:
        out["description"] = A.condition_text(e.description)[:220]
        out["benefits"] = A.condition_text(e.benefits)[:200]
        out["application_link"] = e.link
        out["summary"] = A.condition_text(e.effective.get("summary", ""))[:300]
    return out


class _ProcessLinkParser(HTMLParser):
    """Collect safe link text from the stored application-process markup."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a" and self._href is None:
            href = dict(attrs).get("href", "").strip()
            if re.match(r"^https?://", href, re.IGNORECASE) or (href.startswith("/") and not href.startswith("//")):
                self._href, self._text = href, []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            label = re.sub(r"\s+", " ", " ".join(self._text)).strip()
            if label:
                self.links.append({"href": self._href, "label": label})
            self._href, self._text = None, []


def _application_process_links(raw: str) -> list:
    # Some legacy rows contain entity-escaped markup rather than literal tags.
    text = raw or ""
    for _ in range(3):
        decoded = html.unescape(text)
        if decoded == text:
            break
        text = decoded
    parser = _ProcessLinkParser()
    try:
        parser.feed(text)
    except Exception:
        return []
    return parser.links


def run_matches(user, *, sync_budget_s: float = 20.0, exclude: Iterable[str] = (), allow_llm: bool = True,
                question_limit: Optional[int] = None) -> dict:
    t0 = time.time()
    entries = INDEX.ensure()
    snap = store.snapshot(user)
    results = classify_all(snap, entries)
    analysed_now = 0
    queued_bg = 0

    if allow_llm and llm.available():
        now_ids, later = _extraction_candidates(results, entries)
        if now_ids:
            extraction.QUEUE.submit(now_ids[:8], priority=True)   # most relevant first, ahead of bulk work
            extraction.QUEUE.submit(now_ids[8:])
            _wait_for(now_ids, sync_budget_s)
            done = [i for i in now_ids if i not in extraction.QUEUE.pending_ids()]
            analysed_now = len(done)
            INDEX.refresh_schemes(done)
        if later:
            queued_bg = extraction.QUEUE.submit(later)
        entries = INDEX.ensure()
        results = classify_all(snap, entries)

        # contextual inference for the unknowns that matter
        unknown_attrs = {u["attribute"] for r in results[POSSIBLE] for u in r["unresolved"] if u["askable"]}
        if unknown_attrs and time.time() - t0 < sync_budget_s + 25:
            try:
                got = inference.infer(user, snap, unknown_attrs)
            except Exception as e:
                log.warning("inference failed: %s", e)
                M.db.session.rollback()
                got = {}
            # consolidate near-duplicate dynamic attributes before asking
            try:
                merged = questionnaire.consolidate(unknown_attrs)
            except Exception as e:
                log.warning("consolidation failed: %s", e)
                M.db.session.rollback()
                merged = {}
            if got or merged:
                if merged:
                    INDEX.invalidate()
                    entries = INDEX.ensure()
                snap = store.snapshot(user)
                results = classify_all(snap, entries)

    return _finish(user, snap, results, entries, exclude=exclude, question_limit=question_limit,
                   meta={"analysed_now": analysed_now, "queued_background": queued_bg,
                         "elapsed_s": round(time.time() - t0, 2), "llm_available": llm.available()})


def _finish(user, snap, results, entries, *, exclude, question_limit, meta) -> dict:
    qn = questionnaire.build(_unresolved_items(results), snap, exclude=exclude, limit=question_limit)
    pending = extraction.QUEUE.pending_ids()
    awaiting = [r["id"] for r in results[POSSIBLE] if r["reason_code"] == "full_review_pending"]
    for k in results:
        results[k].sort(key=lambda r: _sort_key(r, None))
    results[POSSIBLE].sort(key=lambda r: (r["reason_code"] == "full_review_pending", len(r["unresolved"]),
                                          0 if r["state_specific"] else 1, r["name"].lower()))
    results[INELIGIBLE].sort(key=lambda r: (len(r["blocking"]), r["name"].lower()))
    summary = {"eligible": len(results[ELIGIBLE]), "possible": len(results[POSSIBLE]),
               "ineligible": len(results[INELIGIBLE]), "total": sum(len(v) for v in results.values()),
               "awaiting_review": len(awaiting), "analysis_in_progress": len(set(awaiting) & pending),
               "conflicts": len(snap.conflicts),
               "profile_facts": sum(1 for f in snap.facts.values() if f.kind == "explicit")}
    payload = {
        "summary": summary,
        "eligible": [_public_result(r, entries) for r in results[ELIGIBLE]],
        "possible": [_public_result(r, entries) for r in results[POSSIBLE]],
        "ineligible": [_public_result(r, entries) for r in results[INELIGIBLE]],
        "questionnaire": qn,
        "conflicts": [c.public() for c in snap.conflicts],
        "profile_fingerprint": snap.fingerprint,
        "requirements_fingerprint": INDEX.signature(),
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "meta": meta,
    }
    _persist_run(user, snap, payload)
    return payload


def _persist_run(user, snap, payload):
    try:
        compact = {k: [{"id": r["id"], "status": r["status"], "reason_code": r["reason_code"],
                        "unresolved": [u["attribute"] for u in r["unresolved"]],
                        "blocking": [b["description"] for b in r["blocking"]][:3]} for r in payload[k]]
                   for k in (ELIGIBLE, POSSIBLE, INELIGIBLE)}
        run = M.MatchRun(user_id=user.id, profile_fp=snap.fingerprint, requirements_fp=payload["requirements_fingerprint"],
                         status="complete", summary_json=json.dumps(payload["summary"]), results_json=json.dumps(compact),
                         questionnaire_json=json.dumps(payload["questionnaire"]))
        M.db.session.add(run)
        M.db.session.flush()
        old = (M.MatchRun.query.filter(M.MatchRun.user_id == user.id, M.MatchRun.id != run.id)
               .order_by(M.MatchRun.id.desc()).offset(4).all())
        for o in old:
            M.db.session.delete(o)
        M.db.session.commit()
    except Exception as e:
        M.db.session.rollback()
        log.warning("could not persist match run: %s", e)


def latest_verdicts(user) -> dict:
    """Latest persisted run if it is still current, else None."""
    run = M.MatchRun.query.filter_by(user_id=user.id).order_by(M.MatchRun.id.desc()).first()
    if run is None:
        return {"current": False, "run": None}
    snap = store.snapshot(user)
    INDEX.ensure()
    current = run.profile_fp == snap.fingerprint and run.requirements_fp == INDEX.signature()
    return {"current": current, "run": run}


def progress(user) -> dict:
    st = extraction.QUEUE.status()
    st["llm"] = {"available": llm.available()}
    return st


# --------------------------------------------------------------------------- #
# Answers
# --------------------------------------------------------------------------- #
def submit_answers(user, answers, *, source: str = "questionnaire", context: Optional[dict] = None) -> dict:
    """Persist questionnaire answers. `answers`: list of {attribute, value} (or a dict)."""
    if isinstance(answers, dict):
        values = dict(answers)
    else:
        values = {}
        for a in answers or []:
            if not isinstance(a, dict) or not a.get("attribute"):
                continue
            values[a["attribute"]] = a.get("value")
    values = {k: v for k, v in values.items() if v is not None}  # questionnaires never clear values
    if not values:
        return {"changed": [], "cleared": [], "confirmed": [], "invalidated": []}
    # The deduplicated Batch 1/Batch 2 mappings identify aliases that are
    # semantically equivalent (same fact, operator, subject, and logic-safe
    # presentation). Persist the answer under every registered member so a
    # canonical answer resolves all linked scheme rules on the next pass.
    # Unknown/unregistered aliases are ignored; they cannot affect evaluation.
    try:
        fanout = deepseek_archive.answer_fanout()
        expanded = dict(values)
        groups = [(canonical, [canonical, *aliases])
                  for canonical, aliases in fanout.items()]
        for canonical, members in groups:
            supplied = next((values[m] for m in members if m in values), None)
            if supplied is None:
                continue
            for member in members:
                if A.REGISTRY.get(member) is not None:
                    expanded.setdefault(member, supplied)
        values = expanded
    except Exception as exc:
        log.warning("Question answer fanout skipped: %s", exc)
    return store.set_attributes(user, values, source=source, context=context)


# --------------------------------------------------------------------------- #
# Single-scheme evaluation (details, Instant Strict Audit)
# --------------------------------------------------------------------------- #
def scheme_detail(user, scheme_id: int, *, analyse: bool = False, wait_s: float = 45.0,
                  question_limit: Optional[int] = None) -> Optional[dict]:
    entries = INDEX.ensure()
    entry = entries.get(scheme_id)
    scheme = M.Scheme.query.get(scheme_id)
    if scheme is None:
        return None
    if entry is None:  # inactive scheme: build an ad-hoc entry
        INDEX.refresh_schemes([scheme_id])
        entry = INDEX.ensure().get(scheme_id) or INDEX._entry(scheme, M.Condition.query.filter_by(scheme_id=scheme_id).all(), M.SchemeRequirementSet.query.filter_by(scheme_id=scheme_id).order_by(M.SchemeRequirementSet.id).all())
    analysis = "complete" if entry.effective.get("complete") else (
        "incomplete" if entry.effective["reviewed"] else "pending")
    if not entry.effective["reviewed"] and llm.available() and not entry.review_failed:
        if analyse:
            extraction.QUEUE.submit([scheme_id], priority=True)
            _wait_for([scheme_id], wait_s)
            INDEX.refresh_schemes([scheme_id])
            entry = INDEX.ensure().get(scheme_id, entry)
            analysis = "complete" if entry.effective.get("complete") else "incomplete" if entry.effective["reviewed"] else (
                "in_progress" if extraction.QUEUE.is_busy(scheme_id) else "failed")
        else:
            extraction.QUEUE.submit([scheme_id], priority=True)   # the user is looking at it
            analysis = "in_progress"
    elif entry.review_failed:
        analysis = "failed"
    elif not llm.available() and not entry.effective["reviewed"]:
        analysis = "unavailable"

    snap = store.snapshot(user)
    r = evaluate_entry(entry, snap, detail=True)
    if r["status"] == POSSIBLE and llm.available():
        attrs = {u["attribute"] for u in r["unresolved"] if u["askable"]}
        try:
            if attrs and inference.infer(user, snap, attrs):
                snap = store.snapshot(user)
                r = evaluate_entry(entry, snap, detail=True)
        except Exception as e:
            M.db.session.rollback()
            log.warning("inference failed: %s", e)
    items = [{"scheme_id": r["id"], "scheme_name": r["name"], "attribute": u["attribute"],
              "requirement": {"description": u["description"], "askable": u["askable"], "user_answerable": True,
                              "question_audience": u.get("question_audience"),
                              "audience_deferred": u.get('audience_deferred', False),
                              "condition_question_override": u.get('condition_question_override'),
                              "subject": u.get("subject", "applicant"),
                              "exclusion_form": u.get("exclusion_form", False)}}
             for u in r["unresolved"]]
    r["questionnaire"] = questionnaire.build(items, snap, limit=question_limit) if r["status"] == POSSIBLE else {"questions": [], "total": 0}
    r["analysis"] = analysis
    r["eligibility_text"] = segment.html_to_text(getattr(scheme, "eligibility", None) or "")
    raw_process = getattr(scheme, "application_process", None) or ""
    r["application_process"] = segment.html_to_text(raw_process)
    r["application_process_links"] = _application_process_links(raw_process)
    r["documents_required"] = segment.html_to_text(getattr(scheme, "documents_required", None) or "")
    r["conflicts"] = [c.public() for c in snap.conflicts if any(
        a in {u["attribute"] for u in r["unresolved"]} for a in c.attrs)]
    return r


def pick_scheme(query: str):
    """(scheme_id, hits): a scheme id only when the name match is unambiguous, else None + candidates."""
    hits = search_schemes(query, limit=6)
    if not hits:
        return None, []
    top = hits[0]["score"]
    confident = top >= 0.9 or len(hits) == 1 or (top >= 0.6 and top - hits[1]["score"] >= 0.2)
    return (hits[0]["id"] if confident else None), hits


def search_schemes(query: str, limit: int = 6) -> list:
    q = re.sub(r"\s+", " ", (query or "")).strip()
    if len(q) < 2:
        return []
    entries = INDEX.ensure()
    ql = q.lower()
    toks = [t for t in re.findall(r"[a-z0-9]+", ql) if len(t) > 1]
    scored = []
    for e in entries.values():
        name = e.name.lower()
        if ql == name:
            score = 1.0
        else:
            tok_hit = sum(1 for t in toks if t in name) / max(1, len(toks))
            ratio = difflib.SequenceMatcher(None, ql, name).ratio()
            score = 0.6 * tok_hit + 0.4 * ratio + (0.15 if ql in name else 0)
        if score >= 0.35:
            scored.append((score, e))
    scored.sort(key=lambda x: -x[0])
    return [{"id": e.id, "name": e.name, "category": e.category, "score": round(s, 3)} for s, e in scored[:limit]]
