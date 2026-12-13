"""Database integrity + performance measurements for the audit (isolated audit DB only)."""
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

DB = sys.argv[1] if len(sys.argv) > 1 else "instance/audit_test.db"
BASE = "http://127.0.0.1:5057"
REPORT = {}

import sqlite3

c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row


def q(sql, *args):
    return c.execute(sql, args).fetchall()


def one(sql, *args):
    r = q(sql, *args)
    return r[0][0] if r else None


# ------------------------------------------------------------------ integrity
integrity = {}
tables = [r[0] for r in q("select name from sqlite_master where type='table' order by name")]
integrity["tables"] = len(tables)
integrity["row_counts"] = {t: one(f"select count(*) from '{t}'") for t in tables}

integrity["foreign_key_violations"] = [dict(r) for r in q("pragma foreign_key_check")][:20]

integrity["orphan_conditions"] = one(
    "select count(*) from conditions c left join scheme s on s.id=c.scheme_id where s.id is null")
integrity["orphan_user_attributes"] = one(
    "select count(*) from ym_user_attribute a left join user u on u.id=a.user_id where u.id is null")
integrity["orphan_requirement_sets"] = one(
    "select count(*) from ym_scheme_requirements r left join scheme s on s.id=r.scheme_id where s.id is null")

integrity["schemes_total"] = one("select count(*) from scheme")
integrity["schemes_active"] = one("select count(*) from scheme where is_active=1")
integrity["duplicate_scheme_names"] = one(
    "select count(*) from (select lower(trim(name)) t, count(*) n from scheme group by t having n>1)")
integrity["missing_title"] = one("select count(*) from scheme where name is null or trim(name)=''")
integrity["missing_description"] = one("select count(*) from scheme where description is null or trim(description)=''")
integrity["missing_eligibility"] = one("select count(*) from scheme where eligibility is null or trim(eligibility)=''")
integrity["schemes_without_conditions"] = one(
    "select count(*) from scheme s where not exists (select 1 from conditions c where c.scheme_id=s.id)")
integrity["conditions_total"] = one("select count(*) from conditions")
integrity["conditions_blank_field"] = one("select count(*) from conditions where field is null or trim(field)=''")
integrity["conditions_bad_value_json"] = one(
    "select count(*) from conditions where value is not null and json_valid(value)=0")
integrity["pending_schemes"] = one("select count(*) from pending_scheme")
integrity["legacy_user_profile_attributes_rows"] = one("select count(*) from user_profile_attributes")
integrity["attribute_history_rows"] = one("select count(*) from ym_user_attribute_history")
integrity["users"] = one("select count(*) from user")

# legacy column vs v2 store sync for users with both
sync_rows = q("""
 select u.id, u.gender, u.state, u.occupation, u.income
 from user u limit 50""")
mismatch = 0
for r in sync_rows:
    for col in ("gender", "state", "occupation"):
        legacy = r[col]
        if not legacy:
            continue
        live = one("select value_json from ym_user_attribute where user_id=? and attr_id=?", r["id"], col)
        if live is None:
            mismatch += 1
        else:
            try:
                if str(json.loads(live)).lower() != str(legacy).lower():
                    mismatch += 1
            except Exception:
                mismatch += 1
integrity["legacy_vs_v2_mismatches_sampled"] = mismatch
REPORT["integrity"] = integrity

# ------------------------------------------------------------------ security headers / misc
r = requests.get(BASE + "/api/health", timeout=20)
REPORT["headers"] = dict(r.headers)

# ------------------------------------------------------------------ performance
def timed(method, path, session=None, **kw):
    s = session or requests
    t0 = time.perf_counter()
    try:
        rr = s.request(method, BASE + path, timeout=kw.pop("timeout", 180), **kw)
        return (time.perf_counter() - t0) * 1000, rr.status_code
    except Exception as e:
        return (time.perf_counter() - t0) * 1000, type(e).__name__


perf = {}
uid = int(time.time())
email, pw = f"perf_{uid}@example.com", "Str0ngPass!23"
s = requests.Session()
s.post(BASE + "/api/register", json={"name": "Perf", "email": email, "password": pw, "mobile": "9000000002"})
s.post(BASE + "/api/login", json={"email": email, "password": pw})
s.put(BASE + "/api/v2/profile", json={"attributes": {
    "gender": "female", "state": "kerala", "occupation": "farmer", "annual_income": 120000,
    "caste": "obc", "age": 31, "education": "12th pass", "district": "thrissur"}})

single = [
    ("GET", "/api/health", None),
    ("GET", "/api/config", None),
    ("GET", "/api/schemes?limit=20", s),
    ("GET", "/api/schemes/1", s),
    ("GET", "/api/v2/schemes/search?q=scholarship", s),
    ("GET", "/api/v2/profile", s),
    ("GET", "/api/v2/attributes", s),
    ("GET", "/api/v2/matches", s),
    ("POST", "/api/v2/matches", s),
    ("GET", "/api/conditions", None),
]
perf["single_request_ms"] = {}
for method, path, sess in single:
    ms, code = timed(method, path, sess, timeout=180)
    perf["single_request_ms"][f"{method} {path}"] = {"ms": round(ms, 1), "status": code}

# concurrency on a cheap read and on profile read
def worker(i):
    ss = requests.Session()
    ss.post(BASE + "/api/login", json={"email": email, "password": pw})
    return timed("GET", "/api/v2/profile", ss, timeout=60)

concurrency = {}
for level in (1, 5, 10, 25):
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=level) as ex:
        res = list(ex.map(worker, range(level)))
    total = time.perf_counter() - t0
    times = [t for t, _ in res]
    codes = {}
    for _, code in res:
        codes[code] = codes.get(code, 0) + 1
    concurrency[str(level)] = {
        "total_ms": round(total * 1000, 1),
        "mean_ms": round(statistics.mean(times), 1),
        "p95_ms": round(sorted(times)[max(0, int(len(times) * 0.95) - 1)], 1),
        "max_ms": round(max(times), 1),
        "codes": codes,
    }
perf["concurrency_profile_read"] = concurrency
REPORT["performance"] = perf

json.dump(REPORT, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "integrity_perf.json"), "w"),
          indent=1, default=str)
print(json.dumps(REPORT, indent=1, default=str)[:6000])
