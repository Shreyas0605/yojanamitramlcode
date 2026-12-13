"""Phase 8: Repeatability test — 10 schemes run 3 times each in fresh isolated DBs."""
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRESS_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from dotenv import load_dotenv
load_dotenv(os.path.join(ROOT, ".env"))

# Use a single fresh isolated DB for runs 2 and 3? NO — the prompt says:
# "Use isolated test records for each run so that previous test outputs do not influence subsequent runs."
# So we spawn a fresh subprocess per run with its own temp SQLite DB so REGISTRY & AttributeDefinition are 100% clean!
import subprocess

SUBSET = ["ST01", "ST02", "ST05", "ST06", "ST11", "ST15", "ST19", "ST23", "ST26", "ST28"]

WORKER_CODE = r'''
import json, os, sys, tempfile, time, uuid
ROOT = sys.argv[1]
CODES = set(sys.argv[2].split(","))
GT_PATH = sys.argv[3]
OUT_PATH = sys.argv[4]

_TMP = tempfile.mkdtemp(prefix="ym_rep_")
_DB = os.path.join(_TMP, "rep.db").replace("\\", "/")
os.environ["DATABASE_URL"] = "sqlite:///" + _DB
os.environ["YM_WARM_INDEX"] = "0"
os.environ["YM_LLM_DISABLED"] = "0"
os.environ["YM_DISABLE_QUEUE"] = "1"
os.chdir(ROOT)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import app as pkg
from werkzeug.security import generate_password_hash
from ymcore import extraction, pipeline, questionnaire, store
from ymcore.models import M

with open(GT_PATH, "r", encoding="utf-8") as f:
    gt = json.load(f)

with pkg.app.app_context():
    u = M.User(name="Rep User", email=f"rep_{uuid.uuid4().hex[:8]}@example.com", password_hash=generate_password_hash("pw123456"))
    M.db.session.add(u); M.db.session.commit()
    out = {}
    for sdef in gt["schemes"]:
        if sdef["scheme_code"] not in CODES:
            continue
        s = M.Scheme(
            name=sdef["name"], description=sdef["description"], category=sdef["category"],
            eligibility=sdef["eligibility"], exclusions=sdef.get("exclusions", ""),
            documents_required=sdef.get("documents_required", ""), benefits=sdef.get("benefits", ""),
            is_active=True,
        )
        M.db.session.add(s); M.db.session.commit()
        row = extraction.run_extraction(s, [])
        reqs = json.loads(row.requirements_json or "{}")
        logic_tree = json.loads(row.logic_json or "{}")
        notes = json.loads(row.notes_json or "{}")
        entry = pipeline.INDEX._entry(s, [], [row])
        snap = store.snapshot(u)
        ev = pipeline.evaluate_entry(entry, snap, detail=True)
        unresolved = [{"scheme_id": s.id, "scheme_name": s.name, "attribute": x["attribute"],
                       "requirement": {"description": x["description"], "askable": x["askable"], "user_answerable": True}}
                      for x in ev.get("unresolved", [])]
        qn = questionnaire.build(unresolved, snap)
        dyn = [a.as_row() for a in M.AttributeDefinition.query.filter_by(created_from_scheme_id=s.id).all()]
        out[sdef["scheme_code"]] = {
            "status": row.status, "provider": row.provider, "model": row.model,
            "req_count": len(reqs),
            "requirements": reqs,
            "logic": logic_tree,
            "notes": notes,
            "dynamic_attributes": dyn,
            "questions": qn.get("questions", []),
        }
        print(f"  {sdef['scheme_code']}: status={row.status} reqs={len(reqs)} dyn={len(dyn)} qs={len(qn.get('questions', []))}", flush=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
'''


def main():
    gt_path = os.path.join(STRESS_DIR, "EXTRACTION_GROUND_TRUTH.json")
    worker_path = os.path.join(STRESS_DIR, "_rep_worker.py")
    with open(worker_path, "w", encoding="utf-8") as f:
        f.write(WORKER_CODE)

    runs = {}
    for r in (1, 2, 3):
        print(f"=== Repeatability Run {r}/3 ===", flush=True)
        out_p = os.path.join(STRESS_DIR, f"_rep_run_{r}.json")
        subprocess.run(
            [sys.executable, worker_path, ROOT, ",".join(SUBSET), gt_path, out_p],
            check=True,
        )
        with open(out_p, "r", encoding="utf-8") as f:
            runs[f"run_{r}"] = json.load(f)

    summary = {}
    for code in SUBSET:
        per_run = [runs[f"run_{r}"][code] for r in (1, 2, 3)]
        req_counts = [x["req_count"] for x in per_run]
        attrs_per_run = [sorted(r.get("attribute") for r in x["requirements"].values()) for x in per_run]
        mand_per_run = [sorted((r.get("attribute"), bool(r.get("mandatory", True))) for r in x["requirements"].values()) for x in per_run]
        q_texts_per_run = [sorted(q["text"] for q in x["questions"]) for x in per_run]
        summary[code] = {
            "req_counts": req_counts,
            "req_count_consistent": len(set(req_counts)) == 1,
            "attributes_consistent": attrs_per_run[0] == attrs_per_run[1] == attrs_per_run[2],
            "mandatory_consistent": mand_per_run[0] == mand_per_run[1] == mand_per_run[2],
            "questions_consistent": q_texts_per_run[0] == q_texts_per_run[1] == q_texts_per_run[2],
            "statuses": [x["status"] for x in per_run],
            "runs": per_run,
        }

    out_path = os.path.join(STRESS_DIR, "REPEATABILITY_RESULTS.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
