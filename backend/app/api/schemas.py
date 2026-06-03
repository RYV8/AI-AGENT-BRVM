from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class APIMessage(BaseModel):
    message: str
    detail: str | None = None


class PaginationMeta(BaseModel):
    total: int
    page: int
    page_size: int


class CompanyItem(BaseModel):
    symbol: str
    company_name: str
    sector: str | None = None
    is_active: bool
    source_domain: str
    first_listed_date: date | None = None
    last_seen_at: datetime


class CompanyListResponse(BaseModel):
    items: list[CompanyItem]
    pagination: PaginationMeta


class PriceItem(BaseModel):
    trade_date: date
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: int | None = None
    value_traded: float | None = None
    currency: str
    quality_flag: str


class PriceListResponse(BaseModel):
    symbol: str
    items: list[PriceItem]
    pagination: PaginationMeta


class DocumentItem(BaseModel):
    id: str
    company_symbol: str | None = None
    document_type: str
    title: str
    document_date: date | None = None
    document_url: str
    status: str
    classification: str
    source_confidence: float


class DocumentListResponse(BaseModel):
    symbol: str
    items: list[DocumentItem]
    pagination: PaginationMeta


class AnalysisInputPayload(BaseModel):
    symbol: str = Field(min_length=1, max_length=24)
    data_coverage: float = Field(ge=0, le=1)
    financial: dict[str, float | None] = Field(default_factory=dict)
    valuation: dict[str, float | None] = Field(default_factory=dict)
    dividend: dict[str, float | int | None] = Field(default_factory=dict)
    liquidity: dict[str, float | bool | None] = Field(default_factory=dict)
    technical: dict[str, float | None] = Field(default_factory=dict)
    sentiment: dict[str, float | int | None] = Field(default_factory=dict)
    growth_capital_score: float | None = None
    accounting_incoherence: bool = False
    governance_red_flag: bool = False
    measured_fields: dict[str, float | int | str] = Field(default_factory=dict)
    estimated_fields: dict[str, float | int | str] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)


class RunAnalysisRequest(BaseModel):
    mode: Literal["analysis_standard", "analysis_premium"] = "analysis_standard"
    second_opinion: bool = False
    payload: AnalysisInputPayload


class AnalysisCitationResponse(BaseModel):
    citation_id: str
    source_document_id: str | None = None
    chunk_id: str | None = None
    source_domain: str
    doc_type: str | None = None
    doc_year: int | None = None
    excerpt: str
    score: float | None = None
    evidence_type: str


class AnalysisSummaryResponse(BaseModel):
    analysis_id: str
    symbol: str
    mode: str
    status: str
    recommendation: str
    score_global: float
    confidence: float
    created_at: datetime
    model: str | None = None
    provider: str | None = None


class AnalysisSummaryListResponse(BaseModel):
    items: list[AnalysisSummaryResponse]
    pagination: PaginationMeta


class AnalysisDetailResponse(BaseModel):
    analysis_id: str
    symbol: str
    mode: str
    status: str
    recommendation: str | None = None
    score_global: float | None = None
    confidence: float | None = None
    report_json: dict[str, Any] | None = None
    report_markdown: str | None = None
    citations: list[AnalysisCitationResponse] = Field(default_factory=list)
    model: str | None = None
    provider: str | None = None
    profile: str
    prompt_version: str
    llm_attempts: int
    fallback_count: int
    llm_estimated_cost_usd: float | None = None
    second_opinion_used: bool
    error_message: str | None = None
    metadata_json: dict[str, Any] | None = None
    started_at: datetime
    completed_at: datetime | None = None


class ChatRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=24)
    question: str = Field(min_length=3, max_length=2000)


class ChatResponse(BaseModel):
    answer: str
    citations: list[AnalysisCitationResponse] = Field(default_factory=list)
    model_metadata: dict[str, Any] = Field(default_factory=dict)


class ResearchWebRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=24)
    question: str = Field(min_length=3, max_length=2000)


class ResearchWebResponse(BaseModel):
    summary: str
    findings: list[str] = Field(default_factory=list)
    external_sources: list[AnalysisCitationResponse] = Field(default_factory=list)
    model_metadata: dict[str, Any] = Field(default_factory=dict)


class RealtimeMarketItem(BaseModel):
    symbol: str
    snapshot_time: datetime
    last_price: float
    day_change_pct: float | None = None
    cumulative_volume: int | None = None


class RealtimeMarketResponse(BaseModel):
    items: list[RealtimeMarketItem]
    pagination: PaginationMeta


class RealtimeEventItem(BaseModel):
    id: str
    event_type: str
    severity: str
    company_symbol: str
    event_time: datetime
    message: str
    llm_explanation: str | None = None
    llm_status: str
    context: dict[str, Any] = Field(default_factory=dict)


class RealtimeEventResponse(BaseModel):
    items: list[RealtimeEventItem]
    pagination: PaginationMeta


class AdminJobRequest(BaseModel):
    symbols: list[str] = Field(default_factory=list)
    years: list[int] = Field(default_factory=list)


class AdminJobResponse(BaseModel):
    job: str
    accepted: bool
    detail: str
    metadata: dict[str, Any] = Field(default_factory=dict)
