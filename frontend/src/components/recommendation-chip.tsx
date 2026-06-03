import type { Recommendation } from "@/lib/api";
import { recommendationClass } from "@/lib/format";

export function RecommendationChip({
  recommendation,
}: {
  recommendation: Recommendation | null | undefined;
}) {
  const label = recommendation ?? "DONNEES_INSUFFISANTES";
  return <span className={`recommendation-chip ${recommendationClass(label)}`}>{label.replaceAll("_", " ")}</span>;
}
