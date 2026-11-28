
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
