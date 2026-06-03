from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class EvidenceCitation(BaseModel):
    citation_id: str = Field(min_length=1, max_length=64)
    source_document_id: str | None = None
    chunk_id: str | None = None
    source_domain: str = Field(min_length=1, max_length=255)
    doc_type: str | None = Field(default=None, max_length=64)
    doc_year: int | None = None
    excerpt: str = Field(min_length=1, max_length=4000)
    score: float | None = None
    evidence_type: Literal["internal_rag", "research_web"] = "internal_rag"


class EvidencePack(BaseModel):
    symbol: str = Field(min_length=1, max_length=24)
    generated_at: datetime
    deterministic: dict
    coverage: dict
    factors: dict
    flags: dict
    citations: list[EvidenceCitation]


class ReportFactor(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    detail: str = Field(min_length=1, max_length=1200)
    citation_ids: list[str] = Field(default_factory=list)


class ReportOutput(BaseModel):
    recommendation: Literal[
        "ACHETER",
        "ACHAT_PRUDENT",
        "ATTENDRE",
        "NE_PAS_ACHETER",
        "DONNEES_INSUFFISANTES",
    ]
    score_global: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)
    positive_factors: list[ReportFactor] = Field(default_factory=list, max_length=3)
    risks: list[ReportFactor] = Field(default_factory=list, max_length=3)
    limitations: list[str] = Field(default_factory=list, max_length=8)
    factor_scores: dict[str, float] = Field(default_factory=dict)
    citations: list[EvidenceCitation] = Field(default_factory=list)
    model_metadata: dict = Field(default_factory=dict)
    disclaimers: list[str] = Field(default_factory=list, max_length=4)

    @model_validator(mode="after")
    def enforce_required_sections(self) -> "ReportOutput":
        if not self.limitations:
            raise ValueError("limitations section cannot be empty")
        if not self.citations:
            raise ValueError("at least one citation is required")
        return self


class ChatAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)
    citations: list[EvidenceCitation] = Field(default_factory=list)
    model_metadata: dict = Field(default_factory=dict)


class RealtimeExplainAnswer(BaseModel):
    explanation: str = Field(min_length=1, max_length=400)
    model_metadata: dict = Field(default_factory=dict)


class ResearchWebOutput(BaseModel):
    summary: str = Field(min_length=1, max_length=5000)
    findings: list[str] = Field(default_factory=list, max_length=8)
    external_sources: list[EvidenceCitation] = Field(default_factory=list, max_length=12)
    model_metadata: dict = Field(default_factory=dict)
