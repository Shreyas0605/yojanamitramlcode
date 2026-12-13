"""Regression tests for scheduler recovery reconciliation and controlled reporting."""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "batch"))

import parallel_extract as PE  # noqa: E402


def _make_jobs(db: Path, rows):
    con = sqlite3.connect(db)
    con.execute("""create table jobs(
        scheme_id integer primary key, status text, attempts integer, worker integer,
        key_id integer, started_at real, finished_at real, latency real, next_attempt real,
        last_error text, result_status text)""")
    for sid, status, latency in rows:
        con.execute("""insert into jobs(scheme_id,status,attempts,worker,key_id,latency,result_status)
                       values(?,?,?,?,?,?,?)""", (sid, status, 1, 1, 0, latency, status))
    con.commit(); con.close()


def test_summarize_reconciles_recovery_without_erasing_history(tmp_path):
    db = tmp_path / "_parallel_jobs.db"
    _make_jobs(db, [(1, "done_failed", 10.0), (2, "done_incomplete", 20.0), (3, "done", 30.0)])
    (tmp_path / "1.json").write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    (tmp_path / "2.json").write_text(json.dumps({"status": "incomplete"}), encoding="utf-8")
    (tmp_path / "3.json").write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    (tmp_path / "_parallel_summary.json").write_text(
        json.dumps({"schemes": 3, "per_key": {"0": {"rate_limit_events": 4}}}), encoding="utf-8")
    out = PE.summarize_run(tmp_path, "recovery_dir")
    assert out["initial_status_counts"] == {"done_failed": 1, "done_incomplete": 1, "done": 1}
    assert out["final_status_counts"] == {"recovered_ok": 1, "done_incomplete": 1, "done_ok": 1}
    assert [r["scheme_id"] for r in out["recoveries"]] == [1]
    assert out["per_key"]["0"]["rate_limit_events"] == 4  # preserved observed metrics


def test_parent_resume_requeues_failed_jobs_and_archives_history(tmp_path):
    db = tmp_path / "_parallel_jobs.db"
    _make_jobs(db, [(1, "done_failed", 10.0), (2, "running", None), (3, "done", 30.0)])
    con = sqlite3.connect(db)
    con.execute("update jobs set last_error='provider unavailable' where scheme_id=1")
    con.commit(); con.close()

    rows = PE.requeue_interrupted_jobs(db)

    con = sqlite3.connect(db)
    states = dict(con.execute("select scheme_id,status from jobs"))
    con.close()
    assert states == {1: "retry", 2: "retry", 3: "done"}
    assert {row["scheme_id"] for row in rows} == {1, 2}
    history = list(tmp_path.glob("_resume_history_*.json"))
    assert len(history) == 1
    archived = json.loads(history[0].read_text(encoding="utf-8"))
    assert {row["scheme_id"] for row in archived["jobs"]} == {1, 2}


def test_controlled_report_source_is_dynamic_and_provider_accurate():
    src = (ROOT / "scripts" / "batch" / "controlled_report.py").read_text(encoding="utf-8")
    assert "Controlled 5" not in src
    assert "Controlled {len(per)}" in src
    assert "nvidia_alt" in src and "No vendor switch" in src


def test_generated_controlled_report_if_present():
    p = ROOT / "data" / "controlled_parallel_v2" / "251_265" / "CONTROLLED_REPORT.md"
    if not p.exists():
        pytest.skip("controlled report not generated")
    text = p.read_text(encoding="utf-8")
    assert "Controlled 15" in text
    assert "Controlled 5" not in text
    assert "Provider/vendor" in text and "nvidia_alt" in text
    assert "Recovery: scheme 287" in text
    assert "Per-key rate-limit events" in text
    assert "not evidence of logical correctness" in text
