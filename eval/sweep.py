"""Chunking sweep for one doc_type, everything else held fixed.

    python -m eval.sweep --doc-type loyalty_terms --child 15,40,80 --overlap 0,10
"""
import argparse
from rag.docs import load_config
from eval.run import evaluate

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-type", required=True)
    ap.add_argument("--child", default="15,40,80"); ap.add_argument("--overlap", default="0,10")
    ap.add_argument("--no-header", action="store_true")
    a = ap.parse_args(argv)
    rows = []
    for c in [int(x) for x in a.child.split(",")]:
        for o in [int(x) for x in a.overlap.split(",")]:
            if o >= c: continue
            ov = {"profiles": {a.doc_type: {"child": c, "overlap": o}}}
            if a.no_header: ov["contextual_header"] = False
            cfg = load_config(ov)
            m = evaluate(cfg)
            rows.append((c, o, m))
    best = max(rows, key=lambda r: (r[2]["status_acc"], r[2]["nDCG@6"], -r[2]["wrong"]))
    print(f"  doc_type={a.doc_type}  header={'off' if a.no_header else 'on'}")
    print("  child overlap  hit@1  recall@6  nDCG@6  grounded  wrong  status_acc")
    for c, o, m in rows:
        print(f"  {c:<5} {o:<8} {m['hit@1']:.2f}   {m['recall@6']:.2f}      {m['nDCG@6']:.2f}    {m['grounded']:.2f}      "
              f"{m['wrong']:.2f}   {m['status_acc']:.2f}" + ("  <- best" if (c, o) == best[:2] else ""))

if __name__ == "__main__":
    main()
