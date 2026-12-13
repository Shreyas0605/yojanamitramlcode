"""
Step 1 of the historical backfill: verified backup + working database. The live local database is only READ.

    venv\\Scripts\\python -I backfill\\prepare_work_db.py

1. Backs up instance/yojanamitra.db with SQLite's online-backup API (consistent even while open), checks
   integrity, compares every table's row count with the source, and test-restores it to a scratch file.
2. Creates backfill/work.db from the backup.
3. Adds the schemes that exist in the deployment catalog (data/scheme_catalog.json.gz, what production is
   seeded from) but not locally, with their ORIGINAL ids and their summary conditions, so the backfill covers
   production's full catalogue. Nothing else is changed; user tables are copied as they are and never written.
"""
import gzip
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIVE = os.path.join(ROOT, "instance", "yojanamitra.db")
STAMP = datetime.now().strftime("%Y%m%d-%H%M")
BACKUP = os.path.join(ROOT, "instance", f"yojanamitra.backup-{STAMP}-before-backfill.db")
WORK = os.path.join(HERE, "work.db")


def counts(con):
    tabs = [r[0] for r in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
    return {t: con.execute(f'select count(*) from "{t}"').fetchone()[0] for t in tabs}


def main():
    src = sqlite3.connect(f"file:{LIVE}?mode=ro", uri=True)
    before = counts(src)
    dst = sqlite3.connect(BACKUP)
    src.backup(dst)
    dst.close()
    b = sqlite3.connect(f"file:{BACKUP}?mode=ro", uri=True)
    assert b.execute("pragma integrity_check").fetchone()[0] == "ok", "backup integrity check failed"
    bc = counts(b)
    diff = {t: (before[t], bc.get(t)) for t in before if bc.get(t) != before[t]}
    # the live DB may gain rows while copying only if something writes to it; nothing should be running
    assert not diff, f"backup row counts differ from the live database: {diff}"
    restore = os.path.join(tempfile.mkdtemp(prefix="ym_restore_test_"), "restored.db")
    shutil.copy2(BACKUP, restore)
    r = sqlite3.connect(restore)
    assert r.execute("pragma integrity_check").fetchone()[0] == "ok" and counts(r) == bc, "test restore failed"
    r.close()
    print(f"backup verified: {os.path.basename(BACKUP)} | {len(bc)} tables, integrity ok, row counts identical, "
          f"test restore ok")

    shutil.copy2(BACKUP, WORK)
    w = sqlite3.connect(WORK)
    cat = json.load(gzip.open(os.path.join(ROOT, "data", "scheme_catalog.json.gz"), "rt", encoding="utf-8"))
    have = {r[0] for r in w.execute("select id from scheme")}
    scols = [r[1] for r in w.execute("pragma table_info(scheme)")]
    ccols = [r[1] for r in w.execute("pragma table_info(conditions)")]
    new = [s for s in cat["schemes"] if s["id"] not in have]
    new_ids = {s["id"] for s in new}
    have_cond = {r[0] for r in w.execute("select id from conditions")}
    conds = [c for c in cat["conditions"] if c["scheme_id"] in new_ids and c["id"] not in have_cond]
    with w:
        for s in new:
            row = {k: s.get(k) for k in scols if k in s}
            w.execute(f"insert into scheme ({', '.join(row)}) values ({', '.join('?' * len(row))})",
                      [json.dumps(v) if isinstance(v, (list, dict)) else v for v in row.values()])
        for c in conds:
            row = {k: c.get(k) for k in ccols if k in c}
            w.execute(f"insert into conditions ({', '.join(row)}) values ({', '.join('?' * len(row))})",
                      [json.dumps(v) if isinstance(v, (list, dict)) else v for v in row.values()])
    active = w.execute("select count(*) from scheme where coalesce(is_active,1)=1").fetchone()[0]
    print(f"work.db: added {len(new)} deployment-catalog schemes (+{len(conds)} summary conditions); "
          f"{active} active schemes in total")
    assert counts(w)["user"] == before["user"], "user table changed"
    w.close()


if __name__ == "__main__":
    sys.exit(main())
