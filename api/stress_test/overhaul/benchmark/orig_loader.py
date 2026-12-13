"""Load the ORIGINAL 30-scheme ground truth.

The file is expected at stress_test/EXTRACTION_GROUND_TRUTH.json. In this checkout it only exists
inside stress_test/YojanaMitra_Extraction_Stress_Test_Deliverables.zip, so we fall back to reading
that single member from the archive (in memory; nothing else in the archive is read or extracted).
An explicit path can be given through the ORIGINAL_GT environment variable.
"""
import json
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLAIN = ROOT / "stress_test" / "EXTRACTION_GROUND_TRUTH.json"
ZIP = ROOT / "stress_test" / "YojanaMitra_Extraction_Stress_Test_Deliverables.zip"
MEMBER_SUFFIX = "EXTRACTION_GROUND_TRUTH.json"


def load_original():
    env = os.environ.get("ORIGINAL_GT")
    if env:
        return json.loads(Path(env).read_text(encoding="utf-8")), env
    if PLAIN.exists():
        return json.loads(PLAIN.read_text(encoding="utf-8")), str(PLAIN)
    with zipfile.ZipFile(ZIP) as zf:
        member = next(n for n in zf.namelist() if n.endswith(MEMBER_SUFFIX))
        return json.loads(zf.read(member).decode("utf-8")), f"{ZIP}!{member}"
