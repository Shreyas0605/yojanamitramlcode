"""Read complete, current DeepSeek rule sets from the offline scheme archive.

The archive also contains curated records and partial/failed extractions. Matching
may use only canonical DeepSeek extraction payloads marked complete, and only when
their source hash matches the live scheme text and structured conditions.
"""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Optional

log = logging.getLogger("ymcore.deepseek_archive")
ARCHIVE_PATH = Path(__file__).resolve().parent.parent / "data" / "deepseek_extractions.json"

_lock = threading.Lock()
_cached_signature = None
_cached_payloads: dict[int, dict] = {}


def signature() -> tuple:
    """Small index signature; archive edits trigger a scheme-index rebuild."""
    try:
        stat = ARCHIVE_PATH.stat()
        return stat.st_mtime_ns, stat.st_size
    except OSError:
        return None


def _logic_ids(node) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        if isinstance(node.get("req"), str):
            return [node["req"]]
        out = []
        for item in node.get("items") or []:
            out.extend(_logic_ids(item))
        return out
    return []


def _valid_logic(node, requirement_ids: set[str]) -> bool:
    if isinstance(node, str):
        return node in requirement_ids
    if not isinstance(node, dict):
        return False
    if isinstance(node.get("req"), str):
        return node["req"] in requirement_ids
    op, items = node.get("op"), node.get("items")
    return op in ("all", "any") and isinstance(items, list) and all(
        _valid_logic(item, requirement_ids) for item in items
    )


def _load() -> dict[int, dict]:
    global _cached_signature, _cached_payloads
    sig = signature()
    if sig is None:
        with _lock:
            _cached_signature, _cached_payloads = None, {}
        return {}
    if sig == _cached_signature:
        return _cached_payloads
    with _lock:
        if sig == _cached_signature:
            return _cached_payloads
        try:
            archive = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8-sig"))
            rows = archive.get("schemes")
            if not isinstance(rows, list):
                raise ValueError("archive has no schemes list")
            payloads: dict[int, dict] = {}
            duplicates: set[int] = set()
            for row in rows:
                if not isinstance(row, dict):
                    continue
                run = row.get("deepseek_priority_run")
                payload = run.get("extraction") if isinstance(run, dict) else None
                if not isinstance(payload, dict):
                    continue
                if str(payload.get("provider") or "").lower() != "deepseek":
                    continue
                notes = payload.get("notes")
                requirements = payload.get("requirements")
                logic = payload.get("logic")
                try:
                    scheme_id = int(row.get("scheme_id"))
                    payload_id = int(payload.get("scheme_id"))
                except (TypeError, ValueError):
                    continue
                if scheme_id != payload_id or payload.get("status") != "ok":
                    continue
                # Require explicit positive completeness. Do not infer it from status alone.
                if (not isinstance(notes, dict) or notes.get("complete") is not True
                        or notes.get("incomplete_reasons")):
                    continue
                if not isinstance(requirements, dict) or not isinstance(logic, dict):
                    continue
                if any(not isinstance(r, dict) or r.get("id") != rid for rid, r in requirements.items()):
                    continue
                if not isinstance(payload.get("text_hash"), str) or len(payload["text_hash"]) != 64:
                    continue
                if not isinstance(payload.get("review", []), list) or not isinstance(payload.get("documents", []), list):
                    continue
                requirement_ids = set(requirements)
                if not _valid_logic(logic, requirement_ids) or any(
                        rid not in requirements for rid in _logic_ids(logic)):
                    continue
                if scheme_id in payloads:
                    duplicates.add(scheme_id)
                    payloads.pop(scheme_id, None)
                    continue
                if scheme_id in duplicates:
                    continue
                payloads[scheme_id] = {
                    "requirements": requirements,
                    "logic": logic,
                    "documents": payload.get("documents") or [],
                    "review": payload.get("review") or [],
                    "notes": notes,
                    "summary": payload.get("summary") or "",
                    "set_id": f"deepseek-archive:{scheme_id}:{payload['text_hash']}",
                    "status": "ok",
                    "complete": True,
                    "text_hash": payload["text_hash"],
                    "provider": "deepseek",
                    "model": payload.get("model"),
                    "created_at": payload.get("saved_at"),
                }
            _cached_payloads = payloads
            _cached_signature = sig
            return _cached_payloads
        except Exception as exc:
            log.warning("DeepSeek extraction archive could not be loaded: %s", exc)
            _cached_payloads = {}
            _cached_signature = sig
            return {}


def complete_for(scheme_id: int, text_hash: str) -> Optional[dict]:
    """Return a normalized complete rule set only for an exact current source hash."""
    payload = _load().get(int(scheme_id))
    if payload is None or payload.get("text_hash") != text_hash:
        return None
    return payload
