"""
Isolated eligibility challenge.

Runs the 20 synthetic conditions in conditions.py through the repository's actual evaluation
code (ymcore.logic.evaluate_requirement / evaluate_tree / relevant_unknowns,
ymcore.questionnaire.build, ymcore.store.Snapshot) and writes results.json + REPORT.md.

No database, no AI provider, no production configuration is touched. Dynamic attributes are
registered in the in-process REGISTRY only.

Usage (from the repository root):
    python experiments/eligibility_challenge/run_challenge.py
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from ymcore import attributes as A  # noqa: E402
from ymcore.attributes import REGISTRY  # noqa: E402
from ymcore.logic import (  # noqa: E402
    MET, NA, NOT_MET, UNKNOWN, evaluate_requirement, evaluate_tree, failing_requirements,
    relevant_unknowns, tree_requirement_ids,
)
from ymcore.extraction import CATEGORIES  # noqa: E402
from ymcore.questionnaire import build as build_questionnaire  # noqa: E402
from ymcore.store import Fact, Snapshot  # noqa: E402

from conditions import CONDITIONS, NEW_ATTRIBUTES, PROFILES  # noqa: E402

OUT_JSON = HERE / "results.json"
OUT_MD = HERE / "REPORT.md"

STATUS = {MET: "eligible", NOT_MET: "ineligible", UNKNOWN: "possible"}
MANDATORY_STATUSES = (MET, NOT_MET, UNKNOWN)


# --------------------------------------------------------------------------- #
# Setup: register dynamic attributes in-process (never the DB)
# --------------------------------------------------------------------------- #
def register_dynamic_attributes() -> list[str]:
    registered = []
    for aid, definition in NEW_ATTRIBUTES.items():
        if REGISTRY.get(aid) is not None:
            registered.append(aid)
            continue
        attr = A.attr_from_definition({"id": aid, **definition})
        REGISTRY.add_dynamic(attr)
        registered.append(aid)
    return registered


def make_snapshot(values: dict, conflict=(), stale=()) -> Snapshot:
    facts = {aid: Fact(aid, val, "explicit", stale=aid in stale, conflict=aid in conflict)
             for aid, val in values.items()}
    return Snapshot(0, facts, [], 0)


# --------------------------------------------------------------------------- #
# Evaluation (mirrors ymcore.pipeline.evaluate_entry, minus schemes/DB)
# --------------------------------------------------------------------------- #
def evaluate(cond: dict, snap: Snapshot) -> dict:
    reqs = cond["requirements"]
    statuses, outcomes = {}, {}
    for rid, rq in reqs.items():
        outcome = evaluate_requirement(rq, snap.lookup)
        outcomes[rid] = outcome
        statuses[rid] = outcome.status if rq.get("mandatory", True) else NA

    root = evaluate_tree(cond["logic"], statuses)
    status = STATUS[root]

    unresolved_rids = relevant_unknowns(cond["logic"], statuses)
    unresolved = []
    for rid in unresolved_rids:
        rq = reqs[rid]
        o = outcomes[rid]
        unresolved.append({
            "requirement_id": rid,
            "attribute": o.blocking_attr or rq["attribute"],
            "description": rq["description"],
            "askable": bool(rq.get("askable", True)),
            "user_answerable": bool(rq.get("user_answerable", True)),
            "exclusion_form": False,
            "subject": rq.get("subject", "applicant"),
        })

    items = [{
        "scheme_id": cond["id"],
        "scheme_name": f"Condition {cond['id']}: {cond['title']}",
        "attribute": u["attribute"],
        "requirement": {
            "description": u["description"], "askable": u["askable"],
            "user_answerable": True, "exclusion_form": False, "subject": u["subject"],
        },
    } for u in unresolved]
    questions = build_questionnaire(items, snap)["questions"] if items else []

    blocking = []
    if status == "ineligible":
        for rid in dict.fromkeys(failing_requirements(cond["logic"], statuses)):
            blocking.append({"requirement_id": rid, "description": reqs[rid]["description"]})

    return {
        "status": status,
        "root": root,
        "statuses": statuses,
        "unresolved": unresolved,
        "questions": questions,
        "blocking": blocking,
    }


# --------------------------------------------------------------------------- #
# Structural / semantic validation
# --------------------------------------------------------------------------- #
def _iters(node, ancestors=()):
    """Yield (rid, ancestors) for requirement leaves and (None, ancestors) for group nodes."""
    if isinstance(node, str):
        yield node, ancestors
        return
    if isinstance(node, dict) and "req" in node:
        yield node["req"], ancestors
        return
    for item in node.get("items") or []:
        yield from _iters(item, ancestors + (node.get("op", "all"),))


def _groups(node):
    if not isinstance(node, dict):
        return 0
    return 1 + sum(_groups(i) for i in (node.get("items") or []))


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def structural_checks(cond: dict, dynamic_ids: set) -> tuple[list, dict]:
    """Returns (failures, metrics)."""
    reqs = cond["requirements"]
    logic = cond["logic"]
    fails = []

    referenced = tree_requirement_ids(logic)
    mandatory = {rid for rid, rq in reqs.items() if rq.get("mandatory", True)}
    soft = set(cond.get("soft", []))

    # 1. no mandatory requirement silently dropped
    missing = mandatory - set(referenced)
    if missing:
        fails.append(f"mandatory requirements absent from the logic tree: {sorted(missing)}")
    if len(referenced) != len(set(referenced)):
        fails.append("a requirement is referenced more than once in the logic tree")

    # soft requirements must be non-mandatory and must never be enforced
    for rid in soft:
        if reqs[rid].get("mandatory", True):
            fails.append(f"soft requirement {rid} is marked mandatory")
        if rid in referenced:
            fails.append(f"soft requirement {rid} is enforced by the logic tree")

    # all references are real
    for rid in referenced:
        if rid not in reqs:
            fails.append(f"logic references unknown requirement {rid}")

    # 2. exception groups sit inside an OR branch
    for group in cond.get("exceptions", []):
        for rid in group:
            ancestors = [a for r, a in _iters(logic) if r == rid]
            if not any("any" in anc for anc in ancestors):
                fails.append(f"exception requirement {rid} is not inside an OR branch")

    # 3. every attribute is static or a declared + registered dynamic attribute
    for rid, rq in reqs.items():
        aid = REGISTRY.resolve(rq["attribute"])
        if REGISTRY.get(aid) is None:
            fails.append(f"{rid}: attribute {aid!r} is not registered")
        if aid not in A.STATIC and aid not in dynamic_ids:
            fails.append(f"{rid}: dynamic attribute {aid!r} was not declared")

    # 4. no requirement enforced twice (duplicate attribute/operator/value among mandatory)
    seen = {}
    for rid in sorted(mandatory):
        rq = reqs[rid]
        key = (rq["attribute"], rq["operator"], json.dumps(rq["value"], sort_keys=True, default=str))
        if key in seen:
            fails.append(f"{rid} duplicates {seen[key]} ({key[0]} {key[1]} {key[2]})")
        seen[key] = rid

    # 5. evidence must come from the supplied condition text
    condition_text = _norm(cond["text"])
    for rid, rq in reqs.items():
        if _norm(rq["evidence"]) not in condition_text:
            fails.append(f"{rid}: evidence is not a quote from the condition text")
        if rq["category"] not in CATEGORIES:
            fails.append(f"{rid}: invalid category {rq['category']}")

    metrics = {
        "requirements": len(reqs),
        "mandatory": len(mandatory),
        "standard_attributes": len({REGISTRY.resolve(rq["attribute"]) for rq in reqs.values()
                                    if REGISTRY.resolve(rq["attribute"]) in A.STATIC}),
        "new_attributes": len({REGISTRY.resolve(rq["attribute"]) for rq in reqs.values()
                               if REGISTRY.resolve(rq["attribute"]) in dynamic_ids}),
        "nested_groups": max(0, _groups(logic) - 1),
        "exceptions": sum(len(g) for g in cond.get("exceptions", [])),
        "soft": len(soft),
    }
    return fails, metrics


def semantic_checks(cond: dict, snap: Snapshot, result: dict) -> list:
    """Rules the pipeline guarantees: unknown never confirms eligibility, NA is neutral."""
    fails = []
    reqs = cond["requirements"]
    if result["status"] == "eligible":
        # A satisfied OR branch legitimately makes unknown siblings irrelevant, so the strict
        # guarantee is: eligibility survives the most pessimistic reading of every unknown
        # (every UNKNOWN forced to NOT_MET). If the tree still says MET, no unknown was treated
        # as satisfied. If it does not, the verdict leaned on unknown information.
        pessimistic = {rid: (NOT_MET if st == UNKNOWN else st) for rid, st in result["statuses"].items()}
        if evaluate_tree(cond["logic"], pessimistic) != MET:
            fails.append("eligibility depends on unknown information")
    for rid, rq in reqs.items():
        if not rq.get("mandatory", True):
            if result["statuses"].get(rid) != NA:
                fails.append(f"soft requirement {rid} was not neutral (status {result['statuses'].get(rid)})")
    # every generated question must map to an actually-unresolved requirement
    allowed = set()
    pending = [u["attribute"] for u in result["unresolved"]]
    seen = set()
    while pending:
        aid = REGISTRY.resolve(pending.pop())
        if aid in seen:
            continue
        seen.add(aid)
        allowed.add(aid)
        attr = REGISTRY.get(aid)
        if attr is None:
            continue
        # questions may legitimately target a derived attribute's source (ask_via) or the
        # parent fact that gates a dependent attribute (applicable_if)
        if attr.ask_via:
            pending.append(attr.ask_via)
        if attr.applicable_if and attr.applicable_if.get("attr"):
            pending.append(attr.applicable_if["attr"])
    for q in result["questions"]:
        if q["attribute"] not in allowed:
            fails.append(f"question {q['id']} does not correspond to an unresolved requirement")
    return fails


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main() -> int:
    dynamic_ids = set(register_dynamic_attributes())
    profiles_by_cond: dict[int, list] = {}
    for p in PROFILES:
        profiles_by_cond.setdefault(p["condition"], []).append(p)

    all_failures: list = []
    condition_rows = []
    totals = {"requirements": 0, "mandatory": 0, "standard_attributes": set(), "new_attributes": set(),
              "nested_groups": 0, "exceptions": 0, "soft": 0, "acquirable": 0, "exclusions": 0,
              "profiles": 0, "questions": 0, "question_attributes": set(),
              "correct": 0, "wrong": 0, "expected_possible": 0, "possible_results": 0,
              "wrong_expected_eligible": 0, "wrong_expected_ineligible": 0,
              "wrong_expected_possible": 0}

    for cond in CONDITIONS:
        cid = cond["id"]
        fails, metrics = structural_checks(cond, dynamic_ids)
        all_failures.extend(f"condition {cid}: {f}" for f in fails)

        totals["requirements"] += metrics["requirements"]
        totals["mandatory"] += metrics["mandatory"]
        totals["nested_groups"] += metrics["nested_groups"]
        totals["exceptions"] += metrics["exceptions"]
        totals["soft"] += metrics["soft"]
        totals["acquirable"] += sum(1 for rq in cond["requirements"].values() if rq.get("acquirable"))
        totals["exclusions"] += sum(1 for rq in cond["requirements"].values() if rq.get("kind") == "exclusion")
        for rq in cond["requirements"].values():
            aid = REGISTRY.resolve(rq["attribute"])
            (totals["standard_attributes"] if aid in A.STATIC else totals["new_attributes"]).add(aid)

        profile_rows = []
        for p in profiles_by_cond.get(cid, []):
            snap = make_snapshot(p["values"], p["conflict"], p["stale"])
            result = evaluate(cond, snap)
            sfails = semantic_checks(cond, snap, result)
            all_failures.extend(f"condition {cid} profile {p['id']}: {f}" for f in sfails)

            got = result["status"]
            ok = got == p["expect"]
            totals["profiles"] += 1
            totals["questions"] += len(result["questions"])
            totals["question_attributes"].update(q["attribute"] for q in result["questions"])
            totals["correct" if ok else "wrong"] += 1
            if p["expect"] == "possible":
                totals["expected_possible"] += 1
            if got == "possible":
                totals["possible_results"] += 1
            if not ok:
                totals["wrong_expected_" + p["expect"]] += 1
                all_failures.append(
                    f"condition {cid} profile {p['id']}: expected {p['expect']}, got {got} "
                    f"({p['note']})")

            profile_rows.append({
                "id": p["id"], "note": p["note"], "values": p["values"],
                "conflict": p["conflict"], "stale": p["stale"],
                "expected": p["expect"], "got": got, "matches": ok,
                "requirement_statuses": result["statuses"],
                "blocking": result["blocking"],
                "unresolved": result["unresolved"],
                "questions": [{"attribute": q["attribute"], "text": q["text"], "kind": q["kind"]}
                              for q in result["questions"]],
            })

        condition_rows.append({
            "id": cid, "title": cond["title"], "text": cond["text"],
            "requirements": cond["requirements"], "logic": cond["logic"],
            "assumptions": cond.get("assumptions", []),
            "metrics": metrics, "structural_failures": fails,
            "profiles": profile_rows,
        })
        print(f"condition {cid:>2}  reqs={metrics['requirements']:<2} nested={metrics['nested_groups']:<2} "
              f"profiles={len(profile_rows):<2} fails={len(fails)}")

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "architecture": {
            "schema": "ymcore.extraction requirement dicts + logic tree",
            "evaluation": ["ymcore.logic.evaluate_requirement", "ymcore.logic.evaluate_tree",
                           "ymcore.logic.relevant_unknowns", "ymcore.questionnaire.build"],
            "snapshot": "ymcore.store.Snapshot / Fact (in-memory)",
            "dynamic_attributes": sorted(dynamic_ids),
            "database_touched": False,
            "ai_provider_called": False,
        },
        "totals": {
            "conditions": len(CONDITIONS),
            "requirements": totals["requirements"],
            "mandatory_requirements": totals["mandatory"],
            "standard_attributes": sorted(totals["standard_attributes"]),
            "new_attributes": sorted(totals["new_attributes"]),
            "nested_groups": totals["nested_groups"],
            "exceptions_preserved": totals["exceptions"],
            "soft_requirements": totals["soft"],
            "acquirable_requirements": totals["acquirable"],
            "exclusion_requirements": totals["exclusions"],
            "profiles": totals["profiles"],
            "questions": totals["questions"],
            "question_attributes": sorted(totals["question_attributes"]),
            "correct": totals["correct"],
            "wrong": totals["wrong"],
            "profiles_expecting_possible": totals["expected_possible"],
            "profiles_resulting_possible": totals["possible_results"],
            "wrong_expected_eligible": totals["wrong_expected_eligible"],
            "wrong_expected_ineligible": totals["wrong_expected_ineligible"],
            "wrong_expected_possible": totals["wrong_expected_possible"],
        },
        "failures": all_failures,
        "conditions": condition_rows,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    write_report(payload)
    print(f"\n{len(all_failures)} failure(s)")
    for f in all_failures:
        print("  -", f)
    print(f"wrote {OUT_JSON.relative_to(ROOT)} and {OUT_MD.relative_to(ROOT)}")
    return 0 if not all_failures else 1


def write_report(p: dict) -> None:
    t = p["totals"]
    lines = [
        "# YojanaMitra Eligibility Extraction Challenge — Results",
        "",
        f"Generated {p['generated_at']}",
        "",
        "All 20 synthetic conditions were encoded with the repository's real requirement dicts and "
        "logic-tree schema and evaluated with its real matching functions "
        "(`evaluate_requirement` → `evaluate_tree`), question generation (`questionnaire.build`) and "
        "`Snapshot`/`Fact` model. No database, AI provider or production configuration was used.",
        "",
        "## Totals",
        "",
        f"- Conditions processed: **{t['conditions']}**",
        f"- Individual requirements extracted: **{t['requirements']}** "
        f"({t['mandatory_requirements']} mandatory, {t['requirements'] - t['mandatory_requirements']} soft)",
        f"- Standard attributes used: **{len(t['standard_attributes'])}** "
        f"({', '.join(f'`{a}`' for a in t['standard_attributes'])})",
        f"- New custom attributes declared: **{len(t['new_attributes'])}**",
        f"- Nested logic groups below the root: **{t['nested_groups']}**",
        f"- Exception clauses preserved: **{t['exceptions_preserved']}** requirements across the conditions",
        f"- Soft (display-only) requirements: **{t['soft_requirements']}**",
        f"- Acquirable requirements (obtainable rather than innate): **{t['acquirable_requirements']}**",
        f"- Exclusion requirements (negated / must-not facts): **{t['exclusion_requirements']}**",
        f"- Test profiles evaluated: **{t['profiles']}**",
        f"- Questions generated: **{t['questions']}** over {len(t['question_attributes'])} distinct attributes",
        f"- Evaluations correct: **{t['correct']}**, wrong: **{t['wrong']}**",
        f"- Profiles whose correct answer is `possible` (unknown information): **{t['profiles_expecting_possible']}**; "
        f"evaluations that actually returned `possible`: **{t['profiles_resulting_possible']}**",
        f"- Questions per distinct attribute: **{len(t['question_attributes'])}**",
        "",
        "## Isolation and repository changes",
        "",
        "Added files only, under `experiments/eligibility_challenge/`:",
        "",
        "- `conditions.py` — the 20 encoded conditions, dynamic attribute definitions and test profiles",
        "- `run_challenge.py` — runner and validators",
        "- `results.json` — full machine-readable results (requirements, logic trees, per-profile statuses)",
        "- `REPORT.md` — this report",
        "",
        "Unchanged: no production database record, no scheme row, no AI provider configuration, no existing "
        "source file. Dynamic attributes are added to the in-process `REGISTRY` only; the process exits "
        "without persisting them. Re-running the script reproduces these results and deleting the folder "
        "reverts the experiment.",
        "",
        "Facts collected from the applicant in this experiment are exactly the question attributes listed "
        "per condition. The architecture's dynamic-attribute loader marks definitions `inferable=True` "
        "(`ymcore/attributes.py::attr_from_definition`), so the schema carries no per-attribute "
        "'must not be inferred' flag; facts such as criminal convictions, ownership percentages and "
        "pension amounts are nevertheless only ever collected by direct questions here. No inference "
        "module was invoked.",
        "",
        "## Validation",
        "",
    ]
    t = p["totals"]
    checks = [
        ("No mandatory requirement silently dropped",
         all("absent from the logic tree" not in f for f in p["failures"])),
        ("No exception converted into a mandatory requirement",
         all("not inside an OR branch" not in f and "soft requirement" not in f for f in p["failures"]
             and t["wrong_expected_eligible"] == 0)),
        ("No OR converted into AND",
         t["wrong_expected_eligible"] == 0),
        ("No AND converted into OR",
         t["wrong_expected_ineligible"] == 0),
        ("Negations / exclusions retain their meaning",
         t["wrong_expected_ineligible"] == 0),
        ("Unknown information never yields eligibility",
         all("depends on unknown information" not in f for f in p["failures"])
         and t["wrong_expected_possible"] == 0),
        ("Every dynamic attribute declared and registered",
         all("not registered" not in f and "not declared" not in f for f in p["failures"])),
        ("Every question corresponds to a missing requirement",
         all("does not correspond" not in f for f in p["failures"])),
        ("No requirement enforced twice",
         all("duplicates" not in f for f in p["failures"])),
        ("Final evaluation agrees with the intended test cases",
         not p["failures"]),
    ]
    for name, ok in checks:
        lines.append(f"- {'PASS' if ok else 'FAIL'} — {name}")

    lines += ["", "## Per-condition detail", "",
              "| # | Condition | Reqs | Mandatory | Standard attrs | New attrs | Nested groups | Exceptions | Soft | Profiles | Failures |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in p["conditions"]:
        m = c["metrics"]
        lines.append(f"| {c['id']} | {c['title']} | {m['requirements']} | {m['mandatory']} | "
                     f"{m['standard_attributes']} | {m['new_attributes']} | {m['nested_groups']} | "
                     f"{m['exceptions']} | {m['soft']} | {len(c['profiles'])} | {len(c['structural_failures'])} |")

    lines += ["", "## Evaluation matrix", ""]
    for c in p["conditions"]:
        lines.append(f"### {c['id']}. {c['title']}")
        lines.append("")
        lines.append(f"> {c['text']}")
        lines.append("")
        if c["assumptions"]:
            for a in c["assumptions"]:
                lines.append(f"- Assumption: {a}")
            lines.append("")
        lines.append("| Profile | Expected | Got | Match | Decisive fact(s) |")
        lines.append("|---|---|---|---|---|")
        for pr in c["profiles"]:
            if pr["blocking"]:
                detail = "blocked: " + "; ".join(b["requirement_id"] for b in pr["blocking"])
            elif pr["unresolved"]:
                detail = "unknown: " + ", ".join(u["attribute"] for u in pr["unresolved"])
            else:
                detail = "—"
            lines.append(f"| `{pr['id']}` | {pr['expected']} | {pr['got']} | "
                         f"{'yes' if pr['matches'] else 'NO'} | {detail} |")
        lines.append("")
        qs = sorted({q["attribute"] for r in c["profiles"] for q in r["questions"]})
        lines.append(f"Question attributes generated: {', '.join(f'`{a}`' for a in qs) or '—'}")
        lines.append("")

    lines += ["## Failures", ""]
    if p["failures"]:
        lines += [f"- {f}" for f in p["failures"]]
    else:
        lines.append("None.")

    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
