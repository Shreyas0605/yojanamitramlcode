"""
Production-safety check on a COPY of the production database (the original is only ever opened
read-only, to compare counts before and after).

Verifies, with the overhaul code:
  * existing scheme data, user profiles, answers and history are intact (row counts + checksums);
  * the new code reads the old database without migrations or errors;
  * existing ym-req-v2 requirement sets no longer match the new extraction version, so every scheme is
    "pending analysis" until re-analysed — and NO user gets an authoritative ELIGIBLE meanwhile;
  * the main API endpoints answer for real users (frontend/backend compatibility).

    python -I stress_test/overhaul/prod_copy_check.py
"""
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PROD = os.path.join(ROOT, "instance", "yojanamitra.db")
TABLES = ["scheme", "condition", "user", "ym_user_attribute", "ym_user_attribute_history", "ym_scheme_requirements",
          "ym_attribute_definition", "scheme_clarifications", "ym_questionnaire_sheet", "ym_match_run"]


def snapshot(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    out = {}
    for t in TABLES:
        try:
            out[t] = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        except sqlite3.OperationalError:
            out[t] = None
    h = hashlib.sha256()
    for row in con.execute("SELECT user_id, attr_id, value_json FROM ym_user_attribute ORDER BY user_id, attr_id"):
        h.update(repr(row).encode())
    out["user_attribute_checksum"] = h.hexdigest()[:16]
    h = hashlib.sha256()
    for row in con.execute("SELECT id, name, eligibility FROM scheme ORDER BY id"):
        h.update(repr(row).encode())
    out["scheme_checksum"] = h.hexdigest()[:16]
    con.close()
    return out


before = snapshot(PROD)
prod_mtime = os.path.getmtime(PROD)
tmp = tempfile.mkdtemp(prefix="ym_prodcopy_")
copy = os.path.join(tmp, "copy.db")
shutil.copy2(PROD, copy)
os.environ["DATABASE_URL"] = "sqlite:///" + copy.replace("\\", "/")
os.environ["YM_WARM_INDEX"] = "0"
os.environ["YM_DISABLE_QUEUE"] = "1"
os.environ["YM_LLM_DISABLED"] = "1"
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import app as pkg  # noqa: E402
from ymcore import extraction, pipeline, store  # noqa: E402
from ymcore.models import M  # noqa: E402

assert os.path.abspath(pkg.app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")) == os.path.abspath(copy), \
    "refusing to run: not pointed at the copy"
report = {"before": before}
with pkg.app.app_context():
    entries = pipeline.INDEX.ensure()
    complete = sum(1 for e in entries.values() if e.effective.get("complete"))
    reviewed = sum(1 for e in entries.values() if e.effective["reviewed"])
    report["index"] = {"schemes": len(entries), "complete_sets": complete, "reviewed_sets": reviewed,
                       "extraction_version": extraction.EXTRACTION_VERSION}
    users = M.User.query.all()
    checked, eligible_total, errors = 0, 0, []
    api_ok = 0
    client = pkg.app.test_client()
    for u in users:
        try:
            snap = store.snapshot(u, with_inferences=False)
            if sum(1 for f in snap.facts.values() if f.kind == "explicit") < 3:
                continue
            res = pipeline.classify_all(snap, entries)
            eligible_total += len(res[pipeline.ELIGIBLE])
            checked += 1
            if checked <= 3:
                with client.session_transaction() as sess:
                    sess["user_id"] = u.id
                r1 = client.get("/api/v2/profile")
                r2 = client.post("/api/v2/matches", json={"allow_llm": False, "sync_budget_s": 0})
                sid = next(iter(entries))
                r3 = client.get(f"/api/v2/schemes/{sid}/eligibility")
                ok = all(r.status_code == 200 for r in (r1, r2, r3))
                api_ok += int(ok)
                if not ok:
                    errors.append({"user": u.id, "status": [r1.status_code, r2.status_code, r3.status_code]})
                if r2.status_code == 200:
                    j = r2.get_json()
                    report.setdefault("api_samples", []).append(
                        {"summary": j.get("summary"), "questions": len((j.get("questionnaire") or {}).get("questions", []))})
        except Exception as e:  # report, never hide
            errors.append({"user": u.id, "error": f"{type(e).__name__}: {e}"})
    report["users_checked"] = checked
    report["eligible_verdicts_during_transition"] = eligible_total
    report["api_endpoints_ok_for_users"] = api_ok
    report["errors"] = errors[:10]
    M.db.session.remove()
after = snapshot(PROD)
report["after"] = after
report["production_untouched"] = before == after and os.path.getmtime(PROD) == prod_mtime
report["copy_after"] = snapshot(copy)
shutil.rmtree(tmp, ignore_errors=True)
out = os.path.join(HERE, "PRODUCTION_SAFETY_CHECK.json")
json.dump(report, open(out, "w", encoding="utf-8"), indent=1, default=str)
print(json.dumps({k: report[k] for k in ("index", "users_checked", "eligible_verdicts_during_transition",
                                          "api_endpoints_ok_for_users", "errors", "production_untouched")}, indent=1))
