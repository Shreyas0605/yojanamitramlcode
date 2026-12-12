"""Classify schemes as central (applies in Karnataka and other states) or Karnataka-specific."""

import csv
import json
import os
import re

SRC = "/vercel/sandbox/uploads/e345f869-baa3-4b1c-b5ab-22ab78f8d010/original/schemes.json"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "karnataka")

STATES = {
    "andhra pradesh": "AP", "arunachal pradesh": "AR", "assam": "AS", "bihar": "BR",
    "chhattisgarh": "CG", "chattisgarh": "CG", "goa": "GA", "gujarat": "GJ",
    "haryana": "HR", "himachal pradesh": "HP", "jammu and kashmir": "JK", "jammu & kashmir": "JK",
    "jharkhand": "JH", "karnataka": "KA", "kerala": "KL", "madhya pradesh": "MP",
    "maharashtra": "MH", "manipur": "MN", "meghalaya": "ML", "mizoram": "MZ",
    "nagaland": "NL", "odisha": "OD", "orissa": "OD", "punjab": "PB", "rajasthan": "RJ",
    "sikkim": "SK", "tamil nadu": "TN", "tamilnadu": "TN", "telangana": "TS",
    "tripura": "TR", "uttar pradesh": "UP", "uttarakhand": "UK", "uttaranchal": "UK",
    "west bengal": "WB", "delhi": "DL", "puducherry": "PY", "pondicherry": "PY",
    "chandigarh": "CH", "ladakh": "LA", "andaman and nicobar": "AN", "lakshadweep": "LD",
    "dadra and nagar haveli": "DN", "daman and diu": "DD", "dnh & dd": "DN", "dnh&dd": "DN",
    "dnh and dd": "DN", "dnh": "DN", "dd": "DD",
}
# city / region hints that imply a state (used only when no explicit state word)
CITY_HINTS = {
    "bengaluru": "KA", "bangalore": "KA", "mysuru": "KA", "mysore": "KA", "mangaluru": "KA",
    "hubballi": "KA", "belagavi": "KA", "kalaburagi": "KA", "vijayapura": "KA",
}

PAN = re.compile(
    r"all\s+(the\s+)?states|pan[\s-]?india|entire\s+country|whole\s+country|"
    r"across\s+(the\s+)?country|all\s+over\s+india|throughout\s+the\s+country|"
    r"all\s+indian\s+states|union\s+territor(y|ies)\s+(and|&)\s+states|"
    r"anywhere\s+in\s+india|any\s+state\s+of\s+india"
)
KA_RESIDENT = re.compile(
    r"(resident|domicile|permanent\s+resident|native|bonafide\s+resident)\s+of\s+karnataka|"
    r"karnataka\s+(state\s+)?(resident|domicile)|"
    r"domiciled\s+in\s+karnataka|belong(s|ing)?\s+to\s+karnataka"
)
ANY_RESIDENT = re.compile(
    r"(?:resident|domicile|native|bonafide\s+resident)\s+of\s+(?:the\s+)?(?:union\s+territory\s+of\s+|state\s+of\s+|ut\s+of\s+)?([a-z][a-z&. ]{2,24})"
)

CENTRAL_MARKERS = re.compile(
    r"pradhan\s+mantri|prime\s+minister|national\b|central\s+(government|government\s+scheme|"
    r"sector|sponsored)|ministry\s+of|govt\.?\s+of\s+india|government\s+of\s+india|"
    r"ayushman\s+bharat|\bpm\b|csr|csir|icmr|dst\b|ugc|aicte|nit\b|iit\b|isro|drdo|"
    r"india\s+post|sbi\b|lic\b|epfo|esic|nabard|sidbi|mudra|startup\s+india|skill\s+india|"
    r"digital\s+india|make\s+in\s+india|beti\s+bachao|swachh\s+bharat|jal\s+jeevan|"
    r"national\s+mission"
)


def states_in(text, lexicon):
    text = text.lower()
    found = set()
    for name, code in lexicon.items():
        if re.search(r"\b" + re.escape(name) + r"\b", text):
            found.add(code)
    return found


def parse_codes(raw):
    if raw is None:
        return []
    try:
        val = json.loads(raw) if isinstance(raw, str) else raw
    except (json.JSONDecodeError, TypeError):
        return []
    if isinstance(val, str):
        return [val]
    if isinstance(val, list):
        return [str(v) for v in val if v]
    return []


def residency_states(text):
    """State codes named in a 'resident of X' style clause. Generic wording is ignored."""
    found = set()
    for m in ANY_RESIDENT.finditer(text):
        tail = m.group(1).strip()
        for name, code in STATES.items():
            if tail.startswith(name):
                found.add(code)
                break
    return found


def state_in_scope_position(title, code):
    """True when the state appears as the scheme's scope (e.g. suffix), not as a location."""
    for name, c in STATES.items():
        if c != code:
            continue
        if re.search(r"[-–—:(]\s*" + re.escape(name) + r"\s*\)?\s*$", title):
            return True
        if re.search(r"\b" + re.escape(name) + r"\s*\)?\s*$", title):
            return True
    return False


def classify(rec):
    codes = parse_codes(rec.get("allowed_states"))
    title = (rec.get("name") or "").lower()
    body = " ".join(
        str(rec.get(k) or "")
        for k in ("description", "eligibility", "exclusions", "benefits")
    ).lower()
    # forces named after states are not state scope
    title = re.sub(r"assam\s+rifles", "assamrifles", title)
    body = re.sub(r"assam\s+rifles", "assamrifles", body)
    body = re.sub(r"madras\s+(regiment|engineers|medical)", r"madras\1", body)
    body = body.replace("&amp;", "&")
    title = title.replace("&amp;", "&")

    title_states = states_in(title, STATES)
    body_states = states_in(body, STATES) | states_in(body, CITY_HINTS)
    pan = bool(PAN.search(body)) or bool(PAN.search(title))
    ka_res = bool(KA_RESIDENT.search(body))
    res_states = residency_states(body)

    evidence = {
        "codes": codes,
        "title_states": sorted(title_states),
        "body_states": sorted(body_states),
        "pan_india": pan,
        "karnataka_residency": ka_res,
    }

    # 1. Explicitly Karnataka
    if codes == ["KA"]:
        return "karnataka_specific", "allowed_states=KA", evidence
    if "KA" in title_states and not codes:
        return "karnataka_specific", "Karnataka named in title", evidence
    if ka_res and not pan:
        return "karnataka_specific", "eligibility requires Karnataka residency", evidence
    if codes and "KA" in codes and any(c not in ("KA", "ALL") for c in codes):
        return "karnataka_plus_others", "state list includes KA and others", evidence

    # 2. Tagged pan-India
    if codes == ["ALL"]:
        location_phrasing = bool(re.search(r"study tour|tour of|\bvisit|\btrip\b|excursion", title))
        scoped = [] if location_phrasing else [
            c for c in title_states if c != "KA" and state_in_scope_position(title, c)
        ]
        if scoped:
            return "other_state_specific", "tagged ALL but title scopes it to " + ",".join(sorted(scoped)), evidence
        if title_states - {"KA"}:
            mentioned = sorted(title_states - {"KA"})
            if location_phrasing:
                return "central", "pan-India; " + ",".join(mentioned) + " is a tour/visit location", evidence
            if ka_res:
                return "karnataka_specific", "tagged ALL but text requires Karnataka residency", evidence
            return "other_state_specific", "tagged ALL but title names " + ",".join(mentioned), evidence
        if ka_res:
            return "karnataka_specific", "tagged ALL but text requires Karnataka residency", evidence
        if res_states - {"KA"}:
            return "other_state_specific", "tagged ALL but text requires residency of " + ",".join(sorted(res_states)), evidence
        return "central", "allowed_states=ALL", evidence

    # 3. No state tag: decide from text
    if not codes:
        other = (title_states | body_states) - {"KA"}
        if "KA" in title_states:
            return "karnataka_specific", "Karnataka named in title", evidence
        if pan and not other:
            return "central", "text says pan-India, no state restriction", evidence
        if "KA" in body_states and not other:
            return "karnataka_specific", "no state tag; body names Karnataka only", evidence
        if not other and not title_states:
            if CENTRAL_MARKERS.search(title) or CENTRAL_MARKERS.search(body[:1200]):
                return "central", "no state tag; central markers in text", evidence
            return "central_unconfirmed", "no state tag, no state named; central by default", evidence
        if "KA" in body_states and pan:
            return "central", "pan-India wording with Karnataka mention", evidence
        return "other_state_specific", "no tag; text names " + ",".join(sorted(other)), evidence

    # 4. Single non-KA state tag
    if len(codes) == 1 and codes[0] != "KA":
        if "KA" in title_states or ka_res:
            return "review_karnataka_conflict", "tagged " + codes[0] + " but Karnataka appears as requirement", evidence
        return "other_state_specific", "allowed_states=" + codes[0], evidence

    # 5. Multi-state, no ALL
    return "other_state_specific", "allowed_states=" + ",".join(codes), evidence


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(SRC, encoding="utf-8") as f:
        schemes = json.load(f)

    rows = []
    counts = {}
    for rec in schemes:
        cat, reason, ev = classify(rec)
        counts[cat] = counts.get(cat, 0) + 1
        name = rec.get("name") or ""
        central_name = bool(CENTRAL_MARKERS.search(name.lower()))
        rows.append({
            "id": rec.get("id"),
            "name": name,
            "category": rec.get("category"),
            "target_audience": rec.get("target_audience"),
            "allowed_states": rec.get("allowed_states"),
            "classification": cat,
            "central_scheme_name": "yes" if central_name else "no",
            "reason": reason,
            "states_in_title": ";".join(ev["title_states"]),
            "states_in_body": ";".join(ev["body_states"]),
            "pan_india_wording": ev["pan_india"],
            "application_link": rec.get("application_link"),
        })

    fields = list(rows[0].keys())
    groups = {
        "central_applicable_to_karnataka": lambda r: r["classification"] in ("central",),
        "central_unconfirmed_no_state_tag": lambda r: r["classification"] == "central_unconfirmed",
        "karnataka_specific": lambda r: r["classification"] in ("karnataka_specific", "karnataka_plus_others"),
        "needs_manual_review": lambda r: r["classification"] == "review_karnataka_conflict",
        "other_states_only": lambda r: r["classification"] == "other_state_specific",
    }
    written = {}
    for fname, pred in groups.items():
        sel = [r for r in rows if pred(r)]
        path = os.path.join(OUT, fname + ".csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(sel)
        written[fname] = len(sel)

    with open(os.path.join(OUT, "all_schemes_classified.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)

    combined = [r for r in rows if r["classification"] in ("central", "karnataka_specific", "karnataka_plus_others")]
    with open(os.path.join(OUT, "karnataka_relevant_schemes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(combined)

    print(json.dumps({"counts": counts, "files": written, "combined": len(combined)}, indent=2))


if __name__ == "__main__":
    main()
