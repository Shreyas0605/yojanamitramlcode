"""Validate the shipped deliverable. Exit status is the check: 1 if any hard failure.

Reads output/conditions_final.json (the artifact we ship), not the raw checkpoints, so a
record that is malformed on the way in cannot pass on the way out.

Hard failures:
  - a relevant scheme (of the 1,115) has no extraction, or the deliverable is missing a scheme
  - a requirement missing condition_text / evidence / category / kind / section / operator
  - a requirement id does not match its key
  - a value outside a documented vocabulary (section, operator, kind, confidence), a
    non-boolean mandatory/negate, or an empty free tag (category, subject, nature)
  - a logic root or node that is not a tree node {op, items}, an op outside all/any/not,
    "not" without exactly one child, a leaf that is not a requirement id, a reference to an
    unknown id, or a requirement not reachable from the tree
  - a duplicate scheme id, or a scope outside the two classes
Soft warnings (reported, not failing):
  - zero requirements (allowed when the scheme text says there are none)
  - evidence text not found in the source (quote drift)
"""

import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL = os.environ.get("CONDITIONS_FILE") or os.path.join(BASE, "output", "conditions_final.json")
WORK = os.path.join(BASE, "output", "work_records.json")

REQUIRED_FIELDS = ("condition_text", "evidence", "category", "kind", "subject",
                   "mandatory", "section", "operator")

SECTIONS = {"eligibility", "exclusions", "documents_required", "benefits", "application_process"}
OPERATORS = {"eq", "ne", "gte", "lte", "gt", "lt", "in", "not_in", "is_true", "is_false", "between"}
KINDS = {"inclusion", "restriction", "exclusion"}
CONFIDENCE = {"high", "medium", "low"}
SCOPES = {"karnataka_specific", "central", "central_applicable_to_karnataka"}
NO_CONDITION_RE = re.compile(r"no (specific )?eligibility|open to all|no conditions|anyone can apply")


def supported_in(evidence, source_tokens):
    ev = re.findall(r"[a-z0-9]+", str(evidence or "").lower())
    if not ev:
        return False
    sizes = [len(ev)] + [n for n in (10, 6, 3, 2) if n < len(ev)]
    for size in sizes:
        probe = ev[:size]
        n = len(probe)
        if not n:
            continue
        for i in range(len(source_tokens) - n + 1):
            if source_tokens[i:i + n] == probe:
                return True
    return False


def normalise(s):
    """Compare on words only: source text has bullets and typographic punctuation."""
    return " ".join(re.findall(r"[a-z0-9]+", str(s or "").lower()))


def check_tree(logic, reqs, hard, sid):
    """Return the requirement ids the tree references, or None when it is not a tree."""
    if not isinstance(logic, dict):
        hard.append((sid, f"logic root is {type(logic).__name__}, not a tree node"))
        return None
    ids, ok, stack, seen_nodes = set(), True, [logic], 0
    while stack:
        node = stack.pop()
        seen_nodes += 1
        if isinstance(node, str):
            ids.add(node)
            continue
        if not isinstance(node, dict):
            hard.append((sid, f"logic node is {type(node).__name__}, not an id or node"))
            ok = False
            continue
        if node.get("op") not in ("all", "any", "not"):
            hard.append((sid, f"logic op {node.get('op')!r} not in all/any/not"))
            ok = False
            continue
        items = node.get("items")
        if not isinstance(items, list) or (not items and node is not logic):
            hard.append((sid, f"logic {node.get('op')} without a non-empty items list"))
            ok = False
            continue
        if node["op"] == "not" and len(items) != 1:
            hard.append((sid, f"logic not with {len(items)} children"))
            ok = False
        stack.extend(items)
    if seen_nodes > 1000:
        hard.append((sid, f"logic tree has {seen_nodes} nodes; suspected cycle or blow-up"))
        ok = False
    unknown = ids - set(reqs)
    if unknown:
        hard.append((sid, f"logic references unknown ids {sorted(unknown)[:5]}"))
        ok = False
    return ids if ok else None


def main():
    work = {r["scheme_id"]: r for r in json.load(open(WORK, encoding="utf-8"))}
    schemes = json.load(open(FINAL, encoding="utf-8"))

    hard, soft = [], []
    n_req = 0
    valid_trees = 0
    empty = []
    seen_ids = set()

    for s in schemes:
        sid = s.get("scheme_id")
        if sid in seen_ids:
            hard.append((sid, "duplicate scheme id"))
        seen_ids.add(sid)
        if sid not in work:
            hard.append((sid, "scheme not in the relevant list"))
            continue
        if s.get("scope") not in SCOPES:
            hard.append((sid, f"scope {s.get('scope')!r} outside {sorted(SCOPES)}"))

        reqs = s.get("requirements") or {}
        logic = s.get("logic")
        src = work[sid].get("source_text") or {}
        src_tokens = normalise(" ".join(str(v) for v in src.values())).split()

        if not reqs:
            empty.append(sid)
            body = " ".join(str(v) for v in src.values()).lower()
            if not NO_CONDITION_RE.search(body):
                hard.append((sid, "no requirements and the scheme text does not say there are none"))
            if logic is not None:
                hard.append((sid, "no requirements but a logic tree is present"))
            continue

        for rid, r in reqs.items():
            n_req += 1
            for f in REQUIRED_FIELDS:
                if r.get(f) in (None, "", []):
                    hard.append((sid, f"{rid}: missing {f}"))
            if rid != r.get("id"):
                hard.append((sid, f"{rid}: id mismatch ({r.get('id')})"))
            if r.get("section") not in SECTIONS:
                hard.append((sid, f"{rid}: section {r.get('section')!r} not canonical"))
            if r.get("operator") not in OPERATORS:
                hard.append((sid, f"{rid}: operator {r.get('operator')!r} not canonical"))
            if r.get("kind") not in KINDS:
                hard.append((sid, f"{rid}: kind {r.get('kind')!r}"))
            if r.get("confidence") not in CONFIDENCE:
                hard.append((sid, f"{rid}: confidence {r.get('confidence')!r}"))
            if not isinstance(r.get("mandatory"), bool):
                hard.append((sid, f"{rid}: mandatory is not a bool"))
            if not isinstance(r.get("negate"), bool):
                hard.append((sid, f"{rid}: negate is not a bool"))
            for tag in ("category", "subject", "nature"):
                v = r.get(tag)
                if not isinstance(v, str) or not v.strip() or len(v) > 80:
                    hard.append((sid, f"{rid}: {tag} {v!r} is not a usable tag"))
            attr = str(r.get("attribute") or "").strip()
            if not attr or attr.strip("_") in ("condition", "unknown", "other"):
                soft.append((sid, f"{rid}: attribute {r.get('attribute')!r} is a placeholder"))
            if not supported_in(r.get("evidence"), src_tokens):
                soft.append((sid, f"{rid}: evidence not verbatim in source"))

        ids = check_tree(logic, reqs, hard, sid)
        if ids is not None:
            valid_trees += 1
            # rules kept out of the eligibility gate live in their own section lists
            for section, members in (s.get("logic_by_section") or {}).items():
                if section not in SECTIONS:
                    hard.append((sid, f"logic_by_section key {section!r} is not a source section"))
                for rid in members:
                    if rid not in reqs:
                        hard.append((sid, f"logic_by_section references unknown id {rid}"))
                    ids.add(rid)
            orphan = set(reqs) - ids
            if orphan:
                hard.append((sid, f"requirements not in logic tree: {sorted(orphan)[:5]}"))

    missing = sorted(set(work) - seen_ids)

    print(f"relevant schemes: {len(work)}")
    print(f"extractions present: {len(seen_ids & set(work))}")
    print(f"missing: {len(missing)}")
    print(f"requirements total: {n_req}")
    print(f"schemes with a valid logic tree: {valid_trees}")
    print(f"schemes with no conditions (source says none): {len(empty)}")
    print(f"hard failures: {len(hard)}")
    print(f"soft warnings: {len(soft)}")
    if missing[:10]:
        print("first missing ids:", missing[:10])
    for sid, msg in hard[:20]:
        print(f"  HARD {sid}: {msg}")
    for sid, msg in soft[:10]:
        print(f"  soft {sid}: {msg}")

    with open(os.path.join(BASE, "output", "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump({"relevant": len(work), "present": len(seen_ids & set(work)),
                   "missing": missing, "requirements": n_req,
                   "no_conditions": empty,
                   "hard": hard, "soft": soft[:5000]}, f, indent=1, ensure_ascii=False)
    sys.exit(1 if (hard or missing) else 0)


if __name__ == "__main__":
    main()
