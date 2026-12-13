"""
Per-scheme extraction with multi-stage quality control.

  extraction (LLM) -> 1 structural validation (+1 repair call) -> 2 evidence validation (code: exact offsets)
  -> 3 completeness (every statement labelled; uncited condition-like statements -> gap-review LLM pass)
  -> 4 attribute validation -> 5 logic validation -> 6 independent review (risky schemes) -> status

Status: completed (every check passed) | needs_review (any flag; the reasons are listed) | failed.
Nothing the model says is trusted without a check; nothing in the source is dropped silently.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time

from jsonschema import Draft202012Validator

from . import VERSION
from .preprocess import locate, preprocess
from .prompts import (SYSTEM_BLIND, SYSTEM_EXTRACT, SYSTEM_GAP, SYSTEM_LOGIC, blind_prompt, extraction_prompt,
                      gap_prompt, logic_prompt)
from .providers import ProviderError, parse_json
from .registry import value_in_key
from .schema import (BLIND_REVIEW_SCHEMA, GAP_REVIEW_SCHEMA, LOGIC_SCHEMA, MODEL_OUTPUT_SCHEMA, RECORD_SCHEMA,
                     REVIEW_SCHEMA)

COND_LABELS = {"eligibility_condition", "exclusion", "exception", "priority"}
STRONG = re.compile(r"(?i)\b(must|should|shall|not eligible|ineligible|only|eligible|required to|need to|age|income)\b")
NUMERIC_OPS = {"greater_than", "greater_than_or_equal", "less_than", "less_than_or_equal", "between"}
_VAL = {"model": Draft202012Validator(MODEL_OUTPUT_SCHEMA), "gap": Draft202012Validator(GAP_REVIEW_SCHEMA),
        "review": Draft202012Validator(REVIEW_SCHEMA), "blind": Draft202012Validator(BLIND_REVIEW_SCHEMA), "logic": Draft202012Validator(LOGIC_SCHEMA), "record": Draft202012Validator(RECORD_SCHEMA)}


class Context:
    """Shared run state: providers, registry, settings, call log."""

    def __init__(self, provider, registry, run_dir, review_provider=None, review_mode="risky", gap_review=True):
        self.provider, self.review_provider = provider, review_provider or provider
        self.registry, self.run_dir, self.review_mode, self.gap_review = registry, run_dir, review_mode, gap_review
        self._lock = threading.Lock()
        os.makedirs(os.path.join(run_dir, "raw"), exist_ok=True)
        os.makedirs(os.path.join(run_dir, "logs"), exist_ok=True)

    def call(self, sid, purpose, provider, system, user, schema, name):
        rec = {"scheme_id": sid, "purpose": purpose, "provider": provider.name, "model": provider.model,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if hasattr(provider, "current_sid"):
            provider.current_sid = sid
        try:
            r = provider.generate(system, user, schema, name)
        except ProviderError as e:
            rec.update(ok=False, error=str(e)[:500])
            self._log(rec)
            raise
        raw_name = f"{sid}_{purpose}_{int(time.time() * 1000)}.json"
        with open(os.path.join(self.run_dir, "raw", raw_name), "w", encoding="utf-8") as fh:
            json.dump({"prompt_chars": len(user), "response": r.text}, fh, ensure_ascii=False)
        rec.update(ok=True, input_tokens=r.input_tokens, output_tokens=r.output_tokens, latency_s=r.latency_s,
                   attempts=r.attempts, raw=raw_name)
        self._log(rec)
        return r, rec

    def _log(self, rec):
        with self._lock, open(os.path.join(self.run_dir, "logs", "calls.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")


def _errors(validator, obj, limit=12):
    return [f"{'/'.join(map(str, e.path)) or '(root)'}: {e.message[:160]}" for e in list(validator.iter_errors(obj))[:limit]]


_DT = {"bool": "boolean", "boolean": "boolean", "int": "integer", "integer": "integer", "float": "number", "number": "number",
       "numeric": "number", "enum": "enum", "string": "text", "str": "text", "text": "text", "date": "date"}


def normalise_structure(obj, notes: list):
    """STRUCTURAL fixes only (never meaning): shapes, type names, missing empty lists, string values.
    Every fix is recorded in `notes` so it is visible in the quality report."""
    if not isinstance(obj, dict):
        return obj
    sl = obj.get("statement_labels")
    if isinstance(sl, dict):
        obj["statement_labels"] = [{"statement_id": k, "label": v} for k, v in sl.items()]
        notes.append("statement_labels given as a mapping (converted)")
    for k in ("statement_labels", "conditions", "logic_nodes", "custom_attribute_proposals", "documents",
              "application_requirements", "benefits", "post_approval_obligations", "unresolved_items",
              "findings", "new_conditions", "new_custom_attribute_proposals", "issues"):
        if k in obj and obj[k] is None:
            obj[k] = []
    for k in ("documents", "application_requirements", "benefits", "post_approval_obligations"):
        if k in obj and isinstance(obj[k], list):
            obj[k] = [x if isinstance(x, dict) else {"statement_ids": [], "text": str(x)} for x in obj[k]]
    for key in ("custom_attribute_proposals", "new_custom_attribute_proposals"):
        for p in obj.get(key) or []:
            if isinstance(p, dict):
                if "key" not in p and "attribute_key" in p:
                    p["key"] = p.pop("attribute_key")
                    notes.append("proposal used 'attribute_key' (renamed to 'key')")
                if isinstance(p.get("data_type"), str) and p["data_type"].lower() in _DT and p["data_type"] != _DT[p["data_type"].lower()]:
                    notes.append(f"data_type {p['data_type']!r} normalised")
                    p["data_type"] = _DT[p["data_type"].lower()]
                if isinstance(p.get("values"), list):
                    p["values"] = [str(v).lower() if isinstance(v, bool) else str(v) for v in p["values"]]
                for f, d in (("values", []), ("synonyms", []), ("related_but_distinct", []), ("unit", None),
                             ("verification", ""), ("confidence", 0.5), ("display_name", p.get("key", ""))):
                    p.setdefault(f, d)
    for key in ("conditions", "new_conditions"):
        for c in obj.get(key) or []:
            if isinstance(c, dict):
                for f, d in (("negated", False), ("applies_to", "applicant"), ("time_reference", None), ("ambiguity", None),
                             ("attribute_reason", ""), ("unit", None), ("value", None), ("condition_text", "")):
                    if f not in c:
                        c[f] = d
                if "confidence" not in c:
                    c["confidence"] = 0.0
                    notes.append(f"{c.get('id')}: no confidence given (set to 0)")
    return obj


def _ask_json(ctx, sid, purpose, provider, system, user, schema, validator, calls, notes=None):
    """One call + (if invalid) one repair call that lists the exact problems."""
    notes = notes if notes is not None else []
    r, rec = ctx.call(sid, purpose, provider, system, user, schema, purpose)
    calls.append(rec)
    problems = []
    try:
        obj = normalise_structure(parse_json(r.text), notes)
        problems = _errors(validator, obj)
        if not problems:
            return obj, []
    except ValueError as e:
        obj, problems = None, [f"not valid JSON: {e}"]
    fix = (user + "\n\nYOUR PREVIOUS ANSWER WAS REJECTED:\n- " + "\n- ".join(problems) +
           "\nReturn the complete, corrected JSON object only.")
    r, rec = ctx.call(sid, purpose + "_repair", provider, system, fix, schema, purpose)
    calls.append(rec)
    try:
        obj = normalise_structure(parse_json(r.text), notes)
    except ValueError as e:
        return None, [f"repair: not valid JSON: {e}"]
    return obj, _errors(validator, obj)


def process(raw_scheme: dict, ctx: Context) -> dict:
    sch = preprocess(raw_scheme)
    sid = sch.scheme_id
    calls, flags, unresolved, norm_notes = [], [], [], []
    base = {"scheme_id": sid, "scheme_name": sch.name, "extraction_version": VERSION}
    if not sch.statements:
        return _final(base, sch, "needs_review", [], None, [], {}, [{"statement_ids": [], "reason": "scheme has no text"}],
                      {"flags": ["no source text"]}, calls)
    reg = ctx.registry
    focus = " ".join(s.text for s in sch.statements if s.section in ("eligibility", "exclusions", "target_audience")) \
        or " ".join(s.text for s in sch.statements[:8])
    customs = reg.retrieve(focus, k=40)
    std_text, cust_text = reg.render_standard(), reg.render_custom(customs)
    try:
        out, errs = _ask_json(ctx, sid, "extraction", ctx.provider, SYSTEM_EXTRACT,
                              extraction_prompt(sch, std_text, cust_text), MODEL_OUTPUT_SCHEMA, _VAL["model"], calls, norm_notes)
    except ProviderError as e:
        return _final(base, sch, "failed", [], None, [], {}, [{"statement_ids": [], "reason": f"provider: {e}"}],
                      {"flags": ["provider failure"]}, calls)
    if out is None or errs:
        return _final(base, sch, "failed", [], None, [], {}, [{"statement_ids": [], "reason": "invalid model output: " + "; ".join(errs[:5])}],
                      {"flags": ["schema validation failed after repair"], "schema_errors": errs}, calls)

    by_id = {s.id: s for s in sch.statements}
    labels = {x["statement_id"]: x["label"] for x in out["statement_labels"] if x["statement_id"] in by_id}
    conds = _dedupe_ids(out["conditions"], flags)
    proposals = {p["key"]: p for p in out["custom_attribute_proposals"]}

    # ---------------- stage 2: evidence (computed by code, never trusted from the model)
    def evidence(c):
        hit = locate(sch, c.get("statement_ids") or [], c.get("evidence_quote") or "")
        if hit is None and c.get("evidence_quote"):
            hit = locate(sch, list(by_id), c["evidence_quote"])
            if hit:
                flags.append(f"{c['id']}: evidence found in {hit[0]}, not in the cited {c.get('statement_ids')} (corrected)")
                c["statement_ids"] = sorted(set((c.get("statement_ids") or []) + [hit[0]]), key=lambda x: int(x[1:]))
        if hit is None:
            c["_ev"] = ("missing" if not c.get("evidence_quote") else "not_found", None, None, None)
        else:
            s_id, sec, a, b = hit
            c["_ev"] = ("verified", sec, a, b)
    for c in conds:
        evidence(c)

    # ---------------- stage 3: completeness
    missing_labels = [s.id for s in sch.statements if s.id not in labels]
    for m in missing_labels:
        unresolved.append({"statement_ids": [m], "reason": "statement was not classified by the model"})
    cited = {x for c in conds for x in c.get("statement_ids") or []}

    def covered(s):
        return s.id in cited or (s.duplicate_of and s.duplicate_of in cited)
    uncovered = [s for s in sch.statements if labels.get(s.id) in COND_LABELS and not covered(s)]
    suspicious = [s for s in sch.statements if s.section in ("eligibility", "exclusions", "target_audience")
                  and labels.get(s.id) in ("description", "irrelevant", "application_instruction", "benefit")
                  and STRONG.search(s.text) and not covered(s) and not s.duplicate_of]
    gap_info = []

    def run_gap(to_check, why):
        """Targeted second pass over statements that look like (or were independently judged to be) conditions
        but are not cited by any extracted condition. Additions are always flagged for human review."""
        nonlocal conds
        try:
            g, gerrs = _ask_json(ctx, sid, "gap_review", ctx.provider, SYSTEM_GAP,
                                 gap_prompt(sch, to_check, conds, std_text, cust_text), GAP_REVIEW_SCHEMA, _VAL["gap"], calls, norm_notes)
        except ProviderError as e:
            g, gerrs = None, [str(e)]
        if g is None or gerrs:
            flags.append(f"gap review ({why}) failed: " + "; ".join(gerrs[:3]))
            for st in to_check:
                unresolved.append({"statement_ids": [st.id], "reason": f"{why}; gap review could not run"})
            return
        gap_info.append({"trigger": why, "checked": [st.id for st in to_check], "findings": g["findings"]})
        new = _dedupe_ids(g["new_conditions"], flags, taken={c["id"] for c in conds})
        for c in new:
            evidence(c)
            c["_from_gap"] = True
            flags.append(f"{c['id']}: added by the gap review ({why})")
        conds += new
        for pr in g["new_custom_attribute_proposals"]:
            proposals.setdefault(pr["key"], pr)
        now_cited = {x for c in conds for x in c.get("statement_ids") or []}
        for f in g["findings"]:
            if f["verdict"] in ("missing_condition", "ambiguous") and f["statement_id"] not in now_cited:
                unresolved.append({"statement_ids": [f["statement_id"]],
                                   "reason": f"gap review ({why}): {f['verdict']}: {f['explanation'][:200]}"})

    to_check = uncovered + [s for s in suspicious if s not in uncovered]
    if to_check and ctx.gap_review:
        run_gap(to_check, "labelled as a condition but uncited")
    elif uncovered:
        for s in uncovered:
            unresolved.append({"statement_ids": [s.id], "reason": "labelled as a condition but no condition cites it"})

    # ---------------- stage 3b: BLIND independent review (a different model that never sees the extraction lists
    # the requirements itself; the comparison is done here, in code, so it cannot rubber-stamp)
    blind_info = None
    if ctx.review_mode != "off" and (conds or any(labels.get(s.id) in COND_LABELS for s in sch.statements)):
        try:
            bv, berrs = _ask_json(ctx, sid, "blind_review", ctx.review_provider, SYSTEM_BLIND, blind_prompt(sch),
                                  BLIND_REVIEW_SCHEMA, _VAL["blind"], calls, norm_notes)
        except ProviderError as e:
            bv, berrs = None, [str(e)]
        if bv is None or berrs:
            flags.append("independent review could not be completed")
        else:
            rev = {i for r_ in bv["requirements"] for i in r_["statement_ids"] if i in by_id}
            cited_now = {x for c in conds for x in c.get("statement_ids") or []}

            def cov(i):
                st = by_id[i]
                return i in cited_now or (st.duplicate_of and st.duplicate_of in cited_now)
            omitted = sorted((i for i in rev if not cov(i)), key=lambda x: int(x[1:]))
            unsupported = sorted((i for i in cited_now if i in by_id and i not in rev
                                  and not (by_id[i].duplicate_of in rev)), key=lambda x: int(x[1:]))
            if omitted and ctx.gap_review:
                run_gap([by_id[i] for i in omitted], "independent reviewer found a requirement")
            cited_now = {x for c in conds for x in c.get("statement_ids") or []}
            still = [i for i in omitted if not cov(i)]
            for i in still:
                unresolved.append({"statement_ids": [i], "reason": "independent reviewer found a requirement here that no condition covers"})
            if unsupported:
                flags.append(f"independent reviewer sees no requirement in {unsupported} (cited by the extraction)")
            blind_info = {"model": f"{ctx.review_provider.name}/{ctx.review_provider.model}",
                          "requirements": len(bv["requirements"]), "omitted": omitted, "omitted_after_gap": still,
                          "unsupported": unsupported}
    for s in sch.statements:
        if labels.get(s.id) == "ambiguous":
            unresolved.append({"statement_ids": [s.id], "reason": "statement labelled ambiguous"})
    unresolved += [u for u in out["unresolved_items"]]

    # ---------------- stage 4: attributes
    used_props = set()
    for c in conds:
        k = c.get("attribute_key") or ""
        if k.startswith("new:"):
            if k in proposals:
                c["_attr"] = "proposed"
                used_props.add(k)
            else:
                c["_attr"] = "unresolved"
                flags.append(f"{c['id']}: new attribute {k} has no proposal")
        else:
            st = reg.status(k)
            if st == "unknown" and f"new:{k}" in proposals:
                c["attribute_key"], c["_attr"] = f"new:{k}", "proposed"
                used_props.add(f"new:{k}")
            elif st == "unknown":
                c["_attr"] = "unresolved"
                flags.append(f"{c['id']}: attribute {k!r} is not in the registry")
            else:
                c["_attr"] = st
                _type_check(c, reg.get(k), flags)
        if c.get("_attr") in ("proposed", "existing_custom") and value_in_key(c.get("attribute_key", "")):
            flags.append(f"{c['id']}: value encoded in attribute name {c['attribute_key']!r} (use a general attribute + value)")
        if c.get("operator") == "between" and not (isinstance(c.get("value"), list) and len(c["value"]) == 2):
            flags.append(f"{c['id']}: 'between' needs [low, high]")
        if c.get("operator") in NUMERIC_OPS and c.get("value") is None and not c.get("ambiguity"):
            flags.append(f"{c['id']}: numeric comparison without a value and without an ambiguity note")
    dropped = [k for k in proposals if k not in used_props]
    proposals = {k: v for k, v in proposals.items() if k in used_props}
    if dropped:
        flags.append(f"{len(dropped)} custom attribute proposal(s) not used by any condition were dropped")

    # ---------------- stage 5: logic
    nodes, root = out["logic_nodes"], out["logic_root"]
    logic_pass = None
    elig = [c for c in conds if c["type"] != "priority"]
    if len(elig) >= 2:
        # dedicated logic reconstruction over the FINAL condition list (incl. gap/reviewer additions)
        try:
            lg, lerrs = _ask_json(ctx, sid, "logic_reconstruction", ctx.provider, SYSTEM_LOGIC, logic_prompt(sch, conds),
                                  LOGIC_SCHEMA, _VAL["logic"], calls, norm_notes)
        except ProviderError as e:
            lg, lerrs = None, [str(e)]
        if lg and not lerrs:
            ids = {c["id"] for c in elig}
            refs = {ch for n in lg["logic_nodes"] for ch in n["children"]}
            if lg["logic_root"] and ids <= refs:
                nodes, root = lg["logic_nodes"], lg["logic_root"]
                logic_pass = "used"
            else:
                logic_pass = f"not used: {len(ids - refs)} condition(s) not placed"
        else:
            logic_pass = "failed: " + "; ".join(lerrs[:2])
    tree, logic_flags, parent = _logic(nodes, root, conds)
    flags += logic_flags

    # ---------------- final record (+ stage 6)
    status = "completed"
    rec_conds = []
    for c in conds:
        ev, sec, a, b = c["_ev"]
        src = sch.sections[sec][a:b] if ev == "verified" else (c.get("evidence_quote") or "")
        rec_conds.append({"condition_id": c["id"], "condition_type": c["type"], "source_section": sec, "source_text": src,
                          "source_start": a, "source_end": b, "statement_ids": c.get("statement_ids") or [],
                          "condition_text": c.get("condition_text", ""), "attribute_key": c.get("attribute_key", ""),
                          "attribute_status": c["_attr"], "attribute_reason": c.get("attribute_reason", ""),
                          "operator": c["operator"], "value": c.get("value"), "unit": c.get("unit"),
                          "negated": bool(c.get("negated")), "applies_to": c.get("applies_to", "applicant"),
                          "time_reference": c.get("time_reference"), "logic_group_id": parent.get(c["id"]),
                          "confidence": float(c.get("confidence", 0)), "ambiguity": c.get("ambiguity"),
                          "evidence_status": ev, "added_by_gap_review": bool(c.get("_from_gap"))})
        if ev != "verified":
            flags.append(f"{c['id']}: evidence {ev}")
    quality = {"flags": flags, "missing_labels": missing_labels, "gap_review": gap_info,
               "structural_normalisations": norm_notes, "independent_review": blind_info, "logic_pass": logic_pass,
               "label_counts": _count(labels.values())}
    record = {**base, "conditions": rec_conds, "logic_tree": tree,
              "custom_attribute_proposals": [dict(p, source_scheme_ids=[sid],
                                                  source_evidence=[c["source_text"] for c in rec_conds if c["attribute_key"] == k][:3])
                                             for k, p in proposals.items()],
              "exclusions": [c["condition_id"] for c in rec_conds if c["condition_type"] == "exclusion"],
              "exceptions": [c["condition_id"] for c in rec_conds if c["condition_type"] == "exception"],
              "priorities": [c["condition_id"] for c in rec_conds if c["condition_type"] == "priority"],
              "documents": out["documents"], "application_requirements": out["application_requirements"],
              "benefits": out["benefits"], "post_approval_obligations": out["post_approval_obligations"],
              "statement_labels": labels}
    if flags or unresolved or missing_labels:
        status = "needs_review"
    return _final(base, sch, status, record["conditions"], tree, record["custom_attribute_proposals"], record,
                  unresolved, quality, calls)


def _final(base, sch, status, conditions, tree, proposals, record, unresolved, quality, calls):
    rec = dict(record) if record else {}
    rec.update(base)
    rec.update({"extraction_status": status, "conditions": conditions, "logic_tree": tree,
                "custom_attribute_proposals": proposals, "unresolved_items": unresolved, "quality": quality})
    for k in ("exclusions", "exceptions", "priorities", "documents", "application_requirements", "benefits"):
        rec.setdefault(k, [])
    labels = rec.get("statement_labels") or {}
    cond_stmts = [s for s in sch.statements if labels.get(s.id) in COND_LABELS]
    cited = {x for c in conditions for x in c.get("statement_ids", [])}
    rec["coverage"] = {"statements": len(sch.statements), "classified": len(labels),
                       "condition_statements": len(cond_stmts),
                       "condition_statements_cited": sum(1 for s in cond_stmts if s.id in cited or (s.duplicate_of in cited)),
                       "unresolved_items": len(unresolved)}
    rec["provenance"] = {"calls": calls, "input_tokens": sum(c.get("input_tokens", 0) for c in calls),
                         "output_tokens": sum(c.get("output_tokens", 0) for c in calls),
                         "providers": sorted({f"{c['provider']}/{c['model']}" for c in calls})}
    rec["source_sections"] = {k: len(v) for k, v in sch.sections.items()}
    errs = _errors(_VAL["record"], rec)
    if errs:
        rec["extraction_status"] = "failed"
        rec["quality"] = dict(rec.get("quality") or {}, record_schema_errors=errs)
    return rec


def _dedupe_ids(conds, flags, taken=None):
    seen = set(taken or ())
    out = []
    for i, c in enumerate(conds):
        c = dict(c)
        cid = c.get("id") or f"C{i + 1}"
        if cid in seen:
            new = f"{cid}_{i + 1}"
            flags.append(f"duplicate condition id {cid} renamed to {new}")
            cid = new
        c["id"] = cid
        seen.add(cid)
        out.append(c)
    return out


def _type_check(c, attr, flags):
    if not attr:
        return
    dt = (attr.get("data_type") or "").lower()
    op = c.get("operator")
    if dt in ("bool", "boolean") and op not in ("is_true", "is_false", "equals", "not_equals", "exists", "not_exists"):
        flags.append(f"{c['id']}: operator {op} on yes/no attribute {attr['key']}")
    if dt in ("int", "float", "integer", "number") and op in ("is_true", "is_false"):
        flags.append(f"{c['id']}: yes/no operator on numeric attribute {attr['key']}")
    allowed = {v["value"] if isinstance(v, dict) else v for v in attr.get("values") or []}
    if allowed and dt in ("enum", "multi_enum") and op in ("equals", "not_equals", "in", "not_in"):
        vals = c.get("value") if isinstance(c.get("value"), list) else [c.get("value")]
        bad = [v for v in vals if v not in allowed]
        if bad:
            flags.append(f"{c['id']}: value(s) {bad} not allowed for {attr['key']}")


def _logic(nodes, root, conds):
    flags = []
    cids = {c["id"]: c for c in conds}
    nmap = {n["node_id"]: n for n in nodes}
    parent = {}
    eligible = {c["id"] for c in conds if c["type"] != "priority"}

    def build(nid, stack):
        if nid in cids:
            if cids[nid]["type"] == "priority":
                flags.append(f"priority {nid} placed in the logic tree (removed)")
                return None
            return {"condition_id": nid}
        n = nmap.get(nid)
        if n is None:
            flags.append(f"logic reference {nid!r} does not exist")
            return None
        if nid in stack:
            flags.append(f"logic cycle at {nid}")
            return None
        kids = []
        for ch in n["children"]:
            k = build(ch, stack | {nid})
            if k is not None:
                kids.append(k)
                if "condition_id" in k:
                    parent.setdefault(k["condition_id"], nid)
        if n["op"] == "NOT" and len(kids) > 1:          # "none of these": NOT(OR(...)), a defined reading
            kids = [{"node_id": f"{nid}_any", "op": "OR", "children": kids}]
        elif n["op"] == "NOT" and not kids:
            flags.append(f"NOT node {nid} has no children")
        return {"node_id": nid, "op": n["op"], "children": kids}

    tree = build(root, frozenset()) if root else None
    placed = set(parent)
    for c in conds:                      # gap-review additions: inclusion -> root AND, exclusion -> NOT
        if c["id"] in eligible and c["id"] not in placed and c.get("_from_gap") and c["type"] in ("inclusion", "exclusion"):
            leaf = {"condition_id": c["id"]}
            item = leaf if c["type"] == "inclusion" else {"node_id": f"N_gap_{c['id']}", "op": "NOT", "children": [leaf]}
            if tree is None:
                tree = {"node_id": "N_root", "op": "AND", "children": [item]}
            elif tree["op"] != "AND":
                tree = {"node_id": "N_root", "op": "AND", "children": [tree, item]}
            else:
                tree["children"].append(item)
            parent[c["id"]] = item.get("node_id", tree["node_id"])
            placed.add(c["id"])
    for cid in sorted(eligible - placed):
        flags.append(f"{cid} ({cids[cid]['type']}) is not placed in the logic tree")
    # exclusions must be negated somewhere above them (or expressed with a negative operator)

    def neg_ok(node, negs=0):
        if node is None:
            return
        if "condition_id" in node:
            c = cids[node["condition_id"]]
            positive = c["operator"] not in ("is_false", "not_equals", "not_in", "not_exists") and not c.get("negated")
            if c["type"] == "exclusion" and positive and negs % 2 == 0:
                flags.append(f"{c['id']}: exclusion is not under NOT (would make the excluded group a requirement)")
            return
        for ch in node["children"]:
            neg_ok(ch, negs + (node["op"] == "NOT"))
    neg_ok(tree)
    return tree, flags, parent


def _risky(record, flags, mode):
    if mode == "all":
        return True
    conds = record["conditions"]
    ops = json.dumps(record["logic_tree"] or {})
    return (len(conds) >= 8 or '"OR"' in ops or '"NOT"' in ops or any(c["condition_type"] == "exception" for c in conds)
            or any(c["ambiguity"] for c in conds) or any(c.get("added_by_gap_review") for c in conds) or bool(flags))


def _count(xs):
    d = {}
    for x in xs:
        d[x] = d.get(x, 0) + 1
    return d
