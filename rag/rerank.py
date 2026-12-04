"""Reranking stage: score (query, passage) pairs, calibrate to 0..1, diversify with MMR.

`PairScorer` is a transparent stand-in for a cross-encoder: it reads the question and
the passage together (term coverage, phrase matches, exact identifiers). Replace it
with your cross-encoder; keep `calibrate` so one abstain threshold stays meaningful.
"""
from __future__ import annotations
import math
from rag.text import content, identifiers

class PairScorer:
    def predict(self, plan, passage_text: str) -> float:
        p = set(content(passage_text))
        best = 0.0
        for q in [plan.original, *plan.rewrites]:
            qt = [t for t in content(q) if len(t) > 2]
            if not qt: continue
            cov = sum(t in p for t in qt) / len(qt)
            bigrams = list(zip(qt, qt[1:]))
            pw = content(passage_text)
            pb = set(zip(pw, pw[1:]))
            bi = sum(b in pb for b in bigrams) / max(len(bigrams), 1)
            best = max(best, 0.75 * cov + 0.25 * bi)
        ids = identifiers(plan.original)
        if ids and not ids <= p:            # an exact code the passage does not contain
            best *= 0.4
        return best

def calibrate(raw: float, a: float = 9.0, b: float = 4.2) -> float:
    """Platt-style logistic. a and b are fitted on the labelled eval set (eval/threshold.py)."""
    return 1 / (1 + math.exp(-(a * raw - b)))

def jac(a, b):
    a, b = set(content(a)), set(content(b))
    return len(a & b) / max(len(a | b), 1)

def mmr(pool, n, lam):
    out = []
    pool = list(pool)
    while pool and len(out) < n:
        best = max(pool, key=lambda h: lam * h["rel"] - (1 - lam) * max([jac(h["chunk"].raw, o["chunk"].raw) for o in out] or [0]))
        out.append(best); pool.remove(best)
    return out

def rerank(plan, hits, top_n=6, lam=0.75, enabled=True):
    scorer = PairScorer()
    for h in hits:
        h["raw"] = scorer.predict(plan, h["chunk"].text)
        h["rel"] = calibrate(h["raw"])
    if not enabled:                       # keep fusion order, still expose rel for abstain
        return hits[:top_n]
    pool = sorted(hits, key=lambda h: -h["rel"])[:20]
    return mmr(pool, top_n, lam)
