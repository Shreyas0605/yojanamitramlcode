"""
Work queue for the agent provider (LLM_PROVIDER=agent): lets Claude Code subagents act as the model.

  python tools/agent_queue.py --dir DIR prepare-blind --ids 1,2,3   queue the blind-review prompts (statements only)
  python tools/agent_queue.py --dir DIR list [--ids ...] [--purpose P | --exclude-purpose P]
  python tools/agent_queue.py --dir DIR show KEY [--out FILE]       system prompt, prompt and JSON schema
  python tools/agent_queue.py --dir DIR answer KEY FILE             validate FILE against the schema, then store it
  python tools/agent_queue.py --dir DIR step --run-name R --ids 1,2  advance these schemes' pipelines as far as the
                                                                    stored answers allow; list what is still pending
  python tools/agent_queue.py --dir DIR wait --ids 1,2              block until no blind_review prompt of these is pending

"step" runs the unchanged LEE pipeline (lee.pipeline.process) with this queue as the model, so several agents can
advance different schemes at once without touching the run's shared files (outputs are built once at the end).

An answer is accepted only if it is valid JSON that passes the stage's JSON Schema (after the same structural
normalisation the pipeline applies); otherwise the errors are printed and nothing is stored.
"""
import argparse
import glob
import gzip
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from jsonschema import Draft202012Validator  # noqa: E402

from lee.pipeline import normalise_structure  # noqa: E402
from lee.preprocess import preprocess  # noqa: E402
from lee.prompts import SYSTEM_BLIND, blind_prompt  # noqa: E402
from lee.providers import AgentProvider, parse_json  # noqa: E402
from lee.schema import BLIND_REVIEW_SCHEMA  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare-blind")
    p.add_argument("--ids", required=True)
    li = sub.add_parser("list")
    li.add_argument("--ids")
    li.add_argument("--purpose")
    li.add_argument("--exclude-purpose")
    sh = sub.add_parser("show")
    sh.add_argument("key")
    sh.add_argument("--out", help="write to this file instead of printing (prompts can be long)")
    an = sub.add_parser("answer")
    an.add_argument("key")
    an.add_argument("file")
    st = sub.add_parser("step")
    st.add_argument("--run-name", required=True)
    st.add_argument("--ids", required=True)
    st.add_argument("--model", default="claude-opus-5-5 via Claude Code subagents")
    wt = sub.add_parser("wait")
    wt.add_argument("--ids", required=True)
    wt.add_argument("--purpose", default="blind_review")
    wt.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args()
    pend, resp = os.path.join(a.dir, "pending"), os.path.join(a.dir, "responses")
    os.makedirs(pend, exist_ok=True)
    os.makedirs(resp, exist_ok=True)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if a.cmd == "prepare-blind":
        cat = {s["id"]: s for s in json.load(gzip.open(os.path.join(HERE, "inputs", "catalogue.json.gz"), "rt", encoding="utf-8"))["schemes"]}
        n = 0
        for sid in [int(x) for x in a.ids.split(",") if x.strip()]:
            user = blind_prompt(preprocess(cat[sid]))
            k = AgentProvider.key("blind_review", SYSTEM_BLIND, user)
            if os.path.exists(os.path.join(resp, f"{k}.json")):
                continue
            json.dump({"key": k, "scheme_id": sid, "purpose": "blind_review", "system": SYSTEM_BLIND, "user": user,
                       "schema": BLIND_REVIEW_SCHEMA}, open(os.path.join(pend, f"{k}.json"), "w", encoding="utf-8"),
                      ensure_ascii=False)
            n += 1
        print(f"queued {n} blind-review prompts")
    elif a.cmd == "list":
        ids = {int(x) for x in a.ids.split(",")} if a.ids else None
        for f in sorted(glob.glob(os.path.join(pend, "*.json"))):
            d = json.load(open(f, encoding="utf-8"))
            if ids is not None and d.get("scheme_id") not in ids:
                continue
            if a.purpose and d["purpose"] != a.purpose or a.exclude_purpose and d["purpose"] == a.exclude_purpose:
                continue
            print(f"{d['key']}  scheme {d.get('scheme_id')}  {d['purpose']}  ({len(d['user'])} chars)")
    elif a.cmd == "show":
        d = json.load(open(os.path.join(pend, f"{a.key}.json"), encoding="utf-8"))
        txt = ("=== SYSTEM\n" + d["system"] + "\n\n=== PROMPT\n" + d["user"] + "\n\n=== JSON SCHEMA (the answer must satisfy it)\n"
               + json.dumps(d["schema"], indent=1))
        if a.out:
            open(a.out, "w", encoding="utf-8").write(txt)
            print(f"wrote {a.out} ({len(txt)} chars, {txt.count(chr(10)) + 1} lines)")
        else:
            print(txt)
    elif a.cmd == "answer":
        pf = os.path.join(pend, f"{a.key}.json")
        d = json.load(open(pf, encoding="utf-8"))
        text = open(a.file, encoding="utf-8").read()
        try:
            obj = normalise_structure(parse_json(text), [])
        except ValueError as e:
            sys.exit(f"REJECTED: not valid JSON: {e}")
        errs = [f"{'/'.join(map(str, e.path)) or '(root)'}: {e.message[:200]}" for e in Draft202012Validator(d["schema"]).iter_errors(obj)][:15]
        if errs:
            sys.exit("REJECTED (fix and answer again):\n- " + "\n- ".join(errs))
        open(os.path.join(resp, f"{a.key}.json"), "w", encoding="utf-8").write(json.dumps(obj, ensure_ascii=False))
        os.remove(pf)
        print(f"accepted {a.key} ({d['purpose']}, scheme {d.get('scheme_id')})")
    elif a.cmd == "step":
        step(a, pend)
    elif a.cmd == "wait":
        ids, t0 = {int(x) for x in a.ids.split(",")}, time.time()
        while True:
            left = [d for d in _pending(pend) if d.get("scheme_id") in ids and d["purpose"] == a.purpose]
            if not left:
                print(f"no {a.purpose} prompt pending for these schemes")
                return
            if time.time() - t0 > a.timeout:
                sys.exit(f"still {len(left)} {a.purpose} prompt(s) pending after {a.timeout}s")
            time.sleep(20)


def _pending(pend):
    out = []
    for f in sorted(glob.glob(os.path.join(pend, "*.json"))):
        try:
            out.append(json.load(open(f, encoding="utf-8")))
        except ValueError:                                  # being written by another process
            pass
    return out


def step(a, pend):
    os.environ["LLM_AGENT_DIR"] = a.dir
    from lee.cli import CAT, REG
    from lee.pipeline import Context
    from lee.preprocess import load_catalogue
    from lee.registry import Registry
    from lee.run import run, run_dir_for
    schemes, h = load_catalogue(CAT)
    by_id = {s["id"]: s for s in schemes}
    ids = [int(x) for x in a.ids.split(",") if x.strip()]
    ext = AgentProvider(model=a.model)
    rev = AgentProvider(model=a.model + " (separate blind-review agent)")
    rd = run_dir_for(h, a.run_name)
    ctx = Context(ext, Registry(REG), rd, review_provider=rev, review_mode="risky", gap_review=True)
    run([by_id[i] for i in ids], ctx, workers=len(ids))
    print("\nSTATUS")
    for i in ids:
        cp = os.path.join(rd, "schemes", f"{i}.json")
        print(f"  scheme {i}: " + (f"FINISHED ({json.load(open(cp, encoding='utf-8'))['extraction_status']})" if os.path.exists(cp) else "in progress"))
    left = [d for d in _pending(pend) if d.get("scheme_id") in set(ids)]
    print("PENDING PROMPTS" + ("" if left else ": none"))
    for d in left:
        who = "  (answered by the separate blind-review agent; do not answer it)" if d["purpose"] == "blind_review" else ""
        print(f"  {d['key']}  scheme {d['scheme_id']}  {d['purpose']}{who}")


if __name__ == "__main__":
    main()
