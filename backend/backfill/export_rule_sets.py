"""
Export the backfilled rule sets (and the custom attributes they use) from backfill/work.db.

    venv\\Scripts\\python -I backfill\\export_rule_sets.py      -> backfill/export/rule_sets.json.gz

Reads a consistent SNAPSHOT of work.db (SQLite online backup), so it can run while the backfill is writing.
For every active scheme it takes the newest rule set of the CURRENT extraction version whose text_hash matches
the scheme's current text and summary conditions: status 'ok' if one exists, else 'incomplete' ("review
required": safe, never eligible). Failed sets are not exported. Custom x_ attributes referenced by exported
rules (attribute and applies_when, following merged_into) are exported with them.
"""
import gzip
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(HERE, "export")


def main():
    tmp = tempfile.mkdtemp(prefix="ym_export_")
    snap = os.path.join(tmp, "work_snapshot.db")
    src = sqlite3.connect(f"file:{os.path.join(HERE, 'work.db')}?mode=ro", uri=True)
    dst = sqlite3.connect(snap)
    src.backup(dst)
    dst.close()
    src.close()
    os.environ.update({"DATABASE_URL": "sqlite:///" + snap.replace("\\", "/"), "YM_WARM_INDEX": "0",
                       "YM_DISABLE_QUEUE": "1", "YM_LLM_DISABLED": "1"})
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    import app as pkg  # noqa: E402
    from ymcore import extraction as EX  # noqa: E402
    from ymcore.models import M  # noqa: E402

    sets, attr_ids = [], set()
    stats = {"active_schemes": 0, "ok": 0, "incomplete": 0, "no_current_set": 0}
    with pkg.app.app_context():
        conds = {}
        for c in M.Condition.query.all():
            conds.setdefault(c.scheme_id, []).append(c)
        rows = {}
        for r in M.SchemeRequirementSet.query.order_by(M.SchemeRequirementSet.id).all():
            rows.setdefault(r.scheme_id, []).append(r)
        for s in M.Scheme.query.all():
            if s.is_active is False:
                continue
            stats["active_schemes"] += 1
            h = EX.text_hash(s, conds.get(s.id, []))
            cur = [r for r in rows.get(s.id, []) if r.text_hash == h and r.status in ("ok", "incomplete")]
            pick = ([r for r in cur if r.status == "ok"] or cur or [None])[-1]
            if pick is None:
                stats["no_current_set"] += 1
                continue
            stats[pick.status] += 1
            reqs = json.loads(pick.requirements_json or "{}")
            for rq in reqs.values():
                for a in (rq.get("attribute"), (rq.get("applies_when") or {}).get("attribute")):
                    if a and a.startswith("x_") and not a.startswith("x_cond_"):
                        attr_ids.add(a)
            sets.append({"scheme_id": s.id, "scheme_name": s.name, "text_hash": pick.text_hash, "version": pick.version,
                         "status": pick.status, "requirements_json": pick.requirements_json, "logic_json": pick.logic_json,
                         "documents_json": pick.documents_json, "review_json": pick.review_json,
                         "notes_json": pick.notes_json, "summary": pick.summary, "provider": pick.provider,
                         "model": pick.model, "created_at": pick.created_at.isoformat() if pick.created_at else None})
        defs = {d.id: d for d in M.AttributeDefinition.query.all()}
        todo, seen = list(attr_ids), set()
        while todo:                                   # include merge targets too
            a = todo.pop()
            if a in seen or a not in defs:
                continue
            seen.add(a)
            if defs[a].merged_into:
                todo.append(defs[a].merged_into)
        missing = sorted(attr_ids - set(defs))
        adefs = [{k: (getattr(defs[a], k).isoformat() if k == "created_at" and getattr(defs[a], k) else getattr(defs[a], k))
                  for k in ("id", "label", "data_type", "question", "category", "options_json", "unit", "min_value",
                            "max_value", "ttl_days", "help", "merged_into", "created_from_scheme_id", "usage_count",
                            "created_at")} for a in sorted(seen)]
        version = EX.EXTRACTION_VERSION
    os.makedirs(OUT_DIR, exist_ok=True)
    payload = {"meta": {"created_at": datetime.now().isoformat(timespec="seconds"), "extraction_version": version,
                        "source": "backfill/work.db snapshot", **stats, "rule_sets": len(sets),
                        "attribute_definitions": len(adefs), "referenced_attributes_missing_from_registry": missing},
               "rule_sets": sets, "attribute_definitions": adefs}
    path = os.path.join(OUT_DIR, "rule_sets.json.gz")
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    with gzip.open(path, "wb") as fh:
        fh.write(raw)
    digest = hashlib.sha256(raw).hexdigest()
    json.dump({**payload["meta"], "sha256_of_uncompressed_json": digest},
              open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8"), indent=1)
    print(f"exported {len(sets)} rule sets ({stats['ok']} complete, {stats['incomplete']} review-required) for "
          f"{stats['active_schemes']} active schemes; {stats['no_current_set']} still without a set; "
          f"{len(adefs)} custom attributes; {len(missing)} referenced attributes missing from registry -> {path}")


if __name__ == "__main__":
    main()
