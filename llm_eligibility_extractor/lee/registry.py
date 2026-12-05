"""
The existing YojanaMitra attribute registry (snapshot in inputs/registry_snapshot.json):
110 standard attributes (ymcore/attributes.py) + custom x_ attributes (ym_attribute_definition).

All standard attributes go into every prompt. The 7,125 custom attributes do not fit, so for each scheme the
most relevant ones are retrieved with BM25 over key + label + question (pure Python, no external service).
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter

_TOK = re.compile(r"[a-z0-9]+")
_STOP = set("the a an of and or to in for be is are must should shall applicant applicants who with by on at as any "
            "from has have whether your you do does is are was were this that their his her its".split())


STATE_WORDS = {"andhra", "arunachal", "assam", "bihar", "chhattisgarh", "goa", "gujarat", "haryana", "himachal", "jharkhand",
               "karnataka", "kerala", "madhya", "maharashtra", "manipur", "meghalaya", "mizoram", "nagaland", "odisha",
               "orissa", "punjab", "rajasthan", "sikkim", "tamil", "telangana", "tripura", "uttar", "uttarakhand", "bengal",
               "delhi", "puducherry", "pondicherry", "chandigarh", "ladakh", "lakshadweep", "jammu", "kashmir", "andaman",
               "dadra", "daman"}


def value_in_key(key: str) -> bool:
    """True when an attribute key encodes a value (a number or a named state) instead of a reusable concept."""
    parts = re.split(r"[^a-z0-9]+", (key or "").lower().replace("new:", ""))
    return any(p.isdigit() or re.search(r"\d", p) for p in parts) or any(p in STATE_WORDS for p in parts)


def toks(s: str) -> list:
    return [t for t in _TOK.findall((s or "").lower().replace("_", " ")) if t not in _STOP and len(t) > 1]


class Registry:
    def __init__(self, path: str):
        d = json.load(open(path, encoding="utf-8"))
        self.standard = {a["key"]: a for a in d["standard_attributes"]}
        self.custom = {a["key"]: a for a in d["custom_attributes"]}
        self.catalogue_sha256 = d.get("catalogue_sha256")
        # custom keys that bake a value into the name (digits, a state) are an anti-pattern from older pipelines:
        # they stay valid references but are never offered as candidates
        self._docs = [(k, toks(f"{k} {a.get('label', '')} {a.get('question', '')}")) for k, a in self.custom.items()
                      if not value_in_key(k)]
        self._df = Counter(t for _, ts in self._docs for t in set(ts))
        self._avg = sum(len(ts) for _, ts in self._docs) / max(1, len(self._docs))

    def status(self, key: str) -> str:
        if key in self.standard:
            return "existing_standard"
        if key in self.custom:
            return "existing_custom"
        return "unknown"

    def get(self, key: str):
        return self.standard.get(key) or self.custom.get(key)

    def retrieve(self, text: str, k: int = 40) -> list:
        """Top-k custom attributes for a scheme's text (BM25)."""
        q = Counter(toks(text))
        n = len(self._docs)
        scores = []
        for key, ts in self._docs:
            if not ts:
                continue
            tf = Counter(ts)
            s = 0.0
            for t, qf in q.items():
                if t not in tf:
                    continue
                idf = math.log(1 + (n - self._df[t] + 0.5) / (self._df[t] + 0.5))
                s += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * len(ts) / self._avg))
            if s > 0:
                scores.append((s, key))
        scores.sort(reverse=True)
        return [self.custom[k] for _, k in scores[:k]]

    def render_standard(self) -> str:
        lines = []
        for a in self.standard.values():
            vals = [v["value"] for v in a.get("values", [])]
            if a["key"] == "state":
                vals_s = "36 states/UTs as snake_case (e.g. tamil_nadu, uttar_pradesh, jammu_and_kashmir)"
            else:
                vals_s = ", ".join(vals[:25])
            lines.append(f"{a['key']} | {a['label']} | {a['data_type']}{(' | unit ' + a['unit']) if a.get('unit') else ''}"
                         f"{(' | values: ' + vals_s) if vals else ''}")
        return "\n".join(lines)

    @staticmethod
    def render_custom(attrs: list) -> str:
        return "\n".join(f"{a['key']} | {a.get('label', '')} | {a.get('data_type', '')}" for a in attrs) or "(none relevant)"
