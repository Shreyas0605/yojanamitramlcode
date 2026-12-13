"""Inspect EXTRACTION_RESULTS.json against EXTRACTION_GROUND_TRUTH.json for manual/rigorous scoring."""
import json
import os

STRESS_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(STRESS_DIR, "EXTRACTION_GROUND_TRUTH.json"), "r", encoding="utf-8") as f:
    gt = json.load(f)
with open(os.path.join(STRESS_DIR, "EXTRACTION_RESULTS.json"), "r", encoding="utf-8") as f:
    res = json.load(f)

gt_by_code = {s["scheme_code"]: s for s in gt["schemes"]}

for r in res["results"]:
    code = r["scheme_code"]
    g = gt_by_code[code]
    print(f"\n=== {code}: {r['name']} (GT={len(g['ground_truth'])}, EXT={len(r['requirements'])}, DYN={len(r['dynamic_attributes_created'])}, QS={len(r['questions_generated'])}, TRUNC={r['truncated_fields']}, NOTES_COMPLETE={r['notes'].get('complete')}, COMBINED_COMPLETE={r['combined_complete']}) ===")
    print("  LOGIC:", json.dumps(r["logic"]))
    if r["notes"].get("dropped"):
        print("  DROPPED:", r["notes"]["dropped"])
    if r["notes"].get("admin"):
        print("  ADMIN_NOTES:", r["notes"]["admin"])
    for rid, rq in r["requirements"].items():
        print(f"  [EXT {rid}] attr={rq.get('attribute')} op={rq.get('operator')} val={rq.get('value')} rule={rq.get('rule')} mand={rq.get('mandatory')} ask={rq.get('askable')} nr={rq.get('needs_review')} subj={rq.get('subject')} app_when={rq.get('applies_when')}")
        print(f"      desc={rq.get('description')[:110]}")
        print(f"      evid={rq.get('evidence', '')[:110]}")
    for da in r["dynamic_attributes_created"]:
        print(f"  [DYN {da['id']}] type={da['data_type']} q={da['question']} opts={da.get('options')}")
    for q in r["questions_generated"]:
        print(f"  [Q   {q['attribute']}] input={q['input']} text={q['text'][:100]}")
