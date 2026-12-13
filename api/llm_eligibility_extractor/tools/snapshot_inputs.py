"""
Freeze the extractor's inputs (READ-ONLY with respect to YojanaMitra):

  inputs/catalogue.json.gz        copy of data/scheme_catalog.json.gz (+ its sha256)
  inputs/registry_snapshot.json   the existing attribute registry:
        standard attributes from ymcore/attributes.py (id, label, type, options, unit, question)
        custom attributes from ym_attribute_definition (read from a backup snapshot of the local DB)

Run with the APP venv (it reads ymcore):  venv\\Scripts\\python -I llm_eligibility_extractor\\tools\\snapshot_inputs.py
"""
import glob
import gzip
import hashlib
import json
import os
import shutil
import sqlite3
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from ymcore import attributes as A  # noqa: E402

OUT = os.path.join(HERE, "inputs")
os.makedirs(OUT, exist_ok=True)


def main():
    src = os.path.join(ROOT, "data", "scheme_catalog.json.gz")
    dst = os.path.join(OUT, "catalogue.json.gz")
    shutil.copy2(src, dst)
    raw = gzip.open(dst, "rb").read()
    cat_hash = hashlib.sha256(raw).hexdigest()
    standard = []
    for a in A.REGISTRY.all():
        if a.dynamic:
            continue
        standard.append({"key": a.id, "label": a.label, "data_type": a.type, "unit": a.unit, "question": a.question,
                         "category": a.category,
                         "values": [{"value": o.value, "label": o.label, "synonyms": list(o.synonyms)} for o in a.options],
                         "help": a.help, "source": "standard"})
    # custom attributes: newest local DB backup (never the live file while the app may be writing)
    backups = sorted(glob.glob(os.path.join(ROOT, "instance", "yojanamitra.backup-*.db")), key=os.path.getmtime)
    custom = []
    if backups:
        con = sqlite3.connect(f"file:{backups[-1]}?mode=ro", uri=True)
        for row in con.execute("select id,label,data_type,question,category,options_json,unit,merged_into,"
                               "created_from_scheme_id from ym_attribute_definition"):
            k, label, dt, q, cat, opts, unit, merged, sid = row
            if merged:
                continue
            try:
                values = json.loads(opts) if opts else []
            except ValueError:
                values = []
            custom.append({"key": k, "label": label, "data_type": dt, "unit": unit, "question": q, "category": cat,
                           "values": values, "created_from_scheme_id": sid, "source": "custom"})
    reg = {"catalogue_sha256": cat_hash, "standard_attributes": standard, "custom_attributes": custom,
           "custom_source": os.path.basename(backups[-1]) if backups else None}
    json.dump(reg, open(os.path.join(OUT, "registry_snapshot.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"catalogue sha256 {cat_hash[:16]} | standard attributes {len(standard)} | custom attributes {len(custom)} "
          f"(from {reg['custom_source']})")


if __name__ == "__main__":
    main()
