"""
Held-out evaluation on synthetic data (unit level and whole documents).

    python eval_synth.py [checkpoints/last.pt]   -> runs/eval_synth.json

Metrics: parse rate, exact logical match (order-independent), per-structure accuracy, and BEHAVIOURAL checks:
gold and predicted rules are run on generated profiles (boundary values around every threshold + random) and
every profile the prediction calls eligible but the gold rules reject is a FALSE ELIGIBLE. Incomplete
("review required") predictions are never eligible. `test_ood` uses phrasing templates never seen in training.
"""
from __future__ import annotations

import json
import os
import random
import sys
import time

import dsl
from infer import Extractor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def jl(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return [json.loads(x) for x in fh]


def features(target: str) -> list[str]:
    t = dsl.parse(target)
    f = []
    if t[0] == "special":
        return [t[1]]

    def depth(x):
        if x[0] in ("all", "any"):
            return 1 + max(depth(y) for y in x[1])
        if x[0] == "if":
            return 1 + max(depth(x[1]), depth(x[2]))
        return 0
    if "ANY" in target:
        f.append("or")
    if depth(t) >= 2:
        f.append("nested")
    if "IF" in target:
        f.append("conditional")
    if any(s in target for s in ("!=", "NOTIN", "= no")):
        f.append("negation")
    if "COND" in target:
        f.append("subjective")
    if not f:
        f.append("simple")
    return f


def profiles(trees, rng, n=96):
    """Profiles over the attributes used: boundary values around thresholds plus random values."""
    vals = {}
    for t in trees:
        if t is None:
            continue
        for lf in dsl.leaves(t):
            if lf[0] != "cond":
                continue
            _, a, op, v = lf
            typ = dsl.CATALOGUE[a]["type"]
            s = vals.setdefault(a, set())
            if typ == "bool":
                s |= {True, False}
            elif typ in dsl.NUMERIC_TYPES:
                step = 1 if typ == "int" else 0.5
                s |= {v - step, v, v + step, max(0, v * 2), 0}
            else:
                opts = [o["value"] for o in dsl.CATALOGUE[a]["options"]]
                s |= set(opts)
    keys = sorted(vals)
    return [{k: rng.choice(sorted(vals[k], key=str)) for k in keys} for _ in range(n)]


def behaviour(gold, pred, rng, incomplete=False):
    """(false_eligible, false_reject, n) over generated profiles. COND is evaluated both ways."""
    fe = fr = n = 0
    for p in profiles([gold, pred], rng):
        for cv in (True, False):
            g = dsl.evaluate(gold, p, cv)
            if g is None:                      # gold says "review": any non-eligible prediction is right
                g = False
            q = None if (incomplete or pred is None) else dsl.evaluate(pred, p, cv)
            q = bool(q) if q is not None else False      # incomplete / review -> never eligible
            fe += q and not g
            fr += g and not q
            n += 1
    return fe, fr, n


def unit_eval(ex, rows, rng):
    preds = ex.predict([r["input"] for r in rows])
    by_feat, res = {}, {"n": len(rows), "parsed": 0, "exact": 0, "fe": 0, "fr": 0, "checks": 0, "failures": []}
    for r, p in zip(rows, preds):
        res["parsed"] += p["tree"] is not None
        ok = p["tree"] is not None and dsl.same(p["dsl"], r["target"])
        res["exact"] += ok
        gold = dsl.parse(r["target"])
        incomplete = p["tree"] is None or p["conf"] < ex.min_conf
        fe, fr, n = behaviour(gold, p["tree"], rng, incomplete)
        res["fe"] += fe
        res["fr"] += fr
        res["checks"] += n
        for f in features(r["target"]):
            d = by_feat.setdefault(f, [0, 0])
            d[0] += ok
            d[1] += 1
        if not ok and len(res["failures"]) < 60:
            res["failures"].append({"input": r["input"], "expected": r["target"], "got": p["dsl"], "conf": p["conf"],
                                    "false_eligible_profiles": fe})
    res["by_structure"] = {k: {"exact": round(a / b, 4), "n": b} for k, (a, b) in sorted(by_feat.items())}
    res["exact_rate"] = round(res["exact"] / res["n"], 4)
    res["parse_rate"] = round(res["parsed"] / res["n"], 4)
    res["false_eligible_rate"] = round(res["fe"] / max(1, res["checks"]), 5)
    return res


def doc_eval(ex, docs, rng):
    res = {"n": len(docs), "exact": 0, "incomplete": 0, "docs_with_false_eligible": 0, "fe": 0, "checks": 0,
           "long_n": 0, "long_exact": 0, "failures": []}
    for d in docs:
        tree, problems = ex.document_tree(d["units"])
        gold = dsl.parse(d["gold"])
        ok = not problems and dsl.fmt(dsl.canon(tree)) == dsl.fmt(dsl.canon(gold))
        res["exact"] += ok
        res["incomplete"] += bool(problems)
        fe, fr, n = behaviour(gold, tree, rng, incomplete=bool(problems))
        res["fe"] += fe
        res["checks"] += n
        res["docs_with_false_eligible"] += fe > 0
        if d.get("long"):
            res["long_n"] += 1
            res["long_exact"] += ok
        if not ok and len(res["failures"]) < 15:
            res["failures"].append({"doc": d["doc_id"], "units": len(d["units"]), "problems": problems[:5],
                                    "expected": d["gold"][:600], "got": dsl.fmt(tree)[:600], "false_eligible_profiles": fe})
    res["exact_rate"] = round(res["exact"] / res["n"], 4)
    res["false_eligible_rate"] = round(res["fe"] / max(1, res["checks"]), 5)
    return res


def main():
    ckpt = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "checkpoints", "last.pt")
    ex = Extractor(ckpt)
    rng = random.Random(11)
    t0 = time.time()
    out = {"checkpoint": os.path.basename(ckpt), "step": ex.step, "min_conf": ex.min_conf}
    for name in ("synth_test_iid.jsonl", "synth_test_ood.jsonl"):
        out[name.replace(".jsonl", "")] = unit_eval(ex, jl(name), rng)
    for name in ("docs_test_iid.jsonl", "docs_test_ood.jsonl"):
        out[name.replace(".jsonl", "")] = doc_eval(ex, jl(name), rng)
    # consistency: the same inputs twice must give identical outputs (greedy decoding is deterministic)
    sample = [r["input"] for r in jl("synth_test_ood.jsonl")[:200]]
    a, b = ex.predict(sample), ex.predict(sample)
    out["consistency"] = round(sum(x["dsl"] == y["dsl"] for x, y in zip(a, b)) / len(sample), 4)
    out["seconds"] = round(time.time() - t0, 1)
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    path = os.path.join(HERE, "runs", f"eval_synth_step{ex.step}.json")
    json.dump(out, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for k in ("synth_test_iid", "synth_test_ood"):
        r = out[k]
        print(f"{k}: exact {r['exact_rate']:.1%} | parse {r['parse_rate']:.1%} | false-eligible profile rate {r['false_eligible_rate']:.3%}")
    for k in ("docs_test_iid", "docs_test_ood"):
        r = out[k]
        print(f"{k}: exact {r['exact_rate']:.1%} | incomplete {r['incomplete']}/{r['n']} | docs with any false eligible "
              f"{r['docs_with_false_eligible']}/{r['n']} | long docs exact {r['long_exact']}/{r['long_n']}")
    print(f"consistency {out['consistency']:.0%} | {out['seconds']}s -> {path}")


if __name__ == "__main__":
    main()
