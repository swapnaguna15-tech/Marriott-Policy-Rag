# marriott-policy-rag — M2 RAG: Grounded Agents (demo + take-home)

Synthetic Marriott policy corpus, a quality gate, structure-aware chunking, hybrid
retrieval (BM25 + local dense) with reranking, a typed retrieval contract with
citations / abstain / conflict, and `search_policy` exposed as an MCP tool for Cursor.

All documents are synthetic training copies, not real Marriott policy.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests/test_core.py -q                 # 9 passed
python -m ingest.gate corpus                           # quality gate
python -m rag.build_index --version kb-2026.11.2       # gate -> chunk -> index
python -m rag.ask "Do I earn points on a stay booked through Expedia?" --region EMEA
python -m eval.run --show-misses                       # labelled eval (24 questions)
python -m eval.sweep --doc-type loyalty_terms          # chunk size / overlap sweep
python -m eval.threshold                               # abstain threshold sweep
python mcp_smoke.py                                    # MCP server over stdio
./reset-demo.sh                                        # back to the staged demo state
```

| Path | What it is |
|---|---|
| `corpus/` | 16 synthetic docs, 3 deliberately broken (missing metadata, near-duplicate, PII) and 1 superseded |
| `ingest/gate.py` | metadata, freshness, near-duplicate, extraction, PII and structure checks |
| `ingest/conflicts.py` | take-home stub: pre-publish conflict scan |
| `rag/chunk.py` | per-doc_type profiles, contextual headers, stable ids, parent sections |
| `rag/index.py` | BM25 + local dense embedder, metadata pre-filter |
| `rag/query.py`, `rag/rerank.py` | query plan; pair scorer + calibration + MMR |
| `rag/contract.py`, `rag/service.py` | `PolicyResult` contract; search with abstain, conflict and declared overrides |
| `rag/verify.py` | claim-level check: every sentence cited, every value present in a cited passage |
| `mcp_policy/` | FastMCP server: `search_policy`, `verify_answer` (read-only) |
| `.cursor/mcp.json`, `.cursor/rules/` | Cursor wiring and grounding rules |
| `eval/` | labelled set, eval, chunk sweep, threshold sweep |

Stand-ins (so the lab runs offline): the dense leg uses a hashed TF-IDF embedder, the
reranker is a transparent pair scorer, and the query planner is rule-based. Each keeps
the production interface, so you can swap in an approved embedding model, cross-encoder
or small LLM without touching the rest of the pipeline.
