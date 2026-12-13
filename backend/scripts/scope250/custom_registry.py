"""Build, validate and (optionally) register every custom attribute referenced by the 250 rules.

Validation: every referenced attribute must resolve to a definition, have a type compatible with
every operator/value used against it, carry a scope, and be evaluable by the deterministic engine.

Registration: adds missing definitions to `ym_attribute_definition` (idempotent, never overwrites an
existing id). A timestamped backup of the SQLite file is made before the first write.

Usage:
    python -X utf8 scripts/scope250/custom_registry.py            # write artifact + validate
    python -X utf8 scripts/scope250/custom_registry.py --register # also register missing definitions
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sqlite3
from collections import Counter, OrderedDict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"
DB = ROOT / "instance" / "yojanamitra.db"

import build_validation as BV  # loads the read-only dynamic registry and THRESHOLD_DEFS
A = BV.A
L = BV.L


def collect(rules):
    used = OrderedDict()
    for sch in rules:
        items = list(sch["requirements"].values()) + list(sch.get("post_enrolment_or_procedural", {}).values())
        for rq in items:
            aid = rq.get("attribute")
            if not aid or aid in ("__condition__", "__unverified__"):
                continue
            u = used.setdefault(aid, {"attribute": aid, "schemes": set(), "subjects": set(), "operators": set(),
                                      "values": [], "descriptions": [], "verification_basis": set()})
            u["schemes"].add(sch["scheme_id"])
            u["subjects"].add(rq.get("subject") or "applicant")
            u["operators"].add(rq.get("operator"))
            u["values"].append(rq.get("value"))
            u["descriptions"].append(rq.get("description") or "")
            u["verification_basis"].add(rq.get("verification_basis"))
            aw = rq.get("applies_when")
            if aw and aw.get("attribute"):
                a2 = aw["attribute"]
                v = used.setdefault(a2, {"attribute": a2, "schemes": set(), "subjects": set(),
                                         "operators": set(), "values": [], "descriptions": [],
                                         "verification_basis": set()})
                v["schemes"].add(sch["scheme_id"])
                v["operators"].add(aw.get("operator"))
                v["values"].append(aw.get("value"))
                v["subjects"].add(rq.get("subject") or "applicant")
                v["verification_basis"].add("applicant_reported")
    return used


def infer_definition(aid, u):
    if aid in BV.THRESHOLD_DEFS:
        return dict(BV.THRESHOLD_DEFS[aid])
    d = BV.NEW_DEFS.get(aid)
    if d:
        return {"label": d.get("label") or aid, "data_type": d.get("data_type") or "bool",
                "question": d.get("question") or (u["descriptions"][0] if u["descriptions"] else aid),
                "options": d.get("options") or [], "unit": d.get("unit")}
    ops = u["operators"]
    vals = [v for v in u["values"] if v is not None]
    if ops & {"is_true", "is_false"} or all(isinstance(v, bool) for v in vals) and vals:
        dtype = "bool"
    elif any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
        dtype = "float" if any(isinstance(v, float) for v in vals) else "int"
    elif vals and all(isinstance(v, str) for v in vals):
        dtype = "enum" if ops & {"in", "not_in", "eq", "neq"} else "text"
    else:
        dtype = "bool"
    options = []
    if dtype in ("enum", "multi_enum"):
        seen = []
        for v in vals:
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and x not in seen:
                    seen.append(x)
        options = [{"value": x, "label": x.replace("_", " ").title()} for x in seen[:40]]
    desc = next((x for x in u["descriptions"] if x), aid)
    return {"label": aid.replace("x_", "").replace("_", " ")[:200].title(),
            "data_type": dtype, "question": (desc[:300] if len(desc) >= 8 else f"Please answer: {aid}?"),
            "options": options, "unit": None}


def compatible(attr, rq):
    t, op, val = attr.type, rq.get("operator"), rq.get("value")
    if op in ("is_true", "is_false"):
        return t == A.BOOL
    if t == A.BOOL:
        return op in ("eq", "neq", "in", "not_in") and (val is None or isinstance(val, bool)
                                                        or str(val).lower() in ("true", "false", "yes", "no"))
    if t in (A.INT, A.FLOAT):
        if op == "between":
            return isinstance(val, list) and len(val) == 2 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool) for x in val)
        if op in ("in", "not_in"):
            return isinstance(val, list) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in val)
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if t == A.ENUM:
        if op in ("gte", "lte", "gt", "lt", "between"):
            return getattr(attr, "ordinal", None) is not None
        return op in ("eq", "neq", "in", "not_in", "contains_any", "contains_all", "not_contains")
    if t in (A.MULTI, A.TEXT):
        return op in ("eq", "neq", "in", "not_in", "contains_any", "contains_all", "not_contains")
    if t == A.DATE:
        return op in ("eq", "neq", "gt", "gte", "lt", "lte")
    return False


def build_and_validate(rules, register=False):
    used = collect(rules)
    definitions, errors, scope_missing = OrderedDict(), [], []
    for aid, u in used.items():
        canon = BV.resolve_attr(aid)
        attr = A.REGISTRY.get(canon)
        cls = BV.attr_class(aid)["class"]
        if attr is None:
            if cls == "new_custom":
                d = infer_definition(canon, u)
                BV.register_new_custom(canon, definition=d, req=next(
                    (r for s in rules for r in s["requirements"].values() if r.get("attribute") == aid), None))
                attr = A.REGISTRY.get(canon)
                definitions[canon] = {**d, "id": canon, "class": "new_custom", "schemes": sorted(u["schemes"]),
                                      "scope": sorted(u["subjects"]), "usage": len(u["schemes"]),
                                      "verification_basis": sorted(x for x in u["verification_basis"] if x)}
            else:
                errors.append({"attribute": aid, "error": "unresolved attribute"})
                continue
        else:
            definitions[canon] = {"id": canon, "class": cls,
                                  "label": attr.label, "data_type": attr.type, "question": attr.question,
                                  "unit": attr.unit, "options": [{"value": o.value, "label": o.label} for o in attr.options],
                                  "schemes": sorted(u["schemes"]), "scope": sorted(u["subjects"] or {"applicant"}),
                                  "usage": len(u["schemes"]),
                                  "verification_basis": sorted(x for x in u["verification_basis"] if x)}
        if not u["subjects"]:
            scope_missing.append(aid)
        # type/operator compatibility across every use
        for sch in rules:
            for rid, rq in list(sch["requirements"].items()) + list(sch.get("post_enrolment_or_procedural", {}).items()):
                if BV.resolve_attr(rq.get("attribute") or "") == canon and not compatible(attr, rq):
                    errors.append({"attribute": canon, "scheme_id": sch["scheme_id"], "rule_id": rid,
                                   "error": f"incompatible operator/value {rq.get('operator')} {rq.get('value')!r} "
                                            f"for type {attr.type}"})
        # engine evaluability on one requirement
        sample = next((rq for sch in rules for rq in sch["requirements"].values()
                       if BV.resolve_attr(rq.get("attribute") or "") == canon), None)
        if sample is not None and cls != "condition_answer":
            facts, unresolved = BV.solve_constraints([(sample, L.MET)])
            if unresolved and sample.get("attribute") not in ("__condition__",):
                errors.append({"attribute": canon, "scheme_id": None, "rule_id": sample.get("id"),
                               "error": "not evaluable by the engine", "detail": unresolved[:2]})
    scope_file = OUT / "scope_created_attributes.json"
    scope_ids = set()
    if scope_file.exists():
        try:
            scope_ids.update(json.loads(scope_file.read_text(encoding="utf-8")))
        except Exception:
            pass
    scope_ids.update(k for k, v in definitions.items() if v["class"] == "new_custom")
    scope_file.write_text(json.dumps(sorted(scope_ids), indent=1, ensure_ascii=False), encoding="utf-8")
    db_registered, pending = 0, []
    if DB.exists() and scope_ids:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        have = {r[0] for r in con.execute("select id from ym_attribute_definition")}
        con.close()
        db_registered = len(scope_ids & have)
        pending = sorted(scope_ids - have)
    scope_defs = {}
    if scope_ids:
        for aid in sorted(scope_ids):
            d = definitions.get(aid)
            if d:
                scope_defs[aid] = {k: d.get(k) for k in
                                   ("id", "label", "data_type", "question", "unit", "options", "scope",
                                    "verification_basis", "schemes")}
    artifact = {
        "schema_version": "scope250-custom-registry-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "attributes_used": len(definitions),
        "scope_created": sorted(k for k, v in definitions.items() if v["class"] == "new_custom"),
        "scope_created_total": len(scope_ids),
        "scope_created_definitions": scope_defs,
        "db_registration": {"registered": db_registered, "pending": pending},
        "counts": dict(Counter(v["class"] for v in definitions.values())),
        "validation": {"errors": errors, "missing_scope": scope_missing,
                       "all_resolvable": not errors},
        "definitions": definitions,
    }
    (OUT / "custom_attributes_250.json").write_text(json.dumps(artifact, indent=1, ensure_ascii=False),
                                                   encoding="utf-8")
    if register:
        reg = register_definitions([v for v in definitions.values() if v["class"] == "new_custom"])
        artifact["registration"] = reg
        (OUT / "custom_attributes_250.json").write_text(json.dumps(artifact, indent=1, ensure_ascii=False),
                                                       encoding="utf-8")
    return artifact


def register_definitions(defs):
    if not DB.exists():
        return {"status": "db_not_found"}
    backup = DB.with_suffix(".db.scope250.bak")
    if not backup.exists():
        shutil.copy2(DB, backup)
    con = sqlite3.connect(DB)
    cur = con.cursor()
    inserted, skipped, conflicts = [], [], []
    for d in defs:
        aid = d["id"]
        exists = cur.execute("select id, data_type, label from ym_attribute_definition where id=?", (aid,)).fetchone()
        if exists:
            if exists[1] != d["data_type"]:
                conflicts.append({"id": aid, "existing_type": exists[1], "new_type": d["data_type"]})
            skipped.append(aid)
            continue
        options = d.get("options") or []
        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")
        cur.execute(
            "insert into ym_attribute_definition"
            "(id,label,data_type,question,category,options_json,unit,ttl_days,created_from_scheme_id,usage_count,"
            "created_at) values(?,?,?,?,?,?,?,?,?,?,?)",
            (aid, d["label"][:300], d["data_type"], (d["question"] or d["label"])[:300], "other",
             json.dumps(options), d.get("unit"), 730,
             (d.get("schemes") or [None])[0], len(d.get("schemes") or []), created_at))
        inserted.append(aid)
    con.commit()
    con.close()
    return {"status": "ok", "inserted": len(inserted), "skipped_existing": len(skipped),
            "conflicts": conflicts, "backup": str(backup), "inserted_ids": inserted}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", action="store_true")
    args = ap.parse_args()
    rules = json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]
    art = build_and_validate(rules, register=args.register)
    print(f"custom registry: {art['attributes_used']} attributes; "
          f"{len(art['validation']['errors'])} validation errors; counts={art['counts']}")
    if args.register:
        print("registration:", {k: v for k, v in art.get("registration", {}).items() if k != "inserted_ids"})
    return art


if __name__ == "__main__":
    main()
