"""Hybrid index: BM25 (lexical) + local dense vectors, with metadata pre-filtering.

The dense leg uses a deterministic local embedder (hashed TF-IDF over words, word
bigrams and character trigrams) so the lab runs offline. Swap `LocalEmbedder` for
your approved embedding model; the rest of the pipeline is unchanged.
"""
from __future__ import annotations
import hashlib, math, pickle
from collections import Counter
from datetime import date
import numpy as np
from rag.text import tokens, content

class BM25:
    def __init__(self, docs: list[list[str]], k1=1.2, b=0.75):
        self.k1, self.b, self.docs = k1, b, docs
        self.avg = sum(map(len, docs)) / max(len(docs), 1)
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + .5) / (f + .5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in docs]
    def scores(self, q: list[str], idx: list[int]) -> dict[int, float]:
        out = {}
        for i in idx:
            tf, L, s = self.tf[i], len(self.docs[i]), 0.0
            for t in q:
                if t in tf:
                    s += self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + self.k1 * (1 - self.b + self.b * L / self.avg))
            if s > 0:
                out[i] = s
        return out

class LocalEmbedder:
    DIM = 4096
    def _feats(self, text):
        w = content(text)
        f = w + [f"{a}_{b}" for a, b in zip(w, w[1:])]
        f += [f"#{x[i:i+3]}" for x in w for i in range(max(len(x) - 2, 1))]
        return f
    def _h(self, f):
        return int(hashlib.md5(f.encode()).hexdigest()[:8], 16) % self.DIM
    def fit(self, texts):
        df = Counter(self._h(f) for t in texts for f in set(self._feats(t)))
        n = len(texts)
        self.idf = np.ones(self.DIM)
        for h, c in df.items():
            self.idf[h] = math.log((1 + n) / (1 + c)) + 1
        return self
    def encode(self, texts):
        m = np.zeros((len(texts), self.DIM))
        for r, t in enumerate(texts):
            for f in self._feats(t):
                m[r, self._h(f)] += 1.0 if not f.startswith("#") else 0.3
        m *= self.idf
        return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)

class HybridIndex:
    def __init__(self, chunks, version):
        self.chunks, self.version = chunks, version
        self.bm25 = BM25([tokens(c.text) for c in chunks])
        self.emb = LocalEmbedder().fit([c.text for c in chunks])
        self.vecs = self.emb.encode([c.text for c in chunks])
    def allowed(self, brand=None, region=None, as_of=None, include_archived=False):
        as_of = as_of or date.today().isoformat()
        ok = []
        for i, c in enumerate(self.chunks):
            m = c.meta
            if not include_archived and m.get("status") != "active": continue
            if brand and m["brand"] not in (brand, "ALL"): continue
            if region and m["region"] not in (region, "GLOBAL"): continue
            if m["effective_from"] > as_of: continue
            ok.append(i)
        return ok
    def lexical(self, q, idx, k):
        s = self.bm25.scores(tokens(q), idx)
        return sorted(s, key=lambda i: -s[i])[:k]
    def dense(self, q, idx, k):
        if not idx: return []
        sims = self.vecs[idx] @ self.emb.encode([q])[0]
        order = np.argsort(-sims)[:k]
        return [idx[j] for j in order if sims[j] > 0]
    def save(self, path):
        with open(path, "wb") as f: pickle.dump(self, f)
    @staticmethod
    def load(path):
        with open(path, "rb") as f: return pickle.load(f)
