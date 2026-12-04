"""Document and metadata quality gate. Run before every index build.

    python -m ingest.gate corpus
    python -m ingest.gate corpus --fail-on pii_detected,missing
"""
from __future__ import annotations
import argparse, json, re, sys
from collections import Counter
from datetime import date
from rag.docs import Doc, load_corpus, ROOT
from rag.text import tokens

REQUIRED = {"brand", "region", "owner", "doc_type", "effective_from"}
DOC_TYPES = {"loyalty_terms", "brand_standard", "rate_policy", "runbook", "openapi", "faq"}
REGIONS = {"GLOBAL", "AMER", "EMEA", "APEC", "CALA"}
PII = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
}
MIN_WORDS = 20
DUP_JACCARD = 0.9

def shingles(text: str, n: int = 5) -> set:
    t = tokens(text)
    return {" ".join(t[i:i + n]) for i in range(max(len(t) - n + 1, 1))}

def jaccard(a: set, b: set) -> float:
    return len(a & b) / max(len(a | b), 1)

def check(doc: Doc) -> list[str]:
    e, m = [], doc.meta
    if miss := REQUIRED - {k for k, v in m.items() if v}:
        e.append(f"missing:{','.join(sorted(miss))}")
    if m.get("doc_type") and m["doc_type"] not in DOC_TYPES:
        e.append("invalid:doc_type")
    if m.get("region") and m["region"] not in REGIONS:
        e.append("invalid:region")
    if m.get("effective_from"):
        try:
            if date.fromisoformat(m["effective_from"]) > date.today():
                e.append("not_yet_effective")
        except ValueError:
            e.append("invalid:effective_from")
    if len(tokens(doc.body)) < MIN_WORDS:
        e.append("bad_extraction")
    if any(p.search(doc.body) for p in PII.values()):
        e.append("pii_detected")
    if not re.search(r"^#{2,3} ", doc.body, re.M):
        e.append("no_headings")
    return e

def gate(docs: list[Doc]) -> list[Doc]:
    for d in docs:
        d.errors = check(d)
        d.status = "rejected" if d.errors else "active"
        if d.meta.get("superseded_by"):
            d.status = "archived"          # kept for audit, excluded by default
    # near-duplicates: keep the canonical (shorter slug, newer date), reject the copy
    live = [d for d in docs if d.status == "active"]
    sh = {d.slug: shingles(d.body) for d in live}
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            if jaccard(sh[a.slug], sh[b.slug]) > DUP_JACCARD:
                loser = max(a, b, key=lambda d: (len(d.slug), d.meta.get("effective_from", "")))
                keeper = a if loser is b else b
                loser.errors.append(f"near_duplicate:{keeper.slug}")
                loser.status = "rejected"
    return docs

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default=str(ROOT / "corpus"))
    ap.add_argument("--fail-on", default="", help="comma list of error prefixes that fail CI")
    a = ap.parse_args(argv)
    docs = gate(load_corpus(a.folder))
    w = max(len(d.slug) for d in docs)
    for d in docs:
        mark = {"active": "PASS", "archived": "ARCHIVED", "rejected": "FAIL"}[d.status]
        print(f"  {mark:<9}{d.slug:<{w + 2}}{', '.join(d.errors) if d.status == 'rejected' else d.meta.get('superseded_by', '') and 'superseded_by:' + d.meta['superseded_by']}")
    c = Counter(d.status for d in docs)
    reasons = Counter(e.split(":")[0] for d in docs if d.status == "rejected" for e in d.errors)
    print(f"\n  pass {c['active']}  archived {c['archived']}  fail {c['rejected']}"
          + (f"  ({', '.join(f'{k} x{v}' for k, v in reasons.items())})" if reasons else ""))
    (ROOT / "index").mkdir(exist_ok=True)
    (ROOT / "index" / "gate_report.json").write_text(json.dumps(
        [{"slug": d.slug, "status": d.status, "errors": d.errors} for d in docs], indent=2))
    blocking = [r for r in a.fail_on.split(",") if r and r in reasons]
    if blocking:
        print(f"  CI: failing on {blocking}")
        sys.exit(1)

if __name__ == "__main__":
    main()
