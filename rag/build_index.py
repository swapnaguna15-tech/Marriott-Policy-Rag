"""python -m rag.build_index --version kb-2026.11.2"""
import argparse
from rag.docs import ROOT, load_config
from rag.service import build

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--version")
    a = ap.parse_args(argv)
    cfg = load_config()
    ix = build(cfg, a.version)
    (ROOT / "index").mkdir(exist_ok=True)
    ix.save(ROOT / "index" / f"{ix.version}.pkl")
    (ROOT / "index" / "CURRENT").write_text(ix.version)
    docs = len({c.meta["slug"] for c in ix.chunks})
    active = sum(c.meta["status"] == "active" for c in ix.chunks)
    print(f"  indexed {docs} docs -> {len(ix.chunks)} chunks ({active} active, {len(ix.chunks)-active} archived)")
    print(f"  index_version={ix.version}  bm25 + dense({ix.emb.DIM}d)  -> index/CURRENT")

if __name__ == "__main__":
    main()
