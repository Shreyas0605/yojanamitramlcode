"""Chunked extraction for schemes too large for a single model response.

Splits the source text on line boundaries, extracts per chunk, then joins the
per-chunk logic trees under one AND root with chunk-prefixed requirement ids.
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_conditions as ec  # noqa: E402

CK = ec.CKPT
recs = {r["scheme_id"]: r for r in json.load(open(os.path.join(ec.BASE, "output", "work_records.json")))}

SECTIONS = ("eligibility", "exclusions", "benefits", "documents_required", "application_process")


def split_records(rec, limit=3500):
    """Yield record copies whose combined text stays under `limit` characters."""
    chunks = []
    current = {k: [] for k in SECTIONS}
    size = 0
    for key in SECTIONS:
        for line in (rec["source_text"].get(key) or "").splitlines():
            if not line.strip():
                continue
            if size + len(line) > limit and any(current.values()):
                chunks.append(current)
                current = {k: [] for k in SECTIONS}
                size = 0
            current[key].append(line)
            size += len(line) + 1
    if any(current.values()):
        chunks.append(current)
    out = []
    for c in chunks:
        r = dict(rec)
        r["source_text"] = {k: "\n".join(v) for k, v in c.items()}
        out.append(r)
    return out


def merge_chunks(results):
    reqs, items = {}, []
    for i, res in enumerate(results, 1):
        prefix = f"C{i}_"
        mapping = {}
        for rid, r in res["requirements"].items():
            new = prefix + rid
            mapping[rid] = new
            r = dict(r)
            r["id"] = new
            reqs[new] = r

        def rename(node):
            if isinstance(node, str):
                return mapping.get(node)
            if isinstance(node, dict):
                return {**node, "items": [x for x in (rename(it) for it in node.get("items") or []) if x]}
            return node

        tree = rename(res["logic"])
        if tree:
            items.append(tree)
    logic = items[0] if len(items) == 1 else {"op": "all", "items": items}
    return reqs, logic


def extract_chunk(chunk, depth=0):
    """Extract one chunk; on failure split it in half and retry once."""
    try:
        prompt, _ = ec.build_prompt(chunk, "extract")
        data = ec.parse_json(ec.chat(ec.MODEL, prompt, max_tokens=8000))
        reqs = {rid: ec.clean_requirement(r) for rid, r in (data.get("requirements") or {}).items()}
        return {"requirements": reqs, "logic": data.get("logic")}
    except Exception as e:  # noqa: BLE001
        if depth >= 2:
            raise
        text = " ".join((chunk.get("source_text") or {}).values())
        if len(text) < 600:
            raise
        halves = split_records(chunk, max(500, len(text) // 2))
        outs = [extract_chunk(h, depth + 1) for h in halves]
        reqs, logic = merge_chunks(outs)
        return {"requirements": reqs, "logic": logic}


def run_one(sid):
    rec = recs[sid]
    chunks = split_records(rec, 1500)
    results = []
    for chunk in chunks:
        try:
            results.append(extract_chunk(chunk))
        except Exception as e:  # noqa: BLE001
            print(f"{sid}: chunk failed after split: {e}", flush=True)
        reqs, logic = merge_chunks(results)
        reqs, logic, notes = ec.filter_unsupported(reqs, logic, rec)
        out = {
            "scheme_id": sid,
            "scheme_name": rec.get("scheme_name"),
            "requirements": reqs,
            "logic": logic,
            "problems": ec.validate(reqs, logic),
            "changes": [f"extracted in {len(chunks)} chunks"] + notes,
            "model": ec.MODEL,
            "mode": "extract",
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        tmp = os.path.join(CK, f"extract_{sid}.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        os.replace(tmp, os.path.join(CK, f"extract_{sid}.json"))
        print(f"{sid}: {len(reqs)} requirement(s) from {len(chunks)} chunk(s)", flush=True)


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    ids = [int(x) for x in sys.argv[1].split(",")]
    with ThreadPoolExecutor(max_workers=int(os.environ.get("WORKERS", "8"))) as ex:
        list(ex.map(run_one, ids))
