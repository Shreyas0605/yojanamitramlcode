"""
Select the independent benchmark sample (fixed seed) and write annotation packets.

    python benchmark/select_sample.py   ->  benchmark/sample.json, benchmark/packets/<scheme_id>.md

Strata are computed from surface features only (counts and keyword presence), never from any extractor output.
10 schemes form the development set (may be inspected while improving prompts); 30 form the held-out
evaluation set (never inspected for development).
"""
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from lee.preprocess import load_catalogue, preprocess  # noqa: E402

CAT = os.path.join(os.path.dirname(HERE), "inputs", "catalogue.json.gz")
STRATA = [("simple", 6), ("long_complex", 6), ("exclusions", 6), ("exceptions", 6), ("nested_or", 6),
          ("custom_requirements", 5), ("ambiguous", 5)]
RX = {"or": re.compile(r"(?i)\b(either|or|any one of|any of the following|at least one)\b"),
      "exc": re.compile(r"(?i)\b(unless|except|relax|exempt|provided that|however|in case of)\b"),
      "amb": re.compile(r"(?i)(as per (the )?(norms|rules|guidelines)|prescribed|as notified|from time to time|as decided|as may be)"),
      "custom": re.compile(r"(?i)(licen[cs]e|registered|member of|cooperative|udyam|self[- ]help|\bshg\b|experience|certificate of|trained)")}


def features(s):
    el = [x for x in s.statements if x.section in ("eligibility", "exclusions", "target_audience")]
    t = " ".join(x.text for x in el)
    return {"n": len(el), "excl": any(x.section == "exclusions" for x in s.statements),
            "or": bool(RX["or"].search(t)), "exc": bool(RX["exc"].search(t)), "amb": bool(RX["amb"].search(t)),
            "custom": len(RX["custom"].findall(t)) >= 2}


def stratum_ok(name, f):
    return {"simple": 1 <= f["n"] <= 3 and not f["or"] and not f["exc"],
            "long_complex": f["n"] >= 10,
            "exclusions": f["excl"] and 2 <= f["n"] <= 14,
            "exceptions": f["exc"] and 2 <= f["n"] <= 14,
            "nested_or": f["or"] and 4 <= f["n"] <= 14,
            "custom_requirements": f["custom"] and 2 <= f["n"] <= 14,
            "ambiguous": f["amb"] and 2 <= f["n"] <= 14}[name]


def packet(s, stratum, split):
    L = [f"# Scheme {s.scheme_id}: {s.name}", "", f"Stratum: {stratum} | split: {split}", "",
         "Numbered statements (S-ids are fixed; cite them in your annotation). Section in brackets.", ""]
    for st in s.statements:
        dup = f" (duplicate of {st.duplicate_of})" if st.duplicate_of else ""
        L.append(f"- **{st.id}** [{st.section}]{dup}: {st.text}")
    return "\n".join(L) + "\n"


def main():
    schemes, h = load_catalogue(CAT)
    rng = random.Random(2026)
    order = list(range(len(schemes)))
    rng.shuffle(order)
    chosen, used = [], set()
    for name, k in STRATA:
        got = 0
        for i in order:
            r = schemes[i]
            if r["id"] in used or r.get("is_active") in (0, False):
                continue
            s = preprocess(r)
            if stratum_ok(name, features(s)):
                chosen.append((r["id"], name))
                used.add(r["id"])
                got += 1
                if got == k:
                    break
    # development set: the first 2 of the first 5 strata (10); everything else is held-out evaluation
    dev = set()
    for name, _ in STRATA[:5]:
        dev |= {sid for sid, st in chosen if st == name}.__class__(list(sid for sid, st in chosen if st == name)[:2])
    sample = [{"scheme_id": sid, "stratum": st, "split": "dev" if sid in dev else "eval"} for sid, st in chosen]
    os.makedirs(os.path.join(HERE, "packets"), exist_ok=True)
    by_id = {r["id"]: r for r in schemes}
    for x in sample:
        s = preprocess(by_id[x["scheme_id"]])
        open(os.path.join(HERE, "packets", f"{x['scheme_id']}.md"), "w", encoding="utf-8").write(packet(s, x["stratum"], x["split"]))
    json.dump({"catalogue_sha256": h, "seed": 2026, "sample": sample}, open(os.path.join(HERE, "sample.json"), "w"), indent=1)
    print(f"{len(sample)} schemes: {sum(x['split'] == 'dev' for x in sample)} dev, {sum(x['split'] == 'eval' for x in sample)} eval")
    for name, k in STRATA:
        print(f"  {name}: {[x['scheme_id'] for x in sample if x['stratum'] == name]}")


if __name__ == "__main__":
    main()
