"""
Analyse the full text of every active scheme into evidence-checked requirement sets.

Usage (from the project root, with the venv active):
    python scripts/build_requirement_sets.py              # all schemes without a current set
    python scripts/build_requirement_sets.py --limit 200  # only the first 200
    python scripts/build_requirement_sets.py --force      # re-analyse everything

Requirement sets are cached per scheme text; a scheme is re-analysed automatically when its
text or structured conditions change. Without this batch, schemes are analysed lazily when a
user's Find My Matches / scheme details / strict audit needs them.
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    import app as pkg
    from ymcore import extraction, llm
    from ymcore.models import M

    with pkg.app.app_context():
        if not llm.available():
            print("No AI provider available — set GEMINI_API_KEY or NVIDIA_API_KEY in .env")
            return 1
        todo = []
        for s in M.Scheme.query.filter(M.Scheme.is_active.is_(True)).order_by(M.Scheme.id).all():
            row = extraction.latest_set(s.id)
            conds = M.Condition.query.filter_by(scheme_id=s.id).all()
            if args.force or row is None or row.status != "ok" or row.text_hash != extraction.text_hash(s, conds):
                todo.append(s.id)
        if args.limit:
            todo = todo[:args.limit]
        print(f"{len(todo)} schemes to analyse")
        extraction.QUEUE.init_app(pkg.app)
        extraction.QUEUE.submit(todo)
        t0 = time.time()
        while True:
            st = extraction.QUEUE.status()
            busy = st["queued"] + st["running"]
            print(f"\r  done {st['done']}  failed {st['failed']}  remaining {busy}  ({time.time() - t0:.0f}s)", end="", flush=True)
            if not busy:
                break
            time.sleep(5)
        print("\nfinished:", extraction.QUEUE.status())
        return 0


if __name__ == "__main__":
    sys.exit(main())
