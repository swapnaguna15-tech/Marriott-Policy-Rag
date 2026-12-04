"""Tokenisation shared by BM25, the local embedder and the reranker."""
import re

STOP = set("""a an and are as at be by can do does for from has have i if in is it its
my of on or our so that the their them then there these this to was we were what when
where which who will with you your me am i'm im get got keep still they he she any""".split())

def tokens(text: str) -> list[str]:
    out = []
    for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9_\-:.]*[A-Za-z0-9]|[A-Za-z0-9]", text.lower()):
        t = t.strip(".:")
        if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]                      # very light stemming
        out.append(t)
    return out

def content(text: str) -> list[str]:
    return [t for t in tokens(text) if t not in STOP]

def identifiers(text: str) -> set[str]:
    """Code-like tokens that must match exactly (rate codes, ids): XYZ9, ADV14, FLEX."""
    ids = set(re.findall(r"\b[A-Z]{2,}[0-9]+[A-Z0-9]*\b|\b[A-Z0-9]*[0-9]+[A-Z]{2,}\b", text))
    ids |= set(re.findall(r"rate code ([A-Za-z0-9]+)", text, re.I))
    return {i.lower() for i in ids}
