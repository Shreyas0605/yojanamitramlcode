"""Route sweep: unauthenticated GET pass over every registered GET /api route."""
import json, os, re, sys, time
import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5057"
HERE = os.path.dirname(os.path.abspath(__file__))
routes = json.load(open(os.path.join(HERE, "routes.json"), encoding="utf-8"))
s = requests.Session()
rows = []

for rule in routes:
    if rule["methods"] != ["GET"]:
        continue
    path = re.sub(r"<[^>]+>", "1", rule["rule"])
    last = None
    for attempt in range(3):
        t0 = time.time()
        try:
            r = s.get(BASE + path, timeout=60)
            rows.append({"path": path, "code": r.status_code, "ms": int((time.time()-t0)*1000),
                         "len": len(r.content), "snippet": r.text[:120]})
            break
        except Exception as e:
            last = e
            time.sleep(1.5)
    else:
        rows.append({"path": path, "code": None, "ms": None, "error": f"{type(last).__name__}: {last}"})

out = os.path.join(HERE, "route_sweep.json")
json.dump(rows, open(out, "w", encoding="utf-8"), indent=1)
from collections import Counter
c = Counter(r["code"] for r in rows)
print("routes:", len(rows), "status counts:", dict(sorted(c.items(), key=lambda x: str(x[0]))))
print("5xx / no-response:")
for r in rows:
    if r["code"] is None or r["code"] >= 500:
        print(" ", r["code"], r["path"], r.get("error", "")[:120], r.get("snippet", "")[:80])
