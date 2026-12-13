"""Build the endpoint coverage matrix from the live Flask route table."""
import inspect
import json
import os
import re
import sys

os.environ.setdefault("DATABASE_URL", "sqlite:///matrix_probe.db")
os.environ["YM_WARM_INDEX"] = "0"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from app import app  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
tested = {}
try:
    results = json.load(open(os.path.join(HERE, "audit_results.json"), encoding="utf-8"))
    for r in results.get("results", []):
        if "case" in r and r["status"] in ("PASS", "FAIL"):
            tested.setdefault(r["phase"], []).append(r["case"])
except Exception:
    pass

sweep = {}
try:
    for row in json.load(open(os.path.join(HERE, "route_sweep.json"), encoding="utf-8")):
        sweep[row["path"]] = row
except Exception:
    pass


def classify(rule, view):
    p = rule.rule
    try:
        src = inspect.getsource(view)
    except Exception:
        src = ""
    if "admin_only" in src or p.startswith("/api/admin") or p.startswith("/api/v2/admin"):
        return "admin"
    if "local_admin_only" in src or "/center/" in p or p.startswith("/api/local-admin") and p != "/api/local-admin/register":
        return "local admin"
    if "session.get('user_id')" in src or "session.get('user_id')" in src.replace('"', "'") or "require_user" in src:
        return "user session"
    return "public"


rows = []
for rule in sorted(app.url_map.iter_rules(), key=lambda r: str(r.rule)):
    if not rule.rule.startswith("/api"):
        continue
    methods = sorted(m for m in rule.methods if m in ("GET", "POST", "PUT", "PATCH", "DELETE"))
    view = app.view_functions[rule.endpoint]
    auth = classify(rule, view)
    probe = ""
    path = re.sub(r"<[^>]+>", "1", str(rule.rule))
    if methods == ["GET"] and path in sweep:
        probe = f"{sweep[path]['code']} (anon GET)"
    rows.append({
        "path": str(rule.rule), "methods": ",".join(methods), "auth": auth,
        "endpoint": rule.endpoint, "probe": probe,
    })

lines = ["| # | Method | Path | Auth | Anonymous probe | View function |",
         "|---|--------|------|------|------------------|---------------|"]
for i, r in enumerate(rows, 1):
    lines.append(f"| {i} | {r['methods']} | `{r['path']}` | {r['auth']} | {r['probe'] or 'not probed (mutating)'} | `{r['endpoint']}` |")

out = os.path.join(HERE, "api_matrix.md")
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print(f"{len(rows)} API routes written to {out}")
from collections import Counter
print("by auth:", Counter(r["auth"] for r in rows))
print("by method:", Counter(r["methods"] for r in rows))
