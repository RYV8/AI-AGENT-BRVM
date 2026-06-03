from __future__ import annotations

from app.core.exceptions import BRVMInfrastructureError
from app.orchestrator.schemas import EvidencePack, ReportOutput


class OrchestratorValidationError(BRVMInfrastructureError):
    """Raised when orchestrator output violates strict product guards."""


def _recommendation_rank(value: str) -> int:
    order = ["NE_PAS_ACHETER", "ATTENDRE", "ACHAT_PRUDENT", "ACHETER"]
    if value == "DONNEES_INSUFFISANTES":
        return -1
    return order.index(value)


def validate_report_against_evidence(report: ReportOutput, evidence_pack: EvidencePack) -> None:
    allowed_ids = {item.citation_id for item in evidence_pack.citations}
    if not allowed_ids:
        raise OrchestratorValidationError("evidence pack has no citations")

    for citation in report.citations:
        if citation.citation_id not in allowed_ids:
            raise OrchestratorValidationError(f"unknown citation id in report: {citation.citation_id}")

    deterministic = evidence_pack.deterministic
    det_recommendation = str(deterministic.get("recommendation", "DONNEES_INSUFFISANTES"))

    # LLM cannot make recommendation less prudent than deterministic output.
    if det_recommendation != "DONNEES_INSUFFISANTES":
        if _recommendation_rank(report.recommendation) > _recommendation_rank(det_recommendation):
            raise OrchestratorValidationError(
                "report recommendation cannot be less prudent than deterministic recommendation"
            )

    caps = set(evidence_pack.flags.get("caps_applied", []))
    if "coverage_lt_0_60" in caps and report.recommendation != "DONNEES_INSUFFISANTES":
        raise OrchestratorValidationError("coverage cap requires DONNEES_INSUFFISANTES")

    red_flags = set(evidence_pack.flags.get("red_flags", []))
    if "governance_red_flag" in red_flags and report.recommendation in {"ACHETER", "ACHAT_PRUDENT"}:
        raise OrchestratorValidationError("governance red flag cannot yield buy recommendation")
    if "accounting_incoherence" in red_flags and report.recommendation in {"ACHETER", "ACHAT_PRUDENT"}:
        raise OrchestratorValidationError("accounting incoherence cannot yield buy recommendation")


def validate_research_output_sources(citation_count: int) -> None:
    if citation_count <= 0:
        raise OrchestratorValidationError("research_web output requires at least one external source")

