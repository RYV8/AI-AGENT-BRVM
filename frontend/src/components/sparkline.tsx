export function Sparkline({ values, width = 360, height = 120 }: { values: number[]; width?: number; height?: number }) {
  if (values.length < 2) {
    return <div className="sparkline-empty">Pas assez de donnees pour le graphique</div>;
  }

  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const points = values
    .map((value, index) => {
      const x = (index / (values.length - 1)) * width;
      const y = height - ((value - min) / range) * height;
      return String(x.toFixed(2)) + "," + String(y.toFixed(2));
    })
    .join(" ");

  const trendUp = values[values.length - 1] >= values[0];

  return (
    <svg className="sparkline" viewBox={"0 0 " + String(width) + " " + String(height)} role="img" aria-label="Courbe de prix">
      <polyline className="sparkline-grid" points={"0," + String(height - 1) + " " + String(width) + "," + String(height - 1)} />
      <polyline className={trendUp ? "sparkline-line-up" : "sparkline-line-down"} points={points} />
    </svg>
  );
}
