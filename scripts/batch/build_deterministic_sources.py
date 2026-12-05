"""Generate source-grounded requirement payloads for schemes with no DB/JSONL extraction.

Uses the repository's deterministic extractor (no network). Output is written into the
scope's `llm_missing/` directory in the same payload shape build_validation expects, so the
normal build, engine validation and hardening pipeline can consume it unchanged.

Every condition keeps its exact source sentence and is marked with the deterministic
extraction method; uncertain clauses remain review_required.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from ymcore import attributes as A  # noqa: E402
from deterministic_extractor_v0_6.extractor import extract_scheme  # noqa: E402
from deterministic_extractor_v0_6.text_processor import sentences as split_sentences  # noqa: E402

CATALOGUE = ROOT / "data" / "scheme_catalog.json.gz"
DB = ROOT / "instance" / "yojanamitra.db"
NVIDIA = ROOT / "data" / "extracted_conditions_nvidia.jsonl"

CONDITION_CLASSES = {"mandatory_eligibility", "conditional_eligibility", "exclusion",
                     "exception_relaxation", "priority", "ambiguous_requiring_review"}


def load_registry():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    cols = [d[1] for d in con.execute("PRAGMA table_info(ym_attribute_definition)")]
    A.REGISTRY.load_dynamic([dict(zip(cols, r)) for r in con.execute("select * from ym_attribute_definition")])
    con.close()
    return {a.id: {"id": a.id, "label": a.label, "type": a.type,
                   "options": [o.value for o in a.options], "dynamic": a.dynamic, "aliases": []}
            for a in A.REGISTRY.all()}


def db_ok_ids():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ids = {r[0] for r in con.execute("select distinct scheme_id from ym_scheme_requirements where status='ok'")}
    con.close()
    return ids


def jsonl_ids():
    ids = set()
    if NVIDIA.exists():
        for line in open(NVIDIA, encoding="utf-8"):
            try:
                ids.add(json.loads(line)["scheme_id"])
            except Exception:
                continue
    return ids


_OP_ALIASES = {
    "between_inclusive": "between", "between_exclusive": "between_inclusive_exclusive",
    "one_of": "in", "any_of": "in", "none_of": "not_in", "==": "eq", "=": "eq",
    ">=": "gte", "<=": "lte", ">": "gt", "<": "lt", "range": "between",
}


def _normalize_op(op, value, text):
    op = str(op or "").strip().lower()
    op = _OP_ALIASES.get(op, op)
    if op in ("mentioned", ""):
        t = str(text or "").lower()
        if re.search(r"\band above\b|\bor above\b|\bat least\b|\bminimum\b|\bnot less than\b", t):
            op = "gte"
        elif re.search(r"\band below\b|\bor below\b|\bat most\b|\bmaximum\b|\bnot (?:more|exceed)\b|\bup to\b", t):
            op = "lte"
        else:
            op = "is_true"
    if op == "between_inclusive_exclusive":
        op = "between"
    return op


def _compatible(attr_id, op, value):
    d = A.REGISTRY.get(A.REGISTRY.resolve(attr_id))
    if d is None:
        return False
    t = d.type
    if t == A.BOOL:
        return op in ("is_true", "is_false", "eq", "neq")
    if t in (A.INT, A.FLOAT):
        if op == "between":
            return isinstance(value, (list, tuple)) and len(value) == 2
        if op in ("in", "not_in"):
            return isinstance(value, (list, tuple))
        return op in ("gt", "gte", "lt", "lte", "eq", "neq") and isinstance(value, (int, float)) \
            and not isinstance(value, bool)
    if t == A.ENUM:
        return op in ("eq", "neq", "in", "not_in", "contains_any") and value is not None
    if t in (A.MULTI, A.TEXT):
        return op in ("eq", "neq", "in", "not_in", "contains_any", "contains_all", "not_contains") and value is not None
    if t == A.DATE:
        return op in ("eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte") and value is not None
    return False


def _req_from_condition(rid, c, registry):
    attrs = [a for a in (c.get("attributes") or [])
             if a.get("attribute_key") and A.REGISTRY.get(A.REGISTRY.resolve(a["attribute_key"])) is not None]
    attr = attrs[0]["attribute_key"] if attrs else "__condition__"
    kind = "exclusion" if c.get("condition_kind") == "exclusion" else "inclusion"
    negate = bool(c.get("negated")) or kind == "exclusion"
    text = c.get("condition_text") or c.get("source_sentence") or ""
    op = _normalize_op(c.get("operator"), c.get("value"), text)
    value = c.get("value")
    reviews = list(c.get("review_reasons") or [])
    if attr == "documents_available":
        reviews.append("document requirement; represented as a verbatim question")
        attr, op, value = "__condition__", "is_true", None
    if attr != "__condition__" and not _compatible(attr, op, value):
        reviews.append(f"extractor operator/attribute incompatible ({attr} {op} {value!r}); "
                       "represented as a verbatim condition")
        attr, op, value = "__condition__", "is_true", None
    if attr == "__condition__":
        op, value = "is_true", None
    mandatory = c.get("condition_kind") != "exception"
    ev = c.get("source_sentence") or c.get("condition_text") or ""
    if not attrs:
        reviews.append("no registered attribute; represented as a verbatim condition")
    return {
        "id": rid,
        "description": (c.get("condition_text") or ev)[:300],
        "condition_text": c.get("condition_text") or ev,
        "kind": kind,
        "subject": c.get("subject_scope") or "applicant",
        "attribute": attr,
        "attribute_raw": attr,
        "operator": op,
        "value": value,
        "negate": negate,
        "mandatory": mandatory,
        "applies_when": None,
        "evidence": ev,
        "section": c.get("source_field") or "eligibility",
        "nature": "objective",
        "confidence": "low" if reviews else "medium",
        "structured_ids": [c.get("condition_id")] if c.get("condition_id") else [],
        "review_flags": reviews,
        "note": (f"deterministic_v0_6; source_class={c.get('source_classification')}"
                 + (f"; condition_kind={c.get('condition_kind')}" if c.get("condition_kind") else "")),
    }


def _logic_groups(conditions, req_ids, mandatory_ids):
    """Group atomic conditions by their source statement; OR groups become any-nodes."""
    groups = {}
    for c, rid in zip(conditions, req_ids):
        if rid not in mandatory_ids:
            continue
        gid = (c.get("logic_group") or {}).get("id") or c.get("condition_id")
        groups.setdefault(gid, {"ids": [], "expr": (c.get("logic_group") or {}).get("expression") or {}})["ids"].append(rid)
    items = []
    for gid, g in groups.items():
        ids = g["ids"]
        expr = g["expr"]
        op = str(expr.get("op") or "").upper()
        connectors = [str(x).upper() for x in expr.get("connectors") or []]
        if len(ids) > 1 and (op in ("OR", "ANY") or any(x in ("OR", "EITHER") for x in connectors)):
            items.append({"op": "any", "items": ids})
        else:
            items.extend(ids)
    return {"op": "all", "items": items} if items else {"op": "all", "items": []}


def _dedupe_contradictions(reqs):
    """Two deterministic clauses that state the same fact with opposite polarity -> keep one."""
    groups = {}
    for rid, rq in reqs.items():
        if rq.get("attribute") in ("__condition__", "__unverified__") or not rq.get("mandatory"):
            continue
        key = (rq.get("attribute"), rq.get("operator"), json.dumps(rq.get("value"), sort_keys=True))
        groups.setdefault(key, []).append(rid)
    dropped = []
    for ids in groups.values():
        if len(ids) < 2:
            continue
        neg = {rid: bool(reqs[rid].get("negate")) for rid in ids}
        if len(set(neg.values())) != 2:
            continue
        keep = next((rid for rid in ids if not neg[rid] and reqs[rid].get("kind") == "inclusion"), ids[0])
        for rid in ids:
            if rid == keep:
                continue
            reqs[rid]["mandatory"] = False
            reqs[rid]["review_flags"] = list(reqs[rid].get("review_flags") or []) + [
                f"duplicate contradictory clause of {keep}; kept out of the executable tree"]
            dropped.append((rid, keep))
    return dropped


def _apply_mutually_exclusive_scopes(reqs, logic):
    """Wrap requirements whose applies_when scopes are mutually exclusive in an any-node."""
    if not isinstance(logic, dict) or logic.get("op") != "all":
        return logic
    items = list(logic.get("items") or [])
    ids = [x for x in items if isinstance(x, str) and x in reqs]
    groups = {}
    for rid in ids:
        aw = reqs[rid].get("applies_when") or {}
        if aw.get("attribute"):
            groups.setdefault(aw["attribute"], []).append(rid)
    replace = {}
    for attr, rids in groups.items():
        if len(rids) < 2:
            continue
        values = []
        for rid in rids:
            v = (reqs[rid].get("applies_when") or {}).get("value")
            values.append(json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else str(v))
            reqs[rid]["review_flags"] = list(reqs[rid].get("review_flags") or []) + [
                f"mutually exclusive '{attr}' scopes; modelled as alternative pathways"]
        if len(set(values)) == len(values):
            for rid in rids:
                replace[rid] = True
    if not replace:
        return logic
    out, emitted = [], set()
    for x in items:
        if isinstance(x, str) and x in replace:
            if attr := next((k for k, v in groups.items() if x in v), None):
                if attr not in emitted:
                    emitted.add(attr)
                    out.append({"op": "any", "items": list(groups[attr])})
            continue
        out.append(x)
    return {"op": "all", "items": out}


def convert(record, registry):
    out = extract_scheme(record, registry)
    conditions = out.get("conditions") or []
    reqs = {}
    req_ids = []
    for i, c in enumerate(conditions, 1):
        rid = f"R{i}"
        reqs[rid] = _req_from_condition(rid, c, registry)
        req_ids.append(rid)
    # fallback: classified eligibility/exclusion statements with no extracted condition
    audit = out.get("statement_audit") or []
    for st in audit:
        if st.get("condition_ids"):
            continue
        if st.get("source_classification") not in CONDITION_CLASSES:
            continue
        rid = f"R{len(reqs) + 1}"
        reqs[rid] = {
            "id": rid, "description": st.get("source_text", "")[:300],
            "condition_text": st.get("source_text", ""), "kind": "inclusion",
            "subject": "applicant", "attribute": "__condition__", "attribute_raw": "__condition__",
            "operator": "is_true", "value": None, "negate": False, "mandatory": True,
            "applies_when": None, "evidence": st.get("source_text", ""), "section": st.get("source_field"),
            "nature": "objective", "confidence": "low", "structured_ids": [st.get("statement_id")],
            "review_flags": ["source-grounded verbatim condition; atomic extraction unavailable"],
            "note": "deterministic_v0_6 fallback from classified statement",
        }
        req_ids.append(rid)
    if not reqs:
        # last resort: keep source-grounded verbatim conditions for the eligibility text
        for field in ("eligibility", "exclusions"):
            for text, _s, _e in split_sentences(record.get(field)):
                if not text.strip():
                    continue
                rid = f"R{len(reqs) + 1}"
                reqs[rid] = {
                    "id": rid, "description": text[:300], "condition_text": text, "kind": "inclusion",
                    "subject": "applicant", "attribute": "__condition__", "attribute_raw": "__condition__",
                    "operator": "is_true", "value": None, "negate": False, "mandatory": True,
                    "applies_when": None, "evidence": text, "section": field, "nature": "objective",
                    "confidence": "low", "structured_ids": [],
                    "review_flags": ["deterministic extractor found no atomic condition; verbatim fallback"],
                    "note": "deterministic_v0_6 verbatim fallback",
                }
                req_ids.append(rid)
    dropped = _dedupe_contradictions(reqs)
    mandatory = {rid for rid, rq in reqs.items() if rq["mandatory"]}
    if conditions:
        logic = _logic_groups(conditions, req_ids[:len(conditions)], mandatory)
        fallback_ids = [rid for rid in reqs if rid not in set(req_ids[:len(conditions)])
                        and reqs[rid].get("mandatory")]
        if fallback_ids:
            logic = {"op": "all", "items": [logic] + fallback_ids}
    else:
        logic = {"op": "all", "items": [rid for rid in reqs if reqs[rid].get("mandatory")]}
    logic = _apply_mutually_exclusive_scopes(reqs, logic)
    return {
        "scheme_id": record["id"], "scheme_name": record.get("name"),
        "status": "ok", "error": None, "requirements": reqs, "logic": logic,
        "documents": [], "review": out.get("unresolved") or [], "notes": {
            "extraction_method": "deterministic_contextual_rules_v0_6",
            "statement_count": len(audit),
            "condition_count": len(conditions),
        },
        "summary": out.get("summary"), "provider": "deterministic_v0_6", "model": "rules",
        "source": "deterministic_extractor", "text_hash": None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true",
                    help="overwrite previous deterministic payloads (never LLM payloads)")
    args = ap.parse_args()
    registry = load_registry()
    with gzip.open(CATALOGUE, "rt", encoding="utf-8") as f:
        batch = json.load(f)["schemes"][args.start - 1:args.end]
    have = db_ok_ids() | jsonl_ids()
    missing = [r for r in batch if r["id"] not in have]
    if args.limit:
        missing = missing[:args.limit]
    args.out.mkdir(parents=True, exist_ok=True)
    written = 0
    for rec in missing:
        p = args.out / f"{rec['id']}.json"
        if p.exists():
            try:
                prev = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                prev = {}
            if not (args.force and prev.get("source") == "deterministic_extractor"):
                continue
        payload = convert(rec, registry)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)
        written += 1
        print(f"{rec['id']}: {len(payload['requirements'])} conditions", flush=True)
    print(f"wrote {written} deterministic source payloads; missing before={len(missing)}", flush=True)


if __name__ == "__main__":
    main()
