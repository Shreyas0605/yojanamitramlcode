"""
Command line:

  python -m lee.cli estimate [--from-run RUN]           token + cost estimate for all schemes (no API calls)
  python -m lee.cli pilot --run-name NAME [--extra 20]  benchmark sample + random extra schemes
  python -m lee.cli run --run-name NAME --ids 1,2,3     specific schemes
  python -m lee.cli run --run-name full --all --approve-full-run [--max-cost-usd 50]
  python -m lee.cli outputs --run-name NAME             (re)build the 11 output files
  python -m lee.cli score --run-name NAME               score against benchmark/gold (dev and eval separately)

Re-running the same command resumes: finished schemes are skipped.
Provider settings: LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, LLM_MAX_CONCURRENCY, LLM_MIN_INTERVAL_S, LLM_MAX_RETRIES ...
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

from . import VERSION
from .pipeline import Context
from .preprocess import load_catalogue, preprocess
from .prompts import SYSTEM_EXTRACT, extraction_prompt
from .providers import PRICES, make, price
from .registry import Registry
from .run import run, run_dir_for, write_config
from .outputs import build

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(HERE, "inputs", "catalogue.json.gz")
REG = os.path.join(HERE, "inputs", "registry_snapshot.json")
SAMPLE = os.path.join(HERE, "benchmark", "sample.json")


def _active(schemes):
    return [s for s in schemes if s.get("is_active") not in (0, False)]


def cmd_estimate(a, schemes, h, reg):
    chars = []
    for s in schemes:
        sch = preprocess(s)
        focus = " ".join(x.text for x in sch.statements if x.section in ("eligibility", "exclusions", "target_audience"))
        chars.append(len(SYSTEM_EXTRACT) + len(extraction_prompt(sch, reg.render_standard(), reg.render_custom(reg.retrieve(focus, 40)))))
    in_tok = sum(chars) / 3.6
    print(f"{len(schemes)} schemes | extraction prompt ~{in_tok / len(schemes):,.0f} input tokens per scheme "
          f"(chars/3.6), {in_tok / 1e6:.1f}M in total for the first call")
    measured = None
    if a.from_run:
        cr = os.path.join(run_dir_for(h, a.from_run), "cost_report.json")
        if os.path.exists(cr):
            measured = json.load(open(cr, encoding="utf-8"))["per_scheme"]
            print(f"measured in {a.from_run}: {measured['calls']:.1f} calls, {measured['input_tokens']:,.0f} input + "
                  f"{measured['output_tokens']:,.0f} output tokens, {measured['latency_s']:.0f} s model time per scheme")
    per_in = measured["input_tokens"] if measured else in_tok / len(schemes) * 1.6
    per_out = measured["output_tokens"] if measured else 6000
    n = len(schemes)
    print(f"\nFull catalogue estimate ({n} schemes): {per_in * n / 1e6:.0f}M input + {per_out * n / 1e6:.0f}M output tokens")
    for (p, m), (pi, po) in PRICES.items():
        print(f"  {p}/{m}: ${(per_in * pi + per_out * po) * n / 1e6:,.0f}" + ("  (free tier; rate-limited)" if pi == 0 else ""))
    if os.getenv("LLM_PRICE_INPUT_PER_MTOK"):
        pi, po = price("custom", "custom")
        print(f"  configured price: ${(per_in * pi + per_out * po) * n / 1e6:,.0f}")


def _ctx(a, h, reg):
    provider = make()
    # the blind reviewer should be a DIFFERENT model; with NVIDIA the default is the larger Nemotron Ultra
    rp = os.getenv("LLM_REVIEW_PROVIDER") or provider.name
    rm = os.getenv("LLM_REVIEW_MODEL") or ("nvidia/nemotron-3-ultra-550b-a55b" if rp == "nvidia" else None)
    review = make(rp, rm)
    rd = run_dir_for(h, a.run_name)
    return Context(provider, reg, rd, review_provider=review, review_mode=a.review, gap_review=not a.no_gap_review), rd


def cmd_run(a, schemes, h, reg, pick):
    ctx, rd = _ctx(a, h, reg)
    write_config(rd, {"command": a.cmd, "ids": [s["id"] for s in pick], "provider": ctx.provider.name,
                      "model": ctx.provider.model, "review_mode": a.review, "version": VERSION})
    res = run(pick, ctx, workers=a.workers, retry_failed=a.retry_failed, max_cost_usd=a.max_cost_usd)
    q, cost = build(rd, reg, h, CAT)
    print(f"done: {res} | outputs in {rd}")
    print(f"quality: {q['status']} | conditions {q['conditions']} | evidence {q['evidence_status']} | "
          f"cost ${cost['total_usd']:.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lee")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("estimate")
    e.add_argument("--from-run")
    for name in ("pilot", "run"):
        p = sub.add_parser(name)
        p.add_argument("--run-name", required=True)
        p.add_argument("--workers", type=int, default=int(os.getenv("LLM_MAX_CONCURRENCY", "4")))
        p.add_argument("--review", choices=("off", "risky", "all"), default="risky")
        p.add_argument("--no-gap-review", action="store_true")
        p.add_argument("--retry-failed", action="store_true")
        p.add_argument("--max-cost-usd", type=float)
        if name == "pilot":
            p.add_argument("--extra", type=int, default=20)
        else:
            p.add_argument("--ids")
            p.add_argument("--all", action="store_true")
            p.add_argument("--approve-full-run", action="store_true")
    o = sub.add_parser("outputs")
    o.add_argument("--run-name", required=True)
    s = sub.add_parser("score")
    s.add_argument("--run-name", required=True)
    a = ap.parse_args(argv)
    schemes, h = load_catalogue(CAT)
    reg = Registry(REG)
    if a.cmd == "estimate":
        return cmd_estimate(a, _active(schemes), h, reg)
    if a.cmd == "outputs":
        q, cost = build(run_dir_for(h, a.run_name), reg, h, CAT)
        print(json.dumps(q["status"]), f"cost ${cost['total_usd']:.2f}")
        return
    if a.cmd == "score":
        sys.path.insert(0, os.path.join(HERE, "benchmark"))
        import score
        return score.main(run_dir_for(h, a.run_name))
    by_id = {s["id"]: s for s in schemes}
    if a.cmd == "pilot":
        sample = [x["scheme_id"] for x in json.load(open(SAMPLE))["sample"]]
        rest = [s["id"] for s in _active(schemes) if s["id"] not in set(sample)]
        extra = random.Random(77).sample(rest, a.extra)
        pick = [by_id[i] for i in sample + extra]
    elif a.all:
        if not a.approve_full_run:
            sys.exit("Refusing the full-catalogue run without --approve-full-run (present the pilot, accuracy and cost first).")
        pick = schemes
    else:
        pick = [by_id[int(i)] for i in (a.ids or "").split(",") if i.strip()]
    cmd_run(a, schemes, h, reg, pick)


if __name__ == "__main__":
    main()
