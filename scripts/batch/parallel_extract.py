"""Multi-key NVIDIA extraction scheduler.

Parent initialises a persistent SQLite job ledger and spawns one worker process per key.
Each worker has exactly one key via its environment (never printed), claims schemes atomically,
runs the repository's full extraction pipeline sequentially per scheme, and retries provider
failures/incomplete runs with exponential backoff + jitter. Independent schemes run in parallel;
stages inside a scheme remain sequential in `run_extraction`.

Usage:
  python -X utf8 scripts/batch/parallel_extract.py --start 251 --end 255 \
      --out data/controlled_parallel/251_255/llm_missing --workers 3
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "scope250"))


# --------------------------------------------------------------------------- #
# Key loading — values are never printed or written outside the process env
# --------------------------------------------------------------------------- #
def load_keys(needed: int) -> list[str]:
    keys: list[str] = []
    # The dedicated extraction key file is authoritative for this batch. It has
    # one NVIDIA key, so cap the run at one worker rather than silently falling
    # back to older keys or reusing the same credential across parallel workers.
    extraction_env = ROOT / "nvidia_extraction.env"
    if extraction_env.exists():
        from dotenv import dotenv_values
        val = dotenv_values(extraction_env).get("NVIDIA_INTEGRATED_API_KEY")
        if isinstance(val, str) and val.strip():
            return [val.strip()]
    # Without the dedicated extraction file, one-worker runs prefer the
    # integrated key; multi-worker runs use distinct legacy keys as before.
    if needed == 1:
        from dotenv import dotenv_values
        for env_path in (ROOT / ".env", ROOT / "api_keys.env"):
            val = dotenv_values(env_path).get("NVIDIA_INTEGRATED_API_KEY") if env_path.exists() else None
            if isinstance(val, str) and val.strip():
                return [val.strip()]
    for i in range(1, needed + 3):
        v = os.getenv(f"NVIDIA_API_KEY_{i}")
        if v:
            keys.append(v.strip())
    if len(keys) < needed:
        envf = ROOT / ".env"
        if envf.exists():
            for line in envf.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                name, val = s.split("=", 1)
                if name.strip() == "NVIDIA_API_KEY":
                    val = val.strip()
                    if val and val not in keys:
                        keys.append(val)
    return keys[:max(1, needed)]


def init_db(db: Path, ids: list[int]):
    con = sqlite3.connect(db)
    con.execute("""create table if not exists jobs(
        scheme_id integer primary key, status text not null default 'pending',
        attempts integer not null default 0, worker integer, key_id integer,
        started_at real, finished_at real, latency real, next_attempt real,
        last_error text, result_status text)""")
    for sid in ids:
        con.execute("insert or ignore into jobs(scheme_id) values(?)", (sid,))
    con.commit()
    con.close()


def requeue_interrupted_jobs(db: Path) -> list[dict]:
    """Requeue prior failures/orphaned running jobs while archiving their history.

    This makes a stopped or disconnected parent resumable without losing the
    original attempt status, error, worker, or attempt count.
    """
    con = sqlite3.connect(db, timeout=60)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(
        """select scheme_id,status,attempts,worker,started_at,finished_at,latency,
                  next_attempt,last_error,result_status
           from jobs where status in ('running','failed','done_failed') order by scheme_id""")]
    if rows:
        archive = db.parent / f"_resume_history_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
        archive.write_text(json.dumps({"archived_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                       "jobs": rows}, indent=1, ensure_ascii=False), encoding="utf-8")
        con.execute("""update jobs set status='retry', next_attempt=null,
                      last_error='Requeued after interrupted/failed prior run'
                   where status in ('running','failed','done_failed')""")
        con.commit()
    con.close()
    return rows


def claim(db: Path, worker: int, key_id: int, allowed_ids: set[int] | None = None):
    con = sqlite3.connect(db, timeout=60, isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE")
        now = time.time()
        if allowed_ids:
            qmarks = ",".join("?" for _ in allowed_ids)
            row = con.execute(f"""select scheme_id,attempts from jobs
                where scheme_id in ({qmarks}) and status in ('pending','retry')
                and (next_attempt is null or next_attempt<=?)
                order by scheme_id limit 1""", (*allowed_ids, now)).fetchone()
        else:
            row = con.execute("""select scheme_id,attempts from jobs
                where status in ('pending','retry') and (next_attempt is null or next_attempt<=?)
                order by scheme_id limit 1""", (now,)).fetchone()
        if row:
            sid, attempts = row
            con.execute("""update jobs set status='running', attempts=attempts+1, worker=?,
                key_id=?, started_at=? where scheme_id=?""", (worker, key_id, now, sid))
            con.execute("COMMIT")
            return sid, attempts + 1
        con.execute("COMMIT")
        return None, 0
    finally:
        con.close()


def finish(db: Path, sid: int, status: str, latency: float, result_status: str, error: str):
    con = sqlite3.connect(db, timeout=60)
    con.execute("""update jobs set status=?, finished_at=?, latency=?, result_status=?, last_error=?
                   where scheme_id=?""", (status, time.time(), latency, result_status, error[:500], sid))
    con.commit(); con.close()


def retry_later(db: Path, sid: int, latency: float, result_status: str, error: str, attempts: int):
    base = 20.0
    wait = min(300.0, base * (2 ** max(0, attempts - 1))) * (0.75 + 0.5 * random.random())
    con = sqlite3.connect(db, timeout=60)
    con.execute("""update jobs set status='retry', next_attempt=?, latency=?, result_status=?,
                   last_error=? where scheme_id=?""",
                (time.time() + wait, latency, result_status, error[:500], sid))
    con.commit(); con.close()
    return wait


def summarize_run(out_dir: Path, recovery_dir: str | None = None):
    """Reconcile the scheduler's initial job outcomes with later recovery payloads.

    Preserves the original failure history and records a final outcome per scheme.
    """
    out = Path(out_dir)
    db = out / "_parallel_jobs.db"
    base = {}
    sp = out / "_parallel_summary.json"
    if sp.exists():
        try:
            base = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:
            base = {}
    if not db.exists():
        raise SystemExit(f"no job ledger at {db}")
    con = sqlite3.connect(db)
    rows = con.execute("""select scheme_id,status,attempts,worker,latency,result_status,last_error
                          from jobs order by scheme_id""").fetchall()
    con.close()
    initial = {}
    final = {}
    jobs = []
    recoveries = []
    for sid, status, attempts, worker, latency, result_status, error in rows:
        initial[status] = initial.get(status, 0) + 1
        payload_status = None
        p = out / f"{sid}.json"
        if p.exists():
            try:
                payload_status = json.loads(p.read_text(encoding="utf-8")).get("status")
            except Exception:
                payload_status = None
        final_status = status
        recovered = False
        if status == "done_failed" and payload_status in ("ok", "incomplete"):
            final_status = f"recovered_{payload_status}"
            recovered = True
            recoveries.append({"scheme_id": sid, "initial_status": status,
                               "final_payload_status": payload_status,
                               "recovery_dir": recovery_dir})
        elif status == "done_incomplete":
            final_status = "done_incomplete"
        elif status == "done":
            final_status = f"done_{payload_status or 'ok'}"
        final[final_status] = final.get(final_status, 0) + 1
        jobs.append({"scheme_id": sid, "initial_status": status, "final_status": final_status,
                     "attempts": attempts, "worker": worker,
                     "latency_s": round(latency or 0, 1),
                     "payload_status": payload_status, "error": error,
                     "recovered_after_run": recovered})
    reconciled = {
        **base,
        "initial_status_counts": initial,
        "final_status_counts": final,
        "recoveries": recoveries,
        "recovery_dir": recovery_dir,
        "jobs_reconciled": jobs,
        "reconciled_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    target = out / "_parallel_summary_reconciled.json"
    target.write_text(json.dumps(reconciled, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"initial": initial, "final": final,
                      "recoveries": recoveries}, indent=1))
    return reconciled


def worker_counts(db: Path, allowed_ids: set[int] | None = None):
    con = sqlite3.connect(db)
    if allowed_ids:
        qmarks = ",".join("?" for _ in allowed_ids)
        rows = con.execute(f"select status, count(*) from jobs where scheme_id in ({qmarks}) group by status",
                           (*allowed_ids,)).fetchall()
    else:
        rows = con.execute("select status, count(*) from jobs group by status").fetchall()
    con.close()
    return dict(rows)


# --------------------------------------------------------------------------- #
# Worker
# --------------------------------------------------------------------------- #
def run_worker(args):
    import extract_missing as EM  # noqa: E402

    # extract_missing sets YM_LLM_ORDER to NVIDIA at import; reassert the requested
    # provider after import so a DeepSeek batch never falls back to NVIDIA.
    if getattr(args, "provider", "nvidia") == "deepseek":
        try:
            from dotenv import dotenv_values
            _v = dotenv_values(ROOT / ".env")
            if _v.get("DEEPSEEK_API_KEY"):
                os.environ["DEEPSEEK_API_KEY"] = str(_v["DEEPSEEK_API_KEY"]).strip()
        except Exception:
            pass
        os.environ["YM_LLM_ORDER"] = "deepseek"
        os.environ["YM_VERIFY_ORDER"] = "deepseek"
        os.environ.pop("YM_LLM_DISABLED", None)
    elif getattr(args, "provider", "nvidia") == "nvidia":
        # extract_missing sets its default chain while importing; pin this run to
        # NVIDIA after import so a 429 cannot trigger a second NVIDIA model call.
        os.environ["YM_LLM_ORDER"] = "nvidia"

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "attempts").mkdir(exist_ok=True)
    EM.OUT_DIR = out
    EM.LEDGER = out / f"_ledger_key{args.worker}.json"
    EM.DEFS = out / f"_new_attribute_definitions_key{args.worker}.json"
    EM.NEW_DEFS.clear()
    if EM.DEFS.exists():
        try:
            EM.NEW_DEFS.update(json.loads(EM.DEFS.read_text(encoding="utf-8")))
        except Exception:
            pass
    EM._load_dynamic_registry()
    EM._install_shims()
    schemes = EM.slice_schemes(args.start, args.end)
    if args.ids:
        wanted = set(args.ids)
        schemes = [s for s in schemes if s["id"] in wanted]
    by_id = {s["id"]: s for s in schemes}
    conds = EM._conditions_for(schemes)
    ledger = EM._load_ledger()
    db = out / "_parallel_jobs.db"
    allowed_ids = {s["id"] for s in schemes}

    while True:
        sid, attempt = claim(db, args.worker, args.key_index, allowed_ids)
        if sid is None:
            counts = worker_counts(db, allowed_ids)
            if not counts.get("pending") and not counts.get("retry") and not counts.get("running"):
                break
            time.sleep(2)
            continue
        rec = by_id.get(sid)
        if rec is None:
            finish(db, sid, "failed", 0.0, "missing", "scheme not in selected slice")
            continue
        # force a fresh file on retry; preserve the previous attempt
        p = out / f"{sid}.json"
        if p.exists():
            dest = out / "attempts" / f"{sid}.attempt{attempt-1}.json"
            try:
                shutil.move(str(p), str(dest))
            except Exception:
                try:
                    p.unlink()
                except Exception:
                    pass
        t0 = time.time()
        try:
            EM.run_one(rec, conds.get(sid, []), ledger)
        except Exception as e:  # noqa: BLE001
            latency = time.time() - t0
            msg = f"{type(e).__name__}: {e}"
            if attempt < args.max_attempts:
                wait = retry_later(db, sid, latency, "exception", msg, attempt)
                print(f"[w{args.worker}] {sid} exception; retry in {wait:.0f}s", flush=True)
            else:
                finish(db, sid, "failed", latency, "exception", msg)
            continue
        latency = time.time() - t0
        ent = ledger.get(str(sid), {})
        result = ent.get("status") or ("missing" if not p.exists() else "unknown")
        payload = {}
        if p.exists():
            try:
                payload = json.loads(p.read_text(encoding="utf-8"))
                result = payload.get("status") or result
            except Exception:
                payload = {}
        err = ent.get("error") or ""
        if not err and payload:
            reasons = (payload.get("notes") or {}).get("incomplete_reasons") or []
            err = "; ".join(reasons)[:300]
        if result == "ok":
            finish(db, sid, "done", latency, "ok", "")
            print(f"[w{args.worker}] {sid} ok {latency:.0f}s reqs={len(payload.get('requirements') or {})}", flush=True)
        elif result == "incomplete":
            # one semantic retry; provider-induced incompleteness gets more attempts
            provider_issue = bool(payload and not (payload.get("notes") or {}).get("complete", True)
                                  and any("verification" in r or "verification" in err for r in
                                          ((payload.get("notes") or {}).get("incomplete_reasons") or [])))
            if attempt < args.max_attempts and (attempt <= 1 or provider_issue):
                wait = retry_later(db, sid, latency, "incomplete", err, attempt)
                print(f"[w{args.worker}] {sid} incomplete; retry in {wait:.0f}s", flush=True)
            else:
                finish(db, sid, "done_incomplete", latency, "incomplete", err)
                print(f"[w{args.worker}] {sid} incomplete final {latency:.0f}s", flush=True)
        elif result in ("missing", "unknown", "provider_unavailable"):
            if attempt < args.max_attempts:
                wait = retry_later(db, sid, latency, result, err, attempt)
                print(f"[w{args.worker}] {sid} {result}; retry in {wait:.0f}s", flush=True)
            else:
                finish(db, sid, "done_failed", latency, result, err)
                print(f"[w{args.worker}] {sid} {result} final", flush=True)
        elif result == "error" and attempt < args.max_attempts and any(
                marker in str(ent.get("error") or "").lower()
                for marker in ("429", "rate limit", "too many requests", "connection", "timeout",
                               "502", "503", "504", "overloaded")):
            wait = retry_later(db, sid, latency, result, str(ent.get("error") or "provider error"), attempt)
            print(f"[w{args.worker}] {sid} transient provider error; retry in {wait:.0f}s", flush=True)
        else:
            finish(db, sid, "done_failed", latency, result, err)
            print(f"[w{args.worker}] {sid} {result} final", flush=True)
        time.sleep(args.min_interval)


# --------------------------------------------------------------------------- #
# Parent
# --------------------------------------------------------------------------- #
def run_parent(args):
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    import gzip
    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        cat = json.load(f)["schemes"]
    ids = args.ids if args.ids else [s["id"] for s in cat[args.start - 1:args.end]]
    db = out / "_parallel_jobs.db"
    init_db(db, ids)
    resumed = requeue_interrupted_jobs(db)
    if resumed:
        print(f"requeued {len(resumed)} previously failed/interrupted jobs; history archived", flush=True)
    provider = getattr(args, "provider", "nvidia")
    if provider == "deepseek":
        keys: list[str] = []
        workers = max(1, args.workers)
    else:
        keys = load_keys(args.workers)
        workers = min(args.workers, len(keys))
        if workers <= 0:
            raise SystemExit("No NVIDIA key available")
    print(f"jobs={len(ids)} workers={workers} provider={provider} (keys never printed)", flush=True)
    procs = []
    logs = []
    env_base = dict(os.environ)
    if provider == "deepseek":
        env_base["YM_LLM_ORDER"] = "deepseek"
        env_base["YM_VERIFY_ORDER"] = "deepseek"
    else:
        env_base["YM_LLM_ORDER"] = "nvidia"
        # Each child has a separate Python process; use one shared SQLite slot
        # queue so workers cannot burst requests together and trigger account-level
        # rate limits despite their per-process interval setting.
        env_base["YM_LLM_MIN_INTERVAL"] = str(args.min_interval)
        env_base["YM_LLM_SHARED_RATE_DB"] = str((out / "_provider_rate_limit.sqlite").resolve())
        env_base["YM_LLM_MAX_INFLIGHT"] = str(args.max_inflight)
        env_base["YM_LLM_TRANSIENT_RETRIES"] = str(args.transient_retries)
        # Each worker must keep the key assigned below; prefer neither the new integrated
        # key nor the shared api_keys.env value for this explicitly key-sharded run.
        env_base["YM_NVIDIA_WORKER_KEY_OVERRIDE"] = "1"
    for i in range(workers):
        env = dict(env_base)
        if provider != "deepseek":
            env["NVIDIA_API_KEY"] = keys[i]
            env.pop("NVIDIA_INTEGRATED_API_KEY", None)
        logp = out / f"_worker{i+1}.log"
        logs.append(logp)
        logf = open(logp, "w", encoding="utf-8")
        cmd = [sys.executable, "-X", "utf8", str(Path(__file__)), "--role", "worker",
               "--provider", provider, "--worker", str(i + 1), "--key-index", str(i),
               "--start", str(args.start), "--end", str(args.end), "--out", str(out),
               "--max-attempts", str(args.max_attempts), "--min-interval", str(args.min_interval)]
        if args.ids:
            cmd += ["--ids", *[str(x) for x in args.ids]]
        procs.append(subprocess.Popen(cmd, env=env, stdout=logf, stderr=subprocess.STDOUT))
    t0 = time.time()
    for p in procs:
        p.wait()
    wall = time.time() - t0
    # recover jobs left 'running' if a worker exited unexpectedly
    con = sqlite3.connect(db)
    con.execute("""update jobs set status='failed', result_status='worker_exit',
                   last_error='worker exited before finishing the scheme'
                   where status='running'""")
    con.commit(); con.close()
    # merge per-worker ledgers and attribute definitions
    merged_ledger = {}
    for i in range(workers):
        lp = out / f"_ledger_key{i+1}.json"
        if lp.exists():
            try:
                merged_ledger.update(json.loads(lp.read_text(encoding="utf-8")))
            except Exception:
                pass
    (out / "_ledger.json").write_text(json.dumps(merged_ledger, indent=1, ensure_ascii=False), encoding="utf-8")
    merged_defs = {}
    for i in range(workers):
        dp = out / f"_new_attribute_definitions_key{i+1}.json"
        if dp.exists():
            try:
                for k, v in json.loads(dp.read_text(encoding="utf-8")).items():
                    merged_defs.setdefault(k, v)
            except Exception:
                pass
    if merged_defs:
        (out / "_new_attribute_definitions.json").write_text(
            json.dumps(merged_defs, indent=1, ensure_ascii=False), encoding="utf-8")
    # summary
    con = sqlite3.connect(db)
    rows = con.execute("""select scheme_id,status,attempts,worker,latency,result_status,last_error
                          from jobs order by scheme_id""").fetchall()
    con.close()
    per_key = {}
    for i in range(workers):
        log = logs[i].read_text(encoding="utf-8", errors="ignore") if logs[i].exists() else ""
        per_key[str(i)] = {"rate_limit_events": log.count("rate_limit"),
                           "done": sum(1 for r in rows if r[2] and r[3] == i + 1 and r[1].startswith("done")),
                           "latency_sum": round(sum(r[4] or 0 for r in rows if r[3] == i + 1), 1)}
    summary = {
        "scope": f"{args.start}-{args.end}", "schemes": len(ids), "workers": workers,
        "wall_seconds": round(wall, 1), "schemes_per_minute": round(len(ids) / max(wall, 1) * 60, 2),
        "jobs": [{"scheme_id": r[0], "status": r[1], "attempts": r[2], "worker": r[3],
                  "latency_s": round(r[4] or 0, 1), "result_status": r[5], "error": r[6]} for r in rows],
        "per_key": per_key,
        "avg_latency_s": round(sum(r[4] or 0 for r in rows) / max(1, len(rows)), 1),
        "status_counts": dict((s, sum(1 for r in rows if r[1] == s)) for s in {r[1] for r in rows}),
    }
    (out / "_parallel_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("schemes", "workers", "wall_seconds", "schemes_per_minute",
                                               "avg_latency_s", "status_counts", "per_key")}, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", choices=("parent", "worker", "summarize"), default="parent")
    ap.add_argument("--provider", choices=("nvidia", "deepseek"), default="nvidia")
    ap.add_argument("--start", type=int, default=None)
    ap.add_argument("--end", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--ids", type=int, nargs="*", default=None,
                    help="explicit scheme ids within the start..end slice")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--key-index", type=int, default=0)
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--min-interval", type=float, default=2.0)
    ap.add_argument("--max-inflight", type=int, default=2,
                    help="maximum concurrent provider requests across worker processes")
    ap.add_argument("--transient-retries", type=int, default=1,
                    help="same-provider transient retries per stage before job backoff")
    ap.add_argument("--recovery-dir", default=None)
    a = ap.parse_args()
    if a.role == "summarize":
        summarize_run(Path(a.out), a.recovery_dir)
        return 0
    if a.start is None or a.end is None:
        raise SystemExit("--start and --end are required for parent/worker")
    if a.max_inflight < 1 or a.min_interval < 0 or a.transient_retries < 0:
        raise SystemExit("max-inflight must be positive; intervals/retries cannot be negative")
    if a.role == "worker":
        run_worker(a)
        return 0
    return run_parent(a)


if __name__ == "__main__":
    raise SystemExit(main())
