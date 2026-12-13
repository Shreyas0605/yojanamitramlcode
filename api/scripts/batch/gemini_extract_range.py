"""Run an isolated, resumable provider extraction over a catalogue range.

Example:
    py -3.10 -X utf8 scripts/batch/gemini_extract_range.py --start 251 --end 500 --interval 5
    py -3.10 -X utf8 scripts/batch/gemini_extract_range.py --provider freellmapi --start 354 --end 354
    py -3.10 -X utf8 scripts/batch/gemini_extract_range.py --provider nvidia --start 354 --end 359

Uses the strict project extraction pipeline with in-memory persistence shims. Per-scheme
JSONs and a resumable ledger are written under data/{provider}_extractions_from_here;
committed results go to a provider-specific JSONL archive. No production database rows or
dynamic attribute definitions are written.
"""
from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import truststore

truststore.inject_into_ssl()

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "scope250"))
os.chdir(ROOT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

import requests  # noqa: E402

_HELPER_PATH = ROOT / "scripts" / "scope250" / "extract_missing.py"
_SPEC = importlib.util.spec_from_file_location("isolated_gemini_extractor", _HELPER_PATH)
EM = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = EM
_SPEC.loader.exec_module(EM)

# extract_missing sets NVIDIA by default; this runner intentionally uses Gemini only.
os.environ["YM_LLM_ORDER"] = "gemini"
os.environ["YM_LLM_CONCURRENCY"] = "1"
os.environ["YM_EXTRACTION_WORKERS"] = "1"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)

from ymcore import llm  # noqa: E402


class DailyQuotaReached(BaseException):
    """Stop cleanly on a per-day quota so the current scheme is not saved incomplete."""


def _gemini_rest(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
    key = os.environ["GEMINI_API_KEY"]
    model = os.environ["YM_GEMINI_MODEL"]
    parts = [{"text": prompt}]
    for data, mime in images or []:
        parts.append({"inline_data": {"mime_type": mime,
                                      "data": base64.b64encode(data).decode("ascii")}})
    payload = {"contents": [{"parts": parts}],
               "generationConfig": {"responseMimeType": "application/json",
                                    "temperature": temperature,
                                    "maxOutputTokens": max_tokens}}
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": key}, json=payload,
            timeout=(15, min(float(timeout), 180.0)))
    except requests.RequestException as exc:
        raise llm._TransientError(f"Gemini REST connection: {type(exc).__name__}", "connection") from exc

    if response.status_code == 429:
        try:
            body = response.json().get("error", {})
            detail = json.dumps(body, ensure_ascii=False)
        except (ValueError, AttributeError):
            detail = response.text[:500]
        if "PerDay" in detail or "requests per day" in detail.lower():
            raise DailyQuotaReached("Gemini daily request quota reached; batch checkpoint saved.")
        raise llm._TransientError(f"Gemini HTTP 429: {detail[:240]}", "rate_limit")
    if response.status_code in (401, 403):
        raise llm._AuthError(f"Gemini HTTP {response.status_code}")
    if response.status_code >= 500:
        raise llm._TransientError(f"Gemini HTTP {response.status_code}: {response.text[:200]}",
                                  "server_error")
    if not response.ok:
        raise llm._SkipProvider(f"Gemini HTTP {response.status_code}: {response.text[:300]}",
                                f"http_{response.status_code}")
    try:
        body = response.json()
        return "".join(part.get("text", "")
                       for part in body["candidates"][0]["content"]["parts"])
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise llm._TransientError("Gemini returned an empty or malformed response", "empty") from exc


def _atomic_json(path: Path, value):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _archive_record(payload, provider=None):
    return {
        "scheme_id": payload.get("scheme_id"),
        "scheme_name": payload.get("scheme_name"),
        "text_hash": payload.get("text_hash"),
        "provider": payload.get("provider") or provider or "gemini",
        "model": payload.get("model"),
        "status": payload.get("status"),
        "requirements": payload.get("requirements") or {},
        "logic": payload.get("logic") or {},
        "documents": payload.get("documents") or [],
        "condition_reviews": payload.get("review") or payload.get("condition_reviews") or [],
        "notes": payload.get("notes") or {},
        "summary": payload.get("summary"),
        "error": payload.get("error"),
        "saved_at": payload.get("saved_at") or datetime.now(timezone.utc).isoformat(),
    }


def _read_archive(path):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                rows[(row.get("scheme_id"), row.get("text_hash"))] = row
            except (json.JSONDecodeError, TypeError):
                continue
    return rows


def _write_archive(path, rows):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                                 for row in rows.values()), encoding="utf-8", newline="\n")
    tmp.replace(path)


def _from_archive(row):
    return {
        "scheme_id": row.get("scheme_id"), "scheme_name": row.get("scheme_name"),
        "status": row.get("status"), "error": row.get("error"),
        "requirements": row.get("requirements") or {}, "logic": row.get("logic") or {},
        "documents": row.get("documents") or [],
        "review": row.get("condition_reviews") or [], "notes": row.get("notes") or {},
        "summary": row.get("summary"), "provider": row.get("provider"),
        "model": row.get("model"), "text_hash": row.get("text_hash"),
        "source": "reused_gemini_archive", "saved_at": row.get("saved_at"),
        "elapsed_s": 0.0,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--provider", choices=("gemini", "freellmapi", "nvidia"), default="gemini",
                    help="provider used for the isolated extraction")
    ap.add_argument("--start", type=int, required=True, help="1-based catalogue position, inclusive")
    ap.add_argument("--end", type=int, required=True, help="1-based catalogue position, inclusive")
    ap.add_argument("--interval", type=float, default=5.0,
                    help="minimum seconds between request starts (default: 5)")
    ap.add_argument("--model", default=None,
                    help="provider model override (FreeLLMAPI defaults to 'auto')")
    ap.add_argument("--out", default=None, help="checkpoint directory; defaults to a range-specific folder")
    args = ap.parse_args()
    if args.start < 1 or args.end < args.start or args.interval < 0:
        ap.error("range must be positive/inclusive and interval cannot be negative")
    provider_name = args.provider
    if provider_name == "gemini":
        if not os.getenv("GEMINI_API_KEY", "").strip():
            raise SystemExit("GEMINI_API_KEY is empty; set it in the project .env before running.")
        args.model = args.model or "gemini-3.5-flash-lite"
        os.environ["YM_GEMINI_MODEL"] = args.model
    elif provider_name == "freellmapi":
        if not os.getenv("FREELLMAPI_API_KEY", "").strip():
            raise SystemExit("FREELLMAPI_API_KEY is empty; set it in the project .env before running.")
        args.model = args.model or os.getenv("YM_FREELLMAPI_MODEL") or "auto"
        os.environ["YM_FREELLMAPI_MODEL"] = args.model
    else:
        from ymcore.key_config import refresh_api_keys
        refresh_api_keys()
        provider = llm._PROVIDERS["nvidia"]
        if not provider.configured():
            raise SystemExit("NVIDIA_INTEGRATED_API_KEY or NVIDIA_API_KEY is empty; set it in .env or api_keys.env.")
        args.model = args.model or provider.model
        os.environ["YM_NVIDIA_MODEL"] = args.model
    os.environ["YM_LLM_ORDER"] = provider_name
    os.environ["YM_LLM_MIN_INTERVAL"] = str(args.interval)
    if provider_name == "gemini":
        llm._PROVIDERS["gemini"].complete = _gemini_rest.__get__(
            llm._PROVIDERS["gemini"], type(llm._PROVIDERS["gemini"]))

    stamp = datetime.now().strftime("%Y%m%d")
    out_dir = Path(args.out) if args.out else ROOT / "data" / f"{provider_name}_extractions_from_here" / \
        f"batch_{args.start}_{args.end}_{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = ROOT / "data" / f"extracted_conditions_{provider_name}_from_here.jsonl"
    archive_path.touch(exist_ok=True)
    archive = _read_archive(archive_path)

    EM.OUT_DIR = out_dir
    EM.LEDGER = out_dir / "_ledger.json"
    EM.DEFS = out_dir / "_new_attribute_definitions.json"
    EM.NEW_DEFS.clear()
    if EM.DEFS.exists():
        try:
            EM.NEW_DEFS.update(json.loads(EM.DEFS.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass

    dynamic_count = EM._load_dynamic_registry()
    EM._install_shims()
    schemes = EM.slice_schemes(args.start, args.end)
    if len(schemes) != args.end - args.start + 1:
        raise SystemExit(f"Catalogue range has {len(schemes)} schemes, expected {args.end - args.start + 1}.")
    by_id = {scheme["id"]: scheme for scheme in schemes}
    conditions = EM._conditions_for(schemes)
    ledger = EM._load_ledger()
    report_path = out_dir / "batch_report.json"
    started_at = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    results = {}
    paused_for_daily_quota = False

    # Reuse already completed Gemini extractions only when their source-text hash matches.
    for sid, rec in by_id.items():
        scheme = EM._scheme_ns(rec)
        expected_hash = EM.EX.text_hash(scheme, conditions.get(sid, []))
        existing = archive.get((sid, expected_hash))
        out_path = out_dir / f"{sid}.json"
        if existing and existing.get("provider") == provider_name and existing.get("status") == "ok":
            if not out_path.exists():
                _atomic_json(out_path, _from_archive(existing))
            results[str(sid)] = {"status": "reused", "requirements": len(existing.get("requirements") or {}),
                                 "elapsed_s": 0.0}

    targets = [sid for sid in by_id if str(sid) not in results]
    print(f"{provider_name} batch: catalogue positions {args.start}-{args.end}; {len(by_id)} schemes total; "
          f"{len(by_id)-len(targets)} reused; {len(targets)} to extract; interval={args.interval:g}s; "
          f"model={args.model}; dynamic attributes loaded={dynamic_count}", flush=True)

    def save_report(stop_reason=None):
        statuses = {}
        for value in results.values():
            statuses[value["status"]] = statuses.get(value["status"], 0) + 1
        report = {"provider": provider_name, "model": args.model, "catalogue_positions": [args.start, args.end],
                  "target_count": len(by_id), "reused_count": sum(v["status"] == "reused" for v in results.values()),
                  "processed_count": len(results), "statuses": statuses, "request_interval_seconds": args.interval,
                  "started_at": started_at, "elapsed_seconds": round(time.perf_counter() - started, 1),
                  "stop_reason": stop_reason, "results": results,
                  "archive": str(archive_path)}
        _atomic_json(report_path, report)

    for index, sid in enumerate(targets, start=1):
        out_path = out_dir / f"{sid}.json"
        if out_path.exists():
            try:
                prior = json.loads(out_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                prior = {}
            if prior.get("status") == "ok":
                results[str(sid)] = {"status": "already_ok", "requirements": len(prior.get("requirements") or {}),
                                     "elapsed_s": prior.get("elapsed_s", 0.0)}
                archive[(sid, prior.get("text_hash"))] = _archive_record(prior)
                _write_archive(archive_path, archive)
                save_report()
                continue
            # Preserve prior incomplete/failed attempts and retry them on resume.
            attempts = out_dir / "attempts"
            attempts.mkdir(exist_ok=True)
            moved = attempts / f"{sid}_{datetime.now().strftime('%H%M%S')}.json"
            shutil.move(str(out_path), moved)

        try:
            result_path = EM.run_one(by_id[sid], conditions.get(sid, []), ledger)
        except DailyQuotaReached as exc:
            paused_for_daily_quota = True
            save_report(str(exc))
            print(f"PAUSED at scheme {sid}: daily quota reached; completed results and ledger are saved.", flush=True)
            break

        item = ledger.get(str(sid), {})
        payload = {}
        if result_path and Path(result_path).exists():
            try:
                payload = json.loads(Path(result_path).read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                payload = {}
        if payload:
            record = _archive_record(payload, provider_name)
            archive[(sid, record.get("text_hash"))] = record
            _write_archive(archive_path, archive)
        results[str(sid)] = {"status": item.get("status", "no_result"),
                             "requirements": item.get("reqs", len(payload.get("requirements") or {})),
                             "elapsed_s": item.get("elapsed_s", payload.get("elapsed_s"))}
        save_report()
        print(f"[{index}/{len(targets)}] {sid} {by_id[sid]['name'][:62]} -> "
              f"{results[str(sid)]['status']} reqs={results[str(sid)]['requirements']} "
              f"time={results[str(sid)]['elapsed_s']}s", flush=True)

    reason = "daily_quota_reached" if paused_for_daily_quota else None
    save_report(reason)
    final = json.loads(report_path.read_text(encoding="utf-8"))
    print("BATCH_RESULT " + json.dumps({k: final[k] for k in
          ("target_count", "reused_count", "processed_count", "statuses", "elapsed_seconds", "stop_reason", "archive")},
          ensure_ascii=False), flush=True)
    return 2 if paused_for_daily_quota else 0


if __name__ == "__main__":
    raise SystemExit(main())
