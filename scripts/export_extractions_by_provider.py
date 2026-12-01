"""Export existing database extraction rows into provider-separated JSONL files.

Run from the repository root after configuring the normal application database:
    python scripts/export_extractions_by_provider.py
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("nvidia", "gemini", "all"), default="all")
    args = parser.parse_args()

    import app as application
    from ymcore.extraction_archive import archive_rows, archive_path
    from ymcore.models import M

    providers = ("nvidia", "gemini") if args.provider == "all" else (args.provider,)
    with application.app.app_context():
        for provider in providers:
            rows = M.SchemeRequirementSet.query.filter_by(provider=provider).order_by(
                M.SchemeRequirementSet.id).all()
            archive_rows(rows)
            destination = archive_path(provider)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.touch(exist_ok=True)
            print(f"{provider}: exported {len(rows)} rows to {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
