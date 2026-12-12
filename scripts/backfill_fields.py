"""Backfill derived fields on existing checkpoints (idempotent)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

CK = os.path.join(ec.BASE, "output", "checkpoints")
n = 0
for fn in os.listdir(CK):
    if not fn.endswith(".json"):
        continue
    path = os.path.join(CK, fn)
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    reqs = d.get("requirements") or {}
    if not reqs:
        continue
    d["requirements"] = {rid: ec.derive_fields(dict(r)) for rid, r in reqs.items()}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    n += 1
print(f"backfilled {n} checkpoints")
