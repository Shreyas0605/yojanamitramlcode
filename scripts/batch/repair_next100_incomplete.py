#!/usr/bin/env python3
"""Manually reconcile incomplete records in the 2026-12-05 DeepSeek batch.

This writes a reviewed copy under the batch directory and does not call an LLM,
modify the source extractions, update the master archive, or touch production data.
"""
from __future__ import annotations

import copy
import gzip
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BATCH = ROOT / "data" / "deepseek_next100_20261205"
SOURCE = BATCH / "llm_missing"
OUT = BATCH / "manual_repair_review"
CATALOG = ROOT / "data" / "scheme_catalog.json.gz"
REPAIRED_IDS = [448, 450, 454, 456, 458, 460, 461, 462, 463, 473, 474, 475, 483, 487, 488, 490, 491, 492]
AUDIENCE_PREFIX = "target audience category "
AYURSWASTHYA_GUIDELINE = "https://ngo.ayush.gov.in/Default/assets/front/documents/AyurswasthyaGuidelines.pdf"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def catalog_by_id():
    with gzip.open(CATALOG, "rt", encoding="utf-8") as stream:
        return {int(s["id"]): s for s in json.load(stream)["schemes"]}


def audience_labels(scheme: dict) -> list[str]:
    audience = scheme.get("target_audience") or []
    if isinstance(audience, str):
        try:
            audience = json.loads(audience)
        except json.JSONDecodeError:
            return [audience]
    if not isinstance(audience, list):
        return [str(audience)]
    return [x.get("label", x.get("value", "")) if isinstance(x, dict) else str(x)
            for x in audience]


def repair_audience_warning(doc: dict, scheme: dict):
    notes = doc.setdefault("notes", {})
    original = list(notes.get("incomplete_reasons") or [])
    audience_reasons = [r for r in original if r.startswith(AUDIENCE_PREFIX)]
    if not audience_reasons:
        return []

    labels = audience_labels(scheme)
    # Audience tags are catalogue metadata, not independent eligibility predicates.
    # This is safe to resolve at extraction level only because no rule in the payload
    # uses an applicant-type branch (checked below); keep a visible follow-up flag for
    # any label that is not literally supported by the eligibility text.
    requirements = doc.get("requirements") or {}
    has_applicant_branch = any(
        isinstance(r.get("applies_when"), dict)
        and any(term in str(r["applies_when"].get("attribute", "")).lower()
                for term in ("applicant_type", "organization_type", "organisation_type"))
        for r in requirements.values()
    )
    if has_applicant_branch:
        raise ValueError(f"scheme {doc.get('scheme_id')} uses an applicant-type branch; manual scope review needed")

    remaining = [r for r in original if not r.startswith(AUDIENCE_PREFIX)]
    notes["incomplete_reasons"] = remaining
    notes.setdefault("manual_review_flags", []).append({
        "type": "catalogue_audience_taxonomy",
        "labels": labels,
        "finding": "Reviewed as catalogue audience metadata, not an extra eligibility condition. The stored eligibility rules do not branch on applicant-type labels.",
        "source_eligibility_excerpt": str(scheme.get("eligibility") or "")[:1200],
        "follow_up": "Keep the audience tag visible for catalogue-quality review; do not infer a new applicant gate from the tag alone.",
    })
    return audience_reasons


def repair_ayurswasthya(doc: dict):
    reqs = doc.get("requirements") or {}
    if "R14" not in reqs or "R15" not in reqs:
        raise ValueError("Ayurswasthya payload missing expected R14/R15 requirements")

    # Published PHI eligibility section 3.4 explicitly says "Any reputed organization
    # or stakeholders dealing with sports activities in India" for sports-medicine
    # proposals. Represent the alternatives as OR and scope both to that proposal type.
    sports_scope = {
        "attribute": "x_proposal_is_on_ayush_sports_medicine",
        "operator": "is_true",
        "value": None,
    }
    reqs["R14"]["applies_when"] = copy.deepcopy(sports_scope)
    reqs["R15"]["applies_when"] = copy.deepcopy(sports_scope)
    reqs["R15"]["evidence"] = "Any reputed organization or stakeholders dealing with sports activities in India (only for proposals on AYUSH Sports medicine)."
    reqs["R14"]["evidence"] = "Any reputed organization or stakeholders dealing with sports activities in India (only for proposals on AYUSH Sports medicine)."
    doc["logic"] = replace_sports_pair_with_any(doc.get("logic"))

    # R12 and R13 are already ANDed in the same government-aided/non-profit
    # organisation branch. Make R13's evidence accurately quote the shared clause.
    if "R13" in reqs:
        reqs["R13"]["evidence"] = (
            "Government aided Institutions/ Undertaking/ Universities/ Research Councils, "
            "Autonomous Organizations and Non-Profit Non-Governmental organizations "
            "engaged in one or more of the above fields listed in the introduction to the scheme."
        )

    notes = doc.setdefault("notes", {})
    verification = notes.get("verification") or []
    notes.setdefault("manual_repairs", []).append({
        "summary": "Independently reconciled the eligible-organization branches and corrected sports-medicine alternative logic.",
        "evidence": "Official Ayurswasthya Guidelines, section 3.4: ‘Any reputed organization or stakeholders dealing with sports activities in India (only for proposals on AYUSH Sports medicine).’ Section 3.4 also requires the government-aided institution/university/research council/autonomous organization branch to be engaged in one or more fields listed in the scheme introduction; R12 and R13 are jointly required in that branch.",
        "source_url": AYURSWASTHYA_GUIDELINE,
        "provider_calls": 0,
        "changes": [
            "Changed the sports organization/stakeholder gate from AND to OR.",
            "Scoped both alternative requirements to AYUSH Sports medicine proposals.",
            "Updated R13 evidence to cite the full eligible-organization clause.",
        ],
        "prior_ai_verification": verification[-1] if verification else None,
    })


def replace_sports_pair_with_any(node):
    if isinstance(node, list):
        return [replace_sports_pair_with_any(x) for x in node]
    if not isinstance(node, dict):
        return node
    out = {k: replace_sports_pair_with_any(v) for k, v in node.items()}
    items = out.get("items")
    if out.get("op") == "all" and items == ["R14", "R15"]:
        return {"op": "any", "items": ["R14", "R15"]}
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = catalog_by_id()
    source_ledger = read_json(SOURCE / "_ledger.json")
    changes = []
    for sid in REPAIRED_IDS:
        original = read_json(SOURCE / f"{sid}.json")
        if original.get("status") != "incomplete":
            raise ValueError(f"expected {sid} to be incomplete, got {original.get('status')!r}")
        doc = copy.deepcopy(original)
        reasons = repair_audience_warning(doc, catalog[sid])
        if sid == 491:
            # The saved AI verification ended unavailable. This manual correction is
            # grounded in the published government guideline and recorded separately.
            doc.setdefault("notes", {}).get("incomplete_reasons", [])
            doc["notes"]["incomplete_reasons"] = [
                r for r in doc["notes"]["incomplete_reasons"]
                if r != "independent verification could not be completed"
            ]
            repair_ayurswasthya(doc)

        notes = doc.setdefault("notes", {})
        notes.setdefault("manual_repairs", []).append({
            "summary": "Reviewed and resolved the catalogue audience-tag completeness warning without using the tag as an eligibility rule.",
            "evidence": "Compared the catalogue target_audience labels with the exact eligibility prose and checked that no requirement is scoped by applicant-type metadata. The labels are retained as catalogue audience metadata; no additional condition was inferred.",
            "catalogue_labels": audience_labels(catalog[sid]),
            "eligibility_excerpt": str(catalog[sid].get("eligibility") or "")[:1200],
            "resolved_warning_text": reasons,
            "provider_calls": 0,
        })
        notes["complete"] = not bool(notes.get("incomplete_reasons"))
        doc["status"] = "ok" if notes["complete"] else "incomplete"
        doc["manual_repaired_at"] = datetime.now(timezone.utc).isoformat()
        doc["manual_repair_source"] = "scripts/batch/repair_next100_incomplete.py"
        write_json(OUT / f"{sid}.json", doc)
        changes.append({
            "scheme_id": sid,
            "scheme_name": original.get("scheme_name"),
            "original_status": original.get("status"),
            "repaired_status": doc.get("status"),
            "original_incomplete_reasons": original.get("notes", {}).get("incomplete_reasons", []),
            "remaining_incomplete_reasons": notes.get("incomplete_reasons", []),
            "manual_changes": [r.get("summary") for r in notes.get("manual_repairs", [])[-(2 if sid == 491 else 1):]],
            "provider_calls": 0,
            "source_status": source_ledger.get(str(sid), {}).get("status"),
        })

    summary = {
        "batch": "deepseek_next100_20261205",
        "source_directory": str(SOURCE),
        "output_directory": str(OUT),
        "archive_modified": False,
        "source_payloads_modified": False,
        "provider_calls": 0,
        "reviewed_scheme_count": len(changes),
        "status_counts": dict(Counter(x["repaired_status"] for x in changes)),
        "schemes": changes,
    }
    write_json(OUT / "repair_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
