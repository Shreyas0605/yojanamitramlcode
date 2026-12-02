"""
Resumable, idempotent batch runner.

Run directory: output/<version>_<catalogue-sha256[:16]>/<run_name>/
  schemes/<scheme_id>.json   one checkpoint per scheme (written atomically when the scheme finishes)
  raw/                       every raw model response
  logs/calls.jsonl           every provider call: purpose, model, tokens, latency, attempts (never keys)
  run_config.json            what was run

A scheme whose checkpoint exists (completed / needs_review) is skipped on resume; failed schemes are retried
only with --retry-failed. A spending cap stops scheduling new schemes once the measured cost reaches it.
"""
from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import VERSION
from .pipeline import Context, process
from .providers import AwaitingAgent, price

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_dir_for(cat_hash: str, run_name: str) -> str:
    return os.path.join(HERE, "output", f"{VERSION}_{cat_hash[:16]}", run_name)


def run(schemes: list, ctx: Context, workers: int = 4, retry_failed: bool = False, max_cost_usd: float | None = None):
    sdir = os.path.join(ctx.run_dir, "schemes")
    os.makedirs(sdir, exist_ok=True)
    todo = []
    for s in schemes:
        p = os.path.join(sdir, f"{s['id']}.json")
        if os.path.exists(p):
            st = json.load(open(p, encoding="utf-8")).get("extraction_status")
            if st != "failed" or not retry_failed:
                continue
        todo.append(s)
    pin, pout = price(ctx.provider.name, ctx.provider.model)
    spent = {"usd": 0.0}
    lock = threading.Lock()
    done = {"n": 0, "completed": 0, "needs_review": 0, "failed": 0}
    t0 = time.time()
    stop = threading.Event()

    def one(s):
        if stop.is_set():
            return None
        rec = process(s, ctx)
        tmp = os.path.join(sdir, f"{s['id']}.json.tmp")
        json.dump(rec, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, os.path.join(sdir, f"{s['id']}.json"))
        with lock:
            done["n"] += 1
            done[rec["extraction_status"]] += 1
            if pin is not None:
                spent["usd"] += (rec["provenance"]["input_tokens"] * pin + rec["provenance"]["output_tokens"] * pout) / 1e6
                if max_cost_usd is not None and spent["usd"] >= max_cost_usd:
                    stop.set()
            el = time.time() - t0
            print(f"  [{done['n']}/{len(todo)}] scheme {s['id']}: {rec['extraction_status']} "
                  f"({len(rec['conditions'])} conditions) | {el / 60:.1f} min | cost ${spent['usd']:.2f}", flush=True)
        return rec

    print(f"{len(schemes)} schemes requested, {len(todo)} to process, {len(schemes) - len(todo)} already done "
          f"| provider {ctx.provider.name}/{ctx.provider.model} | workers {workers}", flush=True)
    waiting = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, s) for s in todo]
        for f in as_completed(futs):
            try:
                f.result()
            except AwaitingAgent:                   # agent provider: a prompt is queued; no checkpoint, rerun later
                waiting += 1
            except Exception as e:                  # noqa: BLE001  (per-scheme isolation)
                print(f"  scheme error: {type(e).__name__}: {e}", flush=True)
    if waiting:
        print(f"WAITING: {waiting} scheme(s) have a prompt queued for the agent; answer it and run again", flush=True)
        done["waiting"] = waiting
    if stop.is_set():
        print(f"STOPPED: spending cap ${max_cost_usd} reached; resume later with a higher cap", flush=True)
    return done


def write_config(run_dir: str, cfg: dict):
    os.makedirs(run_dir, exist_ok=True)
    p = os.path.join(run_dir, "run_config.json")
    prev = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    prev.setdefault("history", []).append(dict(cfg, at=time.strftime("%Y-%m-%dT%H:%M:%S")))
    json.dump(prev, open(p, "w", encoding="utf-8"), indent=1)
