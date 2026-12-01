"""
Import pre-built rule sets (from backfill/export_rule_sets.py) into a YojanaMitra database: local SQLite or
production PostgreSQL. Run from the project root with the target's DATABASE_URL in the environment.

    python scripts/import_rule_sets.py backfill/export/rule_sets.json.gz                    # dry run (default)
    python scripts/import_rule_sets.py backfill/export/rule_sets.json.gz --apply            # SQLite: auto-backup
    python scripts/import_rule_sets.py backfill/export/rule_sets.json.gz --apply --confirm-backup   # PostgreSQL

Safety:
* It writes only `ym_scheme_requirements` and `ym_attribute_definition`, never schemes, users, answers or
  any other table.
* A rule set is imported only if the target scheme exists AND its current text + summary conditions give the
  SAME text_hash (same text, same extraction version). Anything else is skipped and counted.
* It never overwrites or deletes:
  * schemes that already have a complete set for that text are skipped;
  * an incomplete set is not added where any set already exists;
  * existing attribute definitions are left as they are.
* Everything happens in ONE transaction, which is rolled back on any error.
* SQLite targets are backed up with SQLite's online backup and verified before writing. Other databases
  require --confirm-backup (take a backup first, e.g. Render's PostgreSQL backup or pg_dump).

Restart the app after importing so the scheme index reloads.
"""
import argparse
import gzip
import json
import os
import sqlite3
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
os.environ.setdefault("YM_WARM_INDEX", "0")
os.environ.setdefault("YM_DISABLE_QUEUE", "1")


def sqlite_path(app):
    uri = str(app.config.get("SQLALCHEMY_DATABASE_URI", ""))
    if not uri.startswith("sqlite"):
        return None
    from app import db
    return db.engine.url.database


def backup_sqlite(path):
    dest = path.replace(".db", f".backup-{datetime.now():%Y%m%d-%H%M%S}-before-rule-import.db")
    src = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    dst = sqlite3.connect(dest)
    src.backup(dst)
    dst.close()
    b = sqlite3.connect(f"file:{dest}?mode=ro", uri=True)
    ok = b.execute("pragma integrity_check").fetchone()[0] == "ok"
    same = all(b.execute(f'select count(*) from "{t}"').fetchone()[0] == src.execute(f'select count(*) from "{t}"').fetchone()[0]
               for (t,) in src.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"))
    if not (ok and same):
        raise SystemExit(f"backup verification failed ({dest}); nothing was imported")
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--apply", action="store_true", help="write (default: dry run)")
    ap.add_argument("--confirm-backup", action="store_true", help="required for non-SQLite targets with --apply")
    a = ap.parse_args()
    data = json.load(gzip.open(a.file, "rt", encoding="utf-8"))
    import app as pkg
    from app import db
    from ymcore import extraction as EX
    from ymcore.models import M

    with pkg.app.app_context():
        target = sqlite_path(pkg.app)
        if data["meta"]["extraction_version"] != EX.EXTRACTION_VERSION:
            raise SystemExit(f"export is {data['meta']['extraction_version']}, this code is {EX.EXTRACTION_VERSION}: refusing")
        if a.apply and target is None and not a.confirm_backup:
            raise SystemExit("non-SQLite target: take a database backup first, then re-run with --confirm-backup")
        backup = backup_sqlite(target) if (a.apply and target) else None
        c = dict.fromkeys(("imported_ok", "imported_incomplete", "skipped_already_complete", "skipped_set_exists",
                           "skipped_text_changed", "skipped_scheme_missing", "attributes_added",
                           "attributes_already_present"), 0)
        scheme_ids = {sid for (sid,) in db.session.query(M.Scheme.id).all()}
        have_defs = {d for (d,) in db.session.query(M.AttributeDefinition.id).all()}
        try:
            for d in data["attribute_definitions"]:
                if d["id"] in have_defs:
                    c["attributes_already_present"] += 1
                    continue
                row = dict(d)
                row["created_at"] = datetime.fromisoformat(row["created_at"]) if row.get("created_at") else datetime.utcnow()
                if row.get("created_from_scheme_id") not in scheme_ids:
                    row["created_from_scheme_id"] = None
                db.session.add(M.AttributeDefinition(**row))
                c["attributes_added"] += 1
            conds = {}
            for cond in M.Condition.query.all():
                conds.setdefault(cond.scheme_id, []).append(cond)
            existing = {}
            for r in M.SchemeRequirementSet.query.all():
                existing.setdefault((r.scheme_id, r.text_hash), set()).add(r.status)
            for rs in data["rule_sets"]:
                s = db.session.get(M.Scheme, rs["scheme_id"])
                if s is None:
                    c["skipped_scheme_missing"] += 1
                    continue
                if EX.text_hash(s, conds.get(s.id, [])) != rs["text_hash"]:
                    c["skipped_text_changed"] += 1
                    continue
                have = existing.get((s.id, rs["text_hash"]), set())
                if "ok" in have:
                    c["skipped_already_complete"] += 1
                    continue
                if rs["status"] == "incomplete" and have:
                    c["skipped_set_exists"] += 1
                    continue
                db.session.add(M.SchemeRequirementSet(
                    scheme_id=s.id, text_hash=rs["text_hash"], version=rs["version"] or 1, status=rs["status"],
                    requirements_json=rs["requirements_json"], logic_json=rs["logic_json"],
                    documents_json=rs["documents_json"], review_json=rs["review_json"], notes_json=rs["notes_json"],
                    summary=rs["summary"], provider=rs["provider"], model=rs["model"], error=None,
                    created_at=datetime.fromisoformat(rs["created_at"]) if rs.get("created_at") else datetime.utcnow()))
                c["imported_ok" if rs["status"] == "ok" else "imported_incomplete"] += 1
            if a.apply:
                db.session.commit()
            else:
                db.session.rollback()
        except Exception:
            db.session.rollback()
            raise
    mode = "APPLIED" if a.apply else "DRY RUN (nothing written)"
    print(f"{mode}: " + ", ".join(f"{k} {v}" for k, v in c.items()) + (f" | backup: {backup}" if backup else ""))


if __name__ == "__main__":
    main()
