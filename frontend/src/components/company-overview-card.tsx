import Link from "next/link";

import type { AnalysisSummary, CompanyItem } from "@/lib/api";
import { formatNumber, formatPercent, scoreClass } from "@/lib/format";
import { RecommendationChip } from "@/components/recommendation-chip";
import { ScoreTrend } from "@/components/score-trend";

export function CompanyOverviewCard({
  company,
  analysis,
}: {
  company: CompanyItem;
  analysis: AnalysisSummary | null;
}) {
  return (
    <article className="panel company-card">
      <div className="company-head">
        <div>
          <p className="company-symbol">{company.symbol}</p>
          <h3>{company.company_name}</h3>
          <p className="muted">{company.sector ?? "Secteur non renseigne"}</p>
        </div>
        <RecommendationChip recommendation={analysis?.recommendation} />
      </div>

      <div className="metric-grid">
        <div className="metric-cell">
          <p className="metric-label">Score</p>
          <p className={"metric-value " + scoreClass(analysis?.score_global)}>{formatNumber(analysis?.score_global)}</p>
        </div>
        <div className="metric-cell">
          <p className="metric-label">Conviction</p>
          <p className="metric-value">{formatPercent((analysis?.confidence ?? 0) * 100)}</p>
        </div>
      </div>

      <div className="card-trend-wrap">
        <ScoreTrend score={analysis?.score_global} confidence={analysis?.confidence} />
      </div>

      <div className="button-row compact-row">
        <Link href={"/ticker/" + company.symbol} className="ghost-button small-button">
          Voir le dossier
        </Link>
        <Link href={"/qa?ticker=" + company.symbol} className="ghost-button small-button">
          Poser une question
        </Link>
      </div>
    </article>
  );
}
