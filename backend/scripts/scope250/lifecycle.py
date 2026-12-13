"""Scheme lifecycle audit, kept separate from eligibility.

Records active/closed/expired status, effective end dates, application availability, source authority
and conflicts between sources. Catalogue fields are the baseline; documented official-source checks
(e.g. Stand Up India, closed 31.03.2025) override only where recorded with authority.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "scope250"


def main():
    rules = json.loads((OUT / "rules_250.json").read_text(encoding="utf-8"))["schemes"]
    rows, flags = [], []
    counts = Counter()
    for s in sorted(rules, key=lambda x: x["catalogue_order"]):
        lc = s.get("lifecycle") or {}
        status = lc.get("status") or ("active" if lc.get("is_active") else "inactive")
        if status == "active" and lc.get("expires_at"):
            try:
                if date.fromisoformat(str(lc["expires_at"])[:10]) < date.today():
                    status = "expired"
            except Exception:
                pass
        counts[status] += 1
        row = {"scheme_id": s["scheme_id"], "catalogue_order": s["catalogue_order"],
               "scheme_name": s["scheme_name"], "status": status,
               "is_active": lc.get("is_active"), "expires_at": lc.get("expires_at"),
               "effective_end": lc.get("effective_end"), "application_link": lc.get("application_link"),
               "source_authority": lc.get("source_authority") or "catalogue",
               "notes": lc.get("notes") or []}
        rows.append(row)
        if status in ("inactive", "expired", "closed"):
            flags.append({**row, "check": "scheme_not_active",
                          "recommended_action": "Do not surface as an open application; verify effective dates."})
        if lc.get("is_active") and status == "closed":
            flags.append({**row, "check": "lifecycle_conflict",
                          "recommended_action": "Catalogue says active while an authoritative source says closed; "
                                                "reconcile before recommendation."})
        if not lc.get("application_link"):
            flags.append({**row, "check": "application_link_missing",
                          "recommended_action": "Record the official application route or mark offline."})
    (OUT / "lifecycle_audit_250.json").write_text(
        json.dumps({"schema_version": "scope250-lifecycle-v1", "counts": dict(counts),
                    "flags": flags, "schemes": rows}, indent=1, ensure_ascii=False), encoding="utf-8")

    L = ["# Scheme Lifecycle Audit — First 250 Schemes\n",
         "Eligibility is independent of lifecycle. This audit records active/closed/expired status, effective end "
         "dates, application availability and source authority. The catalogue is the baseline authority; documented "
         "official checks override only where the source and date are recorded.\n",
         "## Status counts\n", "| Status | Schemes |\n|---|---:|"]
    for k, n in counts.most_common():
        L.append(f"| {k} | {n} |")
    L.append(f"\n## Flags ({len(flags)})\n")
    L.append("| # | id | Scheme | Flag | Status | Effective end | Authority | Action |")
    L.append("|---:|---:|---|---|---|---|---|---|")
    for f in flags:
        L.append(f"| {f['catalogue_order']} | {f['scheme_id']} | {f['scheme_name']} | `{f['check']}` | "
                 f"{f['status']} | {f.get('effective_end') or f.get('expires_at') or '—'} | "
                 f"{f.get('source_authority')} | {f['recommended_action']} |")
    L.append("\n## Notes\n")
    L.append("- 'closed' status is set only where an authoritative source with a date is recorded "
             "(Stand Up India: 31.03.2025).")
    L.append("- 'active' reflects the catalogue's `is_active` unless overridden; official verification for every "
             "scheme is not asserted by this audit.")
    L.append("- Application availability and effective dates are preserved per scheme in `rules_250.json` under "
             "`lifecycle`.")
    (OUT / "LIFECYCLE_AUDIT_250.md").write_text("\n".join(L), encoding="utf-8")
    print(f"lifecycle audit: {dict(counts)}; flags {len(flags)}")
    return dict(counts), flags


if __name__ == "__main__":
    main()
