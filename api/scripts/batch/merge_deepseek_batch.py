"""Safely merge a deduplicated DeepSeek batch into data/deepseek_extractions.json.

Only `ok` and `incomplete` extraction payloads are appended. Existing scheme rows
are never overwritten. A pre-merge backup is written before the atomic archive update.
"""
from __future__ import annotations

import argparse
import hashlib
import gzip
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json_atomic(path: Path, value, *, compress_ntfs=False):
    tmp = path.with_name(path.name + ".tmp")
    if compress_ntfs and not tmp.exists():
        tmp.touch()
        import subprocess
        subprocess.run(["compact", "/c", str(tmp)], check=True, capture_output=True)
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(value, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
        fh.flush()
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--archive", default="data/deepseek_extractions.json")
    ap.add_argument("--payload-dir", required=True)
    ap.add_argument("--backup-dir", default="data/backups")
    args = ap.parse_args()

    manifest_path = Path(args.manifest)
    archive_path = Path(args.archive)
    payload_dir = Path(args.payload_dir)
    backup_dir = Path(args.backup_dir)
    manifest = read_json(manifest_path)
    archive_bytes = archive_path.read_bytes()
    archive_hash = hashlib.sha256(archive_bytes).hexdigest()
    expected_hash = manifest.get("archive_file_sha256_at_start")
    if expected_hash and archive_hash != expected_hash:
        raise SystemExit("Archive changed after batch preparation; refusing merge to avoid overwriting new results.")

    archive = json.loads(archive_bytes.decode("utf-8-sig"))
    old_rows = archive.get("schemes")
    if not isinstance(old_rows, list):
        raise SystemExit("Archive has no schemes list")
    old_count = len(old_rows)
    old_ids = {int(row["scheme_id"]) for row in old_rows if row.get("scheme_id") is not None}
    target_rows = manifest.get("target_schemes") or []
    target_ids = [int(row["scheme_id"]) for row in target_rows]
    if len(target_ids) != len(set(target_ids)) or len(target_ids) != int(manifest.get("target_count", -1)):
        raise SystemExit("Manifest target count or uniqueness check failed")
    overlap = old_ids.intersection(target_ids)
    if overlap:
        raise SystemExit(f"Some target IDs already exist in archive; refusing overwrite: {sorted(overlap)}")

    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / f"deepseek_extractions.pre_{manifest['batch_name']}.json.gz"
    if backup_path.exists():
        raise SystemExit(f"Refusing to overwrite existing backup: {backup_path}")
    with archive_path.open("rb") as source, gzip.open(backup_path, "wb", compresslevel=9) as dest:
        shutil.copyfileobj(source, dest)
    with gzip.open(backup_path, "rb") as verified:
        backup_hash = hashlib.sha256(verified.read()).hexdigest()
    if backup_hash != archive_hash:
        raise SystemExit("Backup verification failed; archive not modified")

    target_by_id = {int(row["scheme_id"]): row for row in target_rows}
    additions = []
    status_counts = Counter()
    missing_or_failed = []
    for sid in target_ids:
        path = payload_dir / f"{sid}.json"
        if not path.exists():
            missing_or_failed.append({"scheme_id": sid, "reason": "payload_missing"})
            continue
        payload = read_json(path)
        status = str(payload.get("status") or "unknown")
        if int(payload.get("scheme_id") or -1) != sid:
            missing_or_failed.append({"scheme_id": sid, "reason": "payload_scheme_id_mismatch"})
            continue
        if payload.get("provider") not in (None, "deepseek"):
            missing_or_failed.append({"scheme_id": sid, "reason": "provider_mismatch"})
            continue
        if status not in ("ok", "incomplete"):
            missing_or_failed.append({"scheme_id": sid, "reason": f"not_archived_status:{status}"})
            continue
        item = target_by_id[sid]
        additions.append({
            "scheme_id": sid,
            "scheme_name": payload.get("scheme_name") or item.get("scheme_name"),
            "cohort": "additional_after_first_250",
            "classification": "later complete extraction" if status == "ok" else "later partial extraction",
            "source_method": manifest["batch_name"],
            "primary_record": None,
            "deepseek_priority_run": {
                "scheme_id": sid,
                "ledger": {"status": status, "reqs": len(payload.get("requirements") or {}),
                           "elapsed_s": payload.get("elapsed_s")},
                "extraction": payload,
            },
        })
        status_counts[status] += 1

    archive["schemes"].extend(additions)
    archive["scheme_count"] = len(archive["schemes"])
    summary = archive.setdefault("classification_summary", {})
    summary["later_complete_ok"] = int(summary.get("later_complete_ok", 0)) + status_counts["ok"]
    summary["later_partial_incomplete"] = int(summary.get("later_partial_incomplete", 0)) + status_counts["incomplete"]
    archive.setdefault("batch_history", []).append({
        "batch_name": manifest["batch_name"], "provider": manifest.get("provider"),
        "model": "deepseek-flash", "catalogue_positions": [
            min(r["catalogue_position"] for r in target_rows), max(r["catalogue_position"] for r in target_rows)],
        "target_count": len(target_ids), "appended_count": len(additions),
        "status_counts": dict(status_counts), "not_archived": missing_or_failed,
        "merged_at": datetime.now(timezone.utc).isoformat(),
        "manifest": str(manifest_path), "backup": str(backup_path),
    })

    write_json_atomic(archive_path, archive, compress_ntfs=True)
    check = read_json(archive_path)
    check_ids = [int(r["scheme_id"]) for r in check["schemes"]]
    if len(check_ids) != len(set(check_ids)) or len(check_ids) != old_count + len(additions):
        raise SystemExit("Post-write archive validation failed; verified backup is available")

    manifest["status"] = "merged" if not missing_or_failed else "merged_with_unarchived_results"
    manifest["result_status_counts"] = dict(status_counts)
    manifest["appended_count"] = len(additions)
    manifest["not_archived"] = missing_or_failed
    manifest["archive_count_after_merge"] = len(check["schemes"])
    manifest["backup_path"] = str(backup_path)
    manifest["archive_file_sha256_after_merge"] = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    write_json_atomic(manifest_path, manifest)
    print(json.dumps({"batch": manifest["batch_name"], "target_count": len(target_ids),
                      "appended": len(additions), "status_counts": dict(status_counts),
                      "not_archived": missing_or_failed, "archive_count": len(check["schemes"]),
                      "backup": str(backup_path)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
