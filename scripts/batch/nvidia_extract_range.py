"""Run the isolated, resumable scheme-range extractor through NVIDIA NIM.

Examples:
    py -3.10 -X utf8 scripts/batch/nvidia_extract_range.py --start 354 --end 359 --interval 5

Uses NVIDIA_INTEGRATED_API_KEY when present, otherwise the existing NVIDIA_API_KEY.
"""
from __future__ import annotations

import sys

from gemini_extract_range import main


if __name__ == "__main__":
    if "--provider" not in sys.argv:
        sys.argv[1:1] = ["--provider", "nvidia"]
    raise SystemExit(main())
