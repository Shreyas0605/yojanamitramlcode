"""Final cleanup: drop duplicate requirements within a scheme, repair any tree left behind."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

CK = ec.CKPT


def key(r):
    def norm(s):
        return " ".join(re.findall(r"[a-z0-9]+", str(s or "").lower()))
    text = norm(r.get("condition_text"))
    if text:
        return text
    return "|".join(norm(r.get(k)) for k in ("attribute", "operator", "value", "subject"))


total = 0
touched = 0
for fn in sorted(os.listdir(CK)):
    if not fn.endswith(".json"):
        continue
    path = os.path.join(CK, fn)
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    reqs = d.get("requirements") or {}
    if len(reqs) < 2:
        continue
    seen, keep, dropped = {}, {}, []
    for rid, r in reqs.items():
        k = key(r)
        if k and k in seen:
            dropped.append(rid)
        else:
            if k:
                seen[k] = rid
            keep[rid] = r
    if not dropped:
        continue
    logic = ec.prune_tree(d.get("logic"), set(dropped)) if d.get("logic") else None
    d["requirements"] = keep
    d["logic"] = logic
    d["changes"] = (d.get("changes") or []) + [f"removed {len(dropped)} duplicate requirement(s)"]
    d["problems"] = ec.validate(keep, logic)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    touched += 1
    total += len(dropped)

print(f"schemes deduped: {touched}, duplicates removed: {total}")
