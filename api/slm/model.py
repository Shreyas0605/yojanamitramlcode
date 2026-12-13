"""
YM-SLM: a small encoder-decoder transformer, written here and trained from RANDOM initial weights
(no pretrained parameters anywhere). Pre-LayerNorm, learned positions, tied input/output embeddings.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class Config:
    vocab: int = 8000
    d: int = 256
    heads: int = 4
    enc_layers: int = 4
    dec_layers: int = 4
    ff: int = 1024
    dropout: float = 0.1
    max_src: int = 192
    max_tgt: int = 128
    pad_id: int = 0

    def dict(self):
        return asdict(self)


class MHA(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.h, self.dk = c.heads, c.d // c.heads
        self.q, self.k, self.v, self.o = (nn.Linear(c.d, c.d) for _ in range(4))
        self.drop = c.dropout

    def forward(self, x, mem=None, mask=None, causal=False):
        B, T, D = x.shape
        src = x if mem is None else mem
        q = self.q(x).view(B, T, self.h, self.dk).transpose(1, 2)
        k = self.k(src).view(B, src.size(1), self.h, self.dk).transpose(1, 2)
        v = self.v(src).view(B, src.size(1), self.h, self.dk).transpose(1, 2)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=mask, is_causal=causal and mask is None,
                                           dropout_p=self.drop if self.training else 0.0)
        return self.o(y.transpose(1, 2).reshape(B, T, D))


class FF(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.a, self.b, self.drop = nn.Linear(c.d, c.ff), nn.Linear(c.ff, c.d), nn.Dropout(c.dropout)

    def forward(self, x):
        return self.b(self.drop(F.gelu(self.a(x))))


class EncLayer(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.n1, self.att, self.n2, self.ff, self.drop = nn.LayerNorm(c.d), MHA(c), nn.LayerNorm(c.d), FF(c), nn.Dropout(c.dropout)

    def forward(self, x, mask):
        x = x + self.drop(self.att(self.n1(x), mask=mask))
        return x + self.drop(self.ff(self.n2(x)))


class DecLayer(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.n1, self.self_att = nn.LayerNorm(c.d), MHA(c)
        self.n2, self.cross = nn.LayerNorm(c.d), MHA(c)
        self.n3, self.ff, self.drop = nn.LayerNorm(c.d), FF(c), nn.Dropout(c.dropout)

    def forward(self, y, mem, mem_mask):
        y = y + self.drop(self.self_att(self.n1(y), causal=True))
        y = y + self.drop(self.cross(self.n2(y), mem=mem, mask=mem_mask))
        return y + self.drop(self.ff(self.n3(y)))


class YMSLM(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.c = c
        self.emb = nn.Embedding(c.vocab, c.d, padding_idx=c.pad_id)
        self.pos_src = nn.Embedding(c.max_src, c.d)
        self.pos_tgt = nn.Embedding(c.max_tgt, c.d)
        self.enc = nn.ModuleList(EncLayer(c) for _ in range(c.enc_layers))
        self.dec = nn.ModuleList(DecLayer(c) for _ in range(c.dec_layers))
        self.n_enc, self.n_dec = nn.LayerNorm(c.d), nn.LayerNorm(c.d)
        self.drop = nn.Dropout(c.dropout)
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, std=0.02)
            nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, std=0.02)

    def encode(self, src):
        mask = (src != self.c.pad_id)[:, None, None, :]               # (B,1,1,S) True = attend
        x = self.drop(self.emb(src) * math.sqrt(self.c.d) + self.pos_src(torch.arange(src.size(1), device=src.device)))
        for layer in self.enc:
            x = layer(x, mask)
        return self.n_enc(x), mask

    def decode(self, tgt_in, mem, mem_mask):
        y = self.drop(self.emb(tgt_in) * math.sqrt(self.c.d) + self.pos_tgt(torch.arange(tgt_in.size(1), device=tgt_in.device)))
        for layer in self.dec:
            y = layer(y, mem, mem_mask)
        return self.n_dec(y) @ self.emb.weight.T                       # tied output projection

    def forward(self, src, tgt_in):
        mem, mask = self.encode(src)
        return self.decode(tgt_in, mem, mask)

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    @torch.no_grad()
    def greedy(self, src, bos, eos, max_len=None):
        """Batched greedy decoding (deterministic). Returns token ids and per-token probabilities."""
        self.eval()
        max_len = max_len or self.c.max_tgt
        mem, mask = self.encode(src)
        B = src.size(0)
        out = torch.full((B, 1), bos, dtype=torch.long, device=src.device)
        probs = torch.ones((B, 0), device=src.device)
        done = torch.zeros(B, dtype=torch.bool, device=src.device)
        for _ in range(max_len - 1):
            logits = self.decode(out, mem, mask)[:, -1]
            p = logits.softmax(-1)
            pmax, nxt = p.max(-1)
            nxt = torch.where(done, torch.full_like(nxt, self.c.pad_id), nxt)
            out = torch.cat([out, nxt[:, None]], 1)
            probs = torch.cat([probs, torch.where(done, torch.ones_like(pmax), pmax)[:, None]], 1)
            done |= nxt == eos
            if done.all():
                break
        return out[:, 1:], probs
