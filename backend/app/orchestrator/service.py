from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.schemas import AnalysisInput, RecommendationResult
from app.analytics.service import AnalyticsService
from app.core.config import get_settings
from app.core.exceptions import ExternalAPIError, ProviderNotConfiguredError, RoutingError
from app.core.logging import get_logger
from app.knowledge.service import KnowledgeService
from app.knowledge.types import SearchFilters
from app.llm.factory import LLMProviderFactory, build_default_provider_factory
from app.llm.router import build_default_router
from app.llm.types import ModelSpec
from app.orchestrator.markdown import render_report_markdown
from app.orchestrator.costing import budget_for_profile, estimate_llm_cost_usd
from app.orchestrator.prompts import (
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    qa_user_prompt,
    realtime_explain_prompt,
    report_user_prompt,
    research_web_prompt,
)
from app.orchestrator.repository import (
    AnalysisPersistPayload,
    create_analysis_run,
    finalize_analysis_run_failure,
    finalize_analysis_run_success,
    replace_report_citations,
    upsert_report,
)
from app.orchestrator.schemas import (
    ChatAnswer,
    EvidenceCitation,
    EvidencePack,
    RealtimeExplainAnswer,
    ReportFactor,
    ReportOutput,
    ResearchWebOutput,
)
from app.orchestrator.types import AnalysisMode, profile_for_mode
from app.orchestrator.validation import OrchestratorValidationError, validate_report_against_evidence, validate_research_output_sources

logger = get_logger(__name__)

BUDGET_GUARDRAIL_NOTICE = (
    "Le plafond de coût LLM du profil a été atteint. Les relances coûteuses ont été stoppées pour éviter un surcoût."
)
BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE = (
    "Le plafond de coût LLM du profil a été atteint. La seconde opinion a été désactivée pour éviter un surcoût."
)
DETERMINISTIC_FALLBACK_MODEL = ModelSpec(model_id="deterministic_fallback", provider="internal")


@dataclass(frozen=True)
class LLMAttemptResult:
    content: str
    model: ModelSpec
    latency_ms: int
    input_tokens: int | None
    output_tokens: int | None


@dataclass(frozen=True)
class AnalysisRunResult:
    analysis_id: str
    status: str
    report: ReportOutput
    report_markdown: str
    evidence_pack: EvidencePack


class AnalysisOrchestrator:
    def __init__(
        self,
        analytics_service: AnalyticsService | None = None,
        knowledge_service: KnowledgeService | None = None,
        router=None,
        provider_factory: LLMProviderFactory | None = None,
    ) -> None:
        self.analytics_service = analytics_service or AnalyticsService()
        self.knowledge_service = knowledge_service or KnowledgeService()
        self._router = router
        self._provider_factory = provider_factory

    def _get_router(self):
        if self._router is None:
            self._router = build_default_router()
        return self._router

    def _get_provider_factory(self):
        if self._provider_factory is None:
            self._provider_factory = build_default_provider_factory()
        return self._provider_factory

    @staticmethod
    def _extract_token_usage(raw_response: dict) -> tuple[int | None, int | None]:
        usage = raw_response.get("usage", {}) if isinstance(raw_response, dict) else {}
        if not isinstance(usage, dict):
            return None, None
        prompt_tokens = usage.get("prompt_tokens")
        completion_tokens = usage.get("completion_tokens")
        in_tokens = int(prompt_tokens) if isinstance(prompt_tokens, int) else None
        out_tokens = int(completion_tokens) if isinstance(completion_tokens, int) else None
        return in_tokens, out_tokens

    async def _run_llm_with_fallback(
        self,
        *,
        profile: str,
        user_prompt: str,
        fallback_allowed: bool = True,
        excluded_models: set[str] | None = None,
    ) -> tuple[LLMAttemptResult, int, int]:
        candidates = self._get_router().fallback_chain(profile, excluded_models=excluded_models)
        if not candidates:
            raise RoutingError(f"No available model for profile '{profile}'")

        attempts = 0
        fallback_count = 0
        last_error: Exception | None = None

        for idx, model in enumerate(candidates):
            attempts += 1
            started = time.perf_counter()
            try:
                response = await self._get_provider_factory().chat_completions(
                    model=model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    max_tokens=1400,
                    temperature=0.1,
                )
                elapsed = int((time.perf_counter() - started) * 1000)
                content = str(response["choices"][0]["message"]["content"]).strip()
                input_tokens, output_tokens = self._extract_token_usage(response)
                return (
                    LLMAttemptResult(
                        content=content,
                        model=model,
                        latency_ms=elapsed,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                    ),
                    attempts,
                    fallback_count,
                )
            except (ExternalAPIError, ProviderNotConfiguredError, KeyError, TypeError, ValueError) as exc:
                last_error = exc
                if not fallback_allowed or idx == len(candidates) - 1:
                    break
                fallback_count += 1

        if last_error:
            raise last_error
        raise ExternalAPIError("Unknown LLM failure")

    @staticmethod
    def _merge_model_metadata(payload: dict, *, mode: AnalysisMode, model_id: str, provider: str, profile: str) -> dict:
        merged = dict(payload)
        model_meta = merged.get("model_metadata")
        if not isinstance(model_meta, dict):
            model_meta = {}
        model_meta.update(
            {
                "model": model_id,
                "provider": provider,
                "profile": profile,
                "prompt_version": PROMPT_VERSION,
                "mode": mode.value,
            }
        )
        merged["model_metadata"] = model_meta
        return merged

    def _build_report_from_evidence(
        self,
        *,
        evidence_pack: EvidencePack,
        llm_text: str,
        mode: AnalysisMode,
        used_model: str,
        used_provider: str,
    ) -> ReportOutput:
        deterministic = evidence_pack.deterministic

        positive = []
        for idx, item in enumerate(evidence_pack.citations[:3], start=1):
            positive.append(
                ReportFactor(
                    title=f"Preuve positive #{idx}",
                    detail=f"Source {item.source_domain}: {item.excerpt[:220]}",
                    citation_ids=[item.citation_id],
                )
            )

        risks = []
        for flag in evidence_pack.flags.get("red_flags", [])[:3]:
            risks.append(
                ReportFactor(
                    title=flag.replace("_", " ").upper(),
                    detail=f"Risque detecte par moteur deterministe: {flag}.",
                    citation_ids=[evidence_pack.citations[0].citation_id] if evidence_pack.citations else [],
                )
            )

        limitations = [
            "Le score est deterministe et dépend de la couverture des donnees disponibles.",
        ]
        if deterministic.get("recommendation") == "DONNEES_INSUFFISANTES":
            limitations.append("Donnees insuffisantes pour une recommandation exploitable.")

        if mode == AnalysisMode.RESEARCH_WEB:
            limitations.append("Resultat de recherche externe non injecte dans le scoring automatique.")

        report = ReportOutput(
            recommendation=str(deterministic["recommendation"]),
            score_global=float(deterministic["score"]),
            confidence=float(deterministic["confidence"]),
            positive_factors=positive,
            risks=risks,
            limitations=limitations,
            factor_scores={
                key: float(value)
                for key, value in evidence_pack.factors.items()
                if isinstance(value, (int, float))
            },
            citations=evidence_pack.citations,
            model_metadata={
                "model": used_model,
                "provider": used_provider,
                "profile": profile_for_mode(mode),
                "prompt_version": PROMPT_VERSION,
                "mode": mode.value,
            },
            disclaimers=[
                "Aide a la decision uniquement, pas de conseil d'investissement personnalise.",
                f"Synthese LLM controlee: {llm_text[:240]}",
            ],
        )
        validate_report_against_evidence(report, evidence_pack)
        return report

    async def _build_evidence_pack(
        self,
        *,
        session: AsyncSession,
        analysis_result: RecommendationResult,
        snapshot: dict,
        query: str,
        mode: AnalysisMode,
    ) -> EvidencePack:
        filters = SearchFilters(
            company_symbol=analysis_result.symbol,
            limit=8 if mode != AnalysisMode.QA_GROUNDED else 5,
        )
        citations = await self.knowledge_service.search_cited(
            session,
            query=query,
            filters=filters,
            persist_citations=True,
        )

        normalized_citations: list[EvidenceCitation] = []
        for idx, item in enumerate(citations.passages, start=1):
            normalized_citations.append(
                EvidenceCitation(
                    citation_id=f"C{idx}",
                    source_document_id=item.source_document_id,
                    chunk_id=item.chunk_id,
                    source_domain=item.source_domain,
                    doc_type=item.doc_type,
                    doc_year=item.doc_year,
                    excerpt=item.chunk_text[:1200],
                    score=item.score,
                    evidence_type="internal_rag",
                )
            )

        if not normalized_citations:
            normalized_citations.append(
                EvidenceCitation(
                    citation_id="C1",
                    source_domain="internal",
                    excerpt="Aucune citation documentaire disponible. Le rapport doit rester prudent.",
                    evidence_type="internal_rag",
                )
            )

        return EvidencePack(
            symbol=analysis_result.symbol,
            generated_at=datetime.now(timezone.utc),
            deterministic={
                "score": analysis_result.score,
                "recommendation": analysis_result.recommendation,
                "confidence": analysis_result.confidence,
            },
            coverage={
                "data_coverage": analysis_result.data_coverage,
                "measured_fields": snapshot.get("measured", {}),
                "estimated_fields": snapshot.get("estimated", {}),
                "missing_fields": snapshot.get("missing", []),
            },
            factors=snapshot.get("factor_scores", {}),
            flags={
                "caps_applied": analysis_result.caps_applied,
                "red_flags": analysis_result.red_flags,
            },
            citations=normalized_citations,
        )

    async def run_analysis(
        self,
        *,
        session: AsyncSession,
        mode: AnalysisMode,
        payload: AnalysisInput,
        second_opinion: bool = False,
        requested_by_profile_id: str | None = None,
    ) -> AnalysisRunResult:
        profile = profile_for_mode(mode)
        run_id = str(uuid.uuid4())
        settings = get_settings()
        budget_limit = budget_for_profile(settings, profile)
        budget_exceeded = False
        budget_notice: str | None = None
        budget_guardrail_applied = False
        second_opinion_blocked_by_budget = False

        recommendation_result, snapshot = await self.analytics_service.evaluate_and_persist(session, payload=payload)
        evidence_pack = await self._build_evidence_pack(
            session=session,
            analysis_result=recommendation_result,
            snapshot=snapshot,
            query=f"Analyse fondamentale {payload.symbol}",
            mode=mode,
        )

        await create_analysis_run(
            session,
            AnalysisPersistPayload(
                run_id=run_id,
                symbol=payload.symbol,
                mode=mode.value,
                profile=profile,
                prompt_version=PROMPT_VERSION,
                deterministic_score=recommendation_result.score,
                deterministic_recommendation=recommendation_result.recommendation,
                deterministic_confidence=recommendation_result.confidence,
                data_coverage=recommendation_result.data_coverage,
                caps_applied=recommendation_result.caps_applied,
                red_flags=recommendation_result.red_flags,
                requested_by_profile_id=requested_by_profile_id,
            ),
        )

        fallback_count = 0
        llm_attempts = 0
        total_prompt_tokens = 0
        total_completion_tokens = 0
        total_estimated_cost_usd = 0.0
        second_payload: dict | None = None
        second_opinion_model: str | None = None
        second_opinion_skipped_reason: str | None = None
        selected_llm_result: LLMAttemptResult | None = None
        llm_failure_reason: str | None = None
        llm_failure_error: str | None = None

        try:
            excluded_models: set[str] = set()
            max_validation_retries = 4
            report: ReportOutput | None = None

            for _ in range(max_validation_retries):
                try:
                    llm_result, call_attempts, call_fallback_count = await self._run_llm_with_fallback(
                        profile=profile,
                        user_prompt=report_user_prompt(mode=mode, evidence_pack=evidence_pack.model_dump(mode="json")),
                        fallback_allowed=True,
                        excluded_models=excluded_models,
                    )
                except (ExternalAPIError, ProviderNotConfiguredError, RoutingError, KeyError, TypeError, ValueError) as exc:
                    llm_failure_reason = (
                        "routing_unavailable_after_invalid_llm"
                        if selected_llm_result is not None
                        else "llm_unavailable"
                    )
                    llm_failure_error = str(exc)
                    logger.warning(
                        "analysis_report_llm_unavailable_using_deterministic_fallback",
                        analysis_id=run_id,
                        profile=profile,
                        error=llm_failure_error,
                        fallback_reason=llm_failure_reason,
                    )
                    break

                llm_attempts += call_attempts
                fallback_count += call_fallback_count
                selected_llm_result = llm_result
                total_prompt_tokens += int(llm_result.input_tokens or 0)
                total_completion_tokens += int(llm_result.output_tokens or 0)
                total_estimated_cost_usd += estimate_llm_cost_usd(
                    model_id=llm_result.model.model_id,
                    prompt_tokens=llm_result.input_tokens,
                    completion_tokens=llm_result.output_tokens,
                )
                budget_exceeded = total_estimated_cost_usd > budget_limit

                parsed = parse_json_object(llm_result.content)
                if parsed:
                    try:
                        merged = self._merge_model_metadata(
                            parsed,
                            mode=mode,
                            model_id=llm_result.model.model_id,
                            provider=llm_result.model.provider,
                            profile=profile,
                        )
                        candidate = ReportOutput.model_validate(merged)
                        candidate.factor_scores = {
                            key: float(value)
                            for key, value in evidence_pack.factors.items()
                            if isinstance(value, (int, float))
                        }
                        validate_report_against_evidence(candidate, evidence_pack)
                        report = candidate
                        break
                    except (OrchestratorValidationError, ValueError, TypeError) as exc:
                        logger.warning(
                            "analysis_report_validation_failed",
                            model=llm_result.model.model_id,
                            provider=llm_result.model.provider,
                            error=str(exc),
                        )

                excluded_models.add(llm_result.model.model_id)
                fallback_count += 1
                if budget_exceeded:
                    budget_guardrail_applied = True
                    budget_notice = BUDGET_GUARDRAIL_NOTICE
                    if second_opinion and mode in {AnalysisMode.ANALYSIS_PREMIUM, AnalysisMode.ANALYSIS_STANDARD}:
                        budget_notice = BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE
                    break

            if report is None:
                if selected_llm_result is None:
                    selected_llm_result = LLMAttemptResult(
                        content=f"Fallback deterministe sans reponse LLM valide: {llm_failure_error or 'indisponible'}",
                        model=DETERMINISTIC_FALLBACK_MODEL,
                        latency_ms=0,
                        input_tokens=0,
                        output_tokens=0,
                    )
                report = self._build_report_from_evidence(
                    evidence_pack=evidence_pack,
                    llm_text=selected_llm_result.content,
                    mode=mode,
                    used_model=selected_llm_result.model.model_id,
                    used_provider=selected_llm_result.model.provider,
                )
                report.model_metadata["fallback_reason"] = (
                    "budget_guardrail"
                    if budget_exceeded
                    else llm_failure_reason or "schema_or_validation_failure"
                )
                if llm_failure_error:
                    report.model_metadata["fallback_error"] = llm_failure_error[:500]

            llm_result = selected_llm_result

            if budget_exceeded:
                budget_guardrail_applied = True
                if budget_notice is None:
                    budget_notice = BUDGET_GUARDRAIL_NOTICE
                logger.warning(
                    "llm_budget_exceeded",
                    analysis_id=run_id,
                    profile=profile,
                    estimated_cost_usd=round(total_estimated_cost_usd, 6),
                    budget_limit_usd=budget_limit,
                )

            if second_opinion and mode in {AnalysisMode.ANALYSIS_PREMIUM, AnalysisMode.ANALYSIS_STANDARD}:
                if llm_result.model.provider == "internal":
                    second_opinion_skipped_reason = "primary_llm_unavailable"
                    report.model_metadata["second_opinion_skipped_reason"] = second_opinion_skipped_reason
                else:
                    second_opinion_candidates = self._get_router().fallback_chain("report_premium")
                    if not second_opinion_candidates:
                        second_opinion_skipped_reason = "no_second_opinion_model_available"
                        report.model_metadata["second_opinion_skipped_reason"] = second_opinion_skipped_reason
                    else:
                        estimated_prompt_tokens = max(int(llm_result.input_tokens or 0), 1200)
                        second_opinion_reserve_usd = max(
                            estimate_llm_cost_usd(
                                model_id=candidate.model_id,
                                prompt_tokens=estimated_prompt_tokens,
                                completion_tokens=1400,
                            )
                            for candidate in second_opinion_candidates
                        )

                        if budget_exceeded or total_estimated_cost_usd + second_opinion_reserve_usd > budget_limit:
                            second_opinion_blocked_by_budget = True
                            budget_guardrail_applied = True
                            budget_notice = BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE
                            logger.warning(
                                "llm_second_opinion_blocked_by_budget",
                                analysis_id=run_id,
                                profile=profile,
                                estimated_cost_usd=round(total_estimated_cost_usd, 6),
                                budget_limit_usd=budget_limit,
                                second_opinion_reserve_usd=round(second_opinion_reserve_usd, 6),
                            )
                        else:
                            try:
                                second_result, second_attempts, second_fallback = await self._run_llm_with_fallback(
                                    profile="report_premium",
                                    user_prompt=report_user_prompt(mode=mode, evidence_pack=evidence_pack.model_dump(mode="json")),
                                    fallback_allowed=True,
                                )
                            except (ExternalAPIError, ProviderNotConfiguredError, RoutingError, KeyError, TypeError, ValueError) as exc:
                                second_opinion_skipped_reason = "second_opinion_llm_unavailable"
                                report.model_metadata["second_opinion_skipped_reason"] = second_opinion_skipped_reason
                                report.model_metadata["second_opinion_error"] = str(exc)[:500]
                                logger.warning(
                                    "llm_second_opinion_unavailable",
                                    analysis_id=run_id,
                                    profile=profile,
                                    error=str(exc),
                                )
                            else:
                                llm_attempts += second_attempts
                                fallback_count += second_fallback
                                second_opinion_model = second_result.model.model_id
                                total_prompt_tokens += int(second_result.input_tokens or 0)
                                total_completion_tokens += int(second_result.output_tokens or 0)
                                total_estimated_cost_usd += estimate_llm_cost_usd(
                                    model_id=second_result.model.model_id,
                                    prompt_tokens=second_result.input_tokens,
                                    completion_tokens=second_result.output_tokens,
                                )
                                budget_exceeded = total_estimated_cost_usd > budget_limit
                                if budget_exceeded:
                                    budget_guardrail_applied = True
                                    budget_notice = BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE
                                    logger.warning(
                                        "llm_budget_exceeded",
                                        analysis_id=run_id,
                                        profile=profile,
                                        estimated_cost_usd=round(total_estimated_cost_usd, 6),
                                        budget_limit_usd=budget_limit,
                                    )
                                second_payload = {
                                    "summary": second_result.content[:500],
                                    "model": second_result.model.model_id,
                                    "provider": second_result.model.provider,
                                }

            if budget_guardrail_applied and budget_notice and budget_notice not in report.disclaimers and len(report.disclaimers) < 4:
                report.disclaimers.append(budget_notice)

            if budget_guardrail_applied:
                report.model_metadata["budget_guardrail_applied"] = True
                if second_opinion_blocked_by_budget:
                    report.model_metadata["second_opinion_blocked_by_budget"] = True

            markdown = render_report_markdown(report)
            await upsert_report(
                session,
                run_id=run_id,
                symbol=payload.symbol,
                report=report,
                markdown_report=markdown,
                model_used=llm_result.model.model_id,
                provider_used=llm_result.model.provider,
            )
            await replace_report_citations(session, run_id=run_id, citations=report.citations)
            await finalize_analysis_run_success(
                session,
                run_id=run_id,
                model_used=llm_result.model.model_id,
                provider_used=llm_result.model.provider,
                llm_latency_ms=llm_result.latency_ms,
                llm_input_tokens=total_prompt_tokens,
                llm_output_tokens=total_completion_tokens,
                llm_estimated_cost_usd=round(total_estimated_cost_usd, 6),
                llm_attempts=llm_attempts,
                fallback_count=fallback_count,
                second_opinion_used=bool(second_payload),
                second_opinion_model=second_opinion_model,
                second_opinion_json=second_payload,
                metadata_json={
                    "mode": mode.value,
                    "budget_limit_usd": budget_limit,
                    "estimated_cost_usd": round(total_estimated_cost_usd, 6),
                    "budget_exceeded": budget_exceeded,
                    "budget_guardrail_applied": budget_guardrail_applied,
                    "budget_notice": budget_notice,
                    "second_opinion_requested": second_opinion,
                    "second_opinion_blocked_by_budget": second_opinion_blocked_by_budget,
                    "second_opinion_skipped_reason": second_opinion_skipped_reason,
                    "llm_profile": profile,
                    "prompt_version": PROMPT_VERSION,
                },
            )
            return AnalysisRunResult(
                analysis_id=run_id,
                status="completed",
                report=report,
                report_markdown=markdown,
                evidence_pack=evidence_pack,
            )
        except (
            ExternalAPIError,
            ProviderNotConfiguredError,
            RoutingError,
            OrchestratorValidationError,
            ValueError,
            TypeError,
            KeyError,
        ) as exc:
            await finalize_analysis_run_failure(
                session,
                run_id=run_id,
                error_message=str(exc),
                llm_attempts=llm_attempts,
                fallback_count=fallback_count,
                metadata_json={
                    "mode": mode.value,
                    "llm_profile": profile,
                    "prompt_version": PROMPT_VERSION,
                },
            )
            logger.warning("analysis_orchestrator_failed", analysis_id=run_id, error=str(exc))
            raise

    async def chat_grounded(
        self,
        *,
        session: AsyncSession,
        ticker: str,
        question: str,
    ) -> ChatAnswer:
        filters = SearchFilters(company_symbol=ticker, limit=6)
        cited = await self.knowledge_service.search_cited(
            session,
            query=question,
            filters=filters,
            persist_citations=True,
        )
        citations: list[EvidenceCitation] = []
        for idx, item in enumerate(cited.passages, start=1):
            citations.append(
                EvidenceCitation(
                    citation_id=f"Q{idx}",
                    source_document_id=item.source_document_id,
                    chunk_id=item.chunk_id,
                    source_domain=item.source_domain,
                    doc_type=item.doc_type,
                    doc_year=item.doc_year,
                    excerpt=item.chunk_text[:1000],
                    score=item.score,
                    evidence_type="internal_rag",
                )
            )

        llm_result, _, _ = await self._run_llm_with_fallback(
            profile=profile_for_mode(AnalysisMode.QA_GROUNDED),
            user_prompt=qa_user_prompt(
                ticker=ticker,
                question=question,
                evidence_pack={
                    "symbol": ticker,
                    "citations": [item.model_dump(mode="json") for item in citations],
                },
            ),
            fallback_allowed=True,
        )

        answer = llm_result.content
        if not answer:
            answer = "Je ne peux pas repondre de facon fiable avec les preuves disponibles."

        return ChatAnswer(
            answer=answer[:4000],
            citations=citations,
            model_metadata={
                "model": llm_result.model.model_id,
                "provider": llm_result.model.provider,
                "profile": profile_for_mode(AnalysisMode.QA_GROUNDED),
                "prompt_version": PROMPT_VERSION,
            },
        )

    async def explain_realtime_event(self, *, event_payload: dict) -> RealtimeExplainAnswer:
        llm_result, _, _ = await self._run_llm_with_fallback(
            profile=profile_for_mode(AnalysisMode.REALTIME_EXPLAIN),
            user_prompt=realtime_explain_prompt(event_payload=event_payload),
            fallback_allowed=True,
        )
        return RealtimeExplainAnswer(
            explanation=llm_result.content[:400],
            model_metadata={
                "model": llm_result.model.model_id,
                "provider": llm_result.model.provider,
                "profile": profile_for_mode(AnalysisMode.REALTIME_EXPLAIN),
                "prompt_version": PROMPT_VERSION,
            },
        )

    async def research_web(self, *, ticker: str, question: str) -> ResearchWebOutput:
        llm_result, _, _ = await self._run_llm_with_fallback(
            profile=profile_for_mode(AnalysisMode.RESEARCH_WEB),
            user_prompt=research_web_prompt(ticker=ticker, question=question),
            fallback_allowed=True,
        )

        external = [
            EvidenceCitation(
                citation_id="W1",
                source_domain="research_web",
                excerpt=llm_result.content[:300],
                evidence_type="research_web",
            )
        ]
        validate_research_output_sources(len(external))

        findings = []
        for line in llm_result.content.splitlines():
            stripped = line.strip(" -\t")
            if stripped:
                findings.append(stripped)
            if len(findings) >= 5:
                break

        return ResearchWebOutput(
            summary=llm_result.content[:5000],
            findings=findings,
            external_sources=external,
            model_metadata={
                "model": llm_result.model.model_id,
                "provider": llm_result.model.provider,
                "profile": profile_for_mode(AnalysisMode.RESEARCH_WEB),
                "prompt_version": PROMPT_VERSION,
                "isolated_from_scoring": True,
            },
        )


def parse_json_object(raw: str) -> dict:
    text = raw.strip()
    if not text:
        return {}
    if text.startswith("```"):
        text = text.strip("`")
        if "\n" in text:
            text = text.split("\n", 1)[1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {}
    if isinstance(data, dict):
        return data
    return {}
