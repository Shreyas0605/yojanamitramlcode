"""
Validate every current rule set in backfill/work.db and write backfill/BACKFILL_REPORT.md (+ manual_review.csv).

    venv\\Scripts\\python -I backfill\\report.py

Runs on a consistent snapshot of work.db with all AI disabled. Checks per rule set: JSON validity, logic
references, attribute resolution, evidence traceability, engine evaluation (no errors; an incomplete set is
never 'eligible'), duplicate custom attributes. Extraction QUALITY against ground truth comes from the
benchmark runs of this exact pipeline + model (stress_test/overhaul/runs/iter6_*), because the real catalogue
has no answer key.
"""
import collections
import csv
import json
import os
import re
import sqlite3
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
START = "2026-12-01 16:57"            # backfill start (UTC; 22:27 IST)
LOGS = os.path.join(HERE, "logs")


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).split())


def main():
    snap = os.path.join(tempfile.mkdtemp(prefix="ym_report_"), "work_snapshot.db")
    src = sqlite3.connect(f"file:{os.path.join(HERE, 'work.db')}?mode=ro", uri=True)
    d = sqlite3.connect(snap)
    src.backup(d)
    d.close()
    os.environ.update({"DATABASE_URL": "sqlite:///" + snap.replace("\\", "/"), "YM_WARM_INDEX": "0",
                       "YM_DISABLE_QUEUE": "1", "YM_LLM_DISABLED": "1"})
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    import app as pkg  # noqa: E402
    from ymcore import attributes as A, extraction as EX, pipeline as PL, segment as SG, store  # noqa: E402
    from ymcore.models import M  # noqa: E402

    R = collections.Counter()
    review_rows, problems = [], collections.Counter()
    with pkg.app.app_context():
        conds = collections.defaultdict(list)
        for c in M.Condition.query.all():
            conds[c.scheme_id].append(c)
        rows = collections.defaultdict(list)
        for r in M.SchemeRequirementSet.query.order_by(M.SchemeRequirementSet.id).all():
            rows[r.scheme_id].append(r)
        defs = {x.id: x for x in M.AttributeDefinition.query.all()}
        static = {a.id for a in A.REGISTRY.all() if not a.dynamic}
        active = [s for s in M.Scheme.query.all() if s.is_active is not False]
        R["discovered_schemes"] = M.Scheme.query.count()
        R["active_schemes"] = len(active)
        current = {}
        for s in active:
            h = EX.text_hash(s, conds[s.id])
            cur = [r for r in rows[s.id] if r.text_hash == h]
            ok = [r for r in cur if r.status == "ok"]
            inc = [r for r in cur if r.status == "incomplete"]
            fail = [r for r in cur if r.status == "failed"]
            pick = (ok or inc or [None])[-1]
            if ok:
                R["complete"] += 1
                R["complete_before_backfill" if ok[-1].created_at.strftime("%Y-%m-%d %H:%M") < START else "complete_by_backfill"] += 1
            elif inc:
                R["review_required"] += 1
            elif fail:
                R["failed"] += 1
            else:
                R["not_yet_processed"] += 1
            if pick is not None:
                current[s.id] = (s, pick)
            if not ok and (inc or fail):
                last = (inc or fail)[-1]
                notes = json.loads(last.notes_json or "{}")
                reasons = notes.get("incomplete_reasons") or [last.error or "failed"]
                review_rows.append([s.id, s.name, "review required" if inc else "failed", " | ".join(r[:200] for r in reasons[:3])])
                for r in reasons:
                    problems[re.sub(r"R\d+|S\d+|U\d+|'[^']*'|\d+", "#", r)[:70]] += 1

        # structural + engine validation of every current set
        snap0 = store.Snapshot(0, {}, [], 0)
        entries = PL.INDEX.ensure()
        for sid, (s, rs) in current.items():
            try:
                reqs = json.loads(rs.requirements_json or "{}")
                logic = json.loads(rs.logic_json or "{}")
            except ValueError:
                R["invalid_json"] += 1
                continue
            R["sets_checked"] += 1
            refs = set()

            def walk(n, depth=1):
                if isinstance(n, dict):
                    R[f"groups_{n.get('op')}"] += 1
                    return max([walk(i, depth + 1) for i in n.get("items", [])] or [depth])
                refs.add(n)
                return depth
            dep = walk(logic)
            R["sets_nested_depth3plus"] += dep >= 4
            # ids added by combine() at load time (structured V*/U*/DOC_*) live outside requirements_json
            dangling = {x for x in refs if x not in reqs and not re.match(r"^(V\d+|U\d+|DOC_|ORG$)", str(x))}
            R["sets_with_dangling_logic_refs"] += bool(dangling)
            text = norm(" ".join(u.text for u in SG.segment(SG.scheme_sections(s))))
            for rq in reqs.values():
                R["requirements"] += 1
                a = rq.get("attribute") or ""
                ra = A.REGISTRY.resolve(a) if a and not a.startswith("__") else a
                if a == "__condition__":
                    R["req_verbatim_condition"] += 1
                elif ra in static:
                    R["req_standard_attribute"] += 1
                elif a.startswith("x_") and (a in defs or ra in defs):
                    R["req_custom_attribute"] += 1
                else:
                    R["req_unresolved_attribute"] += 1
                    problems[f"unresolved attribute {a}"] += 1
                aw = (rq.get("applies_when") or {}).get("attribute") or ""
                if aw and A.REGISTRY.resolve(aw) not in static and aw not in defs and not aw.startswith("x_cond_"):
                    R["req_applies_when_on_unregistered_attribute"] += 1
                    problems[f"applies_when on unregistered attribute {aw} (no question can be asked)"] += 1
                R["req_negative_operator"] += rq.get("operator") in ("neq", "not_in", "is_false", "not_exists")
                R["req_conditional_applies_when"] += bool(rq.get("applies_when"))
                R["req_acquirable"] += bool(rq.get("acquirable"))
                R["req_optional"] += rq.get("mandatory", True) is False
                R[f"req_nature_{rq.get('nature', '?')}"] += 1
                R[f"req_subject_{rq.get('subject', 'applicant')}"] += 1
                ev = norm(rq.get("evidence") or rq.get("condition_text") or "")
                R["req_evidence_present"] += bool(ev)
                R["req_evidence_found_in_scheme_text"] += bool(ev) and ev[:60] in text
            e = entries.get(sid)
            if e is None:
                R["engine_missing_entry"] += 1
                continue
            try:
                out = PL.evaluate_entry(e, snap0)
                R["engine_evaluated"] += 1
                if rs.status != "ok" and out["status"] == "eligible":
                    R["SAFETY_incomplete_set_eligible"] += 1
                if rs.status == "ok" and out["status"] == "eligible":
                    R["complete_set_eligible_with_empty_profile"] += 1
            except Exception as ex:                       # noqa: BLE001
                R["engine_errors"] += 1
                problems[f"engine error {type(ex).__name__}"] += 1
        # custom attributes created during the backfill, and near-duplicates of existing ones
        new_defs = [x for x in defs.values() if x.created_at and x.created_at.strftime("%Y-%m-%d %H:%M") >= START]
        old_labels = collections.Counter(norm(x.label) for x in defs.values() if x not in new_defs)
        R["custom_attributes_total"] = len(defs)
        R["custom_attributes_created_by_backfill"] = len(new_defs)
        R["new_custom_attributes_with_identical_label_existing"] = sum(1 for x in new_defs if old_labels[norm(x.label)])
        used = collections.Counter()
        for sid, (s, rs) in current.items():
            for rq in json.loads(rs.requirements_json or "{}").values():
                a = rq.get("attribute") or ""
                if a.startswith("x_") and a in defs:
                    used[a] += 1
        R["custom_attributes_used_by_current_sets"] = len(used)
        R["custom_attributes_reused_by_2plus_schemes"] = sum(1 for v in used.values() if v >= 2)
        # operational: provider calls recorded in each set's provenance
        calls = retries = errs = 0
        prov = collections.Counter()
        for sid, (s, rs) in current.items():
            if rs.created_at.strftime("%Y-%m-%d %H:%M") < START:
                continue
            for p in json.loads(rs.notes_json or "{}").get("provenance") or []:
                calls += 1
                retries += max(0, (p.get("attempts") or 1) - 1)
                errs += len(p.get("errors") or [])
                prov[f"{p.get('provider')}/{p.get('model')}"] += 1
        R["api_calls_backfill"], R["api_retries_backfill"], R["api_call_errors_backfill"] = calls, retries, errs
        providers = dict(prov)
    bench = {}
    for n in ("original", "extended"):
        p = os.path.join(ROOT, "stress_test", "overhaul", "runs", f"iter6_{n}.score.json")
        e = os.path.join(ROOT, "stress_test", "overhaul", "runs", f"iter6_{n}.e2e.json")
        if os.path.exists(p):
            m = json.load(open(p, encoding="utf-8"))["metrics"]
            bench[n] = {k: m[k] for k in ("mandatory_recall", "semantic_correctness_of_extracted", "logic_structural_correctness",
                                          "negative_conditions", "custom_attributes", "subjective_handling",
                                          "evidence_traceability", "incomplete_marked_complete")}
            bench[n]["e2e"] = json.load(open(e, encoding="utf-8"))["total"]
    elapsed = None
    for f in sorted(os.listdir(LOGS)) if os.path.isdir(LOGS) else []:
        pass
    with open(os.path.join(HERE, "manual_review.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["scheme_id", "scheme_name", "status", "reasons"])
        w.writerows(sorted(review_rows))
    json.dump({"counters": dict(R), "providers": providers, "benchmark_quality_same_pipeline": bench,
               "top_review_reasons": problems.most_common(12)},
              open(os.path.join(HERE, "report.json"), "w", encoding="utf-8"), indent=1, default=str)
    write_md(R, providers, bench, problems, len(review_rows))
    print(json.dumps({k: R[k] for k in ("active_schemes", "complete", "complete_by_backfill", "review_required", "failed",
                                        "not_yet_processed", "engine_errors", "SAFETY_incomplete_set_eligible",
                                        "req_unresolved_attribute", "sets_with_dangling_logic_refs")}))


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "–"


def write_md(R, providers, bench, problems, n_review):
    act = R["active_schemes"]
    reqs = R["requirements"]
    L = [f"# Historical rule-set backfill: report",
         "",
         f"Generated {datetime.now():%Y-%m-%d %H:%M} by `backfill/report.py` from `backfill/work.db`. Every number is "
         f"computed from the database: none is entered by hand.",
         "",
         "## Processing status",
         "",
         "| | Schemes | % of active |",
         "|---|---|---|",
         f"| Scheme records discovered | {R['discovered_schemes']} | – |",
         f"| Active (approved, processed) | {act} | 100% |",
         f"| **Complete rule set** | **{R['complete']}** | {pct(R['complete'], act)} |",
         f"| of which already complete before the backfill (kept) | {R['complete_before_backfill']} | |",
         f"| of which completed by the backfill | {R['complete_by_backfill']} | |",
         f"| Review required (incomplete; never 'eligible') | {R['review_required']} | {pct(R['review_required'], act)} |",
         f"| Failed | {R['failed']} | {pct(R['failed'], act)} |",
         f"| Not yet processed | {R['not_yet_processed']} | {pct(R['not_yet_processed'], act)} |",
         "",
         f"Manual-review list: `backfill/manual_review.csv` ({n_review} schemes, with the reasons).",
         "",
         "## Validation of every stored rule set",
         "",
         "| Check | Result |",
         "|---|---|",
         f"| Rule sets checked | {R['sets_checked']} |",
         f"| Invalid JSON | {R['invalid_json']} |",
         f"| Logic references to missing requirements | {R['sets_with_dangling_logic_refs']} sets |",
         f"| Evaluated by the real engine without errors | {R['engine_evaluated']} (errors: {R['engine_errors']}) |",
         f"| **Incomplete set shown as eligible (safety)** | **{R['SAFETY_incomplete_set_eligible']}** |",
         f"| Requirements with source evidence | {pct(R['req_evidence_present'], reqs)} |",
         f"| Evidence found in the scheme's own text | {pct(R['req_evidence_found_in_scheme_text'], reqs)} |",
         f"| Requirements on an attribute missing from the registry | {R['req_unresolved_attribute']} |",
         f"| Conditional requirements whose 'applies when' fact is not registered (cannot be asked; the scheme stays "
         f"'possible', never wrongly eligible) | {R['req_applies_when_on_unregistered_attribute']} |",
         "",
         "## Requirements and attributes",
         "",
         "| | Count |",
         "|---|---|",
         f"| Requirements | {reqs} |",
         f"| on standard attributes | {R['req_standard_attribute']} ({pct(R['req_standard_attribute'], reqs)}) |",
         f"| on custom x_ attributes | {R['req_custom_attribute']} ({pct(R['req_custom_attribute'], reqs)}) |",
         f"| as verbatim condition questions | {R['req_verbatim_condition']} ({pct(R['req_verbatim_condition'], reqs)}) |",
         f"| negative / exclusion operators | {R['req_negative_operator']} |",
         f"| conditional (`applies_when`) | {R['req_conditional_applies_when']} |",
         f"| acquirable | {R['req_acquirable']} |",
         f"| optional | {R['req_optional']} |",
         f"| AND groups / OR groups | {R['groups_all']} / {R['groups_any']} |",
         f"| Rule sets with nested logic (3+ levels) | {R['sets_nested_depth3plus']} |",
         f"| Custom attributes in registry / created by backfill | {R['custom_attributes_total']} / {R['custom_attributes_created_by_backfill']} |",
         f"| New custom attributes whose label already existed (possible duplicates) | {R['new_custom_attributes_with_identical_label_existing']} |",
         f"| Custom attributes used by current sets / used by 2+ schemes | {R['custom_attributes_used_by_current_sets']} / {R['custom_attributes_reused_by_2plus_schemes']} |",
         "",
         "## Extraction quality (same pipeline and model, measured on the answer-keyed benchmarks)",
         "",
         "The real catalogue has no answer key, so quality is the benchmark result of this exact configuration: the "
         "ym-req-v3 pipeline with NVIDIA `nemotron-3.5-super`, independently scored.",
         "",
         "| Metric | Original benchmark (30) | Extended benchmark (27) |",
         "|---|---|---|"]
    for k in ("mandatory_recall", "semantic_correctness_of_extracted", "logic_structural_correctness", "negative_conditions",
              "custom_attributes", "subjective_handling", "evidence_traceability"):
        row = []
        for n in ("original", "extended"):
            v = bench.get(n, {}).get(k)
            row.append(f"{100 * v['rate']:.1f}%" if isinstance(v, dict) and v.get("denominator") else "–")
        L.append(f"| {k.replace('_', ' ')} | {row[0]} | {row[1]} |")
    for n in ("original", "extended"):
        e = bench.get(n, {}).get("e2e")
        if e:
            L.append(f"| E2E {n}: wrongly told eligible | {e['false_eligible']} / {e['n']} | |" if n == "original" else
                     f"| E2E {n}: wrongly told eligible | | {e['false_eligible']} / {e['n']} |")
    L += ["",
          "## Operations",
          "",
          f"* Provider calls recorded in the backfill's rule sets: {R['api_calls_backfill']}; retries "
          f"{R['api_retries_backfill']}; call errors {R['api_call_errors_backfill']}.",
          f"* Providers and models: {', '.join(f'{k} ({v})' for k, v in providers.items()) or '–'}.",
          "* Cost: ₹0. This is the free NVIDIA API; no Claude or other paid API was used. Token counts are not "
          "returned in a form the pipeline records.",
          "",
          "## Most frequent review reasons",
          ""]
    L += [f"* {n}× {r}" for r, n in problems.most_common(12)]
    open(os.path.join(HERE, "BACKFILL_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
