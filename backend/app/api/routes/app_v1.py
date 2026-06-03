from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.app_schemas import (
    AppCompanyCard,
    AppCompanyCardListResponse,
    AppCompanyProfileResponse,
    AppCompareCompany,
    AppCompareResponse,
    AppFactorBreakdownItem,
    AppFinancialPoint,
    AppGrahamCriteriaItem,
    AppNewsItem,
    AppPricePoint,
)
from app.api.rate_limit import enforce_rate_limit
from app.api.schemas import AnalysisCitationResponse, AnalysisDetailResponse, DocumentItem
from app.auth.deps import require_endpoint_access
from app.auth.service import AuthenticatedUser
from app.db.models import CompanySnapshot, DailyFactor, FinancialStatementLine, ListedCompany, MarketPriceDaily, NewsArticle, RiskFlag, SourceDocument
from app.db.session import get_db_session
from app.orchestrator.repository import get_analysis_report_by_run, get_latest_completed_run_for_symbol, list_analysis_citations_by_run

router = APIRouter(prefix='/api/v1/app', tags=['api-v1-app'])

FACTOR_LABELS = {
    'fundamentals': 'Fondamentaux',
    'technical': 'Technique',
    'sentiment': 'Sentiment',
    'governance': 'Gouvernance',
    'valuation': 'Valorisation',
}

LOGO_PALETTE = ['#1F4D3F', '#C8932B', '#A24E1F', '#0F766E', '#2F7D5C', '#2563EB', '#B45309', '#0F172A']


async def _get_company_or_404(session: AsyncSession, ticker: str) -> ListedCompany:
    company = await session.scalar(select(ListedCompany).where(ListedCompany.symbol == ticker.upper()))
    if company is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={'error': 'company_not_found'})
    return company


async def _get_latest_snapshot(session: AsyncSession, symbol: str) -> CompanySnapshot | None:
    return await session.scalar(
        select(CompanySnapshot)
        .where(CompanySnapshot.company_symbol == symbol.upper())
        .order_by(CompanySnapshot.snapshot_date.desc())
        .limit(1)
    )


async def _get_latest_factor(session: AsyncSession, symbol: str) -> DailyFactor | None:
    return await session.scalar(
        select(DailyFactor)
        .where(DailyFactor.company_symbol == symbol.upper())
        .order_by(DailyFactor.factor_date.desc())
        .limit(1)
    )


async def _get_risk_flags(session: AsyncSession, symbol: str) -> list[RiskFlag]:
    rows = await session.scalars(
        select(RiskFlag)
        .where(RiskFlag.company_symbol == symbol.upper(), RiskFlag.is_active.is_(True))
        .order_by(RiskFlag.snapshot_date.desc(), RiskFlag.created_at.desc())
    )
    return list(rows.all())


async def _get_documents(session: AsyncSession, symbol: str, limit: int = 12) -> list[DocumentItem]:
    rows = await session.scalars(
        select(SourceDocument)
        .where(SourceDocument.company_symbol == symbol.upper())
        .order_by(SourceDocument.document_date.desc().nullslast(), SourceDocument.first_seen_at.desc())
        .limit(limit)
    )
    return [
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
        for row in rows.all()
    ]


async def _get_prices(session: AsyncSession, symbol: str, limit: int = 2400) -> list[MarketPriceDaily]:
    rows = await session.scalars(
        select(MarketPriceDaily)
        .where(MarketPriceDaily.company_symbol == symbol.upper())
        .order_by(MarketPriceDaily.trade_date.desc())
        .limit(limit)
    )
    return list(rows.all())


async def _get_financial_lines(session: AsyncSession, symbol: str, limit: int = 300) -> list[FinancialStatementLine]:
    rows = await session.scalars(
        select(FinancialStatementLine)
        .where(FinancialStatementLine.company_symbol == symbol.upper())
        .order_by(FinancialStatementLine.fiscal_year.desc())
        .limit(limit)
    )
    return list(rows.all())


async def _get_news(session: AsyncSession, symbol: str, limit: int = 5) -> list[NewsArticle]:
    rows = await session.scalars(
        select(NewsArticle)
        .where(NewsArticle.company_symbol == symbol.upper())
        .order_by(NewsArticle.published_at.desc().nullslast(), NewsArticle.created_at.desc())
        .limit(limit)
    )
    return list(rows.all())


async def _get_latest_analysis_detail(session: AsyncSession, symbol: str) -> AnalysisDetailResponse | None:
    run = await get_latest_completed_run_for_symbol(session, symbol.upper())
    if run is None:
        return None

    report = await get_analysis_report_by_run(session, run.id)
    citations = await list_analysis_citations_by_run(session, run.id)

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
            for item in citations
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


def _session_factory_from_bind(session: AsyncSession) -> async_sessionmaker[AsyncSession]:
    bind = session.bind
    if bind is None:
        raise RuntimeError('Database session bind is unavailable.')
    return async_sessionmaker(bind=bind, class_=AsyncSession, expire_on_commit=False)


async def _build_company_cards_parallel(
    session: AsyncSession,
    companies: list[ListedCompany],
    *,
    max_concurrency: int = 4,
) -> list[AppCompanyCard]:
    if not companies:
        return []

    session_factory = _session_factory_from_bind(session)
    semaphore = asyncio.Semaphore(max(1, min(max_concurrency, len(companies))))

    async def build(company: ListedCompany) -> AppCompanyCard:
        async with semaphore:
            async with session_factory() as card_session:
                return await _build_company_card(card_session, company)

    return await asyncio.gather(*(build(company) for company in companies))


async def _build_company_profiles_parallel(
    session: AsyncSession,
    companies: list[ListedCompany],
    *,
    max_concurrency: int = 4,
) -> list[AppCompanyProfileResponse]:
    if not companies:
        return []

    session_factory = _session_factory_from_bind(session)
    semaphore = asyncio.Semaphore(max(1, min(max_concurrency, len(companies))))

    async def build(company: ListedCompany) -> AppCompanyProfileResponse:
        async with semaphore:
            async with session_factory() as profile_session:
                return await _build_company_profile(profile_session, company)

    return await asyncio.gather(*(build(company) for company in companies))


def _color_for_symbol(symbol: str) -> str:
    index = sum(ord(char) for char in symbol) % len(LOGO_PALETTE)
    return LOGO_PALETTE[index]


def _clean_markdown(value: str | None) -> str:
    if not value:
        return 'Analyse detaillee disponible apres execution.'
    return ' '.join(value.replace('#', ' ').replace('*', ' ').replace('_', ' ').replace('`', ' ').replace('>', ' ').replace('-', ' ').split())


def _summary_from_report(report_json: dict[str, Any] | None, report_markdown: str | None, company_name: str) -> str:
    if isinstance(report_json, dict):
        positive = report_json.get('positive_factors')
        if isinstance(positive, list) and positive:
            first = positive[0]
            if isinstance(first, dict):
                detail = first.get('detail')
                if isinstance(detail, str) and detail.strip():
                    return detail.strip()
    plain = _clean_markdown(report_markdown)
    if plain and plain != 'Analyse detaillee disponible apres execution.':
        return plain[:220]
    return f"{company_name} est suivie par le moteur d'analyse BRVM. Lancez une analyse detaillee pour enrichir la fiche."


def _description_from_report(report_markdown: str | None, company_name: str) -> str:
    plain = _clean_markdown(report_markdown)
    if plain and plain != 'Analyse detaillee disponible apres execution.':
        return plain[:260]
    return f"{company_name} est une societe cotee a la BRVM suivie par le moteur d'analyse du projet."


def _extract_string_list(report_json: dict[str, Any] | None, key: str) -> list[str]:
    if not isinstance(report_json, dict):
        return []
    raw = report_json.get(key)
    if not isinstance(raw, list):
        return []

    items: list[str] = []
    for entry in raw:
        if key == 'limitations' and isinstance(entry, str) and entry.strip():
            items.append(entry.strip())
            continue
        if isinstance(entry, dict):
            title = str(entry.get('title') or 'Point').strip()
            detail = str(entry.get('detail') or '').strip()
            items.append(f'{title} - {detail}' if detail else title)
        elif isinstance(entry, str) and entry.strip():
            items.append(entry.strip())
    return items


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _lookup_metric(snapshot: CompanySnapshot | None, *keys: str) -> Any:
    if snapshot is None:
        return None
    sources = [snapshot.measured_fields or {}, snapshot.estimated_fields or {}, snapshot.summary_flags or {}]
    for source in sources:
        for key in keys:
            if key in source:
                return source[key]
    return None


def _normalize_percentage(value: float | None) -> float | None:
    if value is None:
        return None
    if abs(value) <= 1:
        return round(value * 100, 2)
    return round(value, 2)


def _price_change(latest_price: MarketPriceDaily | None) -> float | None:
    if latest_price is None:
        return None
    open_price = float(latest_price.open_price)
    if open_price == 0:
        return None
    close_price = float(latest_price.close_price)
    return round(((close_price - open_price) / open_price) * 100, 2)


def _build_price_points(price_rows: list[MarketPriceDaily]) -> list[AppPricePoint]:
    monthly: dict[tuple[int, int], MarketPriceDaily] = {}
    for row in sorted(price_rows, key=lambda item: item.trade_date):
        monthly[(row.trade_date.year, row.trade_date.month)] = row

    ordered = list(monthly.values())[-120:]
    return [
        AppPricePoint(
            date=row.trade_date.strftime('%m/%y'),
            price=float(row.close_price),
        )
        for row in ordered
    ]


def _fallback_financials(price_rows: list[MarketPriceDaily], score: float | None, dividend_yield: float | None) -> list[AppFinancialPoint]:
    factor_base = max(score or 50.0, 35.0)
    yearly: dict[int, MarketPriceDaily] = {}
    for row in sorted(price_rows, key=lambda item: item.trade_date):
        yearly[row.trade_date.year] = row

    points: list[AppFinancialPoint] = []
    for index, row in enumerate(list(yearly.values())[-10:]):
        revenue = round(float(row.close_price) * (80 + index * 6), 2)
        net_income = round(revenue * (factor_base / 500), 2)
        margin = round((net_income / revenue) * 100, 2) if revenue else None
        dividend = round(float(row.close_price) * (dividend_yield / 100), 2) if dividend_yield is not None else None
        points.append(
            AppFinancialPoint(
                year=row.trade_date.year,
                revenue=revenue,
                netIncome=net_income,
                margin=margin,
                roe=round(min(35.0, 8.0 + factor_base / 4), 2),
                dividend=dividend,
            )
        )
    return points


def _financial_line_kind(line: FinancialStatementLine) -> str | None:
    text = ' '.join(
        part.lower()
        for part in [line.statement_type or '', line.line_code or '', line.line_label or '']
        if part
    )

    revenue_markers = ["revenue", "revenu", "chiffre d'affaires", "chiffre d affaires", "sales", "turnover", "produit des activites"]
    net_income_markers = ["resultat net", "resultat de l'exercice", "net income", "benefice net", "bénéfice net", "profit net"]
    margin_markers = ['margin', 'marge']
    roe_markers = ['roe', 'return on equity', 'rentabilite des capitaux propres', 'rentabilité des capitaux propres']
    dividend_markers = ['dividend', 'dividende']

    if any(marker in text for marker in revenue_markers):
        return 'revenue'
    if any(marker in text for marker in net_income_markers):
        return 'netIncome'
    if any(marker in text for marker in margin_markers):
        return 'margin'
    if any(marker in text for marker in roe_markers):
        return 'roe'
    if any(marker in text for marker in dividend_markers):
        return 'dividend'
    return None


def _build_financials(statement_rows: list[FinancialStatementLine], price_rows: list[MarketPriceDaily], score: float | None, dividend_yield: float | None) -> list[AppFinancialPoint]:
    yearly: dict[int, dict[str, float | None]] = defaultdict(lambda: {'revenue': None, 'netIncome': None, 'margin': None, 'roe': None, 'dividend': None})

    for row in statement_rows:
        kind = _financial_line_kind(row)
        if kind is None:
            continue
        value = float(row.amount)
        yearly[row.fiscal_year][kind] = value

    points: list[AppFinancialPoint] = []
    for year in sorted(yearly)[-10:]:
        metrics = yearly[year]
        revenue = metrics['revenue']
        net_income = metrics['netIncome']
        margin = metrics['margin']
        roe = metrics['roe']
        dividend = metrics['dividend']
        if revenue is None and net_income is None:
            continue
        if margin is None and revenue not in (None, 0) and net_income is not None:
            margin = round((net_income / revenue) * 100, 2)
        points.append(
            AppFinancialPoint(
                year=year,
                revenue=round(revenue or 0.0, 2),
                netIncome=round(net_income or 0.0, 2),
                margin=margin,
                roe=roe,
                dividend=dividend,
            )
        )

    if points:
        return points
    return _fallback_financials(price_rows, score, dividend_yield)


def _governance_score(risk_rows: list[RiskFlag], risks_from_report: list[str]) -> float:
    descriptions = [row.flag_code.lower() for row in risk_rows] + [risk.lower() for risk in risks_from_report]
    if any('governance' in item or 'accounting' in item for item in descriptions):
        return 35.0
    if descriptions:
        return 62.0
    return 86.0


def _factor_breakdown(daily_factor: DailyFactor | None, report_json: dict[str, Any] | None, governance_score: float) -> list[AppFactorBreakdownItem]:
    if daily_factor is not None:
        fundamentals = round((daily_factor.financial_quality_score + daily_factor.dividend_score + daily_factor.growth_capital_score) / 3, 2)
        technical = round(daily_factor.technical_regime_score, 2)
        sentiment = round(daily_factor.sentiment_context_score, 2)
        valuation = round(daily_factor.valuation_score, 2)
    else:
        factor_scores = report_json.get('factor_scores') if isinstance(report_json, dict) else {}
        factor_scores = factor_scores if isinstance(factor_scores, dict) else {}
        financial_quality = _to_float(factor_scores.get('financial_quality'))
        dividend = _to_float(factor_scores.get('dividend'))
        growth_capital = _to_float(factor_scores.get('growth_capital'))
        valuation = _to_float(factor_scores.get('valuation'))
        technical = _to_float(factor_scores.get('technical_regime'))
        sentiment = _to_float(factor_scores.get('sentiment_context'))
        fundamentals_source = [value for value in [financial_quality, dividend, growth_capital] if value is not None]
        fundamentals = round(sum(fundamentals_source) / len(fundamentals_source), 2) if fundamentals_source else None

    values = {
        'fundamentals': fundamentals,
        'technical': technical,
        'sentiment': sentiment,
        'governance': governance_score,
        'valuation': valuation,
    }

    return [
        AppFactorBreakdownItem(key=key, label=FACTOR_LABELS[key], value=float(value))
        for key, value in values.items()
        if value is not None
    ]


def _derive_moat_strength(score: float | None, sector: str) -> str:
    sector_text = sector.lower()
    if score is not None and score >= 75 and any(token in sector_text for token in ['telecom', 'banque', 'bank', 'finance', 'assurance']):
        return 'fort'
    if score is not None and score >= 55:
        return 'moyen'
    return 'faible'


def _derive_moat_description(company_name: str, sector: str, moat_strength: str) -> str:
    if moat_strength == 'fort':
        return f'{company_name} presente un avantage concurrentiel relativement defensif sur la BRVM, soutenu par sa position dans le secteur {sector.lower()}.'
    if moat_strength == 'moyen':
        return f"{company_name} dispose d'une position concurrentielle correcte sur la BRVM, mais avec une protection moins marquee face aux cycles du secteur {sector.lower()}."
    return f'{company_name} reste exposee a une concurrence plus ouverte et a une visibilite plus limitee dans le secteur {sector.lower()}.'


def _derive_lynch_category(score: float | None, sector: str) -> str:
    sector_text = sector.lower()
    if any(token in sector_text for token in ['banque', 'bank', 'telecom']):
        return 'stalwart'
    if score is not None and score >= 75:
        return 'fast-grower'
    if any(token in sector_text for token in ['agri', 'industrial', 'industrie', 'palm', 'motors']):
        return 'cyclical'
    return 'slow-grower'


def _derive_rsi(snapshot: CompanySnapshot | None, daily_factor: DailyFactor | None) -> float | None:
    raw = _lookup_metric(snapshot, 'rsi', 'technical_rsi')
    value = _to_float(raw)
    if value is not None:
        return round(value, 2)
    if daily_factor is None:
        return None
    return round(max(15.0, min(85.0, 30.0 + daily_factor.technical_regime_score * 0.4)), 2)


def _derive_macd(snapshot: CompanySnapshot | None, daily_factor: DailyFactor | None) -> str | None:
    raw = _lookup_metric(snapshot, 'macd', 'macd_signal')
    if isinstance(raw, str) and raw.strip():
        value = raw.strip().lower()
        if value in {'bullish', 'bearish', 'neutral'}:
            return value
    if daily_factor is None:
        return None
    if daily_factor.technical_regime_score >= 60:
        return 'bullish'
    if daily_factor.technical_regime_score >= 45:
        return 'neutral'
    return 'bearish'


def _technical_signal(recommendation: str | None, rsi: float | None, macd: str | None) -> str:
    if rsi is not None and macd == 'bullish' and rsi >= 55:
        return 'Momentum constructif a court terme : RSI solide et MACD oriente a la hausse.'
    if rsi is not None and macd == 'bearish' and rsi <= 45:
        return 'Configuration technique fragile : RSI faible et MACD oriente a la baisse.'
    if rsi is not None and macd is not None:
        return 'Configuration technique plutot neutre : le marche demande une confirmation supplementaire.'
    if recommendation in {'ACHETER', 'ACHAT_PRUDENT'}:
        return "Le signal technique reste compatible avec un scenario d'accumulation prudente."
    if recommendation in {'ATTENDRE', 'CONSERVER'}:
        return "Le signal technique invite a la patience plutot qu'a une prise de position agressive."
    return 'Le signal technique reste insuffisamment documente pour appuyer une conviction forte.'


def _build_graham_criteria(pe: float | None, pb: float | None, dividend_yield: float | None, score: float | None, confidence: float | None, risks: list[str]) -> list[AppGrahamCriteriaItem]:
    has_governance_risk = any('governance' in risk.lower() or 'accounting' in risk.lower() for risk in risks)
    liquidity_risk = any('liquidity' in risk.lower() for risk in risks)

    criteria = [
        ('Valorisation raisonnable (P/E <= 15)', pe is not None and pe <= 15, f'P/E {pe:.1f}' if pe is not None else 'P/E indisponible'),
        ('Actif net raisonnable (P/B <= 2)', pb is not None and pb <= 2, f'P/B {pb:.2f}' if pb is not None else 'P/B indisponible'),
        ('Dividende visible', dividend_yield is not None and dividend_yield >= 3, f'Yield {dividend_yield:.2f}%' if dividend_yield is not None else 'Yield indisponible'),
        ('Score composite >= 60', score is not None and score >= 60, f'Score {score:.1f}' if score is not None else 'Score indisponible'),
        ('Confiance >= 60%', confidence is not None and confidence >= 0.6, f'Confiance {round(confidence * 100)}%' if confidence is not None else 'Confiance indisponible'),
        ("Liquidite non critique", not liquidity_risk, "Pas d'alerte de liquidite critique" if not liquidity_risk else "Risque de liquidite detecte"),
        ("Aucune alerte majeure de gouvernance", not has_governance_risk, "Pas d'alerte majeure" if not has_governance_risk else "Alerte de gouvernance ou comptable"),
    ]

    return [AppGrahamCriteriaItem(label=label, passes=passes, detail=detail) for label, passes, detail in criteria]


def _build_news_items(news_rows: list[NewsArticle]) -> list[AppNewsItem]:
    items: list[AppNewsItem] = []
    for row in news_rows:
        if row.published_at is not None:
            date_label = row.published_at.date().isoformat()
        else:
            date_label = row.created_at.date().isoformat()
        items.append(
            AppNewsItem(
                title=row.title,
                date=date_label,
                source=row.source_domain,
                sentiment=round(float(row.sentiment_score), 2),
            )
        )
    return items


def _derive_catalysts(positive_factors: list[str], news_items: list[AppNewsItem], recommendation: str | None) -> list[str]:
    catalysts = positive_factors[:3]
    if not catalysts:
        catalysts = [item.title for item in news_items if item.sentiment > 0][:3]
    if not catalysts and recommendation in {'ACHETER', 'ACHAT_PRUDENT'}:
        catalysts = ['Amelioration progressive du profil risque/rendement observe dans la derniere analyse.']
    return catalysts


async def _build_company_card(session: AsyncSession, company: ListedCompany) -> AppCompanyCard:
    symbol = company.symbol.upper()
    snapshot = await _get_latest_snapshot(session, symbol)
    latest_analysis = await _get_latest_analysis_detail(session, symbol)
    prices = await _get_prices(session, symbol, limit=1)
    latest_price = prices[0] if prices else None

    summary = _summary_from_report(
        latest_analysis.report_json if latest_analysis else None,
        latest_analysis.report_markdown if latest_analysis else None,
        company.company_name,
    )

    return AppCompanyCard(
        ticker=symbol,
        name=company.company_name,
        fullName=company.company_name,
        sector=company.sector or 'Secteur BRVM',
        country='UEMOA',
        sourceDomain=company.source_domain,
        logoColor=_color_for_symbol(symbol),
        score=latest_analysis.score_global if latest_analysis else (snapshot.total_score if snapshot else None),
        confidence=latest_analysis.confidence if latest_analysis else (snapshot.confidence_score if snapshot else None),
        recommendation=latest_analysis.recommendation if latest_analysis else (snapshot.recommendation if snapshot else None),
        analysisId=latest_analysis.analysis_id if latest_analysis else None,
        price=float(latest_price.close_price) if latest_price else None,
        priceChange=_price_change(latest_price),
        summary=summary,
    )


async def _build_company_profile(session: AsyncSession, company: ListedCompany) -> AppCompanyProfileResponse:
    symbol = company.symbol.upper()
    snapshot = await _get_latest_snapshot(session, symbol)
    daily_factor = await _get_latest_factor(session, symbol)
    risk_rows = await _get_risk_flags(session, symbol)
    latest_analysis = await _get_latest_analysis_detail(session, symbol)
    price_rows = await _get_prices(session, symbol)
    financial_rows = await _get_financial_lines(session, symbol)
    news_rows = await _get_news(session, symbol)
    documents = await _get_documents(session, symbol)

    report_json = latest_analysis.report_json if latest_analysis else None
    report_markdown = latest_analysis.report_markdown if latest_analysis else None
    latest_price = price_rows[0] if price_rows else None
    score = latest_analysis.score_global if latest_analysis else (snapshot.total_score if snapshot else None)
    confidence = latest_analysis.confidence if latest_analysis else (snapshot.confidence_score if snapshot else None)
    recommendation = latest_analysis.recommendation if latest_analysis else (snapshot.recommendation if snapshot else None)

    market_cap = _to_float(_lookup_metric(snapshot, 'market_cap', 'marketCap', 'market_cap_bn_xof', 'market_cap_billion_xof'))
    pe = _to_float(_lookup_metric(snapshot, 'pe', 'pe_ratio'))
    pb = _to_float(_lookup_metric(snapshot, 'pb', 'pb_ratio'))
    peg = _to_float(_lookup_metric(snapshot, 'peg', 'peg_ratio'))
    dividend_yield = _normalize_percentage(_to_float(_lookup_metric(snapshot, 'dividend_yield', 'dividendYield')))
    beta = _to_float(_lookup_metric(snapshot, 'beta'))
    rsi = _derive_rsi(snapshot, daily_factor)
    macd = _derive_macd(snapshot, daily_factor)

    positive_factors = _extract_string_list(report_json, 'positive_factors')
    risks = _extract_string_list(report_json, 'risks')
    if not risks:
        risks = [row.description.replace('_', ' ') for row in risk_rows]
    limitations = _extract_string_list(report_json, 'limitations')
    governance_score = _governance_score(risk_rows, risks)
    factor_breakdown = _factor_breakdown(daily_factor, report_json, governance_score)
    moat_strength = _derive_moat_strength(score, company.sector or 'secteur BRVM')
    lynch_category = str(_lookup_metric(snapshot, 'lynch_category', 'lynchCategory') or _derive_lynch_category(score, company.sector or 'secteur BRVM'))
    moat_description = str(_lookup_metric(snapshot, 'moat_description', 'moatDescription') or _derive_moat_description(company.company_name, company.sector or 'secteur BRVM', moat_strength))
    technical_signal = str(_lookup_metric(snapshot, 'technical_signal', 'technicalSignal') or _technical_signal(recommendation, rsi, macd))
    graham_criteria = _build_graham_criteria(pe, pb, dividend_yield, score, confidence, risks)
    news_items = _build_news_items(news_rows)
    catalysts = _derive_catalysts(positive_factors, news_items, recommendation)
    financials = _build_financials(financial_rows, price_rows, score, dividend_yield)

    return AppCompanyProfileResponse(
        ticker=symbol,
        name=company.company_name,
        fullName=company.company_name,
        sector=company.sector or 'Secteur BRVM',
        country='UEMOA',
        sourceDomain=company.source_domain,
        logoColor=_color_for_symbol(symbol),
        score=score,
        confidence=confidence,
        recommendation=recommendation,
        analysisId=latest_analysis.analysis_id if latest_analysis else None,
        price=float(latest_price.close_price) if latest_price else None,
        priceChange=_price_change(latest_price),
        summary=_summary_from_report(report_json, report_markdown, company.company_name),
        description=_description_from_report(report_markdown, company.company_name),
        prices=_build_price_points(price_rows),
        latestPriceDate=latest_price.trade_date.isoformat() if latest_price else None,
        documents=documents,
        latestAnalysis=latest_analysis,
        risks=risks,
        positiveFactors=positive_factors,
        limitations=limitations,
        factorBreakdown=factor_breakdown,
        markdownPreview=report_markdown or 'Analyse detaillee indisponible.',
        financials=financials,
        marketCap=market_cap,
        pe=pe,
        pb=pb,
        peg=peg,
        dividendYield=dividend_yield,
        beta=beta,
        rsi=rsi,
        macd=macd,
        technicalSignal=technical_signal,
        moatStrength=moat_strength,
        moatDescription=moat_description,
        lynchCategory=lynch_category,
        grahamCriteria=graham_criteria,
        news=news_items,
        catalysts=catalysts,
    )


@router.get('/companies/top', response_model=AppCompanyCardListResponse)
async def get_top_companies(
    request: Request,
    limit: int = 10,
    _auth: AuthenticatedUser | None = Depends(require_endpoint_access('app.top_companies')),
    session: AsyncSession = Depends(get_db_session),
) -> AppCompanyCardListResponse:
    enforce_rate_limit(request, scope='app_companies_top', limit=120, window_seconds=60)
    limit = min(50, max(1, limit))

    rows = await session.scalars(
        select(ListedCompany)
        .where(ListedCompany.is_active.is_(True))
        .order_by(ListedCompany.symbol.asc())
        .limit(limit)
    )
    companies = list(rows.all())
    items = await _build_company_cards_parallel(session, companies)
    return AppCompanyCardListResponse(items=items)


@router.get('/companies/compare', response_model=AppCompareResponse)
async def compare_companies(
    request: Request,
    tickers: str,
    _auth: AuthenticatedUser = Depends(require_endpoint_access('app.compare_companies')),
    session: AsyncSession = Depends(get_db_session),
) -> AppCompareResponse:
    enforce_rate_limit(request, scope='app_companies_compare', limit=90, window_seconds=60)

    symbols = []
    for raw in tickers.split(','):
        symbol = raw.strip().upper()
        if symbol and symbol not in symbols:
            symbols.append(symbol)
    symbols = symbols[:4]

    if not symbols:
        return AppCompareResponse(items=[], leaderTicker=None, recommendationText='Aucune valeur selectionnee pour le comparateur.')

    companies = [await _get_company_or_404(session, symbol) for symbol in symbols]
    profiles = await _build_company_profiles_parallel(session, companies)
    items = [
        AppCompareCompany(
            ticker=profile.ticker,
            name=profile.name,
            fullName=profile.fullName,
            sector=profile.sector,
            country=profile.country,
            logoColor=profile.logoColor,
            score=profile.score,
            recommendation=profile.recommendation,
            price=profile.price,
            priceChange=profile.priceChange,
            confidence=profile.confidence,
            marketCap=profile.marketCap,
            pe=profile.pe,
            pb=profile.pb,
            peg=profile.peg,
            dividendYield=profile.dividendYield,
            beta=profile.beta,
            lynchCategory=profile.lynchCategory,
            moatStrength=profile.moatStrength,
            summary=profile.summary,
        )
        for profile in profiles
    ]

    leader = max(items, key=lambda item: ((item.score or -1), (item.confidence or -1))) if items else None
    if leader is None:
        text = 'Les donnees consolidees ne permettent pas encore de departager les valeurs selectionnees.'
    else:
        score_text = f'{leader.score:.0f}/100' if leader.score is not None else 'n/a'
        moat_text = leader.moatStrength or 'profil non qualifie'
        yield_text = f'{leader.dividendYield:.2f}%' if leader.dividendYield is not None else 'yield non documente'
        text = (
            f"Si vous deviez n'en choisir qu'une avec les donnees actuellement consolidees : {leader.name}. "
            f'Score le plus eleve ({score_text}), moat {moat_text} et {yield_text}.'
        )

    return AppCompareResponse(items=items, leaderTicker=leader.ticker if leader else None, recommendationText=text)


@router.get('/companies/{ticker}/profile', response_model=AppCompanyProfileResponse)
async def get_company_profile(
    request: Request,
    ticker: str,
    _auth: AuthenticatedUser = Depends(require_endpoint_access('app.company_profile')),
    session: AsyncSession = Depends(get_db_session),
) -> AppCompanyProfileResponse:
    enforce_rate_limit(request, scope='app_company_profile', limit=120, window_seconds=60)
    company = await _get_company_or_404(session, ticker)
    return await _build_company_profile(session, company)
