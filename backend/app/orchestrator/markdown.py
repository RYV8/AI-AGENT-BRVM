from __future__ import annotations

from app.orchestrator.schemas import ReportOutput


def render_report_markdown(report: ReportOutput) -> str:
    lines: list[str] = []
    lines.append(f"# Rapport BRVM - {report.recommendation}")
    lines.append("")
    lines.append(f"- Score global: **{report.score_global:.2f}/100**")
    lines.append(f"- Confiance: **{report.confidence:.2f}**")
    lines.append("")

    lines.append("## Facteurs positifs")
    if report.positive_factors:
        for item in report.positive_factors:
            refs = ", ".join(item.citation_ids) if item.citation_ids else "sans citation"
            lines.append(f"- **{item.title}**: {item.detail} ({refs})")
    else:
        lines.append("- Aucun facteur positif explicite")
    lines.append("")

    lines.append("## Risques")
    if report.risks:
        for item in report.risks:
            refs = ", ".join(item.citation_ids) if item.citation_ids else "sans citation"
            lines.append(f"- **{item.title}**: {item.detail} ({refs})")
    else:
        lines.append("- Aucun risque explicite")
    lines.append("")

    lines.append("## Limitations")
    for item in report.limitations:
        lines.append(f"- {item}")
    lines.append("")

    lines.append("## Citations")
    for cite in report.citations:
        excerpt = cite.excerpt.replace("\n", " ").strip()
        lines.append(
            f"- {cite.citation_id} | {cite.source_domain} | {cite.doc_type or 'document'} | "
            f"score={cite.score if cite.score is not None else 'n/a'} | {excerpt}"
        )

    return "\n".join(lines)

