"""python -m rag.ask "question" --brand Courtyard --region EMEA --tier "Titanium Elite" """
import argparse, json
from rag.service import search

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("query"); ap.add_argument("--brand"); ap.add_argument("--region")
    ap.add_argument("--tier"); ap.add_argument("--as-of")
    ap.add_argument("--mode", default="hybrid", choices=["hybrid", "bm25", "dense"])
    ap.add_argument("--no-rerank", action="store_true"); ap.add_argument("--plan", action="store_true")
    a = ap.parse_args(argv)
    res, plan, _ = search(a.query, a.brand, a.region, a.tier, a.as_of, mode=a.mode,
                          use_rerank=not a.no_rerank, debug=True)
    if a.plan:
        print("QueryPlan:", plan.model_dump_json(indent=2))
    out = res.model_dump(mode="json")
    for p in out["passages"]:
        p["text"] = p["text"][:110] + ("..." if len(p["text"]) > 110 else "")
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
