"""search(): query plan -> hybrid retrieval -> rerank -> retrieval contract."""
from __future__ import annotations
import uuid
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from rag.contract import Citation, Passage, PolicyResult
from rag.docs import ROOT, load_config, load_corpus
from rag.chunk import chunk
from rag.index import HybridIndex
from rag.query import plan_query
from rag.rerank import rerank
from ingest.gate import gate

def build(cfg: dict, version: str | None = None) -> HybridIndex:
    docs = gate(load_corpus())
    chunks = [c for d in docs if d.status != "rejected" for c in chunk(d, cfg)]
    return HybridIndex(chunks, version or cfg["index_version"])

@lru_cache(maxsize=1)
def current_index() -> HybridIndex:
    cur = ROOT / "index" / "CURRENT"
    if not cur.exists():
        raise SystemExit("No index. Run: python -m rag.build_index")
    return HybridIndex.load(ROOT / "index" / f"{cur.read_text().strip()}.pkl")

def rrf(lists, weights, k_rrf=60):
    score = defaultdict(float)
    for (ranked, w) in zip(lists, weights):
        for rank, i in enumerate(ranked):
            score[i] += w / (k_rrf + rank + 1)
    return sorted(score, key=lambda i: -score[i])

def retrieve(ix, plan, cfg, mode="hybrid"):
    idx = ix.allowed(plan.brand, plan.region, plan.as_of)
    lex_w = cfg["fusion_weights"]["lexical_intents" if plan.intent in ("fee", "rate_change", "cancellation") else "default"]
    lists, weights = [], []
    for q in [plan.original, *plan.rewrites]:
        if mode in ("hybrid", "bm25"):
            lists.append(ix.lexical(q, idx, cfg["k"])); weights.append(lex_w[0])
        if mode in ("hybrid", "dense"):
            lists.append(ix.dense(q, idx, cfg["k"])); weights.append(lex_w[1])
    return [{"i": i, "chunk": ix.chunks[i]} for i in rrf(lists, weights, cfg["rrf_k"])[:cfg["k"]]]

def _overrides(hits):
    """Declared precedence: a regional doc may override named sections of a global doc."""
    dropped = set()
    for h in hits:
        for target in filter(None, h["chunk"].meta.get("overrides", "").split(",")):
            dropped.add(f"kb:{target.strip()}")
    return dropped

def search(query, brand=None, region=None, tier=None, as_of=None, *, cfg=None, ix=None,
           mode="hybrid", use_rerank=True, debug=False):
    cfg = cfg or load_config()
    ix = ix or current_index()
    plan = plan_query(query, brand, region, tier, as_of)
    trace = uuid.uuid4().hex[:12]
    if plan.injection:
        res = PolicyResult(status="abstain", reason="out_of_scope", index_version=ix.version, trace_id=trace)
        return (res, plan, []) if debug else res
    hits = rerank(plan, retrieve(ix, plan, cfg, mode), cfg["top_n"], cfg["mmr_lambda"], use_rerank)
    T = cfg["abstain_threshold"]
    good = [h for h in hits if h["rel"] >= T]
    # small-to-big: one entry per parent section
    seen, parents = set(), []
    for h in good:
        if h["chunk"].parent_id not in seen:
            seen.add(h["chunk"].parent_id); parents.append(h)
    dropped = _overrides(parents)
    applied = [p["chunk"].parent_id for p in parents if p["chunk"].parent_id in dropped]
    parents = [p for p in parents if p["chunk"].parent_id not in dropped]
    if not parents:
        res = PolicyResult(status="abstain", reason="low_relevance", index_version=ix.version, trace_id=trace)
        return (res, plan, hits) if debug else res
    # conflict: same doc_type + section number, overlapping but different scope, no declared precedence
    conflicts = []
    for a in parents:
        for b in parents:
            ma, mb = a["chunk"].meta, b["chunk"].meta
            if (ma["slug"] < mb["slug"] and ma["doc_type"] == mb["doc_type"] and ma["section"] == mb["section"]
                    and (ma["region"], ma["brand"]) != (mb["region"], mb["brand"])
                    and (ma["brand"] == mb["brand"] or "ALL" in (ma["brand"], mb["brand"]))
                    and (ma["region"] == mb["region"] or "GLOBAL" in (ma["region"], mb["region"]))):
                conflicts.append((a["chunk"].parent_id, b["chunk"].parent_id))
    def cite(h):
        c, m = h["chunk"], h["chunk"].meta
        return Citation(chunk_id=c.id, doc_title=m["title"], section_path=m["section_path"],
                        effective_from=m["effective_from"], relevance=round(h["rel"], 3))
    res = PolicyResult(
        status="conflict" if conflicts else "grounded",
        passages=[Passage(chunk_id=h["chunk"].id, text=h["chunk"].parent_text,
                          scope=f"{h['chunk'].meta['brand']} · {h['chunk'].meta['region']}") for h in parents],
        citations=[cite(h) for h in parents], conflicts=conflicts, overrides_applied=applied,
        index_version=ix.version, trace_id=trace)
    return (res, plan, hits) if debug else res
