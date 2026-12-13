"""Provider-separated JSONL copies of AI scheme extraction results.

The relational database remains the matching source of truth. These files are
auditable exports, split by provider, and are updated whenever an extraction row
is committed.
"""
from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("ymcore.extraction_archive")
_lock = threading.RLock()
_PROVIDER_FILES = {
    "nvidia": "extracted_conditions_nvidia.jsonl",
    "gemini": "extracted_conditions_gemini_from_here.jsonl",
}


def archive_path(provider: str) -> Path:
    """Resolve a provider export path, overridable for persistent deployment storage."""
    normalized = (provider or "other").strip().lower()
    filename = _PROVIDER_FILES.get(normalized, "extracted_conditions_other.jsonl")
    directory = Path(os.getenv("YM_EXTRACTION_EXPORT_DIR") or Path(__file__).resolve().parent.parent / "data")
    return directory.expanduser().resolve() / filename


def _record(row, scheme_name=None) -> dict:
    from .models import M

    if scheme_name is None:
        scheme = M.Scheme.query.get(row.scheme_id)
        scheme_name = getattr(scheme, "name", None)
    def parsed(value, fallback):
        try:
            return json.loads(value) if value else fallback
        except (TypeError, json.JSONDecodeError):
            return fallback

    return {
        "scheme_id": row.scheme_id,
        "scheme_name": scheme_name,
        "text_hash": row.text_hash,
        "provider": row.provider or "unknown",
        "model": row.model,
        "status": row.status,
        "requirements": parsed(row.requirements_json, {}),
        "logic": parsed(row.logic_json, {}),
        "documents": parsed(row.documents_json, []),
        "condition_reviews": parsed(row.review_json, []),
        "notes": parsed(row.notes_json, {}),
        "summary": row.summary,
        "error": row.error,
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }


def archive_row(row) -> Path | None:
    """Atomically upsert one committed extraction row into its provider JSONL file."""
    return archive_rows([row])


def archive_rows(rows) -> Path | None:
    """Batch-upsert extraction rows, writing each provider file once."""
    from .models import M

    grouped = {}
    rows = list(rows)
    for row in rows:
        provider = (row.provider or "").strip().lower()
        if provider in _PROVIDER_FILES:
            grouped.setdefault(provider, []).append(row)
    if not grouped:
        return None

    scheme_ids = {row.scheme_id for provider_rows in grouped.values() for row in provider_rows}
    scheme_names = {sid: name for sid, name in M.Scheme.query.filter(M.Scheme.id.in_(scheme_ids))
                    .with_entities(M.Scheme.id, M.Scheme.name).all()}
    result = None
    for provider, provider_rows in grouped.items():
        path = archive_path(provider)
        path.parent.mkdir(parents=True, exist_ok=True)
        with _lock:
            records = {}
            if path.exists():
                with path.open("r", encoding="utf-8") as stream:
                    for line in stream:
                        try:
                            old = json.loads(line)
                            records[(old.get("scheme_id"), old.get("text_hash"))] = old
                        except (json.JSONDecodeError, TypeError):
                            log.warning("Skipping malformed JSONL line in %s", path)
            for row in provider_rows:
                record = _record(row, scheme_names.get(row.scheme_id))
                records[(record["scheme_id"], record["text_hash"])] = record
            fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                    for item in records.values():
                        stream.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(tmp_name, path)
            finally:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
        result = path
    return result
