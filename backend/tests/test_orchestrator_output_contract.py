from __future__ import annotations

import pytest

from app.orchestrator.schemas import EvidenceCitation, ReportFactor, ReportOutput


def _citation() -> EvidenceCitation:
    return EvidenceCitation(
        citation_id="C1",
        source_domain="brvm.org",
        excerpt="Extrait de test.",
        evidence_type="internal_rag",
    )


def test_report_output_rejects_missing_limitations() -> None:
    with pytest.raises(ValueError):
        ReportOutput(
            recommendation="ATTENDRE",
            score_global=51,
            confidence=0.6,
            positive_factors=[
                ReportFactor(title="Facteur", detail="Detail", citation_ids=["C1"]),
            ],
            risks=[],
            limitations=[],
            factor_scores={"financial_quality": 0.5},
            citations=[_citation()],
            model_metadata={"model": "gpt-5.4"},
            disclaimers=["Avertissement"],
        )


def test_report_output_rejects_missing_citations() -> None:
    with pytest.raises(ValueError):
        ReportOutput(
            recommendation="ATTENDRE",
            score_global=51,
            confidence=0.6,
            positive_factors=[],
            risks=[],
            limitations=["Donnees partielles"],
            factor_scores={"financial_quality": 0.5},
            citations=[],
            model_metadata={"model": "gpt-5.4"},
            disclaimers=["Avertissement"],
        )


def test_report_output_accepts_minimum_contract() -> None:
    payload = ReportOutput(
        recommendation="DONNEES_INSUFFISANTES",
        score_global=40,
        confidence=0.44,
        positive_factors=[],
        risks=[
            ReportFactor(title="Risque liquidite", detail="Volume limite", citation_ids=["C1"]),
        ],
        limitations=["Couverture insuffisante"],
        factor_scores={"financial_quality": 0.4, "liquidity_marketability": 0.2},
        citations=[_citation()],
        model_metadata={"model": "gpt-5.4", "profile": "report_standard"},
        disclaimers=["Aide a la decision uniquement"],
    )

    assert payload.recommendation == "DONNEES_INSUFFISANTES"
