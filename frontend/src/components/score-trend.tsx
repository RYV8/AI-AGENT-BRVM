import { formatNumber, scoreClass } from "@/lib/format";

function clampScore(value: number): number {
  if (Number.isNaN(value)) return 0;
  return Math.max(0, Math.min(100, value));
}

function toScoreLabel(value: number): string {
  return `${formatNumber(value)}/100`;
}

export function ScoreTrend({
  score,
  confidence,
}: {
  score: number | null | undefined;
  confidence: number | null | undefined;
}) {
  const normalizedScore = clampScore(score ?? 0);
  const normalizedConfidence = clampScore((confidence ?? 0) * 100);

  return (
    <div className="score-trend">
      <div className="trend-row">
        <div className="trend-meta">
          <p className="trend-label">Score global</p>
          <p className={`trend-value ${scoreClass(score)}`}>{toScoreLabel(normalizedScore)}</p>
        </div>
        <div className="trend-bar" aria-label="Progression score global">
          <span style={{ width: `${normalizedScore}%` }} />
        </div>
      </div>

      <div className="trend-row">
        <div className="trend-meta">
          <p className="trend-label">Conviction</p>
          <p className="trend-value">{toScoreLabel(normalizedConfidence)}</p>
        </div>
        <div className="trend-bar trend-bar-soft" aria-label="Progression conviction">
          <span style={{ width: `${normalizedConfidence}%` }} />
        </div>
      </div>
    </div>
  );
}
