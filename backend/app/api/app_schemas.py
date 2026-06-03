from __future__ import annotations

from pydantic import BaseModel, Field

from app.api.schemas import AnalysisDetailResponse, DocumentItem


class AppFactorBreakdownItem(BaseModel):
    key: str
    label: str
    value: float


class AppPricePoint(BaseModel):
    date: str
    price: float


class AppFinancialPoint(BaseModel):
    year: int
    revenue: float
    netIncome: float
    margin: float | None = None
    roe: float | None = None
    dividend: float | None = None


class AppNewsItem(BaseModel):
    title: str
    date: str
    source: str
    sentiment: float


class AppGrahamCriteriaItem(BaseModel):
    label: str
    passes: bool
    detail: str


class AppCompanyCard(BaseModel):
    ticker: str
    name: str
    fullName: str
    sector: str
    country: str
    sourceDomain: str
    logoColor: str
    score: float | None = None
    confidence: float | None = None
    recommendation: str | None = None
    analysisId: str | None = None
    price: float | None = None
    priceChange: float | None = None
    summary: str


class AppCompanyCardListResponse(BaseModel):
    items: list[AppCompanyCard] = Field(default_factory=list)


class AppCompanyProfileResponse(BaseModel):
    ticker: str
    name: str
    fullName: str
    sector: str
    country: str
    sourceDomain: str
    logoColor: str
    score: float | None = None
    confidence: float | None = None
    recommendation: str | None = None
    analysisId: str | None = None
    price: float | None = None
    priceChange: float | None = None
    summary: str
    description: str
    prices: list[AppPricePoint] = Field(default_factory=list)
    latestPriceDate: str | None = None
    documents: list[DocumentItem] = Field(default_factory=list)
    latestAnalysis: AnalysisDetailResponse | None = None
    risks: list[str] = Field(default_factory=list)
    positiveFactors: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    factorBreakdown: list[AppFactorBreakdownItem] = Field(default_factory=list)
    markdownPreview: str
    financials: list[AppFinancialPoint] = Field(default_factory=list)
    marketCap: float | None = None
    pe: float | None = None
    pb: float | None = None
    peg: float | None = None
    dividendYield: float | None = None
    beta: float | None = None
    rsi: float | None = None
    macd: str | None = None
    technicalSignal: str | None = None
    moatStrength: str | None = None
    moatDescription: str | None = None
    lynchCategory: str | None = None
    grahamCriteria: list[AppGrahamCriteriaItem] = Field(default_factory=list)
    news: list[AppNewsItem] = Field(default_factory=list)
    catalysts: list[str] = Field(default_factory=list)


class AppCompareCompany(BaseModel):
    ticker: str
    name: str
    fullName: str
    sector: str
    country: str
    logoColor: str
    score: float | None = None
    recommendation: str | None = None
    price: float | None = None
    priceChange: float | None = None
    confidence: float | None = None
    marketCap: float | None = None
    pe: float | None = None
    pb: float | None = None
    peg: float | None = None
    dividendYield: float | None = None
    beta: float | None = None
    lynchCategory: str | None = None
    moatStrength: str | None = None
    summary: str


class AppCompareResponse(BaseModel):
    items: list[AppCompareCompany] = Field(default_factory=list)
    leaderTicker: str | None = None
    recommendationText: str
