"""
Standalone inference for YM-SLM (no external AI service). Scheme units -> requirement set in the exact
format the existing ymcore engine and benchmark scorer use.

    from infer import Extractor
    ex = Extractor("checkpoints/last.pt")
    result = ex.requirement_set(units)          # units: [{"id","section","text"}]

Safety: a unit whose output does not parse, contains REVIEW, or whose least-confident token is below
`min_conf`, makes the whole set INCOMPLETE ("review required" — never eligible in the engine).
"""
from __future__ import annotations

import os
import re

import torch
from tokenizers import Tokenizer

import dsl
from model import Config, YMSLM
from synth import model_input

HERE = os.path.dirname(os.path.abspath(__file__))
ITEM = re.compile(r"^\s*(\(?[a-zA-Z0-9]{1,4}[\).]|[•\-\*·▪●])\s+")
# requirement wording: if the model says "no condition" for such a sentence, a person must review it
STRONG = re.compile(r"\b(must|should|shall|is required to|are required to|needs? to|has to|have to)\b", re.IGNORECASE)
VERSION = "ym-slm-v1"


class Extractor:
    def __init__(self, ckpt=os.path.join(HERE, "checkpoints", "last.pt"), min_conf=0.5, device="cpu", batch=64):
        if os.getenv("YM_SLM_THREADS"):                 # e.g. evaluate with few cores while training runs
            torch.set_num_threads(int(os.environ["YM_SLM_THREADS"]))
        ck = torch.load(ckpt, map_location=device)
        self.cfg = Config(**ck["config"])
        self.model = YMSLM(self.cfg).to(device)
        self.model.load_state_dict(ck["model"])
        self.model.eval()
        self.tok = Tokenizer.from_file(os.path.join(os.path.dirname(ckpt), "tokenizer.json"))
        self.pad, self.bos, self.eos = (self.tok.token_to_id(t) for t in ("<pad>", "<s>", "</s>"))
        self.ext = self.tok.token_to_id("[EXT]")
        self.min_conf, self.device, self.batch = min_conf, device, batch
        self.step = ck.get("step")

    # ---------------------------------------------------------------- unit level
    def predict(self, inputs: list[str]) -> list[dict]:
        out = []
        for j in range(0, len(inputs), self.batch):
            chunk = inputs[j:j + self.batch]
            full = [self.tok.encode(x).ids for x in chunk]
            cut = [len(x) > self.cfg.max_src - 1 for x in full]          # never truncate silently
            ids = [[self.ext] + x[: self.cfg.max_src - 1] for x in full]
            S = max(len(x) for x in ids)
            src = torch.full((len(ids), S), self.pad)
            for i, x in enumerate(ids):
                src[i, :len(x)] = torch.tensor(x)
            toks, probs = self.model.greedy(src.to(self.device), self.bos, self.eos)
            for t, p, was_cut in zip(toks.tolist(), probs.tolist(), cut):
                n = t.index(self.eos) if self.eos in t else len(t)
                text = self.tok.decode(t[:n])
                conf = min(p[:n + 1]) if n + 1 <= len(p) else min(p)
                try:
                    tree = dsl.parse(text)
                except dsl.ParseError as e:
                    tree, err = None, str(e)
                else:
                    err = None
                out.append({"dsl": text, "tree": tree, "conf": round(conf, 4), "error": err, "truncated": was_cut})
        return out

    # ---------------------------------------------------------------- document level
    @staticmethod
    def inputs_for(units):
        """Model inputs with list context: an item following an intro ending in ':' sees the intro."""
        res, intro, intro_sec = [], "", None
        for u in units:
            t = u["text"].strip()
            if intro and ITEM.match(t) and u["section"] == intro_sec:
                res.append(model_input(t, u["section"], intro))
                continue
            intro = t if t.endswith(":") else ""
            intro_sec = u["section"]
            res.append(model_input(t, u["section"]))
        return res

    def analyse(self, units, only_candidates=False):
        """-> (document tree, per-unit predictions, problems)."""
        # document lists are handled by the engine's own document logic (DOC_* requirements), not by the model
        use = [u for u in units if (u.get("candidate", True) or not only_candidates)
               and u.get("section") not in ("documents_required", "name")]
        preds = self.predict(self.inputs_for(use))
        problems, top, group, gsec = [], [], None, None
        for u, p in zip(use, preds):
            p["unit"] = u
            if p["tree"] is None:
                problems.append(f"{u['id']}: unparseable output ({p['error']})")
                continue
            if p.get("truncated"):
                problems.append(f"{u['id']}: sentence longer than the model's input window (not read in full)")
            if p["conf"] < self.min_conf and p["tree"] != ("special", "NONE"):
                problems.append(f"{u['id']}: low confidence ({p['conf']:.2f})")
            t = p["tree"]
            is_item = bool(ITEM.match(u["text"]))
            if group is not None and not (is_item and u["section"] == gsec):
                if group[1]:
                    top.append(group)
                group = None
            if t == ("special", "GROUP_ANY") or t == ("special", "GROUP_ALL"):
                group, gsec = ("any" if t[1] == "GROUP_ANY" else "all", []), u["section"]
                continue
            if t == ("special", "NONE"):
                if u["section"] in ("eligibility", "exclusions") and STRONG.search(u["text"]):
                    problems.append(f"{u['id']}: requirement wording, but the model found no condition")
                continue
            if any(lf == ("special", "REVIEW") for lf in dsl.leaves(t)):
                problems.append(f"{u['id']}: the model marked this condition as unsafe to interpret")
            (group[1] if group is not None else top).append((t, u))
        if group is not None and group[1]:
            top.append(group)
        return top, preds, problems

    def requirement_set(self, units, only_candidates=False) -> dict:
        top, preds, problems = self.analyse(units, only_candidates)
        reqs, items = {}, []
        for entry in top:
            if isinstance(entry[0], str):              # a list group: (op, [(tree, unit), ...])
                sub = [dsl.to_logic(t, u, reqs, problems) for t, u in entry[1]]
                sub = [s for s in sub if s is not None]
                if sub:
                    items.append({"op": entry[0], "items": sub})
            else:
                node = dsl.to_logic(entry[0], entry[1], reqs, problems)
                if node is not None:
                    items.append(node)
        complete = not problems and bool(reqs)
        if not reqs and not problems:
            problems.append("no eligibility condition was found")
        return {"requirements": reqs, "logic": {"op": "all", "items": items}, "status": "ok" if complete else "incomplete",
                "notes": {"version": VERSION, "complete": complete, "incomplete_reasons": problems,
                          "beneficiary_type": "individual", "units_total": len(units)},
                "unit_predictions": [{"unit": p["unit"]["id"], "dsl": p["dsl"], "conf": p["conf"]} for p in preds]}

    def document_tree(self, units):
        """For synthetic documents: the assembled DSL tree (or None when the set would be incomplete)."""
        top, _, problems = self.analyse(units)
        kids = []
        for e in top:
            kids.append((e[0], [t for t, _ in e[1]]) if isinstance(e[0], str) else e[0])
        tree = ("all", kids) if kids else ("special", "NONE")
        return tree, problems
