"""
Analyse the full text of every active scheme into evidence-checked requirement sets.

Usage (from the project root, with the venv active):
    python scripts/build_requirement_sets.py              # everything not analysed yet (resumable)
    python scripts/build_requirement_sets.py --limit 200  # only the first 200 pending schemes
    python scripts/build_requirement_sets.py --force      # re-analyse everything

Runs in rounds until nothing is left: new schemes first, then one retry for each scheme whose
analysis failed once. A scheme whose analysis failed twice is decided from its summary data
plus questions (and labelled as such in the app). Requirement sets are cached per scheme text;
a scheme is re-analysed automatically when its text or structured conditions change.
Needs GEMINI_API_KEY (preferred) and/or NVIDIA_API_KEY in .env.
"""
import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
os.environ.setdefault("YM_WARM_INDEX", "0")


def pending(M, extraction, force_all=False):
    """(never analysed or stale, failed exactly once) for the current scheme texts."""
    rows = {}
    for r in M.SchemeRequirementSet.query.order_by(M.SchemeRequirementSet.id).all():
        rows.setdefault(r.scheme_id, []).append(r)
    new, retry = [], []
    for s in M.Scheme.query.filter(M.Scheme.is_active.is_(True)).order_by(M.Scheme.id).all():
        conds = M.Condition.query.filter_by(scheme_id=s.id).all()
        th = extraction.text_hash(s, conds)
        current = [r for r in rows.get(s.id, []) if r.text_hash == th]
        if force_all:
            new.append(s.id)
        elif any(r.status == "ok" for r in current):
            continue
        elif not current:
            new.append(s.id)
        elif sum(1 for r in current if r.status == "failed") < 2:
            retry.append(s.id)
    return new, retry


def users_first(M, pipeline, ids):
    """Order scheme ids so that schemes still open ('possible', not yet analysed) for real users
    come first — those are the ones people are waiting on."""
    wanted = []
    entries = pipeline.INDEX.ensure()
    from ymcore import store
    for u in M.User.query.all():
        try:
            snap = store.snapshot(u, with_inferences=False)
            if sum(1 for f in snap.facts.values() if f.kind == "explicit") < 3:
                continue
            res = pipeline.classify_all(snap, entries)
            wanted += [r["id"] for r in res["possible"] if r.get("basis") == "pending"]
        except Exception as e:  # one odd profile must not stop the batch
            print(f"  (skipping user {u.id}: {e})")
    first = [i for i in dict.fromkeys(wanted) if i in set(ids)]
    rest = [i for i in ids if i not in set(first)]
    return first, rest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    import app as pkg
    from ymcore import extraction, llm, pipeline
    from ymcore.models import M

    extraction.QUEUE.init_app(pkg.app)
    t0 = time.time()
    for rnd in range(1, 4):
        with pkg.app.app_context():
            if not llm.enabled():
                print("No AI provider configured — set GEMINI_API_KEY or NVIDIA_API_KEY in .env")
                return 1
            new, retry = pending(M, extraction, force_all=args.force and rnd == 1)
            first, new = users_first(M, pipeline, new) if rnd == 1 else ([], new)
            M.db.session.remove()
        if args.limit:
            new, retry = new[:args.limit], retry[:max(0, args.limit - len(new))]
        if not first and not new and not retry:
            break
        print(f"round {rnd}: {len(first)} waiting users' schemes first, then {len(new)} new, {len(retry)} retries",
              flush=True)
        extraction.QUEUE.submit(first, force=args.force)       # queue is FIFO: these run first
        extraction.QUEUE.submit(new, force=args.force)
        extraction.QUEUE.submit(retry, force=True)
        while True:
            st = extraction.QUEUE.status()
            busy = st["queued"] + st["running"]
            print(f"\r  done {st['done']}  failed {st['failed']}  remaining {busy}  ({time.time() - t0:.0f}s)",
                  end="", flush=True)
            if not busy:
                break
            time.sleep(5)
        print(flush=True)
    with pkg.app.app_context():
        RS = M.SchemeRequirementSet
        ok = M.db.session.query(M.db.func.count(M.db.func.distinct(RS.scheme_id))).filter(RS.status == "ok").scalar()
        total = M.Scheme.query.filter(M.Scheme.is_active.is_(True)).count()
        print(f"finished: {ok} of {total} active schemes analysed; {extraction.QUEUE.status()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
