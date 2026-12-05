"""FreeLLMAPI CLI for the isolated, resumable scheme-range extractor.

Example:
    py -3.10 -X utf8 scripts/batch/freellmapi_extract_range.py --start 354 --end 354
    py -3.10 -X utf8 scripts/batch/freellmapi_extract_range.py --start 251 --end 500 --interval 5

Set FREELLMAPI_API_KEY in the project .env. The default endpoint and model are
http://127.0.0.1:31415/v1 and ``auto`` respectively.
"""
from __future__ import annotations

import sys

from gemini_extract_range import main


if __name__ == "__main__":
    if "--provider" not in sys.argv:
        sys.argv[1:1] = ["--provider", "freellmapi"]
    raise SystemExit(main())
