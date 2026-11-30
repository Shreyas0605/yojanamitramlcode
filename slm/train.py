"""
Train YM-SLM from random initial weights.

    python train.py --minutes 95                # CPU (this laptop); checkpoints every 15 min
    python train.py --minutes 600 --device cuda # same script on a free Kaggle/Colab GPU

Two objectives in one run (T5-style multitask):
  [EXT] extraction   — synthetic scheme sentences -> YM-DSL rules (labels exact by construction)
  [DEN] denoising    — REAL scheme sentences with masked spans -> the missing spans
                       (teaches the language of real Indian scheme documents; no labels needed)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time

import torch
import torch.nn.functional as F
from tokenizers import Tokenizer, decoders, models, normalizers, pre_tokenizers, trainers

from model import Config, YMSLM

HERE = os.path.dirname(os.path.abspath(__file__))
DATA, CK, RUNS = (os.path.join(HERE, d) for d in ("data", "checkpoints", "runs"))
SPECIAL = ["<pad>", "<s>", "</s>", "<unk>", "[EXT]", "[DEN]"] + [f"<x{i}>" for i in range(16)]
TOK_PATH = os.path.join(CK, "tokenizer.json")


def jl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh]


def real_units(split):
    out = []
    for r in jl(os.path.join(DATA, f"schemes_{split}.jsonl")):
        out += [u["text"] for u in r["units"] if len(u["text"]) > 15]
    return out


def build_tokenizer(vocab):
    tok = Tokenizer(models.BPE(unk_token="<unk>"))
    tok.normalizer = normalizers.NFKC()
    tok.pre_tokenizer = pre_tokenizers.Metaspace()
    tok.decoder = decoders.Metaspace()
    trainer = trainers.BpeTrainer(vocab_size=vocab, special_tokens=SPECIAL, min_frequency=3, show_progress=False)

    def corpus():
        yield from real_units("train")
        for r in jl(os.path.join(DATA, "synth_train.jsonl")):
            yield r["input"]
            yield r["target"]
    tok.train_from_iterator(corpus(), trainer)
    os.makedirs(CK, exist_ok=True)
    tok.save(TOK_PATH)
    return tok


class Data:
    def __init__(self, tok, cfg, train_file="synth_train.jsonl"):
        self.tok, self.cfg = tok, cfg
        self.pad, self.bos, self.eos = (tok.token_to_id(t) for t in ("<pad>", "<s>", "</s>"))
        self.ext_id, self.den_id = tok.token_to_id("[EXT]"), tok.token_to_id("[DEN]")
        self.sent = [tok.token_to_id(f"<x{i}>") for i in range(16)]
        self.ext = self._pairs(jl(os.path.join(DATA, train_file)))
        self.val = self._pairs(jl(os.path.join(DATA, "synth_val.jsonl")))
        self.val_raw = jl(os.path.join(DATA, "synth_val.jsonl"))
        self.den = [e.ids[: 120] for e in tok.encode_batch(real_units("train")) if len(e.ids) >= 6]
        self.den_val = [e.ids[: 120] for e in tok.encode_batch(real_units("val")[:2000]) if len(e.ids) >= 6]

    def src_ids(self, text):
        return [self.ext_id] + self.tok.encode(text).ids[: self.cfg.max_src - 1]

    def _pairs(self, rows):
        srcs = self.tok.encode_batch([r["input"] for r in rows])
        tgts = self.tok.encode_batch([r["target"] for r in rows])
        return [([self.ext_id] + s.ids[: self.cfg.max_src - 1], [self.bos] + t.ids[: self.cfg.max_tgt - 2] + [self.eos])
                for s, t in zip(srcs, tgts)]

    def corrupt(self, ids, rng):
        n = len(ids)
        n_noise = max(1, round(0.15 * n))
        n_spans = max(1, min(15, round(n_noise / 3)))
        starts = sorted(rng.sample(range(n), min(n_spans, n)))
        src, tgt, i, k = [self.den_id], [self.bos], 0, 0
        for s in starts:
            if s < i:
                continue
            ln = max(1, min(n - s, rng.randint(1, 5)))
            src += ids[i:s] + [self.sent[k]]
            tgt += [self.sent[k]] + ids[s:s + ln]
            i, k = s + ln, k + 1
        src += ids[i:]
        return src[: self.cfg.max_src], (tgt + [self.eos])[: self.cfg.max_tgt]

    def batches(self, rng, bs, task):
        pool = self.ext if task == "ext" else self.den
        idx = [rng.randrange(len(pool)) for _ in range(bs * 8)]
        items = [pool[i] for i in idx] if task == "ext" else [self.corrupt(pool[i], rng) for i in idx]
        items.sort(key=lambda x: len(x[0]))                       # length bucketing: little padding
        chunks = [items[j:j + bs] for j in range(0, len(items), bs)]
        rng.shuffle(chunks)
        for ch in chunks:
            yield self.collate(ch)

    def collate(self, items):
        S = max(len(s) for s, _ in items)
        T = max(len(t) for _, t in items)
        src = torch.full((len(items), S), self.pad)
        tgt = torch.full((len(items), T), self.pad)
        for i, (s, t) in enumerate(items):
            src[i, :len(s)] = torch.tensor(s)
            tgt[i, :len(t)] = torch.tensor(t)
        return src, tgt


def loss_fn(model, src, tgt, pad):
    logits = model(src, tgt[:, :-1])
    return F.cross_entropy(logits.reshape(-1, logits.size(-1)), tgt[:, 1:].reshape(-1), ignore_index=pad)


@torch.no_grad()
def evaluate(model, data, device, n_exact=300):
    model.eval()
    rng = random.Random(0)
    vb = data.collate(data.val[:512])
    v_ext = loss_fn(model, vb[0].to(device), vb[1].to(device), data.pad).item()
    db = data.collate([data.corrupt(x, rng) for x in data.den_val[:512]])
    v_den = loss_fn(model, db[0].to(device), db[1].to(device), data.pad).item()
    from dsl import same
    hits = 0
    for j in range(0, n_exact, 100):
        rows = data.val_raw[j:j + 100]
        src = data.collate([(data.src_ids(r["input"]), [0]) for r in rows])[0].to(device)
        out, _ = model.greedy(src, data.bos, data.eos)
        for r, ids in zip(rows, out.tolist()):
            ids = ids[: ids.index(data.eos)] if data.eos in ids else ids
            hits += same(data.tok.decode(ids), r["target"])
    model.train()
    return {"val_loss_ext": round(v_ext, 4), "val_loss_den": round(v_den, 4), "val_exact": round(hits / n_exact, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=95)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=7e-4)
    ap.add_argument("--den-frac", type=float, default=0.25)
    ap.add_argument("--ckpt-minutes", type=float, default=15)
    ap.add_argument("--resume", default="")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--train-file", default="synth_train.jsonl")
    ap.add_argument("--warmup", type=int, default=400)
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    rng = random.Random(a.seed)
    if a.device == "cpu":
        torch.set_num_threads(os.cpu_count() or 4)
    os.makedirs(CK, exist_ok=True)
    os.makedirs(RUNS, exist_ok=True)
    t_tok = time.time()
    tok = Tokenizer.from_file(TOK_PATH) if os.path.exists(TOK_PATH) else build_tokenizer(8000)
    cfg = Config(vocab=tok.get_vocab_size(), pad_id=tok.token_to_id("<pad>"))
    data = Data(tok, cfg, a.train_file)
    model = YMSLM(cfg).to(a.device)
    step0, elapsed0 = 0, 0.0
    if a.resume:
        ck = torch.load(a.resume, map_location=a.device)
        model.load_state_dict(ck["model"])
        step0, elapsed0 = ck["step"], ck["elapsed_min"] * 60
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, betas=(0.9, 0.98), weight_decay=0.01)
    log = open(os.path.join(RUNS, "train_log.jsonl"), "a", encoding="utf-8")
    info = {"event": "start", "params": model.n_params(), "vocab": cfg.vocab, "ext_examples": len(data.ext),
            "den_units": len(data.den), "device": a.device, "minutes": a.minutes, "prep_s": round(time.time() - t_tok, 1),
            "config": cfg.dict(), "args": vars(a)}
    print(json.dumps(info), flush=True)
    log.write(json.dumps(info) + "\n")
    budget = a.minutes * 60
    t0, last_ck, step, run_loss = time.time(), time.time(), step0, {"ext": None, "den": None}
    warm = a.warmup
    model.train()
    while True:
        task = "den" if rng.random() < a.den_frac else "ext"
        for src, tgt in data.batches(rng, a.bs, task):
            el = time.time() - t0
            frac = min(1.0, el / budget)
            lr = a.lr * min(1.0, (step - step0 + 1) / warm) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * frac)))
            for g in opt.param_groups:
                g["lr"] = lr
            loss = loss_fn(model, src.to(a.device), tgt.to(a.device), data.pad)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            step += 1
            rl = run_loss[task]
            run_loss[task] = loss.item() if rl is None else 0.98 * rl + 0.02 * loss.item()
            if step % 100 == 0:
                rec = {"event": "step", "step": step, "min": round((el + elapsed0) / 60, 2), "lr": round(lr, 6),
                       "loss_ext": round(run_loss["ext"] or 0, 4), "loss_den": round(run_loss["den"] or 0, 4)}
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n")
                log.flush()
            done = el >= budget
            if done or time.time() - last_ck >= a.ckpt_minutes * 60:
                ev = evaluate(model, data, a.device)
                mins = round((time.time() - t0 + elapsed0) / 60, 1)
                path = os.path.join(CK, f"ckpt_step{step}.pt")
                torch.save({"model": model.state_dict(), "config": cfg.dict(), "step": step, "elapsed_min": mins, "eval": ev}, path)
                torch.save({"model": model.state_dict(), "config": cfg.dict(), "step": step, "elapsed_min": mins, "eval": ev},
                           os.path.join(CK, "last.pt"))
                rec = {"event": "checkpoint", "step": step, "min": mins, "path": os.path.basename(path), **ev}
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n")
                log.flush()
                last_ck = time.time()
                if done:
                    return


if __name__ == "__main__":
    main()
