"""
Export the factual training material from the YojanaMitra database (READ-ONLY) into slm/data/.

    python -I slm/export_data.py          (run with the APP's venv: it uses ymcore's segmenter/catalogue)

Writes
  data/catalogue.json        attribute ids, types and allowed values (what rules may test)
  data/schemes_train.jsonl   real scheme texts, segmented into units, for self-supervised training
  data/schemes_val.jsonl     held-out real schemes (validation of the language objective)
  data/schemes_bench.jsonl   the 40 benchmark schemes (original + extended): NEVER used for training
No user data is read: only the `scheme` table.
"""
import json
import os
import random
import sqlite3
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from ymcore import attributes as A  # noqa: E402
from ymcore import segment as SG  # noqa: E402

OUT = os.path.join(HERE, "data")
os.makedirs(OUT, exist_ok=True)
DB = os.path.join(ROOT, "instance", "yojanamitra.db")
GT_FILES = [os.path.join(ROOT, "stress_test", "overhaul", "inputs", "ORIGINAL_GROUND_TRUTH.json"),
            os.path.join(ROOT, "stress_test", "overhaul", "benchmark", "EXTENDED_GROUND_TRUTH.json")]


def bench_ids():
    """Scheme ids used by either benchmark (any key named scheme_id / source_scheme_id)."""
    ids = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("scheme_id", "source_scheme_id") and isinstance(v, int):
                    ids.add(v)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    names = set()
    for f in GT_FILES:
        g = json.load(open(f, encoding="utf-8"))
        walk(g)
        names |= {norm_name(s.get("name")) for s in g.get("schemes", []) if s.get("name")}
    return ids, names


def norm_name(s):
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in (s or "")).split())


def catalogue():
    out = []
    for a in A.REGISTRY.all():
        if a.dynamic or a.type not in (A.BOOL, A.INT, A.FLOAT, A.ENUM, A.MULTI):
            continue
        out.append({"id": a.id, "label": a.label, "type": a.type, "unit": a.unit,
                    "options": [{"value": o.value, "label": o.label, "synonyms": list(o.synonyms)} for o in a.options]})
    return out


def main():
    cat = catalogue()
    json.dump(cat, open(os.path.join(OUT, "catalogue.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    bench_id_set, bench_names = bench_ids()
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cols = ["id", "name"] + [c for c in SG.SECTIONS if c != "name"]
    rows = con.execute(f"select {', '.join(cols)} from scheme where coalesce(is_active, 1) = 1 order by id").fetchall()
    recs = []
    for r in rows:
        units = SG.segment(SG.scheme_sections(SimpleNamespace(**dict(r))))
        recs.append({"scheme_id": r["id"], "name": r["name"],
                     "units": [{"id": u.id, "section": u.section, "text": u.text, "candidate": u.candidate}
                               for u in units]})
    def is_bench(x):
        return x["scheme_id"] in bench_id_set or norm_name(x["name"]) in bench_names
    rng = random.Random(1234)
    pool = [x for x in recs if not is_bench(x)]
    rng.shuffle(pool)
    n_val = max(100, len(pool) // 20)
    split = {"train": pool[n_val:], "val": pool[:n_val], "bench": [x for x in recs if is_bench(x)]}
    bench = bench_id_set
    for name, items in split.items():
        with open(os.path.join(OUT, f"schemes_{name}.jsonl"), "w", encoding="utf-8") as fh:
            for x in items:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    # the two benchmarks exactly as the real pipeline segments them (identical inputs for the comparison)
    for tag, f in (("original", GT_FILES[0]), ("extended", GT_FILES[1])):
        g = json.load(open(f, encoding="utf-8"))
        with open(os.path.join(OUT, f"bench_{tag}_units.jsonl"), "w", encoding="utf-8") as fh:
            for s in g["schemes"]:
                ns = SimpleNamespace(**{k: s.get(k, "") or "" for k in SG.SECTIONS})
                units = SG.segment(SG.scheme_sections(ns))
                fh.write(json.dumps({"scheme_code": s["scheme_code"], "name": s.get("name", ""),
                                     "units": [{"id": u.id, "section": u.section, "text": u.text, "candidate": u.candidate}
                                               for u in units]}, ensure_ascii=False) + "\n")
    chars = {k: sum(len(u["text"]) for x in v for u in x["units"]) for k, v in split.items()}
    print(f"catalogue: {len(cat)} attributes | benchmark scheme ids: {len(bench)}")
    for k, v in split.items():
        print(f"{k}: {len(v)} schemes, {sum(len(x['units']) for x in v)} units, {chars[k]:,} chars")


if __name__ == "__main__":
    main()
