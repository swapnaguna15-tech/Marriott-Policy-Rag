"""The retrieval contract every agent depends on (versioned like an API)."""
from __future__ import annotations
from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, model_validator

class Citation(BaseModel):
    chunk_id: str                      # "kb:loyalty-terms#3.1.0"
    doc_title: str
    section_path: str                  # "3 Elite benefits > 3.1 Late checkout"
    effective_from: date
    relevance: float = Field(ge=0, le=1)

class Passage(BaseModel):
    chunk_id: str
    text: str                          # full parent section (small-to-big)
    scope: str                         # "ALL · EMEA"

class PolicyResult(BaseModel):
    schema_version: Literal["policy_result/v1"] = "policy_result/v1"
    status: Literal["grounded", "abstain", "conflict"]
    passages: list[Passage] = Field(default_factory=list, max_length=6)
    citations: list[Citation] = Field(default_factory=list)
    reason: Literal["low_relevance", "out_of_scope", "stale_only", "access_denied", None] = None
    conflicts: list[tuple[str, str]] = Field(default_factory=list)
    overrides_applied: list[str] = Field(default_factory=list)
    index_version: str
    trace_id: str

    @model_validator(mode="after")
    def _rules(self):
        if self.status == "grounded" and not self.citations:
            raise ValueError("grounded requires citations")
        if self.status == "abstain" and self.reason is None:
            raise ValueError("abstain requires a reason")
        if self.status == "conflict" and not self.conflicts:
            raise ValueError("conflict requires the conflicting chunk ids")
        return self
