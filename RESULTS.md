# M2 take-home results — sguna633

## Step 8 Retrieval comparison (python -m eval.run ...)
T=0.38, contextual header on, 24 labelled questions.

| Configuration | hit@1 | recall@6 | nDCG@6 | grounded | wrong | abstain_prec |
|---|---|---|---|---|---|---|
| dense only, no rerank | 0.79 | 1.00 | 0.91 | 0.94 | 0.04 | 0.80 |
| bm25 only, no rerank | 0.63 | 0.95 | 0.82 | 0.89 | 0.08 | 0.80 |
| hybrid, no rerank | 0.84 | 1.00 | 0.93 | 0.94 | 0.04 | 0.80 |
| hybrid + rerank | 0.89 | 1.00 | 0.94 | 0.94 | 0.04 | 0.80 |

Hybrid + rerank is the working config: best hit@1 and nDCG@6, same grounded / wrong / abstain_prec as hybrid without rerank. BM25 alone under-ranks (hit@1 0.63, wrong 0.08).

## Step 7 Chunking choice for loyalty_terms (python -m eval.sweep ...)
Chosen child / overlap / header: **40 / 10 / on**.

Sweep (`python -m eval.sweep --doc-type loyalty_terms`) marked 40/0 as best (status_acc 0.92, nDCG@6 0.94, wrong 0.04). 40/10 is tied on those three metrics and is the existing profile, so we keep overlap 10 rather than retuning a zero-overlap window. Smaller children (15) drop status_acc to 0.88; larger (80) drop hit@1 to 0.84.

## Step 9 Abstain threshold
Chosen threshold: **0.38**.

From `python -m eval.threshold`:

| T | grounded | wrong | abstain_prec | status_acc |
|---|---|---|---|---|
| 0.30 | 1.00 | 0.08 | 1.00 | 0.92 |
| 0.34 | 0.94 | 0.04 | 0.80 | 0.92 |
| 0.38 | 0.94 | 0.04 | 0.80 | 0.92 |
| 0.42 | 0.89 | 0.04 | 0.67 | 0.88 |

0.30 answers every grounded item but lets wrong through (0.08). 0.42 (the demo default) fails abstain_prec (0.67) and status_acc (0.88). 0.34 and 0.38 both meet abstain_prec >= 0.8, wrong <= 0.05, status_acc >= 0.90; 0.38 is the higher of those two, so we abstain a bit more aggressively without losing status_acc.

## Step 10 Example outputs (paste JSON from python -m rag.ask)
### grounded
Query: `Until what time can a Gold Elite member request late checkout? --region AMER`

```json
{
  "schema_version": "policy_result/v1",
  "status": "grounded",
  "passages": [
    {
      "chunk_id": "kb:loyalty-terms#3.1.0",
      "text": "Gold Elite members may request late checkout until 2:00 pm. Platinum Elite, Titanium Elite and Ambassador Elit...",
      "scope": "ALL · GLOBAL"
    }
  ],
  "citations": [
    {
      "chunk_id": "kb:loyalty-terms#3.1.0",
      "doc_title": "Marriott Bonvoy Programme Terms (synthetic training copy)",
      "section_path": "3 Elite benefits > 3.1 Late checkout",
      "effective_from": "2026-01-01",
      "relevance": 0.979
    }
  ],
  "reason": null,
  "conflicts": [],
  "overrides_applied": [],
  "index_version": "kb-2026.11.2"
}
```

### abstain
Query: `What is the cancellation fee for rate code XYZ9?`

```json
{
  "schema_version": "policy_result/v1",
  "status": "abstain",
  "passages": [],
  "citations": [],
  "reason": "low_relevance",
  "conflicts": [],
  "overrides_applied": [],
  "index_version": "kb-2026.11.2"
}
```

### conflict
Query: `Do I earn points on a stay booked through Expedia? --region EMEA`

```json
{
  "schema_version": "policy_result/v1",
  "status": "conflict",
  "passages": [
    {
      "chunk_id": "kb:loyalty-terms#5.2.0",
      "text": "Stays booked through third-party travel sites (online travel agencies such as Expedia or Booking.com) are not ...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:loyalty-terms-emea-addendum#5.2.0",
      "text": "At participating EMEA properties, stays booked through approved online travel agency partners earn base points...",
      "scope": "ALL · EMEA"
    }
  ],
  "citations": [
    {
      "chunk_id": "kb:loyalty-terms#5.2.0",
      "doc_title": "Marriott Bonvoy Programme Terms (synthetic training copy)",
      "section_path": "5 Earning points > 5.2 Third-party bookings",
      "effective_from": "2026-01-01",
      "relevance": 0.98
    },
    {
      "chunk_id": "kb:loyalty-terms-emea-addendum#5.2.0",
      "doc_title": "Bonvoy EMEA Regional Addendum (synthetic training copy)",
      "section_path": "5 Earning points > 5.2 Third-party bookings",
      "effective_from": "2026-03-01",
      "relevance": 0.972
    }
  ],
  "reason": null,
  "conflicts": [
    [
      "kb:loyalty-terms#5.2",
      "kb:loyalty-terms-emea-addendum#5.2"
    ]
  ],
  "overrides_applied": [],
  "index_version": "kb-2026.11.2"
}
```
