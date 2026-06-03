type RadarMetric = {
  label: string;
  value: number;
};

type Point = {
  x: number;
  y: number;
};

function clamp01(value: number): number {
  if (Number.isNaN(value)) return 0;
  return Math.max(0, Math.min(1, value));
}

export function AnalysisRadar({
  metrics,
  size = 280,
}: {
  metrics: RadarMetric[];
  size?: number;
}) {
  const items = metrics.slice(0, 8);
  if (items.length < 3) {
    return <p className="muted">Donnees insuffisantes pour afficher le radar d'analyse.</p>;
  }

  const center = size / 2;
  const outerRadius = size * 0.38;
  const rings = [0.25, 0.5, 0.75, 1];

  function angleAt(index: number): number {
    return (Math.PI * 2 * index) / items.length - Math.PI / 2;
  }

  function toPoint(index: number, normalizedRadius: number): Point {
    const angle = angleAt(index);
    const radius = outerRadius * normalizedRadius;
    return {
      x: center + Math.cos(angle) * radius,
      y: center + Math.sin(angle) * radius,
    };
  }

  const polygon = items
    .map((item, index) => {
      const point = toPoint(index, clamp01(item.value));
      return `${point.x.toFixed(2)},${point.y.toFixed(2)}`;
    })
    .join(" ");

  return (
    <div className="radar-wrap">
      <svg className="analysis-radar" viewBox={`0 0 ${size} ${size}`} role="img" aria-label="Radar des sous-scores d'analyse">
        {rings.map((ring) => {
          const points = items
            .map((_, index) => {
              const p = toPoint(index, ring);
              return `${p.x.toFixed(2)},${p.y.toFixed(2)}`;
            })
            .join(" ");
          return <polygon key={`ring-${ring}`} className="radar-ring" points={points} />;
        })}

        {items.map((_, index) => {
          const p = toPoint(index, 1);
          return <line key={`axis-${index}`} className="radar-axis" x1={center} y1={center} x2={p.x} y2={p.y} />;
        })}

        <polygon className="radar-shape" points={polygon} />

        {items.map((item, index) => {
          const p = toPoint(index, 1.12);
          return (
            <text key={`label-${item.label}`} className="radar-label" x={p.x} y={p.y} textAnchor="middle">
              {item.label}
            </text>
          );
        })}
      </svg>
    </div>
  );
}
