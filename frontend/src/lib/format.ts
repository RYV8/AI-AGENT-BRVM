import type { Recommendation } from "@/lib/api";

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "n/a";
  }
  return new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(value);
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "n/a";
  }
  return `${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(value)}%`;
}

export function formatFCFA(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "n/a";
  }
  return new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency: "XOF",
    maximumFractionDigits: 0,
  }).format(value);
}

export function recommendationClass(value: Recommendation | null | undefined): string {
  if (value === "ACHETER") return "rec-buy";
  if (value === "ACHAT_PRUDENT") return "rec-prudent";
  if (value === "ATTENDRE") return "rec-wait";
  if (value === "NE_PAS_ACHETER") return "rec-no";
  return "rec-insufficient";
}

export function scoreClass(score: number | null | undefined): string {
  if (score === null || score === undefined) return "score-flat";
  if (score >= 75) return "score-strong";
  if (score >= 60) return "score-medium";
  if (score >= 45) return "score-weak";
  return "score-risk";
}
