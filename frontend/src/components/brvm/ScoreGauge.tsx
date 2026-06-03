interface ScoreGaugeProps {
  score: number | null | undefined;
  size?: "sm" | "md" | "lg";
  label?: string;
}

function gaugeColor(score: number | null | undefined) {
  if (score === null || score === undefined) return "var(--muted-foreground)";
  if (score >= 75) return "var(--bull)";
  if (score >= 55) return "var(--gold)";
  if (score >= 40) return "var(--neutral)";
  return "var(--bear)";
}

export function ScoreGauge({ score, size = "md", label }: ScoreGaugeProps) {
  const value = score === null || score === undefined ? null : Math.max(0, Math.min(100, Math.round(score)));
  const radius = size === "lg" ? 56 : size === "md" ? 42 : 30;
  const stroke = size === "lg" ? 10 : size === "md" ? 8 : 6;
  const circumference = 2 * Math.PI * radius;
  const offset = value === null ? circumference : circumference - (value / 100) * circumference;
  const dimension = (radius + stroke) * 2;
  const fontSize = size === "lg" ? "1.6rem" : size === "md" ? "1.1rem" : "0.85rem";

  return (
    <div className="relative inline-flex flex-col items-center">
      <svg width={dimension} height={dimension} className="-rotate-90">
        <circle
          cx={dimension / 2}
          cy={dimension / 2}
          r={radius}
          stroke="var(--border)"
          strokeWidth={stroke}
          fill="none"
        />
        <circle
          cx={dimension / 2}
          cy={dimension / 2}
          r={radius}
          stroke={gaugeColor(value)}
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          fill="none"
          className="transition-all duration-700"
        />
      </svg>

      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display num font-semibold tabular" style={{ fontSize }}>
          {value === null ? "--" : value}
        </span>
        {size !== "sm" && <span className="text-[10px] uppercase tracking-wider text-muted-foreground">/ 100</span>}
      </div>

      {label ? <span className="mt-1 text-xs text-muted-foreground">{label}</span> : null}
    </div>
  );
}
