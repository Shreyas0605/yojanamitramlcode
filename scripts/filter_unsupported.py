"""Remove requirements whose evidence is not in the source text (model-memory padding)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

CK = os.path.join(ec.BASE, "output", "checkpoints")
recs = {r["scheme_id"]: r for r in json.load(open(os.path.join(ec.BASE, "output", "work_records.json")))}

total_dropped = 0
touched = 0
for fn in sorted(os.listdir(CK)):
    if not fn.endswith(".json"):
        continue
    path = os.path.join(CK, fn)
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    reqs = d.get("requirements") or {}
    if not reqs:
        continue
    rec = recs.get(d["scheme_id"]) or {}
    kept, logic, notes = ec.filter_unsupported(reqs, d.get("logic"), rec)
    if notes:
        d["requirements"] = kept
        d["logic"] = logic
        d["changes"] = (d.get("changes") or []) + notes
        d["problems"] = ec.validate(kept, logic)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        touched += 1
        total_dropped += len(reqs) - len(kept)
print(f"schemes cleaned: {touched}, requirements dropped: {total_dropped}")
