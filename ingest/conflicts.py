"""TAKE-HOME (Step 6): pre-publish conflict scan.

Two ACTIVE documents conflict when they have the same rule-bearing doc_type
(loyalty_terms, brand_standard or rate_policy; FAQ and OpenAPI numbering is not a rule), contain a section
with the same number (e.g. "5.2"), their scopes overlap (one is GLOBAL/ALL or both
are the same region/brand) and the later document does NOT declare that section
in its `overrides:` front-matter key.

Return one tuple per conflict: (section_id_a, section_id_b), where a section id
looks like "loyalty-terms#5.2".
"""
from rag.chunk import sections
from rag.docs import Doc

RULE_TYPES = {"loyalty_terms", "brand_standard", "rate_policy"}


def _scopes_overlap(a: dict, b: dict) -> bool:
    brand_ok = a.get("brand") == b.get("brand") or "ALL" in (a.get("brand"), b.get("brand"))
    region_ok = a.get("region") == b.get("region") or "GLOBAL" in (a.get("region"), b.get("region"))
    return brand_ok and region_ok


def scan_conflicts(docs: list[Doc]) -> list[tuple[str, str]]:
    live = [d for d in docs if d.status == "active" and d.meta.get("doc_type") in RULE_TYPES]
    found: list[tuple[str, str]] = []
    for i, a in enumerate(live):
        a_secs = {num for num, _, _ in sections(a)}
        for b in live[i + 1:]:
            if a.meta.get("doc_type") != b.meta.get("doc_type"):
                continue
            if not _scopes_overlap(a.meta, b.meta):
                continue
            later, earlier = (a, b) if a.meta.get("effective_from", "") >= b.meta.get("effective_from", "") else (b, a)
            declared = {t.strip() for t in later.meta.get("overrides", "").split(",") if t.strip()}
            for num in a_secs & {n for n, _, _ in sections(b)}:
                pair = (f"{earlier.slug}#{num}", f"{later.slug}#{num}")
                if pair[0] in declared:
                    continue
                found.append(pair)
    return found
