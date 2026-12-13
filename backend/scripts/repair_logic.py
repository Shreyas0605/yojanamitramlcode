"""Repair logic trees that dropped requirements. Idempotent; rewrites only defective checkpoints."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

CK = os.path.join(ec.BASE, "output", "checkpoints")
recs = {r["scheme_id"]: r for r in json.load(open(os.path.join(ec.BASE, "output", "work_records.json")))}

fixed = 0
checked = 0
for fn in sorted(os.listdir(CK)):
    if not fn.endswith(".json"):
        continue
    path = os.path.join(CK, fn)
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    reqs = d.get("requirements") or {}
    if not reqs:
        continue
    ids = set()
    ec.walk_collect(d.get("logic"), ids)
    orphans = [rid for rid in reqs if rid not in ids]
    checked += 1
    if not orphans:
        continue
    rec = recs.get(d["scheme_id"]) or {}
    new_logic, notes = ec.repair_orphans(rec, reqs, d.get("logic"))
    d["logic"] = new_logic
    d["changes"] = (d.get("changes") or []) + notes
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    fixed += 1
    print(f"{d['scheme_id']}: {notes}")

print(f"checked {checked}, repaired {fixed}")
