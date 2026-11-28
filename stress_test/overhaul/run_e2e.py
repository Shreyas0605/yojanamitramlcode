"""
End-to-end eligibility test with simulated applicants, through the REAL pipeline
(store -> derivations -> evaluate_entry -> questionnaire -> answers -> re-evaluation),
in an isolated temporary database (the production database is never opened).

For every scheme of a benchmark results file, applicants are generated from the ground truth:
  all_pass            satisfies every requirement
  fail_one            fails one mandatory condition (each condition in turn)
  missing_one         never supplies the facts for one condition (each condition in turn)
  conflict            contradictory age / date of birth (schemes with an age condition)
  stale               an outdated answer for one requirement (must be re-confirmed)
  one_or_branch       exactly one branch of an OR group true
  all_or_fail         every branch of an OR group false
  nested              random combinations of condition outcomes (seeded)

The simulated applicant answers questions from its scenario TRUTH: registry questions from its
profile facts; verbatim condition questions by matching the quoted text to the ground-truth
condition; custom yes/no questions by the truth of the named fact (with an explicit negation
check of the question wording). It never looks at how the requirement was encoded, so an
inverted or wrong encoding produces a wrong verdict and is counted.

    python -I run_e2e.py GT.json RESULTS.json OUT.json [--supplement SUPP.json] [--codes ...]
"""
import argparse
import json
import os
import random
import re
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser()
ap.add_argument("gt")
ap.add_argument("results")
ap.add_argument("out")
ap.add_argument("--supplement", default="")
ap.add_argument("--codes", default="")
ap.add_argument("--max-per-type", type=int, default=12)
args = ap.parse_args()

_TMP = tempfile.mkdtemp(prefix="ym_e2e_")
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_TMP, "e2e.db").replace("\\", "/")
os.environ["YM_WARM_INDEX"] = "0"
os.environ["YM_DISABLE_QUEUE"] = "1"
os.environ["YM_LLM_DISABLED"] = "1"          # deterministic: no inference calls during the simulation
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import app as pkg  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402
from ymcore import attributes as A  # noqa: E402
from ymcore import logic as L  # noqa: E402
from ymcore import pipeline, store  # noqa: E402
from ymcore.models import M  # noqa: E402
import scorer as SC  # noqa: E402

assert "yojanamitra.db" not in str(pkg.app.config.get("SQLALCHEMY_DATABASE_URI")), "refusing to use production DB"
sys.stdout.reconfigure(encoding="utf-8")

gt = json.load(open(args.gt, encoding="utf-8"))
res = json.load(open(args.results, encoding="utf-8"))
supp = (json.load(open(args.supplement, encoding="utf-8")) if args.supplement else {}).get("schemes", {})
codes = set(c for c in args.codes.split(",") if c)
by_code = {r["scheme_code"]: r for r in res["results"]}
FIELDS = ("description", "eligibility", "exclusions", "benefits", "documents_required", "application_process",
          "target_audience")
NEG = re.compile(r"\b(not|no|never|without|non)\b", re.IGNORECASE)


# --------------------------------------------------------------------------- ground truth helpers
def cond_info(scheme, c):
    s = supp.get(scheme["scheme_code"], {}).get("conditions", {}).get(c["condition_id"], {})
    return {**c, **{k: v for k, v in s.items() if v is not None}}


def gt_logic(scheme):
    return supp.get(scheme["scheme_code"], {}).get("logic") or scheme.get("logic") or \
        {"op": "all", "items": [c["condition_id"] for c in scheme["ground_truth"] if c.get("mandatory", True)]}


def eval3(node, truth):
    """3-valued GT logic: True / False / None (unknown); 'na' conditions are neutral."""
    if isinstance(node, str):
        return truth.get(node, None)
    vals = [eval3(i, truth) for i in node.get("items", [])]
    vals = [v for v in vals if v != "na"]
    if not vals:
        return "na"
    if node.get("op", "all") == "all":
        if any(v is False for v in vals):
            return False
        if any(v is None for v in vals):
            return None
        return True
    if any(v is True for v in vals):
        return True
    if any(v is None for v in vals):
        return None
    return False


def expected_status(logic, truth):
    v = eval3(logic, truth)
    return {True: "eligible", "na": "eligible", False: "ineligible", None: "possible"}[v]


def test_values(c):
    tv = c.get("test_values") or {}
    if "pass" in tv and "fail" in tv:
        return tv["pass"], tv["fail"]
    op, val = c.get("expected_operator"), c.get("expected_value")
    attr = SC.reg_attr(c.get("expected_attribute"))
    if attr and op:
        try:
            p, f = SC.attr_worlds(attr, op, val)
            return p[0], f[0]
        except Exception:
            pass
    if op == "is_false":
        return False, True
    return True, False


def registry_value(attr_id, v):
    a = A.REGISTRY.get(attr_id)
    if a is None:
        return v
    try:
        if attr_id == "state":
            return SC._state_key(v)
        return A.normalize(a, v)
    except Exception:
        return v


def condition_truth_from_facts(c, facts):
    """Actual truth of a registry-attribute condition given the profile facts (None if not decidable)."""
    attr_id = SC.reg_attr(c.get("expected_attribute"))
    if not attr_id or attr_id not in facts:
        return None
    aw = c.get("applies_when")
    if aw:
        aw_attr = SC.reg_attr(aw["attribute"])
        r = L.compare(A.REGISTRY.get(aw_attr), facts.get(aw_attr), aw["operator"], aw.get("value"))
        if r is False:
            return "na"
        if r is None:
            return None
    op, val = c.get("expected_operator"), c.get("expected_value")
    if attr_id == "state" and val is not None:
        val = [SC._state_key(x) for x in val] if isinstance(val, list) else SC._state_key(val)
    return L.compare(A.REGISTRY.get(attr_id), facts[attr_id], op, val)


# --------------------------------------------------------------------------- scenario building
class Scenario:
    def __init__(self, kind, truth, facts, withheld=(), note=""):
        self.kind, self.truth, self.facts, self.withheld, self.note = kind, truth, facts, set(withheld), note


def build_facts(scheme, conds, truth, persona):
    """Registry facts that realise `truth` (cond id -> True/False); returns (facts, actual truth)."""
    facts = dict(persona)
    for c in conds:
        attr_id = SC.reg_attr(c.get("expected_attribute"))
        if not attr_id or truth.get(c["condition_id"]) is None:
            continue
        if attr_id in persona:
            continue
        pv, fv = test_values(c)
        facts[attr_id] = registry_value(attr_id, pv if truth[c["condition_id"]] else fv)
    facts = SC.expand(facts)
    actual = {}
    for c in conds:
        cid = c["condition_id"]
        attr_id = SC.reg_attr(c.get("expected_attribute"))
        if attr_id and A.REGISTRY.get(attr_id) is not None and not c.get("fallback_appropriate"):
            t = condition_truth_from_facts(c, facts) if truth.get(cid) is not None else None
            actual[cid] = t if t is not None else truth.get(cid)
        else:
            aw = c.get("applies_when")
            if aw:
                aw_attr = SC.reg_attr(aw["attribute"])
                r = L.compare(A.REGISTRY.get(aw_attr), facts.get(aw_attr), aw["operator"], aw.get("value"))
                if r is False:
                    actual[cid] = "na"
                    continue
            actual[cid] = truth.get(cid)
    return facts, actual


def personas(conds):
    """Profiles for conditional rules: one per distinct applies_when (it applies), plus none."""
    out = [{}]
    seen = set()
    for c in conds:
        aw = c.get("applies_when")
        if not aw:
            continue
        key = json.dumps(aw, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        attr = SC.reg_attr(aw["attribute"])
        try:
            pv, _ = SC.attr_worlds(attr, aw["operator"], aw.get("value"))
            out.append({attr: registry_value(attr, pv[0])})
        except Exception:
            pass
    return out


def scenarios_for(scheme):
    conds = [cond_info(scheme, c) for c in scheme["ground_truth"]]
    mand = [c for c in conds if c.get("mandatory", True)]
    ids = [c["condition_id"] for c in mand]
    logic = gt_logic(scheme)
    rnd = random.Random(hash(scheme["scheme_code"]) & 0xFFFF)
    out = []
    for pi, persona in enumerate(personas(mand)):
        base = {i: True for i in ids}
        f, act = build_facts(scheme, mand, base, persona)
        out.append(Scenario("all_pass", act, f, note=f"persona {pi}"))
        if pi:
            continue
        for c in ids[: args.max_per_type * 3]:
            t = dict(base)
            t[c] = False
            f, act = build_facts(scheme, mand, t, persona)
            out.append(Scenario("fail_one", act, f, note=c))
        for c in ids[: args.max_per_type * 3]:
            t = dict(base)
            t[c] = None                              # the applicant never supplies this condition's facts
            f, act = build_facts(scheme, mand, t, persona)
            act = dict(act)
            if act.get(c) != "na":
                act[c] = None
            out.append(Scenario("missing_one", act, f, withheld=[c], note=c))
        groups = {frozenset(v) for v in SC.gt_any_siblings(logic).values()}
        for g in groups:
            g = sorted(g)
            for keep in g:
                t = dict(base)
                for x in g:
                    t[x] = (x == keep)
                f, act = build_facts(scheme, mand, t, persona)
                out.append(Scenario("one_or_branch", act, f, note=keep))
            t = dict(base)
            for x in g:
                t[x] = False
            f, act = build_facts(scheme, mand, t, persona)
            out.append(Scenario("all_or_fail", act, f, note=",".join(g)))
        for _ in range(min(args.max_per_type, 2 ** min(len(ids), 6))):
            t = {i: rnd.random() > 0.3 for i in ids}
            f, act = build_facts(scheme, mand, t, persona)
            out.append(Scenario("nested", act, f))
        age_conds = [c for c in mand if SC.reg_attr(c.get("expected_attribute")) == "age"]
        if age_conds:
            f, act = build_facts(scheme, mand, base, persona)
            out.append(Scenario("conflict", act, f, note="age vs date of birth"))
        reg_conds = [c for c in mand if SC.reg_attr(c.get("expected_attribute")) in
                     ("annual_family_income", "annual_income", "state", "social_category", "land_size_acres")]
        if reg_conds:
            f, act = build_facts(scheme, mand, base, persona)
            out.append(Scenario("stale", act, f, note=SC.reg_attr(reg_conds[0].get("expected_attribute"))))
    return conds, logic, out


# --------------------------------------------------------------------------- the simulated applicant
def map_text_to_conds(text, conds):
    """Ground-truth conditions a requirement/quote is about (best overlap)."""
    scored = []
    for c in conds:
        ov = SC.text_overlap(c["source_text"], {"evidence": text})
        if ov >= 0.6 or SC.norm(c["source_text"]) in SC.norm(text):
            scored.append((ov, c))
    return [c for _, c in sorted(scored, key=lambda x: -x[0])]


def joined_truth(cs, truth, logic):
    """Does the applicant meet a quoted text covering these conditions? = the ground-truth logic
    restricted to exactly those conditions (every other condition neutral)."""
    ids = {c["condition_id"] for c in cs}
    sub = {cid: (truth.get(cid) if cid in ids else "na") for cid in SC.all_condition_ids(logic) | ids}
    v = eval3(logic if ids & SC.all_condition_ids(logic) else {"op": "all", "items": sorted(ids)}, sub)
    return True if v == "na" else v


def answer_for(question, reqs, conds, sc, logic):
    """The applicant's truthful answer to one question, or None (skip)."""
    aid = question["attribute"]
    a = A.REGISTRY.get(aid)
    if aid in sc.facts:
        return sc.facts[aid]
    # find the requirement(s) behind the question
    rel = [rq for rq in reqs.values() if rq.get("attribute") == aid or pipeline.condition_key(rq) == aid]
    texts = [rq.get("condition_text") or rq.get("evidence") or rq.get("description") or "" for rq in rel]
    texts += [r for r in question.get("reasons") or []]
    cs = []
    for t in texts:
        for c in map_text_to_conds(t, conds):
            if c not in cs:
                cs.append(c)
    if not cs:
        return None
    if aid.startswith(A.COND_PREFIX):
        # the quoted text is answered from the applicant's knowledge; an unknown part matters only when
        # it changes the answer (joined_truth is None then)
        t = joined_truth(cs, sc.truth, logic)
        if t is None:
            return None
        excl = any(rq.get("exclusion_form") for rq in rel) or question["text"].startswith("Does this apply")
        return (not t) if excl else bool(t)
    if a is not None and a.dynamic:
        # a custom attribute names ONE fact: pick the condition its own label/question talks about
        lab = a.label + " " + (a.question or "")
        ranked = sorted(cs, key=lambda c: -len(SC.content_toks(c["source_text"]) & SC.content_toks(lab)))
        cs = ranked
    c = cs[0]
    if c["condition_id"] in sc.withheld:
        return None                                       # the "missing" applicant never answers it
    t = sc.truth.get(c["condition_id"])
    if t is None:
        return None
    if t == "na":
        t = False if (c.get("expected_operator") != "is_false") else True
    if a is not None and a.type in (A.INT, A.FLOAT):
        op, val = c.get("expected_operator"), c.get("expected_value")
        pv, fv = test_values(c)
        num = pv if t else fv
        if not isinstance(num, (int, float)) or isinstance(num, bool):
            return None
        if "hectare" in c["source_text"].lower() and "acre" in ((a.unit or "") + aid):
            num = num * SC.HECTARE_TO_ACRE
        return num
    if a is not None and a.type == A.BOOL:
        fact = t if c.get("expected_operator") != "is_false" else (not t)   # the truth of the named fact
        label = (a.label + " " + (a.question or ""))
        fact_text = (c.get("dynamic_meaning") or c["source_text"])
        label_neg = bool(NEG.search(label))
        fact_neg = bool(NEG.search(fact_text)) and c.get("expected_operator") != "is_false"
        return (not fact) if (label_neg and not fact_neg) else fact
    return None


def run_scenario(scheme, entry_id, reqs, conds, logic, sc, user):
    facts = {k: v for k, v in sc.facts.items() if A.REGISTRY.get(k) is not None and k not in A.DERIVED_ONLY}
    if sc.kind == "conflict":
        facts["age"] = 25
        facts["date_of_birth"] = (date.today().replace(year=date.today().year - 45)).isoformat()
    try:
        store.set_attributes(user, facts, source="profile")
    except Exception as e:
        return {"error": f"profile: {e}"}
    if sc.kind == "stale":
        for row in M.UserAttribute.query.filter_by(user_id=user.id, attr_id=sc.note).all():
            old = datetime.utcnow() - timedelta(days=3650)
            row.updated_at = old
            if hasattr(row, "confirmed_at"):
                row.confirmed_at = old
        M.db.session.commit()
    first = pipeline.scheme_detail(user, entry_id, analyse=False)
    history = [first["status"]]
    answered = set()
    for _ in range(8):
        d = pipeline.scheme_detail(user, entry_id, analyse=False)
        qs = d.get("questionnaire", {}).get("questions", [])
        todo = {}
        for q in qs:
            if q["attribute"] in answered:
                continue
            v = answer_for(q, reqs, conds, sc, logic)
            answered.add(q["attribute"])
            if v is None:
                continue
            todo[q["attribute"]] = v
        # a truthful applicant who knows a dependent fact also answers its parent question consistently
        # (e.g. "How much land do you own?" implies "Do you own agricultural land?")
        for k, v in list(todo.items()):
            a = A.REGISTRY.get(k)
            rule = getattr(a, "applicable_if", None) if a else None
            if rule and rule.get("attr") not in todo and rule.get("attr") not in facts:
                if rule.get("op", "eq") == "is_true":
                    todo[rule["attr"]] = bool(v) if not isinstance(v, (int, float)) or isinstance(v, bool) else v > 0
                elif rule.get("op", "eq") == "eq" and rule.get("value") is not None:
                    todo[rule["attr"]] = rule["value"]
        if sc.kind == "stale" and sc.note in sc.facts:
            todo.setdefault(sc.note, sc.facts[sc.note])     # re-confirming the outdated answer
        if not todo:
            break
        try:
            store.set_attributes(user, todo, source="questionnaire", confirm=tuple(todo))
        except TypeError:
            store.set_attributes(user, todo, source="questionnaire")
        except Exception:
            pass
        history.append(pipeline.scheme_detail(user, entry_id, analyse=False)["status"])
    final = pipeline.scheme_detail(user, entry_id, analyse=False)
    return {"first": first["status"], "final": final["status"], "reason": final["reason_code"], "history": history,
            "unanswered": [q["attribute"] for q in final.get("questionnaire", {}).get("questions", [])]}


# --------------------------------------------------------------------------- main
out_rows = []
with pkg.app.app_context():
    for sdef in gt["schemes"]:
        code = sdef["scheme_code"]
        if codes and code not in codes:
            continue
        r = by_code.get(code)
        if r is None or r.get("status") not in ("ok", "incomplete"):
            out_rows.append({"scheme": code, "kind": "extraction", "error": f"no usable set ({(r or {}).get('status')})"})
            continue
        s = M.Scheme(name=sdef["name"], category=sdef.get("category", ""), is_active=True,
                     **{f: sdef.get(f) or "" for f in FIELDS})
        M.db.session.add(s)
        M.db.session.flush()
        for d in r.get("dynamic_attributes_created") or []:
            if M.AttributeDefinition.query.get(d["id"]) is None:
                M.db.session.add(M.AttributeDefinition(id=d["id"], label=d["label"], data_type=d["data_type"],
                                                       question=d["question"],
                                                       options_json=json.dumps(d.get("options") or []),
                                                       unit=d.get("unit")))
        M.db.session.commit()
        store.refresh_registry(force=True)
        from ymcore import extraction
        row = M.SchemeRequirementSet(scheme_id=s.id, text_hash=extraction.text_hash(s, []), status=r["status"],
                                     requirements_json=json.dumps(r["requirements"]), logic_json=json.dumps(r["logic"]),
                                     documents_json=json.dumps(r.get("documents") or []), review_json="[]",
                                     notes_json=json.dumps(r.get("notes") or {}), summary=r.get("summary") or "",
                                     provider=r.get("provider"), model=r.get("model"))
        M.db.session.add(row)
        M.db.session.commit()
        pipeline.INDEX.invalidate()
        conds, logic, scs = scenarios_for(sdef)
        for sc in scs:
            u = M.User(name="E2E", email=f"e2e_{uuid.uuid4().hex[:10]}@example.com",
                       password_hash=generate_password_hash("x"))
            M.db.session.add(u)
            M.db.session.commit()
            exp = expected_status(logic, sc.truth)
            got = run_scenario(sdef, s.id, r["requirements"], conds, logic, sc, u)
            row_out = {"scheme": code, "kind": sc.kind, "note": sc.note, "expected": exp, **got,
                       "set_status": r["status"]}
            if "final" in got:
                f = got["final"]
                row_out["false_eligible"] = f == "eligible" and exp != "eligible"
                row_out["false_ineligible"] = f == "ineligible" and exp != "ineligible"
                row_out["unresolved"] = f == "possible" and exp != "possible"
                row_out["match"] = f == exp
                if sc.kind in ("conflict", "stale"):
                    # before the conflict/staleness is resolved the engine must not decide on it
                    row_out["premature_decision"] = got["first"] == "eligible"
            out_rows.append(row_out)
        print(code, "scenarios:", len(scs), "mismatches:",
              sum(1 for x in out_rows if x.get("scheme") == code and not x.get("match", True)), flush=True)

summary = {}
for x in out_rows:
    k = x.get("kind")
    s = summary.setdefault(k, {"n": 0, "match": 0, "false_eligible": 0, "false_ineligible": 0, "unresolved": 0,
                               "premature_decision": 0, "errors": 0})
    s["n"] += 1
    if "final" not in x:
        s["errors"] += 1
        continue
    for key in ("match", "false_eligible", "false_ineligible", "unresolved", "premature_decision"):
        s[key] += int(bool(x.get(key)))
tot = {key: sum(v[key] for v in summary.values()) for key in ("n", "match", "false_eligible", "false_ineligible",
                                                               "unresolved", "premature_decision", "errors")}
json.dump({"summary": summary, "total": tot, "rows": out_rows}, open(args.out, "w", encoding="utf-8"), indent=1,
          default=str)
print(json.dumps({"total": tot, "by_kind": summary}, indent=1))
