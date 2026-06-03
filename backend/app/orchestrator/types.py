from __future__ import annotations

from enum import StrEnum


class AnalysisMode(StrEnum):
    ANALYSIS_STANDARD = "analysis_standard"
    ANALYSIS_PREMIUM = "analysis_premium"
    QA_GROUNDED = "qa_grounded"
    RESEARCH_WEB = "research_web"
    REALTIME_EXPLAIN = "realtime_explain"


def profile_for_mode(mode: AnalysisMode) -> str:
    if mode == AnalysisMode.ANALYSIS_STANDARD:
        return "report_standard"
    if mode == AnalysisMode.ANALYSIS_PREMIUM:
        return "report_premium"
    if mode == AnalysisMode.QA_GROUNDED:
        return "report_standard"
    if mode == AnalysisMode.RESEARCH_WEB:
        return "research_web"
    if mode == AnalysisMode.REALTIME_EXPLAIN:
        return "route_short"
    return "report_standard"

