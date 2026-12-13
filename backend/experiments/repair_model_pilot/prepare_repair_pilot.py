#!/usr/bin/env python3
"""Build an isolated, auditable pilot corpus for scheme-repair model research.

Reads existing extraction/audit artifacts and writes only under this experiment folder.
It does not modify the extraction pipeline or source data.
"""
from __future__ import annotations

import gzip
import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
VERIFIED_STATUS = "implemented_and_tested"
HOLDOUT_SCHEME_IDS = {83, 101, 193, 200, 219, 239, 273, 274}
CORE_FIELDS = ("attribute", "operator", "value", "negate", "kind", "mandatory", "applies_when")
SOURCE_FIELDS = ("description", "benefits", "eligibility", "exclusions", "application_process", "documents_required")
MANUAL_REPAIRS = {
    17: "Kept the two-year card exclusion and its explicit changed-land-ownership/cultivation exception; removed a false numeric-limit warning.",
    479: "Mapped Business Entity/Industries catalogue tags to source-listed entrepreneurs, private firms, and fisheries entities; tags are metadata, not extra gates.",
    485: "Classified 13 unaccounted units as headings, SHG data collection, benefit disbursal, linked-programme background, or implementation support rather than applicant eligibility.",
    861: "Kept the broad audience tag from ‘Anyone can apply’ as metadata, not a restrictive condition.",
    888: "Preserved the ordinary 15–35 branch and explicit special-group 15–45 branch; removed a false missing-limit warning.",
    1030: "Scoped Tarun Plus repayment to its selector and removed duplicate company/legal-form fragments from the mandatory gate.",
    1354: "Mapped ‘All landholding farmers’ families’ to the source-defined family landholding rule.",
    1388: "Preserved the explicit MTS/Class IV/Group D age exception and negative-condition polarity.",
    1897: "Preserved the Group A subsequent-failure exception as an OR alternative to the no-subsequent-failure rule.",
    2604: "Separated Part-A Fellowship and Part-B Scholarship into OR paths with an explicit track selector; scoped requirements and removed narrative/documentation/priority units from the eligibility gate.",
    3796: "Kept the source’s artisan/craftsperson and 18-trade scope; treated ‘Artists’ as a catalogue tag, not an eligibility expansion.",
    3899: "Moved the second-child clause out of the automatic eligibility AND gate into annual slot availability and scoped J-1 visa to US universities.",
    4328: "Separated individual and business-entity paths; confined the male SC/ST test to the individual path and 51% ownership/control to the entity path.",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def norm(value: object) -> str:
    return re.sub(r"\s+", " ", html.unescape(str(value)).replace("�", " ").lower()).strip()


def walk_rule_objects(value, rule_id: str):
    found = []
    if isinstance(value, dict):
        if value.get("id") == rule_id or value.get("rule_id") == rule_id:
            found.append(value)
        for child in value.values():
            found.extend(walk_rule_objects(child, rule_id))
    elif isinstance(value, list):
        for child in value:
            found.extend(walk_rule_objects(child, rule_id))
    return found


def compact_initial_model(model: dict) -> dict:
    fields = (
        "scheme_id", "scheme_name", "logic", "requirements", "documents",
        "post_enrolment_or_procedural", "advisory_not_in_tree", "benefit_pathways",
        "attribute_dependencies", "conflicts", "ambiguities", "summary",
    )
    return {key: model.get(key) for key in fields if key in model}


def source_fields(scheme: dict) -> dict:
    return {key: scheme.get(key) for key in SOURCE_FIELDS if scheme.get(key) not in (None, "")}


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    scope = read_json(ROOT / "data/scope250/rules_250.json")["schemes"]
    initial_models = read_json(ROOT / "data/scope250/backups/pre_repair_20261203/rules_250.json")["schemes"]
    initial_by_id = {str(row["scheme_id"]): row for row in initial_models}
    with gzip.open(ROOT / "data/scheme_catalog.json.gz", "rt", encoding="utf-8") as handle:
        catalog_rows = json.load(handle)["schemes"]
    catalog_by_id = {str(row["id"]): row for row in catalog_rows}

    candidates, excluded = [], []
    for current in scope:
        sid = str(current["scheme_id"])
        initial = initial_by_id[sid]
        for index, repair in enumerate(current.get("repairs") or []):
            evidence = repair.get("evidence") or (repair.get("after") or repair.get("before") or {}).get("evidence")
            example = {
                "example_id": f"scope250:{sid}:{repair.get('rule_id')}:{index + 1}",
                "scheme_id": int(sid),
                "scheme_name": current.get("scheme_name"),
                "source_catalogue": source_fields(catalog_by_id[sid]),
                "source_snapshot": initial.get("source_text"),
                "initial_extraction": compact_initial_model(initial),
                "audit_finding": {"rule_id": repair.get("rule_id"), "reason": repair.get("reason"), "evidence": evidence},
                "target_patch": {"action": repair.get("action"), "rule_id": repair.get("rule_id"), "before": repair.get("before"), "after": repair.get("after"), "rationale": repair.get("reason")},
                "repair_status": repair.get("status"),
                "audit_tests": repair.get("audit_tests") or [],
            }
            reasons = []
            if repair.get("status") != VERIFIED_STATUS:
                reasons.append("repair is not marked implemented_and_tested")

            blobs = []
            snap = initial.get("source_text") or {}
            blobs.extend(str(v) for v in snap.values()) if isinstance(snap, dict) else blobs.append(str(snap))
            blobs.extend(str(v) for v in source_fields(catalog_by_id[sid]).values())
            if not evidence or not any(norm(evidence) in norm(blob) for blob in blobs):
                reasons.append("evidence quote does not match the saved source after whitespace/entity normalization")

            before = repair.get("before")
            if before is not None:
                matches = walk_rule_objects(initial, str(repair.get("rule_id")))
                if not any(all(candidate.get(k) == before.get(k) for k in CORE_FIELDS) for candidate in matches):
                    reasons.append("recorded before-state does not match the pre-repair snapshot")

            after = repair.get("after")
            if after is not None:
                matches = walk_rule_objects(current, str(repair.get("rule_id")))
                if not any(all(candidate.get(k) == after.get(k) for k in CORE_FIELDS) for candidate in matches):
                    reasons.append("recorded after-state does not match the final rule model")
            if not repair.get("audit_tests"):
                reasons.append("no audit test reference")

            if reasons:
                example["exclusion_reasons"] = reasons
                excluded.append(example)
            else:
                candidates.append(example)

    # Whole schemes, never individual rows, are reserved for the unseen-scheme holdout.
    eligible_ids = {row["scheme_id"] for row in candidates}
    if not HOLDOUT_SCHEME_IDS <= eligible_ids:
        raise SystemExit(f"Holdout IDs are not eligible: {sorted(HOLDOUT_SCHEME_IDS - eligible_ids)}")
    for row in candidates:
        row["split"] = "holdout" if row["scheme_id"] in HOLDOUT_SCHEME_IDS else "train_candidate"

    manual_dir = ROOT / "data/most_important_schemes_run_20261204"
    manual_holdout = []
    for sid, repair_note in MANUAL_REPAIRS.items():
        before_path = manual_dir / "attempts/pre_manual_repair" / f"{sid}.json"
        after_path = manual_dir / f"{sid}.json"
        if not before_path.is_file() or not after_path.is_file():
            raise SystemExit(f"Missing manual before/after pair for scheme {sid}")
        manual_holdout.append({
            "example_id": f"manual:{sid}",
            "scheme_id": sid,
            "scheme_name": catalog_by_id[str(sid)].get("name"),
            "source_catalogue": source_fields(catalog_by_id[str(sid)]),
            "before_extraction": read_json(before_path),
            "auditor_finding": repair_note,
            "corrected_extraction": read_json(after_path),
            "label_status": "source-backed manual repair; held out from training",
            "split": "manual_holdout",
        })

    if len(candidates) != 90 or len(excluded) != 11 or len(manual_holdout) != 13:
        raise SystemExit(f"Unexpected integrity-filtered counts: candidate={len(candidates)}, excluded={len(excluded)}, manual={len(manual_holdout)}")
    train = [r for r in candidates if r["split"] == "train_candidate"]
    holdout = [r for r in candidates if r["split"] == "holdout"]
    if {r["scheme_id"] for r in train} & {r["scheme_id"] for r in holdout}:
        raise SystemExit("Scheme leakage across train and holdout")

    OUT.mkdir(parents=True, exist_ok=True)
    write_jsonl(OUT / "repair_actions.jsonl", candidates)
    write_jsonl(OUT / "manual_repair_holdout.jsonl", manual_holdout)
    write_jsonl(OUT / "excluded_repair_records.jsonl", excluded)
    action_counts = Counter(r["target_patch"]["action"] for r in candidates)
    train_actions = Counter(r["target_patch"]["action"] for r in train)
    holdout_actions = Counter(r["target_patch"]["action"] for r in holdout)
    split = {
        "seed": 20261205,
        "policy": "fixed scheme-level holdout; no scheme appears in both train and holdout",
        "train_candidate_scheme_ids": sorted({r["scheme_id"] for r in train}),
        "train_candidate_rows": len(train),
        "holdout_scheme_ids": sorted(HOLDOUT_SCHEME_IDS),
        "holdout_rows": len(holdout),
        "manual_holdout_scheme_ids": sorted(MANUAL_REPAIRS),
        "manual_holdout_rows": len(manual_holdout),
        "excluded_rows": len(excluded),
    }
    (OUT / "split_manifest.json").write_text(json.dumps(split, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    reason_counts = Counter(reason for row in excluded for reason in row["exclusion_reasons"])
    lines = [
        "# Repair-model pilot data readiness", "",
        "## Scope", "",
        "Reviewed the relevant extraction, audit, and correction artifacts dated Dec 2–5, 2026. This is an isolated data-preparation experiment: no production extraction code or provider settings were changed, and no model training was started.", "",
        "## Curated counts", "",
        "- Structured scope-250 repairs marked implemented and tested: 97.",
        f"- Included after exact source-evidence, pre-repair-state, final-state, and test-reference checks: **{len(candidates)}** across **{len(eligible_ids)} schemes**.",
        f"- Unseen-scheme holdout: **{len(holdout)} actions across {len(HOLDOUT_SCHEME_IDS)} schemes**. Training candidates: **{len(train)} actions across {len(split['train_candidate_scheme_ids'])} schemes**.",
        f"- Source-backed manual before/after pairs held out separately: **{len(manual_holdout)}**.",
        f"- Excluded structured records: **{len(excluded)}** (4 not fully verified; 7 verified-status rows fail source-evidence or before-state checks).",
        "- No verified `drop_advisory` patch survives the integrity checks; that class is absent from this pilot corpus.", "",
        "## Patch action coverage", "",
        "| Action | Training candidates | Unseen-scheme holdout | Total |", "|---|---:|---:|---:|",
    ]
    for action in sorted(action_counts):
        lines.append(f"| `{action}` | {train_actions[action]} | {holdout_actions[action]} | {action_counts[action]} |")
    lines += ["", "## Exclusion reasons", "", "| Reason | Records |", "|---|---:|"]
    for reason, count in sorted(reason_counts.items()):
        lines.append(f"| {reason} | {count} |")
    lines += [
        "", "## Other reviewed artifacts and limits", "",
        "- `data/most_important_schemes_run_20261204/MANUAL_REPAIR_AUDIT.md` documents 13 source-backed repairs; original and corrected payloads are preserved. They are held out because they are whole-scheme repairs, unlike the structured patch actions.",
        "- `data/scope250/EXCEPTION_RESOLUTION_250.json` has 70 `review_required` items. They are unresolved findings, not correction labels, and are excluded.",
        "- The 419-scheme archive is extraction output, not a gold repair set. Incomplete and unreviewed outputs are not training targets.",
        "- The Dec 2 v0.5 audit says its 200-scheme sample was not fully manually annotated; it is not treated as repair-model gold data.",
        "- Saved provenance includes stage/provider/model/error metadata, not full prompts and responses. The pilot uses audited findings and source-linked patches as the closest available repair-stage inputs.",
        "- Existing YMSLM was trained for condition extraction, not patch generation; its report shows weak document OOD performance. It is not assumed to be a suitable repair model.",
        "", "## Readiness decision", "",
        "The corpus supports a small supervised repair pilot and held-out evaluation, not a claim of autonomous production reliability. Before integration, a candidate must pass the unseen-scheme and manual holdouts, exact patch checks, and the existing extraction validators. If it abstains or fails those gates, the API repair fallback remains necessary. No extractor integration is part of this experiment.", "",
    ]
    (OUT / "DATA_READINESS_REPORT.md").write_text("\n".join(lines), encoding="utf-8")

    # Read-after-write integrity checks; this is a dataset validation, not a production test run.
    assert len(read_jsonl(OUT / "repair_actions.jsonl")) == 90
    assert len(read_jsonl(OUT / "manual_repair_holdout.jsonl")) == 13
    assert len(read_jsonl(OUT / "excluded_repair_records.jsonl")) == 11
    assert set(split["train_candidate_scheme_ids"]).isdisjoint(split["holdout_scheme_ids"])
    print(json.dumps({
        "output": str(OUT), "train_candidates": len(train), "unseen_scheme_holdout": len(holdout),
        "manual_holdout": len(manual_holdout), "excluded": len(excluded),
        "actions": dict(action_counts), "exclusion_reasons": dict(reason_counts), "validated": True,
    }, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
