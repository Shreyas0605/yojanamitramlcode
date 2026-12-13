"""Build work_records.json: one record per relevant scheme (1115) with source text,
plus existing requirements/logic from deepseek_extractions.json for schemes already done."""

import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH = "/vercel/sandbox/uploads/e345f869-baa3-4b1c-b5ab-22ab78f8d010/original/schemes.json"
EXT = "/vercel/sandbox/uploads/2768291b-eb48-41d3-bb74-29903723ac65/original/deepseek_extractions.json"
CLASS = os.path.join(BASE, "karnataka", "all_schemes_classified.json")
OUT = os.path.join(BASE, "output", "work_records.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

schemes = {s["id"]: s for s in json.load(open(SCH))}
ext = json.load(open(EXT))

# existing extractions: primary_record wins, then nvidia_priority_run.extraction
existing = {}
for s in ext["schemes"]:
    sid = s["scheme_id"]
    pr = s.get("primary_record")
    if pr is None:
        nv = (s.get("nvidia_priority_run") or {}).get("extraction") or {}
        if nv.get("requirements"):
            pr = nv
    if pr and pr.get("requirements"):
        existing[sid] = {"requirements": pr["requirements"], "logic": pr.get("logic"),
                         "model": pr.get("model"), "prev_status": s.get("classification"),
                         "prev_cohort": s.get("cohort")}

classif = {r["id"]: r for r in json.load(open(CLASS))}
relevant = {i for i, r in classif.items() if r["classification"] in ("central", "karnataka_specific")}
print(f"relevant: {len(relevant)}, with existing extraction: {len(relevant & set(existing))}, "
      f"missing: {len(relevant - set(existing))}")

records = []
for sid in sorted(relevant):
    s = schemes[sid]
    cat = classif[sid]
    st_fields = ("eligibility", "exclusions", "benefits", "documents_required", "application_process")
    exclude = {"id", "name", "application_link"} | set(st_fields)
    has_text = any((s.get(k) or "").strip() for k in st_fields)
    ex = existing.get(sid)
    records.append({
        "scheme_id": sid,
        "scheme_name": s["name"],
        "classification": cat["classification"],
        "allowed_states": s.get("allowed_states"),
        "source_text": {k: s.get(k) or "" for k in st_fields},
        "catalogue_structured": {k: s.get(k) for k in s if k not in exclude},
        "existing": ex,
        "no_text": not has_text,
    })

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False)
print(f"wrote {len(records)} records -> {OUT}")
