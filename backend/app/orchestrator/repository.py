from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AnalysisCitation, AnalysisReport, AnalysisRun
from app.orchestrator.schemas import EvidenceCitation, ReportOutput


@dataclass(frozen=True)
class AnalysisPersistPayload:
    run_id: str
    symbol: str
    mode: str
    profile: str
    prompt_version: str
    deterministic_score: float
    deterministic_recommendation: str
    deterministic_confidence: float
    data_coverage: float
    caps_applied: list[str]
    red_flags: list[str]
    requested_by_profile_id: str | None = None


async def create_analysis_run(session: AsyncSession, payload: AnalysisPersistPayload) -> AnalysisRun:
    row = AnalysisRun(
        id=payload.run_id,
        requested_by_profile_id=payload.requested_by_profile_id,
        company_symbol=payload.symbol,
        mode=payload.mode,
        profile=payload.profile,
        status="running",
        prompt_version=payload.prompt_version,
        deterministic_score=payload.deterministic_score,
        deterministic_recommendation=payload.deterministic_recommendation,
        deterministic_confidence=payload.deterministic_confidence,
        data_coverage=payload.data_coverage,
        caps_json={"caps_applied": payload.caps_applied},
        red_flags_json={"red_flags": payload.red_flags},
        llm_attempts=0,
        fallback_count=0,
        second_opinion_used=False,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def finalize_analysis_run_success(
    session: AsyncSession,
    *,
    run_id: str,
    model_used: str,
    provider_used: str,
    llm_latency_ms: int | None,
    llm_input_tokens: int | None,
    llm_output_tokens: int | None,
    llm_estimated_cost_usd: float | None,
    llm_attempts: int,
    fallback_count: int,
    second_opinion_used: bool,
    second_opinion_model: str | None,
    second_opinion_json: dict | None,
    metadata_json: dict | None,
) -> AnalysisRun:
    row = await session.scalar(select(AnalysisRun).where(AnalysisRun.id == run_id))
    if row is None:
        raise ValueError(f"analysis run not found: {run_id}")

    row.status = "completed"
    row.model_used = model_used
    row.provider_used = provider_used
    row.llm_latency_ms = llm_latency_ms
    row.llm_input_tokens = llm_input_tokens
    row.llm_output_tokens = llm_output_tokens
    row.llm_estimated_cost_usd = llm_estimated_cost_usd
    row.llm_attempts = llm_attempts
    row.fallback_count = fallback_count
    row.second_opinion_used = second_opinion_used
    row.second_opinion_model = second_opinion_model
    row.second_opinion_json = second_opinion_json
    row.metadata_json = metadata_json
    row.completed_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(row)
    return row


async def finalize_analysis_run_failure(
    session: AsyncSession,
    *,
    run_id: str,
    error_message: str,
    llm_attempts: int,
    fallback_count: int,
    metadata_json: dict | None,
) -> AnalysisRun:
    row = await session.scalar(select(AnalysisRun).where(AnalysisRun.id == run_id))
    if row is None:
        raise ValueError(f"analysis run not found: {run_id}")

    row.status = "failed"
    row.error_message = error_message
    row.llm_attempts = llm_attempts
    row.fallback_count = fallback_count
    row.metadata_json = metadata_json
    row.completed_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(row)
    return row


async def upsert_report(
    session: AsyncSession,
    *,
    run_id: str,
    symbol: str,
    report: ReportOutput,
    markdown_report: str,
    model_used: str,
    provider_used: str,
) -> AnalysisReport:
    existing = await session.scalar(select(AnalysisReport).where(AnalysisReport.analysis_run_id == run_id))
    data = report.model_dump(mode="json")

    if existing is None:
        row = AnalysisReport(
            analysis_run_id=run_id,
            company_symbol=symbol,
            report_json=data,
            markdown_report=markdown_report,
            recommendation=report.recommendation,
            score=report.score_global,
            confidence=report.confidence,
            model_used=model_used,
            provider_used=provider_used,
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row

    existing.report_json = data
    existing.markdown_report = markdown_report
    existing.recommendation = report.recommendation
    existing.score = report.score_global
    existing.confidence = report.confidence
    existing.model_used = model_used
    existing.provider_used = provider_used
    await session.commit()
    await session.refresh(existing)
    return existing


async def replace_report_citations(
    session: AsyncSession,
    *,
    run_id: str,
    citations: list[EvidenceCitation],
) -> int:
    await session.execute(delete(AnalysisCitation).where(AnalysisCitation.analysis_run_id == run_id))
    for idx, citation in enumerate(citations, start=1):
        session.add(
            AnalysisCitation(
                analysis_run_id=run_id,
                citation_rank=idx,
                citation_id=citation.citation_id,
                source_document_id=citation.source_document_id,
                chunk_id=citation.chunk_id,
                source_domain=citation.source_domain,
                doc_type=citation.doc_type,
                doc_year=citation.doc_year,
                excerpt=citation.excerpt,
                score=citation.score,
                evidence_type=citation.evidence_type,
            )
        )

    await session.commit()
    return len(citations)


async def get_analysis_run(session: AsyncSession, run_id: str) -> AnalysisRun | None:
    return await session.scalar(select(AnalysisRun).where(AnalysisRun.id == run_id))


async def get_analysis_report_by_run(session: AsyncSession, run_id: str) -> AnalysisReport | None:
    return await session.scalar(select(AnalysisReport).where(AnalysisReport.analysis_run_id == run_id))


async def list_analysis_citations_by_run(session: AsyncSession, run_id: str) -> list[AnalysisCitation]:
    rows = await session.scalars(
        select(AnalysisCitation)
        .where(AnalysisCitation.analysis_run_id == run_id)
        .order_by(AnalysisCitation.citation_rank.asc())
    )
    return list(rows.all())


async def get_latest_completed_run_for_symbol(session: AsyncSession, symbol: str) -> AnalysisRun | None:
    rows = await session.scalars(
        select(AnalysisRun)
        .where(AnalysisRun.company_symbol == symbol, AnalysisRun.status == "completed")
        .order_by(AnalysisRun.completed_at.desc().nullslast(), AnalysisRun.started_at.desc())
        .limit(1)
    )
    return rows.first()


async def list_recent_completed_runs(session: AsyncSession, *, limit: int = 50) -> list[AnalysisRun]:
    rows = await session.scalars(
        select(AnalysisRun)
        .where(AnalysisRun.status == "completed")
        .order_by(AnalysisRun.completed_at.desc().nullslast(), AnalysisRun.started_at.desc())
        .limit(limit)
    )
    return list(rows.all())
