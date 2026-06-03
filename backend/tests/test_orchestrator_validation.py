from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.orchestrator.schemas import EvidenceCitation, EvidencePack, ReportOutput
from app.orchestrator.validation import OrchestratorValidationError, validate_report_against_evidence


def _evidence_pack() -> EvidencePack:
    return EvidencePack(
        symbol="SNTS",
        generated_at=datetime.now(timezone.utc),
        deterministic={
            "score": 52.0,
            "recommendation": "ATTENDRE",
            "confidence": 0.61,
        },
        coverage={"data_coverage": 0.72},
        factors={},
        flags={"caps_applied": [], "red_flags": []},
        citations=[
            EvidenceCitation(
                citation_id="C1",
                source_domain="brvm.org",
                excerpt="Document officiel.",
                evidence_type="internal_rag",
            )
        ],
    )


def test_validation_rejects_unknown_citation_id() -> None:
    evidence = _evidence_pack()
    report = ReportOutput(
        recommendation="ATTENDRE",
        score_global=52,
        confidence=0.61,
        positive_factors=[],
        risks=[],
        limitations=["test"],
        factor_scores={"financial_quality": 0.6},
        citations=[
            EvidenceCitation(
                citation_id="C2",
                source_domain="brvm.org",
                excerpt="invalid id",
            )
        ],
        model_metadata={},
        disclaimers=[],
    )

    with pytest.raises(OrchestratorValidationError):
        validate_report_against_evidence(report, evidence)


def test_validation_rejects_less_prudent_recommendation() -> None:
    evidence = _evidence_pack()
    report = ReportOutput(
        recommendation="ACHETER",
        score_global=82,
        confidence=0.8,
        positive_factors=[],
        risks=[],
        limitations=["test"],
        factor_scores={"financial_quality": 0.7},
        citations=evidence.citations,
        model_metadata={},
        disclaimers=[],
    )

    with pytest.raises(OrchestratorValidationError):
        validate_report_against_evidence(report, evidence)


def test_validation_accepts_same_or_more_prudent_recommendation() -> None:
    evidence = _evidence_pack()
    report = ReportOutput(
        recommendation="NE_PAS_ACHETER",
        score_global=35,
        confidence=0.5,
        positive_factors=[],
        risks=[],
        limitations=["test"],
        factor_scores={"financial_quality": 0.4},
        citations=evidence.citations,
        model_metadata={},
        disclaimers=[],
    )

    validate_report_against_evidence(report, evidence)
