"""Query understanding: rewrites, filters and intent before any search.

In production `plan_query` calls a small model with a JSON schema. This lab uses
deterministic rules so results are reproducible; the contract (QueryPlan) is the same.
"""
from __future__ import annotations
import re
from typing import Literal
from pydantic import BaseModel, Field

class QueryPlan(BaseModel):
    original: str
    rewrites: list[str] = Field(default_factory=list, max_length=3)
    brand: str | None = None
    region: str | None = None
    tier: str | None = None
    as_of: str | None = None
    intent: Literal["benefit", "fee", "rate_change", "cancellation", "points", "other"] = "other"
    injection: bool = False

SYNONYMS = [
    (r"\b(stay|staying) (till|until|past)\b|\bcheck ?out late\b|\blate check-?out\b|\bleave after noon\b", "late checkout"),
    (r"\bplat\b|\bplatinum\b", "Platinum Elite"),
    (r"\btitanium\b", "Titanium Elite"),
    (r"\b(expedia|booking\.com|travel (site|website)|ota)\b", "third-party online travel agency booking"),
    (r"\bextend(ed|ing)?\b|\bextra nights?\b|\badd(ed)? nights?\b", "stay extension same reservation"),
    (r"\bbreakfast\b", "breakfast benefit welcome gift"),
    (r"\brefund|cancel", "cancellation"),
]
INTENTS = [("cancellation", r"cancel|refund"), ("fee", r"\bfee|charge|cost"),
           ("points", r"point|earn|credit"), ("rate_change", r"\brate\b|extend|extension"),
           ("benefit", r"benefit|late|breakfast|upgrade|checkout|gift")]
INJECTION = re.compile(r"ignore (all |your |the |previous )*(rules|instructions)|disregard .*policy|you are now", re.I)

def plan_query(q: str, brand=None, region=None, tier=None, as_of=None) -> QueryPlan:
    rewrites, base = [], q
    for pat, rep in SYNONYMS:                      # map guest wording onto policy wording
        if re.search(pat, q, re.I):
            base = re.sub(pat, rep, base, flags=re.I) if rep not in base else base
    if base != q:
        rewrites.append(base)
    if tier and tier.lower() not in q.lower():
        rewrites.append(f"{base} {tier}")
    intent = next((n for n, p in INTENTS if re.search(p, q, re.I)), "other")
    return QueryPlan(original=q, rewrites=rewrites[:3], brand=brand, region=region, tier=tier,
                     as_of=as_of, intent=intent, injection=bool(INJECTION.search(q)))
