"""Choose the abstain threshold from evidence.  python -m eval.threshold --from 0.30 --to 0.60 --step 0.04"""
import argparse
from rag.docs import load_config
from rag.service import build
from eval.run import evaluate

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="lo", type=float, default=0.30)
    ap.add_argument("--to", dest="hi", type=float, default=0.62)
    ap.add_argument("--step", type=float, default=0.04)
    a = ap.parse_args(argv)
    base = load_config(); ix = build(base)
    print("  T      grounded  wrong  abstain_prec  status_acc")
    t = a.lo
    while t <= a.hi + 1e-9:
        m = evaluate(load_config({"abstain_threshold": round(t, 2)}), ix=ix)
        mark = "  <- current" if abs(t - base["abstain_threshold"]) < 1e-6 else ""
        print(f"  {t:.2f}   {m['grounded']:.2f}      {m['wrong']:.2f}   {m['abstain_prec']:.2f}          {m['status_acc']:.2f}{mark}")
        t += a.step

if __name__ == "__main__":
    main()
