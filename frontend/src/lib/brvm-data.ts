import {
  getAppCompanyProfile,
  getAppCompare,
  getAppTopCompanies,
  type AnalysisDetail,
  type AppCompanyCard,
  type AppCompareCompany,
  type AppCompanyProfileResponse,
  type AppFactorBreakdownItem,
  type DocumentItem,
  type Recommendation,
} from "@/lib/api";
import { ApiError, getApiErrorMessage, type ApiRequestOptions } from "@/lib/http";

export type VerdictLabel = Recommendation | "CONSERVER" | "VENDRE";

export type PriceChartPoint = {
  date: string;
  price: number;
};

export type FinancialChartPoint = {
  year: number;
  revenue: number;
  netIncome: number;
  ebitda: number;
  margin: number;
  roe: number;
  dividend: number;
  eps: number;
  bookValue: number;
  debt: number;
  cashflow: number;
};

export type FactorKey = "fundamentals" | "technical" | "sentiment" | "governance" | "valuation";

export type ScoreBreakdown = Record<FactorKey, number>;

export type FactorBreakdown = {
  key: FactorKey;
  label: string;
  value: number;
};

export type GrahamCriterion = {
  label: string;
  passes: boolean;
  detail: string;
};

export type NewsView = {
  date: string;
  title: string;
  source: string;
  sentiment: number;
};

export type CompanyCardView = {
  ticker: string;
  name: string;
  fullName: string;
  sector: string;
  country: string;
  sourceDomain: string;
  logoColor: string;
  score: number | null;
  confidence: number | null;
  recommendation: VerdictLabel | null;
  analysisId: string | null;
  price: number | null;
  priceChange: number | null;
  summary: string;
  longTermAnalysis: string;
  marketCap: number | null;
  pe: number | null;
  peg: number | null;
  pb: number | null;
  dividendYield: number | null;
  beta: number | null;
  liquidity: string | null;
  lynchCategory: string | null;
  moatStrength: string | null;
  scoreBreakdown: ScoreBreakdown;
};

export type CompanyProfileView = CompanyCardView & {
  description: string;
  prices: PriceChartPoint[];
  latestPriceDate: string | null;
  documents: DocumentItem[];
  latestAnalysis: AnalysisDetail | null;
  risks: string[];
  positiveFactors: string[];
  limitations: string[];
  factorBreakdown: FactorBreakdown[];
  markdownPreview: string;
  financials: FinancialChartPoint[];
  grahamCriteria: GrahamCriterion[];
  moatDescription: string;
  rsi: number | null;
  macd: string | null;
  technicalSignal: string;
  catalysts: string[];
  news: NewsView[];
};

export type CompareCompaniesView = {
  items: CompanyCardView[];
  leaderTicker: string | null;
  recommendationText: string;
};

export class BrvmDataError extends Error {
  code: "not_found" | "unavailable";
  status: number | null;

  constructor(code: "not_found" | "unavailable", message: string, status: number | null = null) {
    super(message);
    this.name = "BrvmDataError";
    this.code = code;
    this.status = status;
  }
}

const FACTOR_ORDER: FactorKey[] = ["fundamentals", "technical", "sentiment", "governance", "valuation"];

const FACTOR_LABELS: Record<FactorKey, string> = {
  fundamentals: "Fondamentaux",
  technical: "Technique",
  sentiment: "Sentiment",
  governance: "Gouvernance",
  valuation: "Valorisation",
};

function normalizeTicker(value: string): string {
  return value.trim().toUpperCase();
}

function toBrvmDataError(error: unknown, fallback: string): BrvmDataError {
  if (error instanceof BrvmDataError) {
    return error;
  }
  if (error instanceof ApiError && error.status === 404) {
    return new BrvmDataError("not_found", error.message || "Ressource introuvable.", 404);
  }
  return new BrvmDataError(
    "unavailable",
    getApiErrorMessage(error, fallback),
    error instanceof ApiError ? error.status : null,
  );
}

export function isBrvmDataNotFound(error: unknown): boolean {
  return error instanceof BrvmDataError && error.code === "not_found";
}

export function getBrvmDataErrorMessage(
  error: unknown,
  fallback = "Le service BRVM est temporairement indisponible.",
): string {
  return toBrvmDataError(error, fallback).message;
}

function clampScore(value: number | null | undefined): number {
  const safe = typeof value === "number" && Number.isFinite(value) ? value : 58;
  return Math.max(0, Math.min(100, Math.round(safe)));
}

function cleanText(value: string | null | undefined): string {
  if (!value) return "";
  return value.replace(/[#*_`>-]/g, " ").replace(/\s+/g, " ").trim();
}

function chartNumber(value: number | null | undefined): number {
  return typeof value === "number" && Number.isFinite(value) ? value : Number.NaN;
}

function defaultScoreBreakdown(score: number | null | undefined): ScoreBreakdown {
  const base = clampScore(score);
  return {
    fundamentals: clampScore(base + 6),
    technical: clampScore(base - 4),
    sentiment: clampScore(base - 2),
    governance: clampScore(base + 2),
    valuation: clampScore(base),
  };
}

function normalizeFactorKey(key: string): FactorKey | null {
  if (key === "fundamentals" || key === "technical" || key === "sentiment" || key === "governance" || key === "valuation") {
    return key;
  }
  return null;
}

function buildScoreBreakdown(items: AppFactorBreakdownItem[] | undefined, score: number | null | undefined): ScoreBreakdown {
  const breakdown = defaultScoreBreakdown(score);
  for (const item of items ?? []) {
    const key = normalizeFactorKey(item.key);
    if (!key) continue;
    breakdown[key] = clampScore(item.value);
  }
  return breakdown;
}

function buildFactorBreakdown(items: AppFactorBreakdownItem[] | undefined, scoreBreakdown: ScoreBreakdown): FactorBreakdown[] {
  const labels = new Map<FactorKey, string>();
  const values = new Map<FactorKey, number>();

  for (const item of items ?? []) {
    const key = normalizeFactorKey(item.key);
    if (!key) continue;
    labels.set(key, item.label || FACTOR_LABELS[key]);
    values.set(key, typeof item.value === "number" && Number.isFinite(item.value) ? item.value : scoreBreakdown[key]);
  }

  return FACTOR_ORDER.map((key) => ({
    key,
    label: labels.get(key) ?? FACTOR_LABELS[key],
    value: values.get(key) ?? scoreBreakdown[key],
  }));
}

function buildLongTermAnalysis(profile: AppCompanyProfileResponse): string {
  const plain = cleanText(profile.markdownPreview);
  if (plain) return plain.slice(0, 400);

  const segments = [
    profile.summary,
    profile.positiveFactors[0],
    profile.catalysts[0],
    profile.risks[0],
  ].filter((value): value is string => Boolean(value && value.trim()));

  return segments.join(" ") || "Historique detaille indisponible pour le moment.";
}

function deriveLiquidity(profile: AppCompanyProfileResponse): string | null {
  const liquidityCriterion = profile.grahamCriteria.find((criterion) => criterion.label.toLowerCase().includes("liquid"));
  if (liquidityCriterion) {
    return liquidityCriterion.passes ? "non critique" : "sous surveillance";
  }
  return null;
}

function toPriceSeries(points: AppCompanyProfileResponse["prices"]): PriceChartPoint[] {
  return points.map((point) => ({
    date: point.date,
    price: point.price,
  }));
}

function toFinancialSeries(points: AppCompanyProfileResponse["financials"]): FinancialChartPoint[] {
  return points.map((point) => {
    const margin = point.margin ?? (point.revenue ? Number(((point.netIncome / point.revenue) * 100).toFixed(2)) : null);
    const roe = point.roe ?? null;
    const dividend = point.dividend ?? null;

    return {
      year: point.year,
      revenue: point.revenue,
      netIncome: point.netIncome,
      ebitda: Number((point.netIncome * 1.35).toFixed(2)),
      margin: chartNumber(margin),
      roe: chartNumber(roe),
      dividend: chartNumber(dividend),
      eps: chartNumber(null),
      bookValue: chartNumber(null),
      debt: chartNumber(null),
      cashflow: Number((point.netIncome * 1.2).toFixed(2)),
    };
  });
}

function mapCard(apiCard: AppCompanyCard): CompanyCardView {
  const scoreBreakdown = defaultScoreBreakdown(apiCard.score);

  return {
    ticker: apiCard.ticker,
    name: apiCard.name,
    fullName: apiCard.fullName,
    sector: apiCard.sector,
    country: apiCard.country,
    sourceDomain: apiCard.sourceDomain,
    logoColor: apiCard.logoColor,
    score: apiCard.score,
    confidence: apiCard.confidence,
    recommendation: apiCard.recommendation as VerdictLabel | null,
    analysisId: apiCard.analysisId,
    price: apiCard.price,
    priceChange: apiCard.priceChange,
    summary: apiCard.summary,
    longTermAnalysis: apiCard.summary,
    marketCap: null,
    pe: null,
    peg: null,
    pb: null,
    dividendYield: null,
    beta: null,
    liquidity: null,
    lynchCategory: null,
    moatStrength: null,
    scoreBreakdown,
  };
}

function mapCompareCompany(item: AppCompareCompany): CompanyCardView {
  const scoreBreakdown = defaultScoreBreakdown(item.score);

  return {
    ticker: item.ticker,
    name: item.name,
    fullName: item.fullName,
    sector: item.sector,
    country: item.country,
    sourceDomain: "BRVM Insight",
    logoColor: item.logoColor,
    score: item.score,
    confidence: item.confidence,
    recommendation: item.recommendation as VerdictLabel | null,
    analysisId: null,
    price: item.price,
    priceChange: item.priceChange,
    summary: item.summary,
    longTermAnalysis: item.summary,
    marketCap: item.marketCap,
    pe: item.pe,
    peg: item.peg,
    pb: item.pb,
    dividendYield: item.dividendYield,
    beta: item.beta,
    liquidity: null,
    lynchCategory: item.lynchCategory,
    moatStrength: item.moatStrength,
    scoreBreakdown,
  };
}

function mapProfile(profile: AppCompanyProfileResponse): CompanyProfileView {
  const scoreBreakdown = buildScoreBreakdown(profile.factorBreakdown, profile.score);

  return {
    ticker: profile.ticker,
    name: profile.name,
    fullName: profile.fullName,
    sector: profile.sector,
    country: profile.country,
    sourceDomain: profile.sourceDomain,
    logoColor: profile.logoColor,
    score: profile.score,
    confidence: profile.confidence,
    recommendation: profile.recommendation as VerdictLabel | null,
    analysisId: profile.analysisId,
    price: profile.price,
    priceChange: profile.priceChange,
    summary: profile.summary,
    longTermAnalysis: buildLongTermAnalysis(profile),
    marketCap: profile.marketCap,
    pe: profile.pe,
    peg: profile.peg,
    pb: profile.pb,
    dividendYield: profile.dividendYield,
    beta: profile.beta,
    liquidity: deriveLiquidity(profile),
    lynchCategory: profile.lynchCategory,
    moatStrength: profile.moatStrength,
    scoreBreakdown,
    description: profile.description,
    prices: toPriceSeries(profile.prices),
    latestPriceDate: profile.latestPriceDate,
    documents: profile.documents,
    latestAnalysis: profile.latestAnalysis,
    risks: profile.risks,
    positiveFactors: profile.positiveFactors,
    limitations: profile.limitations,
    factorBreakdown: buildFactorBreakdown(profile.factorBreakdown, scoreBreakdown),
    markdownPreview: profile.markdownPreview,
    financials: toFinancialSeries(profile.financials),
    grahamCriteria: profile.grahamCriteria,
    moatDescription: profile.moatDescription ?? "Avantage concurrentiel detaille indisponible.",
    rsi: profile.rsi,
    macd: profile.macd,
    technicalSignal: profile.technicalSignal ?? "Signal technique indisponible.",
    catalysts: profile.catalysts,
    news: profile.news.map((item) => ({
      date: item.date,
      title: item.title,
      source: item.source,
      sentiment: item.sentiment,
    })),
  };
}

function toCardView(profile: CompanyProfileView): CompanyCardView {
  return {
    ticker: profile.ticker,
    name: profile.name,
    fullName: profile.fullName,
    sector: profile.sector,
    country: profile.country,
    sourceDomain: profile.sourceDomain,
    logoColor: profile.logoColor,
    score: profile.score,
    confidence: profile.confidence,
    recommendation: profile.recommendation,
    analysisId: profile.analysisId,
    price: profile.price,
    priceChange: profile.priceChange,
    summary: profile.summary,
    longTermAnalysis: profile.longTermAnalysis,
    marketCap: profile.marketCap,
    pe: profile.pe,
    peg: profile.peg,
    pb: profile.pb,
    dividendYield: profile.dividendYield,
    beta: profile.beta,
    liquidity: profile.liquidity,
    lynchCategory: profile.lynchCategory,
    moatStrength: profile.moatStrength,
    scoreBreakdown: profile.scoreBreakdown,
  };
}

export async function loadCompanyCards(limit = 10): Promise<CompanyCardView[]> {
  try {
    const response = await getAppTopCompanies(limit);
    return response.items.map(mapCard);
  } catch (error) {
    throw toBrvmDataError(error, "Les cartes entreprises BRVM sont temporairement indisponibles.");
  }
}

export async function loadCompanyCardsByTickers(tickers: string[], options?: ApiRequestOptions): Promise<CompanyCardView[]> {
  const normalizedTickers = Array.from(new Set(tickers.map(normalizeTicker))).filter(Boolean);
  const profiles = await Promise.all(normalizedTickers.map((ticker) => loadCompanyProfile(ticker, options)));
  return profiles.filter((profile): profile is CompanyProfileView => profile !== null).map(toCardView);
}

export async function loadCompanyProfile(ticker: string, options?: ApiRequestOptions): Promise<CompanyProfileView | null> {
  try {
    const response = await getAppCompanyProfile(normalizeTicker(ticker), options);
    return mapProfile(response);
  } catch (error) {
    const dataError = toBrvmDataError(error, "La fiche entreprise est temporairement indisponible.");
    if (dataError.code === "not_found") {
      return null;
    }
    throw dataError;
  }
}

export async function loadCompareCompanies(tickers: string[], options?: ApiRequestOptions): Promise<CompareCompaniesView> {
  const normalizedTickers = Array.from(new Set(tickers.map(normalizeTicker))).filter(Boolean).slice(0, 4);
  if (normalizedTickers.length === 0) {
    return {
      items: [],
      leaderTicker: null,
      recommendationText: "Aucune valeur selectionnee pour le comparateur.",
    };
  }

  try {
    const response = await getAppCompare(normalizedTickers, options);
    return {
      items: response.items.map(mapCompareCompany),
      leaderTicker: response.leaderTicker,
      recommendationText: response.recommendationText,
    };
  } catch (error) {
    throw toBrvmDataError(error, "Le moteur de comparaison BRVM est temporairement indisponible.");
  }
}

export function verdictLabel(value: VerdictLabel | null | undefined): string {
  if (!value) return "Analyse en attente";
  return value.replace(/_/g, " ");
}
