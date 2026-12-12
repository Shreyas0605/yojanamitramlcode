"""Re-extract schemes whose source text is short and whose extraction came back empty or thin."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

CK = os.path.join(ec.BASE, "output", "checkpoints")
recs = {r["scheme_id"]: r for r in json.load(open(os.path.join(ec.BASE, "output", "work_records.json")))}

targets = []
if len(sys.argv) > 1:
    targets = [int(x) for x in sys.argv[1].split(",")]
else:
    for fn in sorted(os.listdir(CK)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(CK, fn), encoding="utf-8") as f:
            d = json.load(f)
        if not d.get("requirements"):
            targets.append(d["scheme_id"])

for sid in targets:
    rec = recs.get(sid)
    if not rec:
        continue
    prompt, _ = ec.build_prompt(rec, "extract")
    prompt += ec.SPARSE_ADDENDUM
    data = ec.parse_json(ec.chat(ec.MODEL, prompt))
    reqs = {rid: ec.clean_requirement(r) for rid, r in (data.get("requirements") or {}).items()}
    logic = data.get("logic")
    reqs, logic, notes = ec.filter_unsupported(reqs, logic, rec)
    path = os.path.join(CK, f"extract_{sid}.json")
    old = {}
    for fn in (f"extract_{sid}.json", f"audit_{sid}.json"):
        p = os.path.join(CK, fn)
        if os.path.exists(p):
            old = json.load(open(p))
            break
    out = {
        "scheme_id": sid,
        "scheme_name": rec.get("scheme_name"),
        "requirements": reqs,
        "logic": logic,
        "problems": ec.validate(reqs, logic),
        "changes": ["re-extracted from short source"] + notes,
        "model": ec.MODEL,
        "mode": old.get("mode", "extract"),
        "ts": __import__("time").strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{sid}: {len(reqs)} requirement(s) from {len(rec['source_text']['eligibility'])} chars of eligibility")
