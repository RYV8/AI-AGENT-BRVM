from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    FinancialInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)
from app.api.deps import ServiceContainer, get_services
from app.auth.deps import require_endpoint_access
from app.auth.service import AuthenticatedUser
from app.api.rate_limit import enforce_rate_limit
from app.api.schemas import (
    AdminJobRequest,
    AdminJobResponse,
    AnalysisCitationResponse,
    AnalysisDetailResponse,
    AnalysisInputPayload,
    AnalysisSummaryListResponse,
    AnalysisSummaryResponse,
    ChatRequest,
    ChatResponse,
    CompanyItem,
    CompanyListResponse,
    DocumentItem,
    DocumentListResponse,
    PaginationMeta,
    PriceItem,
    PriceListResponse,
    RealtimeEventItem,
    RealtimeEventResponse,
    RealtimeMarketItem,
    RealtimeMarketResponse,
    ResearchWebRequest,
    ResearchWebResponse,
    RunAnalysisRequest,
)
from app.db.models import (
    AnalysisRun,
    DocumentChunk,
    ListedCompany,
    MarketPriceDaily,
    PriceIntraday,
    RealtimeEvent,
    SourceDocument,
)
from app.core.logging import get_logger
from app.db.session import get_db_session
from app.billing.service import BillingServiceError, get_billing_service
from app.ingestion.backfill import run_document_backfill, run_price_backfill_10y, run_universe_backfill
from app.orchestrator.repository import (
    get_analysis_report_by_run,
    get_analysis_run,
    get_latest_completed_run_for_symbol,
    list_analysis_citations_by_run,
)
from app.orchestrator.types import AnalysisMode
from app.whatsapp.service import WhatsAppServiceError, get_whatsapp_service

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1", tags=["api-v1"])


def _to_analysis_input(payload: AnalysisInputPayload) -> AnalysisInput:
    financial = payload.financial
    valuation = payload.valuation
    dividend = payload.dividend
    liquidity = payload.liquidity
    technical = payload.technical
    sentiment = payload.sentiment

    return AnalysisInput(
        symbol=payload.symbol,
        data_coverage=payload.data_coverage,
        financial=FinancialInputs(
            profit_margin=financial.get("profit_margin") if isinstance(financial.get("profit_margin"), (int, float)) else None,
            return_on_equity=financial.get("return_on_equity") if isinstance(financial.get("return_on_equity"), (int, float)) else None,
            debt_to_equity=financial.get("debt_to_equity") if isinstance(financial.get("debt_to_equity"), (int, float)) else None,
            interest_coverage=financial.get("interest_coverage") if isinstance(financial.get("interest_coverage"), (int, float)) else None,
            cash_conversion=financial.get("cash_conversion") if isinstance(financial.get("cash_conversion"), (int, float)) else None,
            stability_score=financial.get("stability_score") if isinstance(financial.get("stability_score"), (int, float)) else None,
        ),
        valuation=ValuationInputs(
            pe_ratio=valuation.get("pe_ratio") if isinstance(valuation.get("pe_ratio"), (int, float)) else None,
            pb_ratio=valuation.get("pb_ratio") if isinstance(valuation.get("pb_ratio"), (int, float)) else None,
            ev_ebitda=valuation.get("ev_ebitda") if isinstance(valuation.get("ev_ebitda"), (int, float)) else None,
            margin_of_safety=valuation.get("margin_of_safety") if isinstance(valuation.get("margin_of_safety"), (int, float)) else None,
            sector_relative_percentile=valuation.get("sector_relative_percentile")
            if isinstance(valuation.get("sector_relative_percentile"), (int, float))
            else None,
        ),
        dividend=DividendInputs(
            dividend_yield=dividend.get("dividend_yield") if isinstance(dividend.get("dividend_yield"), (int, float)) else None,
            payout_ratio=dividend.get("payout_ratio") if isinstance(dividend.get("payout_ratio"), (int, float)) else None,
            growth_years=int(dividend["growth_years"]) if isinstance(dividend.get("growth_years"), int) else None,
            continuity_ratio=dividend.get("continuity_ratio") if isinstance(dividend.get("continuity_ratio"), (int, float)) else None,
        ),
        liquidity=LiquidityInputs(
            avg_daily_volume=liquidity.get("avg_daily_volume") if isinstance(liquidity.get("avg_daily_volume"), (int, float)) else None,
            trading_frequency_ratio=liquidity.get("trading_frequency_ratio")
            if isinstance(liquidity.get("trading_frequency_ratio"), (int, float))
            else None,
            depth_score=liquidity.get("depth_score") if isinstance(liquidity.get("depth_score"), (int, float)) else None,
            is_critical=bool(liquidity.get("is_critical", False)),
        ),
        technical=TechnicalInputs(
            trend_score=technical.get("trend_score") if isinstance(technical.get("trend_score"), (int, float)) else None,
            volatility_score=technical.get("volatility_score") if isinstance(technical.get("volatility_score"), (int, float)) else None,
            relative_position_score=technical.get("relative_position_score")
            if isinstance(technical.get("relative_position_score"), (int, float))
            else None,
        ),
        sentiment=SentimentInputs(
            sentiment_score=sentiment.get("sentiment_score") if isinstance(sentiment.get("sentiment_score"), (int, float)) else None,
            recency_days=int(sentiment["recency_days"]) if isinstance(sentiment.get("recency_days"), int) else None,
        ),
        growth_capital_score=payload.growth_capital_score,
        accounting_incoherence=payload.accounting_incoherence,
        governance_red_flag=payload.governance_red_flag,
        measured_fields=payload.measured_fields,
        estimated_fields=payload.estimated_fields,
        missing_fields=payload.missing_fields,
    )


@router.get("/companies", response_model=CompanyListResponse)
async def list_companies(
    request: Request,
    search: str | None = None,
    sector: str | None = None,
    sort: str = "symbol",
    order: str = "asc",
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db_session),
) -> CompanyListResponse:
    enforce_rate_limit(request, scope="companies_list", limit=180, window_seconds=60)

    page = max(1, page)
    page_size = min(100, max(1, page_size))

    query = select(ListedCompany)
    if search:
        like = f"%{search.upper()}%"
        query = query.where(
            ListedCompany.symbol.ilike(like) | ListedCompany.company_name.ilike(f"%{search}%")
        )
    if sector:
        query = query.where(ListedCompany.sector == sector)

    sort_column = ListedCompany.symbol
    if sort == "name":
        sort_column = ListedCompany.company_name
    elif sort == "last_seen":
        sort_column = ListedCompany.last_seen_at

    query = query.order_by(sort_column.desc() if order.lower() == "desc" else sort_column.asc())

    total = int((await db.scalar(select(func.count()).select_from(query.subquery()))) or 0)
    rows = (
        await db.scalars(
            query.offset((page - 1) * page_size).limit(page_size)
        )
    ).all()

    items = [
        CompanyItem(
            symbol=row.symbol,
            company_name=row.company_name,
            sector=row.sector,
            is_active=row.is_active,
            source_domain=row.source_domain,
            first_listed_date=row.first_listed_date,
            last_seen_at=row.last_seen_at,
        )
        for row in rows
    ]

    return CompanyListResponse(
        items=items,
        pagination=PaginationMeta(total=total, page=page, page_size=page_size),
    )


@router.get("/companies/{ticker}", response_model=CompanyItem)
async def get_company(
    request: Request,
    ticker: str,
    db: AsyncSession = Depends(get_db_session),
) -> CompanyItem:
    enforce_rate_limit(request, scope="company_detail", limit=240, window_seconds=60)
    row = await db.scalar(select(ListedCompany).where(ListedCompany.symbol == ticker.upper()))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "company_not_found"})

    return CompanyItem(
        symbol=row.symbol,
        company_name=row.company_name,
        sector=row.sector,
        is_active=row.is_active,
        source_domain=row.source_domain,
        first_listed_date=row.first_listed_date,
        last_seen_at=row.last_seen_at,
    )


@router.get("/companies/{ticker}/prices", response_model=PriceListResponse)
async def get_company_prices(
    request: Request,
    ticker: str,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db_session),
) -> PriceListResponse:
    enforce_rate_limit(request, scope="company_prices", limit=180, window_seconds=60)

    page = max(1, page)
    page_size = min(500, max(1, page_size))
    symbol = ticker.upper()

    base = select(MarketPriceDaily).where(MarketPriceDaily.company_symbol == symbol)
    total = int((await db.scalar(select(func.count()).select_from(base.subquery()))) or 0)

    rows = (
        await db.scalars(
            base.order_by(MarketPriceDaily.trade_date.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    return PriceListResponse(
        symbol=symbol,
        items=[
            PriceItem(
                trade_date=row.trade_date,
                open_price=float(row.open_price),
                high_price=float(row.high_price),
                low_price=float(row.low_price),
                close_price=float(row.close_price),
                volume=row.volume,
                value_traded=float(row.value_traded) if row.value_traded is not None else None,
                currency=row.currency,
                quality_flag=row.quality_flag,
            )
            for row in rows
        ],
        pagination=PaginationMeta(total=total, page=page, page_size=page_size),
    )


@router.get("/companies/{ticker}/documents", response_model=DocumentListResponse)
async def get_company_documents(
    request: Request,
    ticker: str,
    page: int = 1,
    page_size: int = 30,
    db: AsyncSession = Depends(get_db_session),
) -> DocumentListResponse:
    enforce_rate_limit(request, scope="company_documents", limit=180, window_seconds=60)

    page = max(1, page)
    page_size = min(200, max(1, page_size))
    symbol = ticker.upper()

    base = select(SourceDocument).where(SourceDocument.company_symbol == symbol)
    total = int((await db.scalar(select(func.count()).select_from(base.subquery()))) or 0)
    rows = (
        await db.scalars(
            base.order_by(SourceDocument.document_date.desc().nullslast(), SourceDocument.first_seen_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    return DocumentListResponse(
        symbol=symbol,
        items=[
            DocumentItem(
                id=row.id,
                company_symbol=row.company_symbol,
                document_type=row.document_type,
                title=row.title,
                document_date=row.document_date,
                document_url=row.document_url,
                status=row.status,
                classification=row.classification,
                source_confidence=row.source_confidence,
            )
            for row in rows
        ],
        pagination=PaginationMeta(total=total, page=page, page_size=page_size),
    )


@router.get("/analyses/latest/{ticker}", response_model=AnalysisSummaryResponse)
async def get_latest_analysis(
    request: Request,
    ticker: str,
    _auth: AuthenticatedUser = Depends(require_endpoint_access("analysis.latest")),
    db: AsyncSession = Depends(get_db_session),
) -> AnalysisSummaryResponse:
    enforce_rate_limit(request, scope="analysis_latest", limit=180, window_seconds=60)

    run = await get_latest_completed_run_for_symbol(db, ticker.upper())
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "analysis_not_found"})

    report = await get_analysis_report_by_run(db, run.id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "analysis_report_not_found"})

    return AnalysisSummaryResponse(
        analysis_id=run.id,
        symbol=run.company_symbol,
        mode=run.mode,
        status=run.status,
        recommendation=report.recommendation,
        score_global=report.score,
        confidence=report.confidence,
        created_at=run.completed_at or run.started_at,
        model=run.model_used,
        provider=run.provider_used,
    )


@router.get("/analyses", response_model=AnalysisSummaryListResponse)
async def list_recent_analyses(
    request: Request,
    page: int = 1,
    page_size: int = 20,
    _auth: AuthenticatedUser = Depends(require_endpoint_access("analysis.list")),
    db: AsyncSession = Depends(get_db_session),
) -> AnalysisSummaryListResponse:
    enforce_rate_limit(request, scope="analysis_list", limit=180, window_seconds=60)

    page = max(1, page)
    page_size = min(100, max(1, page_size))
    offset = (page - 1) * page_size

    total = int((await db.scalar(select(func.count()).select_from(AnalysisRun).where(AnalysisRun.status == "completed"))) or 0)
    rows = await db.scalars(
        select(AnalysisRun)
        .where(AnalysisRun.status == "completed")
        .order_by(AnalysisRun.completed_at.desc().nullslast(), AnalysisRun.started_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    runs = list(rows.all())

    items: list[AnalysisSummaryResponse] = []
    for run in runs:
        report = await get_analysis_report_by_run(db, run.id)
        if report is None:
            continue
        items.append(
            AnalysisSummaryResponse(
                analysis_id=run.id,
                symbol=run.company_symbol,
                mode=run.mode,
                status=run.status,
                recommendation=report.recommendation,
                score_global=report.score,
                confidence=report.confidence,
                created_at=run.completed_at or run.started_at,
                model=run.model_used,
                provider=run.provider_used,
            )
        )

    return AnalysisSummaryListResponse(
        items=items,
        pagination=PaginationMeta(total=total, page=page, page_size=page_size),
    )


@router.post("/analyses/run", response_model=AnalysisDetailResponse, status_code=status.HTTP_201_CREATED)
async def run_analysis(
    request: Request,
    body: RunAnalysisRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("analysis.run")),
    db: AsyncSession = Depends(get_db_session),
    billing_service = Depends(get_billing_service),
    services: ServiceContainer = Depends(get_services),
) -> AnalysisDetailResponse:
    enforce_rate_limit(request, scope="analysis_run", limit=45, window_seconds=60)

    try:
        await billing_service.reserve_free_analysis_quota(
            db,
            profile_id=auth.profile.id,
            plan_code=auth.plan_code,
        )
    except BillingServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"error": exc.error, "message": exc.detail}) from exc

    mode = AnalysisMode(body.mode)
    result = await services.orchestrator.run_analysis(
        session=db,
        mode=mode,
        payload=_to_analysis_input(body.payload),
        second_opinion=body.second_opinion,
        requested_by_profile_id=auth.profile.id,
    )

    run = await get_analysis_run(db, result.analysis_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail={"error": "analysis_persist_failed"})

    report = await get_analysis_report_by_run(db, result.analysis_id)
    citation_rows = await list_analysis_citations_by_run(db, result.analysis_id)

    if auth.preferences.auto_send:
        try:
            await get_whatsapp_service().send_analysis_pack(
                db,
                profile_id=auth.profile.id,
                plan_code=auth.plan_code,
                analysis_id=run.id,
                asset_types=["text", "audio", "video"],
                trigger_source="auto",
            )
        except WhatsAppServiceError as exc:
            logger.warning(
                "whatsapp_auto_send_failed",
                profile_id=auth.profile.id,
                analysis_id=run.id,
                error=exc.error,
                detail=exc.detail,
            )

    return AnalysisDetailResponse(
        analysis_id=run.id,
        symbol=run.company_symbol,
        mode=run.mode,
        status=run.status,
        recommendation=report.recommendation if report else None,
        score_global=report.score if report else None,
        confidence=report.confidence if report else None,
        report_json=report.report_json if report else None,
        report_markdown=report.markdown_report if report else None,
        citations=[
            AnalysisCitationResponse(
                citation_id=item.citation_id,
                source_document_id=item.source_document_id,
                chunk_id=item.chunk_id,
                source_domain=item.source_domain,
                doc_type=item.doc_type,
                doc_year=item.doc_year,
                excerpt=item.excerpt,
                score=item.score,
                evidence_type=item.evidence_type,
            )
            for item in citation_rows
        ],
        model=run.model_used,
        provider=run.provider_used,
        profile=run.profile,
        prompt_version=run.prompt_version,
        llm_attempts=run.llm_attempts,
        fallback_count=run.fallback_count,
        llm_estimated_cost_usd=run.llm_estimated_cost_usd,
        second_opinion_used=run.second_opinion_used,
        error_message=run.error_message,
        metadata_json=run.metadata_json,
        started_at=run.started_at,
        completed_at=run.completed_at,
    )


@router.get("/analyses/{analysis_id}", response_model=AnalysisDetailResponse)
async def get_analysis_detail(
    request: Request,
    analysis_id: str,
    _auth: AuthenticatedUser = Depends(require_endpoint_access("analysis.detail")),
    db: AsyncSession = Depends(get_db_session),
) -> AnalysisDetailResponse:
    enforce_rate_limit(request, scope="analysis_detail", limit=180, window_seconds=60)

    run = await get_analysis_run(db, analysis_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "analysis_not_found"})

    report = await get_analysis_report_by_run(db, run.id)
    citation_rows = await list_analysis_citations_by_run(db, run.id)

    return AnalysisDetailResponse(
        analysis_id=run.id,
        symbol=run.company_symbol,
        mode=run.mode,
        status=run.status,
        recommendation=report.recommendation if report else None,
        score_global=report.score if report else None,
        confidence=report.confidence if report else None,
        report_json=report.report_json if report else None,
        report_markdown=report.markdown_report if report else None,
        citations=[
            AnalysisCitationResponse(
                citation_id=item.citation_id,
                source_document_id=item.source_document_id,
                chunk_id=item.chunk_id,
                source_domain=item.source_domain,
                doc_type=item.doc_type,
                doc_year=item.doc_year,
                excerpt=item.excerpt,
                score=item.score,
                evidence_type=item.evidence_type,
            )
            for item in citation_rows
        ],
        model=run.model_used,
        provider=run.provider_used,
        profile=run.profile,
        prompt_version=run.prompt_version,
        llm_attempts=run.llm_attempts,
        fallback_count=run.fallback_count,
        llm_estimated_cost_usd=run.llm_estimated_cost_usd,
        second_opinion_used=run.second_opinion_used,
        error_message=run.error_message,
        metadata_json=run.metadata_json,
        started_at=run.started_at,
        completed_at=run.completed_at,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_grounded(
    request: Request,
    body: ChatRequest,
    _auth: AuthenticatedUser = Depends(require_endpoint_access("analysis.chat")),
    db: AsyncSession = Depends(get_db_session),
    services: ServiceContainer = Depends(get_services),
) -> ChatResponse:
    enforce_rate_limit(request, scope="chat", limit=90, window_seconds=60)

    answer = await services.orchestrator.chat_grounded(
        session=db,
        ticker=body.ticker.upper(),
        question=body.question,
    )

    return ChatResponse(
        answer=answer.answer,
        citations=[
            AnalysisCitationResponse(
                citation_id=item.citation_id,
                source_document_id=item.source_document_id,
                chunk_id=item.chunk_id,
                source_domain=item.source_domain,
                doc_type=item.doc_type,
                doc_year=item.doc_year,
                excerpt=item.excerpt,
                score=item.score,
                evidence_type=item.evidence_type,
            )
            for item in answer.citations
        ],
        model_metadata=answer.model_metadata,
    )


@router.post("/research/web", response_model=ResearchWebResponse)
async def research_web(
    request: Request,
    body: ResearchWebRequest,
    _auth: AuthenticatedUser = Depends(require_endpoint_access("analysis.research_web")),
    services: ServiceContainer = Depends(get_services),
) -> ResearchWebResponse:
    enforce_rate_limit(request, scope="research_web", limit=30, window_seconds=60)

    result = await services.orchestrator.research_web(
        ticker=body.ticker.upper(),
        question=body.question,
    )
    return ResearchWebResponse(
        summary=result.summary,
        findings=result.findings,
        external_sources=[
            AnalysisCitationResponse(
                citation_id=item.citation_id,
                source_document_id=item.source_document_id,
                chunk_id=item.chunk_id,
                source_domain=item.source_domain,
                doc_type=item.doc_type,
                doc_year=item.doc_year,
                excerpt=item.excerpt,
                score=item.score,
                evidence_type=item.evidence_type,
            )
            for item in result.external_sources
        ],
        model_metadata=result.model_metadata,
    )


@router.get("/realtime/market", response_model=RealtimeMarketResponse)
async def realtime_market(
    request: Request,
    _auth: AuthenticatedUser | None = Depends(require_endpoint_access("market.realtime")),
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db_session),
) -> RealtimeMarketResponse:
    enforce_rate_limit(request, scope="realtime_market", limit=240, window_seconds=60)

    page = max(1, page)
    page_size = min(300, max(1, page_size))

    base = select(PriceIntraday)
    total = int((await db.scalar(select(func.count()).select_from(base.subquery()))) or 0)
    rows = (
        await db.scalars(
            base.order_by(PriceIntraday.snapshot_time.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    return RealtimeMarketResponse(
        items=[
            RealtimeMarketItem(
                symbol=row.company_symbol,
                snapshot_time=row.snapshot_time,
                last_price=float(row.last_price),
                day_change_pct=row.day_change_pct,
                cumulative_volume=row.cumulative_volume,
            )
            for row in rows
        ],
        pagination=PaginationMeta(total=total, page=page, page_size=page_size),
    )


@router.get("/realtime/events", response_model=RealtimeEventResponse)
async def realtime_events(
    request: Request,
    _auth: AuthenticatedUser | None = Depends(require_endpoint_access("events.realtime")),
    severity: str | None = None,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db_session),
) -> RealtimeEventResponse:
    enforce_rate_limit(request, scope="realtime_events", limit=240, window_seconds=60)

    page = max(1, page)
    page_size = min(300, max(1, page_size))

    query = select(RealtimeEvent)
    if severity:
        query = query.where(RealtimeEvent.severity == severity)

    total = int((await db.scalar(select(func.count()).select_from(query.subquery()))) or 0)
    rows = (
        await db.scalars(
            query.order_by(RealtimeEvent.event_time.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    return RealtimeEventResponse(
        items=[
            RealtimeEventItem(
                id=row.id,
                event_type=row.event_type,
                severity=row.severity,
                company_symbol=row.company_symbol,
                event_time=row.event_time,
                message=row.message,
                llm_explanation=row.llm_explanation,
                llm_status=row.llm_status,
                context=row.context_json or {},
            )
            for row in rows
        ],
        pagination=PaginationMeta(total=total, page=page, page_size=page_size),
    )


@router.post("/admin/jobs/backfill", response_model=AdminJobResponse)
async def admin_backfill(
    request: Request,
    body: AdminJobRequest,
    _service=Depends(require_endpoint_access("admin_jobs.backfill")),
) -> AdminJobResponse:
    enforce_rate_limit(request, scope="admin_backfill", limit=12, window_seconds=60)

    symbols = body.symbols or ["SNTS", "SGBC", "ETIT"]
    years = body.years or [datetime.utcnow().year - 1, datetime.utcnow().year]

    universe = await run_universe_backfill(raw_storage_path="/tmp/brvm/storage/raw")
    prices = await run_price_backfill_10y(raw_storage_path="/tmp/brvm/storage/raw", symbols=symbols)
    documents = await run_document_backfill(raw_storage_path="/tmp/brvm/storage/raw", symbols=symbols, years=years)

    return AdminJobResponse(
        job="backfill",
        accepted=True,
        detail="backfill sequence executed",
        metadata={
            "universe": universe,
            "prices": prices,
            "documents": documents,
        },
    )


@router.post("/admin/jobs/reindex", response_model=AdminJobResponse)
async def admin_reindex(
    request: Request,
    _body: AdminJobRequest,
    _service=Depends(require_endpoint_access("admin_jobs.reindex")),
    db: AsyncSession = Depends(get_db_session),
) -> AdminJobResponse:
    enforce_rate_limit(request, scope="admin_reindex", limit=20, window_seconds=60)

    # MVP: counts chunks as a lightweight reindex signal.
    total_chunks = int((await db.scalar(select(func.count()).select_from(DocumentChunk))) or 0)
    return AdminJobResponse(
        job="reindex",
        accepted=True,
        detail="reindex placeholder completed",
        metadata={"document_chunks": total_chunks},
    )
