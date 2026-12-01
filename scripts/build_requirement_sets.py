"""
Analyse the full text of every active scheme into evidence-checked requirement sets.

Usage (from the project root, with the venv active):
    python scripts/build_requirement_sets.py              # everything not analysed yet (resumable)
    python scripts/build_requirement_sets.py --limit 200  # only the first 200 pending schemes
    python scripts/build_requirement_sets.py --range 200-300  # active schemes 200 through 300, inclusive
    python scripts/build_requirement_sets.py --provider nvidia --range 1-100
    python scripts/build_requirement_sets.py --provider gemini --range 200-300
    python scripts/build_requirement_sets.py --provider nvidia --range 1-100 --workers 1 --request-interval 5
    python scripts/build_requirement_sets.py --force      # re-analyse everything
    python scripts/build_requirement_sets.py --dry-run    # only report what would be analysed

Runs in rounds until nothing is left: new schemes first, then one retry for each scheme whose
analysis failed or was incomplete. A scheme without a COMPLETE analysis is never decided
eligible: the app shows it as "review required" / "analysis pending" (its summary data can
show a clear rejection, never a confirmation). Requirement sets are cached per scheme text and
extraction version; a scheme is re-analysed automatically when its text or conditions change.
Needs NVIDIA_API_KEY (and optionally GEMINI_API_KEY / ANTHROPIC_API_KEY) in .env.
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
        elif sum(1 for r in current if r.status in ("failed", "incomplete")) < 2:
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
    ap.add_argument("--range", dest="scheme_range", metavar="START-END",
                    help="1-based inclusive positions in the active-scheme list ordered by scheme ID")
    ap.add_argument("--provider", choices=("nvidia", "gemini"),
                    help="use only this provider; without it, use YM_LLM_ORDER's provider chain")
    ap.add_argument("--workers", type=int, default=1,
                    help="parallel scheme workers (default: 1 to avoid provider request bursts)")
    ap.add_argument("--request-interval", type=float, default=5.0, metavar="SECONDS",
                    help="minimum gap between calls to the selected provider (default: 5 seconds)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.limit < 0:
        ap.error("--limit must be zero (unlimited) or a positive number")
    if args.workers < 1:
        ap.error("--workers must be at least 1")
    if args.request_interval < 0:
        ap.error("--request-interval cannot be negative")
    selected_positions = None
    if args.scheme_range:
        import re
        match = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", args.scheme_range)
        if not match:
            ap.error("--range must look like START-END, for example 200-300")
        start, end = map(int, match.groups())
        if start < 1 or end < start:
            ap.error("--range uses positive 1-based positions and END must be >= START")
        selected_positions = (start, end)
    if args.provider:
        # Set before importing the app/LLM module so every extraction and verifier call
        # uses only the requested provider (no silent fallback to the other vendor).
        os.environ["YM_LLM_ORDER"] = args.provider
    # Set before importing the app/ymcore modules: those values size the worker pool
    # and the global provider-call semaphore at import time.
    os.environ["YM_EXTRACTION_WORKERS"] = str(args.workers)
    os.environ["YM_LLM_CONCURRENCY"] = str(args.workers)
    os.environ["YM_LLM_MIN_INTERVAL"] = str(args.request_interval)

    import app as pkg
    from ymcore import extraction, llm, pipeline
    from ymcore.models import M

    allowed_ids = None
    if selected_positions:
        with pkg.app.app_context():
            active_ids = [sid for (sid,) in M.Scheme.query.filter(M.Scheme.is_active.is_(True))
                          .order_by(M.Scheme.id).with_entities(M.Scheme.id).all()]
        start, end = selected_positions
        allowed_ids = set(active_ids[start - 1:end])
        if not allowed_ids:
            ap.error(f"--range {args.scheme_range} selects no active schemes; active catalog has {len(active_ids)} schemes")
        print(f"Selected active-scheme positions {start}-{min(end, len(active_ids))} "
              f"(scheme IDs {min(allowed_ids)}-{max(allowed_ids)}; {len(allowed_ids)} schemes)", flush=True)

    extraction.QUEUE.init_app(pkg.app)
    t0 = time.time()
    for rnd in range(1, 4):
        with pkg.app.app_context():
            if not llm.enabled():
                print("No AI provider configured — set GEMINI_API_KEY or NVIDIA_API_KEY in .env")
                return 1
            new, retry = pending(M, extraction, force_all=args.force and rnd == 1)
            if allowed_ids is not None:
                new = [sid for sid in new if sid in allowed_ids]
                retry = [sid for sid in retry if sid in allowed_ids]
            first, new = users_first(M, pipeline, new) if rnd == 1 else ([], new)
            M.db.session.remove()
        if args.limit:              # caps the whole round, including the waiting users' schemes
            first = first[:args.limit]
            new = new[:max(0, args.limit - len(first))]
            retry = retry[:max(0, args.limit - len(first) - len(new))]
        if args.dry_run:
            print(f"dry run: {len(first) + len(new)} schemes need a first analysis, {len(retry)} need a retry "
                  f"(extraction version {extraction.EXTRACTION_VERSION}); nothing was changed")
            return 0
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
        cnt = lambda st: M.db.session.query(M.db.func.count(M.db.func.distinct(RS.scheme_id))).filter(  # noqa: E731
            RS.status == st).scalar()
        total = M.Scheme.query.filter(M.Scheme.is_active.is_(True)).count()
        print(f"finished: {cnt('ok')} of {total} active schemes completely analysed, {cnt('incomplete')} incomplete "
              f"(review required), {cnt('failed')} with failed attempts; {extraction.QUEUE.status()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
