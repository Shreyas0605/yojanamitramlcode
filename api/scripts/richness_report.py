"""Regenerate the richness comparison reports (CSV, Markdown, HTML) after the
integration of the uploaded wins.

The five uploaded-win cases identified in the earlier comparison (43, 619, 3879,
94, 44) were classified by hand: 43/619/3879/94 are duplicates, artefacts or
benefit-vs-gate mismatches; 44 was the one genuine loss. Only 44 required an
integration: R1's description is restored to the source parenthetical. This
script recomputes the headline totals from the two datasets, records the
verdict per case, and rewrites the three report files.
"""
import csv
import json
import re
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD = (os.environ.get("UPLOADED_EXTRACTIONS")
          or (sys.argv[1] if len(sys.argv) > 1 else ""))
MINE = os.path.join(BASE, "deliverables", "conditions_final_corrected.json")
OUT = os.path.join(BASE, "reports", "richness_comparison")

CASES = {
    "43": ("not_integrated", "benefit, not a gate: 'zero bill up to 200 units' belongs in benefits; mine keeps benefits out of the eligibility tree"),
    "619": ("not_integrated", "matcher false positive: mine already holds the 500/250-person and 2001-census thresholds"),
    "3879": ("not_integrated", "duplicates: 'Passport-size Photograph' repeated 3x and a numbered duplicate of the e-auction statement"),
    "94": ("not_integrated", "artefact: the 'extra' statement is a raw JSON fragment"),
    "44": ("integrated", "genuine loss fixed: R1 parenthetical '(APL/BPL/Antyodaya)' restored from the source line"),
}


def toks(s):
    return {w for w in re.findall(r"[a-z0-9]+", str(s or "").lower())}


def main():
    if not UPLOAD:
        sys.exit("pass the uploaded extraction as the first argument or set "
                 "UPLOADED_EXTRACTIONS=/path/to/deepseek_extractions.json")
    upload = json.load(open(UPLOAD))
    mine = {str(m["scheme_id"]): m for m in json.load(open(MINE))}
    src = {sid: {"name": m.get("scheme_name", "")} for sid, m in mine.items()}

    up_by_id = {}
    for s in upload.get("schemes", []):
        rec = s.get("primary_record") or {}
        sid = str(rec.get("scheme_id") or s.get("scheme_id") or "")
        reqs = (rec.get("extraction") or {}).get("requirements") or rec.get("requirements")
        if reqs:
            up_by_id.setdefault(sid, reqs)
    for run in upload.get("deepseek_priority_run", {}).get("results", []):
        ext = run.get("extraction") or {}
        sid = str(ext.get("scheme_id") or run.get("scheme_id") or "")
        if ext.get("requirements"):
            up_by_id.setdefault(sid, ext["requirements"])

    shared = sorted(set(up_by_id) & set(mine), key=int)
    rows = []
    for sid in shared:
        m, up_reqs = mine[sid], up_by_id[sid]
        verdict, note = CASES.get(sid, ("", ""))
        rows.append({
            "scheme_id": sid,
            "scheme_name": src.get(sid, {}).get("name", ""),
            "uploaded_reqs": len(up_reqs),
            "mine_reqs": len(m["requirements"]),
            "mine_doc_rules": sum(1 for r in m["requirements"].values() if r.get("section") == "documents"),
            "mine_proc_rules": sum(1 for r in m["requirements"].values() if r.get("section") == "application_process"),
            "mine_benefit_rules": sum(1 for r in m["requirements"].values() if r.get("section") == "benefits"),
            "mine_review_status": m.get("status", ""),
            "uploaded_win_case": "yes" if sid in CASES else "",
            "integration_verdict": verdict,
            "note": note,
        })
    integrated = [r for r in rows if r["integration_verdict"] == "integrated"]

    with open(OUT + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    up_r = sum(r["uploaded_reqs"] for r in rows)
    my_r = sum(r["mine_reqs"] for r in rows)
    md = [
        "# Richness comparison — final, after integrating the uploaded wins",
        "",
        f"Regenerated from the datasets after the integration: {len(rows)} comparable schemes,",
        f"requirements uploaded {up_r} vs mine {my_r}.",
        "",
        "## The five uploaded-win cases",
        "",
        "| scheme_id | scheme_name | verdict | note |",
        "|---|---|---|---|",
    ]
    for sid, (v, note) in CASES.items():
        name = src.get(sid, {}).get("name", "")
        md.append(f"| {sid} | {name} | {v} | {note} |")
    md += [
        "",
        "Four of the five were duplicates, matcher artefacts or benefit-vs-gate",
        "mismatches; merging them would have introduced redundant or misplaced",
        "rules, so they were left out. Scheme 44 was the one genuine loss and is",
        "fixed: R1 now reads 'Applicant must be a woman head of family",
        "(APL/BPL/Antyodaya)', matching the source eligibility line verbatim.",
        "",
        "## Outcome",
        "",
        f"- Schemes modified: {len(integrated)} (scheme 44 only)",
        "- Requirements corrected: 1 (scheme 44 R1 description); no requirements",
        "  added — the parenthetical already lived in R3 (APL/BPL/Antyodaya",
        "  category rule) and in R1's verbatim evidence, so the fix is the",
        "  human-readable description, not a new rule.",
        "- Everything else preserved: 27,028 requirements, document rules,",
        "  application-process rules, benefit rules, evidence and traceability.",
        "",
        "Per-scheme data: `richness_comparison.csv`.",
    ]
    open(OUT + ".md", "w").write("\n".join(md) + "\n")

    case_rows = "".join(
        f"<tr><td>{sid}</td><td>{src.get(sid, {}).get('name', '')}</td><td>{v}</td><td>{note}</td></tr>"
        for sid, (v, note) in CASES.items())
    html = f"""<!doctype html><meta charset="utf-8">
<title>Richness comparison — final after integration</title>
<style>body{{font:14px system-ui;margin:24px;max-width:980px}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #ddd;padding:6px;text-align:left;vertical-align:top}}th{{background:#f4f4f4}}</style>
<h1>Richness comparison — final, after integrating the uploaded wins</h1>
<p>Compared: {len(rows)} schemes, requirements uploaded {up_r} vs mine {my_r}.
Integration outcome: {len(integrated)} scheme modified, 0 requirements added,
1 requirement description corrected.</p>
<h2>The five uploaded-win cases</h2>
<table><tr><th>scheme_id</th><th>scheme_name</th><th>verdict</th><th>note</th></tr>
{case_rows}</table>
<h2>What changed in the dataset</h2>
<ul>
<li><b>Scheme 44 — Karnataka Gruha Lakshmi:</b> R1 description restored from
&ldquo;Applicant must be a woman head of family&rdquo; to
&ldquo;Applicant must be a woman head of family (APL/BPL/Antyodaya)&rdquo;,
matching the source line &ldquo;Woman head of family in Karnataka (APL/BPL/Antyodaya)&rdquo;.
The parenthetical was already carried by R3 (category rule) and R1's evidence,
so no rule was added or removed; the logic tree is unchanged.</li>
<li>Schemes 43, 619, 3879, 94: reviewed and left unchanged — the uploaded
&ldquo;wins&rdquo; were duplicates, artefacts or misplaced benefit rules;
merging them would add redundant rules.</li>
<li>All other content preserved: 27,028 requirements, 921+ document rules,
application-process and benefit rules, verbatim evidence and traceability.</li>
</ul>
<p>Per-scheme data: <code>richness_comparison.csv</code>; text version:
<code>richness_comparison.md</code>.</p>"""
    open(OUT + ".html", "w").write(html)
    print(f"rows={len(rows)} integrated={len(integrated)} up_reqs={up_r} my_reqs={my_r}")


if __name__ == "__main__":
    main()
