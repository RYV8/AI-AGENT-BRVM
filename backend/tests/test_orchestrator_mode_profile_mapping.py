from __future__ import annotations

from app.orchestrator.types import AnalysisMode, profile_for_mode


def test_mode_to_profile_mapping() -> None:
    assert profile_for_mode(AnalysisMode.ANALYSIS_STANDARD) == "report_standard"
    assert profile_for_mode(AnalysisMode.ANALYSIS_PREMIUM) == "report_premium"
    assert profile_for_mode(AnalysisMode.QA_GROUNDED) == "report_standard"
    assert profile_for_mode(AnalysisMode.RESEARCH_WEB) == "research_web"
    assert profile_for_mode(AnalysisMode.REALTIME_EXPLAIN) == "route_short"
