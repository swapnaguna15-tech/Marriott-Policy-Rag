"""Evaluate retrieval + grounding on the labelled set.

    python -m eval.run                       # current config, hybrid + rerank
    python -m eval.run --mode dense --no-rerank
    python -m eval.run --threshold 0.35 --no-header --show-misses
"""
from __future__ import annotations
import argparse, json, math
from rag.docs import ROOT, load_config
from rag.service import build, search

def load_set(path=ROOT / "eval" / "policy_qa.jsonl"):
    return [json.loads(l) for l in open(path) if l.strip()]

def evaluate(cfg, mode="hybrid", use_rerank=True, items=None, ix=None):
    ix = ix or build(cfg)
    items = items or load_set()
    rec = ndcg = n_ret = hit1 = 0
    correct_status = grounded_ok = expect_grounded = wrong = abst = abst_ok = 0
    misses = []
    for it in items:
        res, plan, hits = search(it["q"], it.get("brand"), it.get("region"), it.get("tier"),
                                 cfg=cfg, ix=ix, mode=mode, use_rerank=use_rerank, debug=True)
        ranked = []
        for h in hits:
            if h["chunk"].parent_id not in ranked:
                ranked.append(h["chunk"].parent_id)
        ranked = ranked[:cfg["top_n"]]
        gold = set(it["gold"])
        if gold:
            n_ret += 1
            rec += any(g in ranked for g in gold)
            hit1 += bool(ranked) and ranked[0] in gold
            ndcg += sum(1 / math.log2(r + 2) for r, p in enumerate(ranked) if p in gold) / \
                    sum(1 / math.log2(r + 2) for r in range(min(len(gold), cfg["top_n"])))
        cited = {c.chunk_id.rsplit(".", 1)[0] for c in res.citations}
        ok = res.status == it["expect"] and (not gold or bool(gold & cited))
        correct_status += ok
        if it["expect"] == "grounded":
            expect_grounded += 1
            grounded_ok += ok
        if res.status == "grounded" and not (it["expect"] == "grounded" and gold & cited):
            wrong += 1
        if res.status == "abstain":
            abst += 1; abst_ok += it["expect"] == "abstain"
        if not ok:
            misses.append((it["id"], it["expect"], res.status, sorted(cited)[:3]))
    n = len(items)
    return {"n": n, "hit@1": hit1 / max(n_ret, 1), "recall@6": rec / max(n_ret, 1), "nDCG@6": ndcg / max(n_ret, 1),
            "grounded": grounded_ok / max(expect_grounded, 1), "wrong": wrong / n,
            "abstain_prec": abst_ok / max(abst, 1), "status_acc": correct_status / n, "misses": misses}

def fmt(m):
    return (f"hit@1={m['hit@1']:.2f}  recall@6={m['recall@6']:.2f}  nDCG@6={m['nDCG@6']:.2f}  grounded={m['grounded']:.2f}  "
            f"wrong={m['wrong']:.2f}  abstain_prec={m['abstain_prec']:.2f}  status_acc={m['status_acc']:.2f}")

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "bm25", "dense"])
    ap.add_argument("--no-rerank", action="store_true"); ap.add_argument("--no-header", action="store_true")
    ap.add_argument("--threshold", type=float); ap.add_argument("--show-misses", action="store_true")
    a = ap.parse_args(argv)
    ov = {}
    if a.no_header: ov["contextual_header"] = False
    if a.threshold is not None: ov["abstain_threshold"] = a.threshold
    cfg = load_config(ov)
    m = evaluate(cfg, a.mode, not a.no_rerank)
    print(f"  {m['n']} questions · mode={a.mode} · rerank={'off' if a.no_rerank else 'on'} · "
          f"header={'off' if a.no_header else 'on'} · T={cfg['abstain_threshold']}")
    print("  " + fmt(m))
    if a.show_misses:
        for x in m["misses"]:
            print(f"    miss {x[0]}: expected {x[1]}, got {x[2]} {x[3]}")

if __name__ == "__main__":
    main()
