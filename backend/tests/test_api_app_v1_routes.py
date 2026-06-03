from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from app.auth.deps import require_authenticated_user
from app.auth.service import AuthenticatedUser
from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    FinancialInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)
from app.analytics.service import AnalyticsService
from app.db.base import Base
from app.db.models import AnalysisCitation, AnalysisReport, AnalysisRun, NewsArticle, UserPreference, UserProfile
from app.db.session import get_db_session
from app.ingestion.repository import insert_documents, insert_market_prices, sync_source_registry, upsert_company_universe
from app.ingestion.types import DocumentRecord, PriceRecord
from app.main import create_app


def _payload(
    symbol: str,
    *,
    company_name: str,
    market_cap: float,
    pe_ratio: float,
    pb_ratio: float,
    peg_ratio: float,
    dividend_yield: float,
    beta: float,
    rsi: float,
    macd: str,
    score_bias: float,
) -> AnalysisInput:
    return AnalysisInput(
        symbol=symbol,
        data_coverage=0.84,
        financial=FinancialInputs(
            profit_margin=0.16,
            return_on_equity=0.21,
            debt_to_equity=0.38,
            interest_coverage=6.3,
            cash_conversion=1.05,
            stability_score=0.81,
        ),
        valuation=ValuationInputs(
            pe_ratio=pe_ratio,
            pb_ratio=pb_ratio,
            ev_ebitda=6.1,
            margin_of_safety=0.14,
            sector_relative_percentile=42,
        ),
        dividend=DividendInputs(
            dividend_yield=dividend_yield,
            payout_ratio=0.47,
            growth_years=5,
            continuity_ratio=0.87,
        ),
        liquidity=LiquidityInputs(
            avg_daily_volume=145000,
            trading_frequency_ratio=0.78,
            depth_score=0.72,
            is_critical=False,
        ),
        technical=TechnicalInputs(
            trend_score=0.60 + score_bias,
            volatility_score=0.58,
            relative_position_score=0.62 + score_bias,
        ),
        sentiment=SentimentInputs(sentiment_score=0.12 + score_bias / 2, recency_days=4),
        growth_capital_score=64 + score_bias * 10,
        measured_fields={
            'company_name': company_name,
            'market_cap': market_cap,
            'pe_ratio': pe_ratio,
            'pb_ratio': pb_ratio,
            'peg_ratio': peg_ratio,
            'dividend_yield': dividend_yield,
            'beta': beta,
            'rsi': rsi,
            'macd': macd,
            'lynch_category': 'stalwart' if symbol == 'SNTS' else 'slow-grower',
            'moat_description': f'{company_name} conserve une position robuste sur son marche BRVM.',
            'technical_signal': f'Signal technique favorable pour {company_name}.',
        },
        estimated_fields={
            'market_cap_billion_xof': market_cap,
        },
        missing_fields=['free_float'],
    )


async def _seed_app_data(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)
        await upsert_company_universe(session, symbol='SNTS', company_name='Sonatel', sector='Telecom', source_domain='brvm.org')
        await upsert_company_universe(session, symbol="BOAC", company_name="BOA Cote d'Ivoire", sector="Banque", source_domain="brvm.org")

        await insert_market_prices(
            session,
            source_domain='brvm.org',
            source_payload_id=None,
            records=[
                PriceRecord('SNTS', date(2024, 12, 31), Decimal('16800'), Decimal('17100'), Decimal('16650'), Decimal('17050'), 120000, Decimal('2046000000'), 'brvm.org'),
                PriceRecord('SNTS', date(2025, 12, 31), Decimal('17150'), Decimal('17420'), Decimal('17010'), Decimal('17380'), 122500, Decimal('2129050000'), 'brvm.org'),
                PriceRecord('SNTS', date(2026, 4, 20), Decimal('17400'), Decimal('17680'), Decimal('17320'), Decimal('17620'), 131000, Decimal('2308220000'), 'brvm.org'),
                PriceRecord('BOAC', date(2024, 12, 31), Decimal('5100'), Decimal('5200'), Decimal('5020'), Decimal('5160'), 86000, Decimal('443760000'), 'brvm.org'),
                PriceRecord('BOAC', date(2025, 12, 31), Decimal('5180'), Decimal('5290'), Decimal('5120'), Decimal('5250'), 89000, Decimal('467250000'), 'brvm.org'),
                PriceRecord('BOAC', date(2026, 4, 20), Decimal('5260'), Decimal('5345'), Decimal('5210'), Decimal('5310'), 91000, Decimal('483210000'), 'brvm.org'),
            ],
        )

        await insert_documents(
            session,
            source_domain='brvm.org',
            records=[
                DocumentRecord(
                    source_domain='brvm.org',
                    document_url='https://example.com/sonatel-rapport-2025.pdf',
                    title='Rapport annuel Sonatel 2025',
                    document_type='rapport_annuel',
                    company_symbol='SNTS',
                    document_date=date(2025, 12, 31),
                    classification='official',
                    confidence=0.95,
                )
            ],
        )

        analytics = AnalyticsService()
        await analytics.evaluate_and_persist(
            session,
            payload=_payload(
                'SNTS',
                company_name='Sonatel',
                market_cap=1800.0,
                pe_ratio=10.5,
                pb_ratio=1.7,
                peg_ratio=1.1,
                dividend_yield=0.056,
                beta=0.72,
                rsi=58.4,
                macd='bullish',
                score_bias=0.08,
            ),
            as_of_date=date(2026, 4, 20),
        )
        await analytics.evaluate_and_persist(
            session,
            payload=_payload(
                'BOAC',
                company_name="BOA Cote d'Ivoire",
                market_cap=410.0,
                pe_ratio=12.8,
                pb_ratio=1.9,
                peg_ratio=1.4,
                dividend_yield=0.041,
                beta=0.88,
                rsi=51.0,
                macd='neutral',
                score_bias=0.01,
            ),
            as_of_date=date(2026, 4, 20),
        )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        session.add(
            AnalysisRun(
                id='app-profile-run-snts',
                company_symbol='SNTS',
                mode='analysis_standard',
                profile='report_standard',
                status='completed',
                prompt_version='orchestrator-v1',
                deterministic_score=82.0,
                deterministic_recommendation='ACHETER',
                deterministic_confidence=0.77,
                data_coverage=0.84,
                caps_json={'caps_applied': []},
                red_flags_json={'red_flags': []},
                model_used='gpt-5.4',
                provider_used='openai',
                llm_attempts=1,
                fallback_count=0,
                second_opinion_used=False,
                started_at=now,
                completed_at=now,
            )
        )
        session.add(
            AnalysisReport(
                analysis_run_id='app-profile-run-snts',
                company_symbol='SNTS',
                report_json={
                    'recommendation': 'ACHETER',
                    'positive_factors': [
                        {'title': 'Cash-flow', 'detail': 'Generation de cash reguliere sur la periode recente.'},
                        {'title': 'Dividende', "detail": "Politique de distribution lisible pour l'actionnaire."},
                    ],
                    'risks': [
                        {'title': 'Regulation', "detail": "L'evolution du cadre telecom reste un point de vigilance."},
                    ],
                    'limitations': ['Couverture partielle de certains indicateurs de free float.'],
                    'factor_scores': {
                        'financial_quality': 84.0,
                        'valuation': 73.0,
                        'dividend': 79.0,
                        'growth_capital': 76.0,
                        'technical_regime': 68.0,
                        'sentiment_context': 65.0,
                    },
                },
                markdown_report='# Sonatel\n\nSonatel affiche une trajectoire robuste avec un dividende visible et un profil relativement defensif sur la BRVM.',
                recommendation='ACHETER',
                score=82.0,
                confidence=0.77,
                model_used='gpt-5.4',
                provider_used='openai',
            )
        )
        session.add(
            AnalysisCitation(
                analysis_run_id='app-profile-run-snts',
                citation_rank=1,
                citation_id='C1',
                source_domain='brvm.org',
                doc_type='rapport_annuel',
                doc_year=2025,
                excerpt='Extrait du rapport annuel Sonatel 2025 utilise comme preuve principale.',
                score=0.91,
                evidence_type='internal_rag',
            )
        )
        session.add(
            NewsArticle(
                company_symbol='SNTS',
                source_domain='sikafinance.com',
                source_classification='news',
                source_confidence=0.82,
                published_at=now,
                title='Sonatel confirme la solidite de sa distribution',
                body_text='Article de test pour la page profil.',
                source_url='https://example.com/news/sonatel-distribution',
                language='fr',
                content_checksum='checksum-sonatel-news-1',
                relevance_label='high',
                relevance_score=0.86,
                sentiment_label='positive',
                sentiment_score=0.54,
                is_deduplicated=True,
                is_relevant=True,
            )
        )
        await session.commit()


def _build_auth(*, plan_code: str = "standard", roles: list[str] | None = None) -> AuthenticatedUser:
    profile = UserProfile(
        id="test-app-profile-user",
        supabase_user_id="supabase-test-app-profile-user",
        email="app.user@example.com",
        full_name="App User",
        is_active=True,
    )
    preferences = UserPreference(id="prefs-test-app-profile-user", user_profile_id=profile.id)
    return AuthenticatedUser(
        profile=profile,
        roles=roles or (["standard", "pro"] if plan_code == "pro" else ["standard"]),
        plan_code=plan_code,
        preferences=preferences,
    )


def _build_app(sqlite_async_session_factory, auth: AuthenticatedUser | None = None) -> TestClient:
    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    if auth is not None:
        app.dependency_overrides[require_authenticated_user] = lambda: auth
    return TestClient(app)


async def test_app_top_companies_endpoint(sqlite_async_session_factory) -> None:
    await _seed_app_data(sqlite_async_session_factory)
    with _build_app(sqlite_async_session_factory) as client:
        response = client.get('/api/v1/app/companies/top?limit=2')

    assert response.status_code == 200
    payload = response.json()
    assert len(payload['items']) == 2
    assert payload['items'][0]['ticker'] == 'BOAC'
    assert any(item['ticker'] == 'SNTS' for item in payload['items'])
    assert all(item['summary'] for item in payload['items'])


async def test_app_company_profile_endpoint(sqlite_async_session_factory) -> None:
    await _seed_app_data(sqlite_async_session_factory)
    with _build_app(sqlite_async_session_factory) as client:
        unauthorized = client.get('/api/v1/app/companies/SNTS/profile')

    assert unauthorized.status_code == 401

    with _build_app(sqlite_async_session_factory, auth=_build_auth()) as client:
        response = client.get('/api/v1/app/companies/SNTS/profile')

    assert response.status_code == 200
    payload = response.json()
    assert payload['ticker'] == 'SNTS'
    assert payload['marketCap'] == 1800.0
    assert payload['pe'] == 10.5
    assert payload['dividendYield'] == 5.6
    assert payload['latestAnalysis']['analysis_id'] == 'app-profile-run-snts'
    assert len(payload['factorBreakdown']) >= 4
    assert len(payload['grahamCriteria']) == 7
    assert len(payload['financials']) >= 1
    assert payload['news'][0]['source'] == 'sikafinance.com'
    assert payload['moatStrength'] in {'fort', 'moyen', 'faible'}


async def test_app_compare_endpoint(sqlite_async_session_factory) -> None:
    await _seed_app_data(sqlite_async_session_factory)
    with _build_app(sqlite_async_session_factory, auth=_build_auth(plan_code="standard")) as client:
        forbidden = client.get('/api/v1/app/companies/compare?tickers=SNTS,BOAC')

    assert forbidden.status_code == 403
    assert forbidden.json()["detail"]["error"] == "plan_upgrade_required"

    with _build_app(sqlite_async_session_factory, auth=_build_auth(plan_code="investisseur")) as client:
        response = client.get('/api/v1/app/companies/compare?tickers=SNTS,BOAC')

    assert response.status_code == 200
    payload = response.json()
    assert len(payload['items']) == 2
    assert payload['leaderTicker'] == 'SNTS'
    assert "Si vous deviez n'en choisir qu'une" in payload['recommendationText']
