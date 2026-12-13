"""
Live extraction benchmark in an ISOLATED temporary database (the production database is never
opened). Inserts the schemes of a ground-truth file, runs the real multi-pass extraction through
the configured provider chain, and writes a results file in the same shape as the original
EXTRACTION_RESULTS.json so that scorer.py grades old and new runs identically.

    python -I run_benchmark.py GT.json OUT.json [--codes ST01,ST02] [--workers 4]
"""
import argparse
import json
import os
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

ap = argparse.ArgumentParser()
ap.add_argument("gt")
ap.add_argument("out")
ap.add_argument("--codes", default="")
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--db", default="")
args = ap.parse_args()

_TMP = tempfile.mkdtemp(prefix="ym_bench_")
_DB = (args.db or os.path.join(_TMP, "bench.db")).replace("\\", "/")
os.environ["DATABASE_URL"] = "sqlite:///" + _DB
os.environ["YM_WARM_INDEX"] = "0"
os.environ["YM_DISABLE_QUEUE"] = "1"
os.environ.setdefault("YM_LLM_CONCURRENCY", str(max(4, args.workers)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import app as pkg  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402
from ymcore import extraction, llm, pipeline, questionnaire, store  # noqa: E402
from ymcore.models import M  # noqa: E402

assert "yojanamitra.db" not in str(pkg.app.config.get("SQLALCHEMY_DATABASE_URI")), "refusing to use production DB"

gt = json.load(open(args.gt, encoding="utf-8"))
codes = set(c for c in args.codes.split(",") if c)
schemes = [s for s in gt["schemes"] if not codes or s["scheme_code"] in codes]
FIELDS = ("description", "eligibility", "exclusions", "benefits", "documents_required", "application_process",
          "target_audience")

with pkg.app.app_context():
    u = M.User(name="Bench User", email=f"bench_{uuid.uuid4().hex[:8]}@example.com",
               password_hash=generate_password_hash("pw123456"))
    M.db.session.add(u)
    ids = {}
    for sdef in schemes:
        s = M.Scheme(name=sdef["name"], category=sdef.get("category", ""), is_active=True,
                     **{f: sdef.get(f) or "" for f in FIELDS})
        M.db.session.add(s)
        M.db.session.flush()
        ids[sdef["scheme_code"]] = s.id
    M.db.session.commit()
    user_id = u.id

results = {}
lock = threading.Lock()
t_start = time.time()


def work(sdef):
    code = sdef["scheme_code"]
    with pkg.app.app_context():
        s = M.Scheme.query.get(ids[code])
        t0 = time.time()
        err = None
        row = None
        for attempt in range(6):
            try:
                row = extraction.run_extraction(s, [])
            except Exception as e:  # never let one scheme stop the benchmark
                err = f"{type(e).__name__}: {e}"
                M.db.session.rollback()
                row = None
            if row is not None:
                break
            time.sleep(min(240, 30 * (2 ** attempt)))   # provider unavailable (rate limit/outage): back off
        elapsed = time.time() - t0
        out = {"scheme_code": code, "scheme_id": s.id, "name": s.name, "elapsed_s": round(elapsed, 2)}
        if row is None:
            out.update({"status": "deferred", "error": err or "provider unavailable", "requirements": {},
                        "logic": {}, "documents": [], "notes": {}, "dynamic_attributes_created": [],
                        "questions_generated": [], "combined_complete": False})
        else:
            notes = json.loads(row.notes_json or "{}")
            reqs = json.loads(row.requirements_json or "{}")
            entry = pipeline.INDEX._entry(s, [], [row])
            usr = M.User.query.get(user_id)
            snap = store.snapshot(usr)
            ev = pipeline.evaluate_entry(entry, snap, detail=True)
            items = [{"scheme_id": s.id, "scheme_name": s.name, "attribute": x["attribute"],
                      "requirement": {"description": x["description"], "askable": x["askable"], "user_answerable": True,
                                      "exclusion_form": x.get("exclusion_form", False)}}
                     for x in ev.get("unresolved", [])]
            qn = questionnaire.build(items, snap)
            dyn = [d.as_row() for d in M.AttributeDefinition.query.filter_by(created_from_scheme_id=s.id).all()]
            out.update({"status": row.status, "provider": row.provider, "model": row.model, "error": row.error,
                        "text_hash": row.text_hash, "notes": notes, "requirements": reqs,
                        "logic": json.loads(row.logic_json or "{}"), "documents": json.loads(row.documents_json or "[]"),
                        "summary": row.summary, "combined_reviewed": entry.effective["reviewed"],
                        "combined_complete": bool(entry.effective.get("complete")),
                        "dynamic_attributes_created": dyn, "eval_status_empty_profile": ev["status"],
                        "eval_reason_empty_profile": ev["reason_code"], "unresolved_count": len(ev.get("unresolved", [])),
                        "questions_generated": qn["questions"]})
        with lock:
            results[code] = out
            done = len(results)
        print(f"[{done}/{len(schemes)}] {code} {out['status']} reqs={len(out['requirements'])} "
              f"{elapsed:.0f}s calls={len(out.get('notes', {}).get('provenance', []))}", flush=True)


with ThreadPoolExecutor(max_workers=args.workers) as ex:
    list(ex.map(work, schemes))

ordered = [results[s["scheme_code"]] for s in schemes if s["scheme_code"] in results]
meta = {"extraction_version": extraction.EXTRACTION_VERSION, "total_schemes": len(ordered),
        "ok_count": sum(1 for r in ordered if r["status"] == "ok"),
        "incomplete_count": sum(1 for r in ordered if r["status"] == "incomplete"),
        "failed_count": sum(1 for r in ordered if r["status"] == "failed"),
        "deferred_count": sum(1 for r in ordered if r["status"] == "deferred"),
        "db_path": os.path.basename(_DB), "elapsed_s": round(time.time() - t_start, 1), "llm_stats": llm.stats(),
        "provider_order": os.getenv("YM_LLM_ORDER", llm.DEFAULT_ORDER), "chunk_chars": extraction.CHUNK_CHARS,
        "verify_rounds": extraction.VERIFY_ROUNDS, "field_limits": None}
json.dump({"meta": meta, "results": ordered}, open(args.out, "w", encoding="utf-8"), indent=1, default=str)
print("wrote", args.out, json.dumps({k: v for k, v in meta.items() if k != "llm_stats"}))
