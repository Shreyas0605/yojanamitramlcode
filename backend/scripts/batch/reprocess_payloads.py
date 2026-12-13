"""Apply the corrected deterministic post-processing to captured extraction payloads.

This is revalidation, not re-extraction: no provider calls, no manual JSON edits. The same
shared helpers used by run_extraction are applied to an existing AI extraction payload.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from ymcore import extraction as EX  # noqa: E402
import sqlite3  # noqa: E402
from ymcore import attributes as A  # noqa: E402

SCHEME_FIELDS = ("id", "name", "description", "target_audience", "benefits", "eligibility",
                 "exclusions", "documents_required", "application_process", "category")


def load_registry(defs_path: Path):
    con = sqlite3.connect(f"file:{ROOT / 'instance' / 'yojanamitra.db'}?mode=ro", uri=True)
    cols = [d[1] for d in con.execute("PRAGMA table_info(ym_attribute_definition)")]
    A.REGISTRY.load_dynamic([dict(zip(cols, r)) for r in con.execute("select * from ym_attribute_definition")])
    con.close()
    if defs_path.exists():
        for aid, d in json.loads(defs_path.read_text(encoding="utf-8")).items():
            try:
                A.REGISTRY.add_dynamic(A.attr_from_definition({**d, "id": aid}))
            except Exception:
                pass


def process(payload: dict, scheme: SimpleNamespace) -> dict:
    reqs = dict(payload.get("requirements") or {})
    logic = payload.get("logic") or {"op": "all", "items": list(reqs)}
    notes = dict(payload.get("notes") or {})
    notes.setdefault("incomplete_reasons", [])
    notes.setdefault("complete", payload.get("status") == "ok")

    EX._unit_repair(reqs, notes)
    EX._prune_unsupported_scopes(reqs, notes)
    EX._fix_contrary_scopes(reqs, notes)
    EX._attach_unit_conversions(reqs, notes)
    EX._demote_benefit_limits(reqs, notes)
    EX._demote_termination_conditions(reqs, notes)
    EX._demote_target_audience_requirements(reqs, notes)
    EX._demote_heading_fragments(reqs, notes)
    EX._demote_scheme_description_requirements(reqs, notes)
    EX._dedupe_native_state_requirements(reqs, notes)
    EX._recover_age_from_verbatim(reqs, notes)
    logic, _ = EX._split_compound_age_verbatim(reqs, logic, notes)
    logic = EX.prune_tree(logic, {k for k, rq in reqs.items() if rq.get("mandatory", True)}) or \
        {"op": "all", "items": []}
    logic, _ = EX._attach_exceptions(reqs, logic, notes)
    EX._map_relaxation_facts(reqs, notes)
    EX._reconcile_applicant_type_scopes(reqs, logic, notes)
    EX._place_branch_requirements(reqs, logic, notes)
    EX._normalize_exclusive_scope_alternatives(reqs, logic, notes)
    EX._clear_scoped_any_false_positive(notes, reqs, logic)
    EX._flag_unspecified_relaxation_branch(reqs, logic, notes)
    EX._flag_ambiguous_relaxations(reqs, notes)
    EX._flag_unresolved_target_audience(scheme, notes)
    for rid, rq in reqs.items():
        if rq.get("mandatory", True) and EX.G.preference_only(
                rq.get("condition_text") or rq.get("evidence") or ""):
            rq["mandatory"] = False
            notes.setdefault("guard_repairs", []).append({"id": rid, "made_optional": "preference wording"})
    logic = EX.prune_tree(logic, {k for k, rq in reqs.items() if rq.get("mandatory", True)}) or \
        {"op": "all", "items": []}
    if not notes.get("complete") and not notes.get("incomplete_reasons"):
        notes["incomplete_reasons"].append("completeness could not be established")
    status = "ok" if notes.get("complete") and not notes.get("incomplete_reasons") else "incomplete"
    out = {**payload, "requirements": reqs, "logic": logic, "notes": notes, "status": status,
           "reprocessed_with": "deterministic_postprocessing_v1"}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", type=int, nargs="+", required=True)
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    load_registry(src / "_new_attribute_definitions.json")
    with gzip.open(ROOT / "data" / "scheme_catalog.json.gz", "rt", encoding="utf-8") as f:
        cat = {s["id"]: s for s in json.load(f)["schemes"]}
    for sid in a.ids:
        payload = json.loads((src / f"{sid}.json").read_text(encoding="utf-8"))
        scheme = SimpleNamespace(**{k: cat[sid].get(k) for k in SCHEME_FIELDS})
        fixed = process(payload, scheme)
        (out / f"{sid}.json").write_text(json.dumps(fixed, indent=1, ensure_ascii=False), encoding="utf-8")
        print(sid, fixed["status"], len(fixed["requirements"]), fixed["notes"].get("incomplete_reasons"))


if __name__ == "__main__":
    main()
