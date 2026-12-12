"""Merge audited/extracted checkpoints into the final deliverable files.

Outputs in output/:
  conditions_final.json      every scheme with requirements + logic + provenance
  conditions_final.jsonl     one scheme per line
  conditions_flat.csv        one requirement per row (spreadsheet/review friendly)
"""

import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

OUT = os.path.join(ec.BASE, "output")
CK = os.path.join(OUT, "checkpoints")
work = {r["scheme_id"]: r for r in json.load(open(os.path.join(OUT, "work_records.json")))}

best = {}
for fn in sorted(os.listdir(CK)):
    if not fn.endswith(".json"):
        continue
    with open(os.path.join(CK, fn), encoding="utf-8") as f:
        d = json.load(f)
    sid = d["scheme_id"]
    prev = best.get(sid)
    if prev is None:
        best[sid] = d
        continue
    # a record with no structural problems always wins; then the most complete one;
    # audit wins a tie
    def rank(x):
        return (not (x.get("problems") or []), len(x.get("requirements") or {}),
                x.get("mode") == "audit")
    if rank(d) > rank(prev):
        best[sid] = d

final = []
for sid, d in sorted(best.items()):
    w = work.get(sid, {})
    d = ec.normalise_record(dict(d), w.get("source_text"))
    problems = ec.validate(d.get("requirements") or {}, d.get("logic"))
    notes = list(d.get("changes") or [])
    for p in (d.get("problems") or []):
        if p.startswith("audit returned empty") and d.get("requirements") and not problems:
            # provenance only: the kept extraction is complete and valid
            notes.append("audit re-run returned no changes; kept the earlier extraction")
    final.append({
        "scheme_id": sid,
        "scheme_name": d.get("scheme_name"),
        "scope": w.get("classification"),
        "allowed_states": w.get("allowed_states"),
        "requirements": d.get("requirements") or {},
        "logic": d.get("logic"),
        "review_status": "corrected" if d.get("changes") else ("checked" if d["mode"] == "audit" else "extracted"),
        "changes_made": notes,
        "model": d.get("model"),
        "problems": problems,
    })

with open(os.path.join(OUT, "conditions_final.json"), "w", encoding="utf-8") as f:
    json.dump(final, f, ensure_ascii=False, indent=1)

with open(os.path.join(OUT, "conditions_final.jsonl"), "w", encoding="utf-8") as f:
    for rec in final:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

fields = ["scheme_id", "scheme_name", "scope", "requirement_id", "category", "kind", "subject",
          "mandatory", "attribute", "operator", "value", "condition_text", "evidence",
          "section", "nature", "confidence"]
rows = []
for rec in final:
    for rid, r in rec["requirements"].items():
        rows.append({
            "scheme_id": rec["scheme_id"], "scheme_name": rec["scheme_name"],
            "scope": rec["scope"], "requirement_id": rid,
            **{k: r.get(k) for k in fields if k in r},
        })


def write_rows(path, subset):
    with open(os.path.join(OUT, path), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(subset)


# the two section files are a partition of the flat file: same rows, split on scope
ks = [r for r in rows if r["scope"] == "karnataka_specific"]
ct = [r for r in rows if r["scope"] == "central"]
assert len(ks) + len(ct) == len(rows), f"scope split loses rows: {len(ks)}+{len(ct)} != {len(rows)}"
write_rows("conditions_flat.csv", rows)
write_rows("conditions_karnataka_specific.csv", ks)
write_rows("conditions_central_applicable_to_karnataka.csv", ct)

missing = sorted(set(work) - set(best))
n_req = sum(len(r["requirements"]) for r in final)
print(f"schemes in output: {len(final)} of {len(work)}")
print(f"requirements: {n_req}")
print(f"still missing: {len(missing)}")
print(f"corrected by audit: {sum(1 for r in final if r['review_status'] == 'corrected')}")
print(f"with logic tree: {sum(1 for r in final if r['logic'])}")
