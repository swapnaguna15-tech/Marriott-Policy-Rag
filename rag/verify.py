"""Claim-level grounding check for an answer drafted from a PolicyResult.

Every sentence must cite at least one returned chunk id, and every number, time
or amount in the sentence must appear in a cited passage.
"""
import re
from rag.contract import PolicyResult

NUM = re.compile(r"\d+(?::\d+)?\s*(?:am|pm)?|\$\d+", re.I)

def verify_answer(answer: str, result: PolicyResult) -> dict:
    text = {p.chunk_id: p.text.lower() for p in result.passages}
    problems = []
    for s in [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", answer) if s.strip()]:
        ids = re.findall(r"\[(kb:[^\]]+)\]", s)
        body = re.sub(r"\[kb:[^\]]+\]", "", s)
        if not ids:
            problems.append({"sentence": s, "issue": "no_citation"}); continue
        unknown = [i for i in ids if i not in text]
        if unknown:
            problems.append({"sentence": s, "issue": f"unknown_citation:{unknown}"}); continue
        cited = " ".join(text[i] for i in ids)
        for n in NUM.findall(body):
            if n.strip().lower() not in cited:
                problems.append({"sentence": s, "issue": f"unsupported_value:{n.strip()}"})
    return {"ok": not problems, "problems": problems}
