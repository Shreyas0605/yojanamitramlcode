"""Single-worker DeepSeek pilot on the first unfinished schemes of 266-515.

Reads the existing NVIDIA batch ledger and outputs read-only, writes only under the pilot
directory. Uses the project's unchanged extraction pipeline with YM_LLM_ORDER=deepseek.
"""
from __future__ import annotations

import argparse
import gzip
import json
import logging
import os
import sqlite3
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "scope250"))

from dotenv import load_dotenv, dotenv_values  # noqa: E402
load_dotenv(ROOT / ".env")
_env_file = dotenv_values(ROOT / ".env")
if _env_file.get("DEEPSEEK_API_KEY"):
    # Prefer the key the user set in .env over any inherited/ambient value.
    os.environ["DEEPSEEK_API_KEY"] = str(_env_file["DEEPSEEK_API_KEY"]).strip()


def _require_key() -> None:
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise SystemExit("DEEPSEEK_API_KEY is not set; pilot not started")


os.environ["YM_LLM_ORDER"] = "deepseek"
os.environ["YM_VERIFY_ORDER"] = "deepseek"
os.environ.pop("YM_LLM_DISABLED", None)

import extract_missing as EM  # noqa: E402
import build_validation as BV  # noqa: E402
from ymcore import attributes as A  # noqa: E402
from ymcore import llm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

# extract_missing.py sets YM_LLM_ORDER to NVIDIA at import; the pilot must remain
# DeepSeek-only and must never fall back to NVIDIA or another provider.
os.environ["YM_LLM_ORDER"] = "deepseek"
os.environ["YM_VERIFY_ORDER"] = "deepseek"


class Preflight(BaseModel):
    ok: bool
    echo: str = ""


def _load_main_ledger(main_dir: Path) -> dict:
    con = sqlite3.connect(f"file:{main_dir / '_parallel_jobs.db'}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = {r["scheme_id"]: dict(r) for r in con.execute("select * from jobs")}
    con.close()
    return rows


def _payload_status(main_dir: Path, sid: int):
    p = main_dir / f"{sid}.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("status")
    except Exception:
        return None


def _select(catalogue, main_dir, jobs, limit):
    unfinished = []
    for pos, rec in catalogue:
        sid = rec["id"]
        st = (jobs.get(sid) or {}).get("status")
        ps = _payload_status(main_dir, sid)
        if ps == "ok" and st == "done":
            continue
        unfinished.append((pos, rec, st, ps))
        if len(unfinished) >= limit:
            break
    return unfinished


class RateCounter(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.events = []

    def emit(self, record):
        msg = record.getMessage()
        if "rate_limit" in msg.lower() or "429" in msg or "too many requests" in msg.lower():
            self.events.append(msg[:300])


def _attempts_from_notes(notes: dict):
    calls = (notes or {}).get("provenance") or []
    attempt_values = [int(c.get("attempts") or 0) for c in calls if isinstance(c, dict)]
    return {"calls": len(calls), "attempt_sum": sum(attempt_values),
            "max_attempt": max(attempt_values) if attempt_values else 0,
            "stages": [c.get("stage") for c in calls if isinstance(c, dict)]}


def _load_defs(paths):
    for p in paths:
        if not p.exists():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for aid, d in data.items():
            try:
                A.REGISTRY.add_dynamic(A.attr_from_definition({**d, "id": aid}))
            except Exception:
                pass


def _payload_metrics(payload: dict, rec: dict):
    source = {"requirements": payload.get("requirements") or {}, "logic": payload.get("logic") or {},
              "status": payload.get("status"), "provider": payload.get("provider"),
              "model": payload.get("model"), "source": "llm_missing_run",
              "documents": payload.get("documents") or [], "review": payload.get("review") or [],
              "notes": payload.get("notes") or {}, "summary": payload.get("summary")}
    try:
        sch = BV.build_scheme(rec, source)
        val = BV.validate_scheme(sch)
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}"}
    reqs = sch["requirements"]
    mapped = sum(1 for r in reqs.values() if r["attribute_class"] in
                 ("standard", "existing_registry", "existing_custom", "new_custom"))
    verb = sum(1 for r in reqs.values() if r["attribute"] in ("__condition__", "__unverified__"))
    return {"requirements": len(reqs), "mapped": mapped, "verbatim": verb,
            "mapped_pct": round(100 * mapped / max(1, len(reqs)), 1),
            "engine_tests": val["total"], "engine_passed": val["passed"],
            "attribute_errors": val["attribute_errors"], "logic_conflicts": val["logic_conflicts"],
            "logic": sch["logic"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="data/controlled_parallel_v3/266_515/llm_missing")
    ap.add_argument("--out", default="data/controlled_parallel_v3/266_515/deepseek_pilot")
    ap.add_argument("--start", type=int, default=266)
    ap.add_argument("--end", type=int, default=515)
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--throttle", type=float, default=1.0)
    a = ap.parse_args()
    _require_key()
    main_dir, out = Path(a.main), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        all_schemes = json.load(f)["schemes"]
    catalogue = [(i + 1, s) for i, s in enumerate(all_schemes[a.start - 1:a.end], start=a.start)]
    jobs = _load_main_ledger(main_dir)
    selected = _select(catalogue, main_dir, jobs, a.limit)
    if len(selected) < a.limit:
        raise SystemExit(f"only {len(selected)} unfinished schemes found")

    EM.OUT_DIR = out
    EM.LEDGER = out / "_ledger.json"
    EM.DEFS = out / "_new_attribute_definitions.json"
    EM.NEW_DEFS.clear()
    if EM.DEFS.exists():
        try:
            EM.NEW_DEFS.update(json.loads(EM.DEFS.read_text(encoding="utf-8")))
        except Exception:
            pass
    n_dyn = EM._load_dynamic_registry()
    EM._install_shims()
    schemes = [s for _, s in catalogue]
    conditions = EM._conditions_for(schemes)

    report = {"provider": "deepseek", "endpoint": "https://api.deepseek.com",
              "model": os.getenv("YM_DEEPSEEK_MODEL") or "deepseek-flash",
              "main_dir": str(main_dir), "pilot_dir": str(out),
              "selected": [{"catalogue_position": pos, "scheme_id": rec["id"], "scheme_name": rec.get("name"),
                            "ledger_status": st, "existing_payload_status": ps}
                           for pos, rec, st, ps in selected],
              "preflight": None, "schemes": [], "total_started": time.time()}
    (out / "_pilot_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")

    # Preflight through the actual DeepSeek adapter, no fallback.
    t0 = time.time()
    try:
        res = llm.generate_json(
            system="Return only a JSON object.",
            prompt='Return {"ok": true, "echo": "deepseek"}.',
            schema=Preflight, purpose="deepseek_preflight",
            max_attempts=2, timeout=60, order="deepseek")
        report["preflight"] = {"ok": True, "provider": res.provider, "model": res.model,
                               "attempts": res.attempts,
                               "latency_s": round(time.time() - t0, 1)}
    except Exception as e:  # noqa: BLE001
        report["preflight"] = {"ok": False, "error": f"{type(e).__name__}: {e}",
                               "latency_s": round(time.time() - t0, 1)}
        (out / "_pilot_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                                encoding="utf-8")
        print("PREFLIGHT FAILED:", report["preflight"]["error"])
        return 2
    (out / "_pilot_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print("preflight ok", report["preflight"])

    ledger = EM._load_ledger()
    counter = RateCounter()
    logging.getLogger("ymcore.llm").addHandler(counter)
    t_all = time.time()
    for pos, rec, st, ps in selected:
        sid = rec["id"]
        out_path = out / f"{sid}.json"
        start = time.time()
        counter.events.clear()
        before = len(counter.events)
        try:
            EM.run_one(rec, conditions.get(sid, []), ledger)
        except Exception as e:  # noqa: BLE001
            pass
        elapsed = round(time.time() - start, 1)
        payload = {}
        if out_path.exists():
            try:
                payload = json.loads(out_path.read_text(encoding="utf-8"))
            except Exception:
                payload = {}
        notes = payload.get("notes") or {}
        entry = {"catalogue_position": pos, "scheme_id": sid, "scheme_name": rec.get("name"),
                 "status": payload.get("status") or ledger.get(str(sid), {}).get("status"),
                 "elapsed_s": elapsed, "output_path": str(out_path),
                 "provider": payload.get("provider"), "model": payload.get("model"),
                 "requirements": len(payload.get("requirements") or {}),
                 "incomplete_reasons": notes.get("incomplete_reasons") or [],
                 "attempts": _attempts_from_notes(notes),
                 "rate_limit_events": len(counter.events),
                 "rate_limit_samples": counter.events[:5],
                 "ledger": ledger.get(str(sid), {}),
                 "existing_nvidia": None, "comparison": None}
        existing = main_dir / f"{sid}.json"
        if existing.exists():
            try:
                nv = json.loads(existing.read_text(encoding="utf-8"))
                entry["existing_nvidia"] = {"status": nv.get("status"), "provider": nv.get("provider"),
                                            "model": nv.get("model"),
                                            "requirements": len(nv.get("requirements") or {}),
                                            "incomplete_reasons": (nv.get("notes") or {}).get("incomplete_reasons")}
            except Exception:
                pass
        report["schemes"].append(entry)
        (out / "_pilot_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                                encoding="utf-8")
        print(sid, entry["status"], f"{elapsed}s", f"reqs={entry['requirements']}",
              f"rate_limits={entry['rate_limit_events']}")
        if pos < selected[-1][0]:
            time.sleep(a.throttle)
    report["total_elapsed_s"] = round(time.time() - t_all, 1)

    # Comparative validation of pilot vs existing NVIDIA output (read-only).
    pilot_defs = [EM.DEFS]
    main_defs = list(main_dir.glob("_new_attribute_definitions*.json"))
    _load_defs(pilot_defs + main_defs)
    for entry in report["schemes"]:
        sid = entry["scheme_id"]
        rec = next(s for p, s, _, _ in selected if s["id"] == sid)
        pp = out / f"{sid}.json"
        if pp.exists():
            try:
                entry["pilot_metrics"] = _payload_metrics(json.loads(pp.read_text(encoding="utf-8")), rec)
            except Exception as e:
                entry["pilot_metrics"] = {"error": str(e)}
        np = main_dir / f"{sid}.json"
        if np.exists():
            try:
                entry["nvidia_metrics"] = _payload_metrics(json.loads(np.read_text(encoding="utf-8")), rec)
            except Exception as e:
                entry["nvidia_metrics"] = {"error": str(e)}
    report["ready_for_larger_run"] = bool(report["preflight"]["ok"])
    (out / "_pilot_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["# DeepSeek Pilot Report", "",
             f"Endpoint: {report['endpoint']}  ",
             f"Model: {report['model']}  ",
             f"Selected: {len(report['schemes'])} schemes  ",
             f"Preflight: {report['preflight']}", "",
             "| Pos | Scheme | Status | Time | Reqs | Attempts | Rate limits | Pilot mapped% | NVIDIA status |",
             "|---:|---|---|---:|---:|---:|---:|---:|---|"]
    for e in report["schemes"]:
        pm = e.get("pilot_metrics") or {}
        lines.append(f"| {e['catalogue_position']} | {e['scheme_id']} {e['scheme_name'][:40]} | {e['status']} | "
                     f"{e['elapsed_s']}s | {e['requirements']} | {e['attempts'].get('attempt_sum')} | "
                     f"{e['rate_limit_events']} | {pm.get('mapped_pct')} | {(e.get('existing_nvidia') or {}).get('status')} |")
    lines += ["", f"Total extraction time: {report.get('total_elapsed_s')}s",
              f"Ready for larger run: {report['ready_for_larger_run']}"]
    (out / "PILOT_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote", out / "_pilot_report.json", out / "PILOT_REPORT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
