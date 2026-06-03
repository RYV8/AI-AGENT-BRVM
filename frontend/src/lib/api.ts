import { apiFetch, buildUrl, type ApiRequestOptions } from "@/lib/http";

export type Recommendation =
  | "ACHETER"
  | "ACHAT_PRUDENT"
  | "ATTENDRE"
  | "NE_PAS_ACHETER"
  | "DONNEES_INSUFFISANTES";

export type CompanyItem = {
  symbol: string;
  company_name: string;
  sector: string | null;
  is_active: boolean;
  source_domain: string;
  first_listed_date: string | null;
  last_seen_at: string;
};

export type Pagination = {
  total: number;
  page: number;
  page_size: number;
};

export type CompanyListResponse = {
  items: CompanyItem[];
  pagination: Pagination;
};

export type PriceItem = {
  trade_date: string;
  open_price: number;
  high_price: number;
  low_price: number;
  close_price: number;
  volume: number | null;
  value_traded: number | null;
  currency: string;
  quality_flag: string;
};

export type PriceListResponse = {
  symbol: string;
  items: PriceItem[];
  pagination: Pagination;
};

export type DocumentItem = {
  id: string;
  company_symbol: string | null;
  document_type: string;
  title: string;
  document_date: string | null;
  document_url: string;
  status: string;
  classification: string;
  source_confidence: number;
};

export type DocumentListResponse = {
  symbol: string;
  items: DocumentItem[];
  pagination: Pagination;
};

export type Citation = {
  citation_id: string;
  source_document_id: string | null;
  chunk_id: string | null;
  source_domain: string;
  doc_type: string | null;
  doc_year: number | null;
  excerpt: string;
  score: number | null;
  evidence_type: string;
};

export type AnalysisSummary = {
  analysis_id: string;
  symbol: string;
  mode: string;
  status: string;
  recommendation: Recommendation;
  score_global: number;
  confidence: number;
  created_at: string;
  model: string | null;
  provider: string | null;
};

export type AnalysisSummaryListResponse = {
  items: AnalysisSummary[];
  pagination: Pagination;
};

export type AnalysisDetail = {
  analysis_id: string;
  symbol: string;
  mode: string;
  status: string;
  recommendation: Recommendation | null;
  score_global: number | null;
  confidence: number | null;
  report_json: Record<string, unknown> | null;
  report_markdown: string | null;
  citations: Citation[];
  model: string | null;
  provider: string | null;
  profile: string;
  prompt_version: string;
  llm_attempts: number;
  fallback_count: number;
  llm_estimated_cost_usd: number | null;
  second_opinion_used: boolean;
  error_message: string | null;
  metadata_json: Record<string, unknown> | null;
  started_at: string;
  completed_at: string | null;
};

export type RealtimeMarketItem = {
  symbol: string;
  snapshot_time: string;
  last_price: number;
  day_change_pct: number | null;
  cumulative_volume: number | null;
};

export type RealtimeMarketResponse = {
  items: RealtimeMarketItem[];
  pagination: Pagination;
};

export type RealtimeEventItem = {
  id: string;
  event_type: string;
  severity: string;
  company_symbol: string;
  event_time: string;
  message: string;
  llm_explanation: string | null;
  llm_status: string;
  context: Record<string, unknown>;
};

export type RealtimeEventsResponse = {
  items: RealtimeEventItem[];
  pagination: Pagination;
};

export type ChatResponse = {
  answer: string;
  citations: Citation[];
  model_metadata: Record<string, unknown>;
};

export type ResearchWebResponse = {
  summary: string;
  findings: string[];
  external_sources: Citation[];
  model_metadata: Record<string, unknown>;
};

export type AppFactorBreakdownItem = {
  key: string;
  label: string;
  value: number;
};

export type AppPricePoint = {
  date: string;
  price: number;
};

export type AppFinancialPoint = {
  year: number;
  revenue: number;
  netIncome: number;
  margin: number | null;
  roe: number | null;
  dividend: number | null;
};

export type AppNewsItem = {
  title: string;
  date: string;
  source: string;
  sentiment: number;
};

export type AppGrahamCriteriaItem = {
  label: string;
  passes: boolean;
  detail: string;
};

export type AppCompanyCard = {
  ticker: string;
  name: string;
  fullName: string;
  sector: string;
  country: string;
  sourceDomain: string;
  logoColor: string;
  score: number | null;
  confidence: number | null;
  recommendation: string | null;
  analysisId: string | null;
  price: number | null;
  priceChange: number | null;
  summary: string;
};

export type AppCompanyCardListResponse = {
  items: AppCompanyCard[];
};

export type AppCompanyProfileResponse = {
  ticker: string;
  name: string;
  fullName: string;
  sector: string;
  country: string;
  sourceDomain: string;
  logoColor: string;
  score: number | null;
  confidence: number | null;
  recommendation: string | null;
  analysisId: string | null;
  price: number | null;
  priceChange: number | null;
  summary: string;
  description: string;
  prices: AppPricePoint[];
  latestPriceDate: string | null;
  documents: DocumentItem[];
  latestAnalysis: AnalysisDetail | null;
  risks: string[];
  positiveFactors: string[];
  limitations: string[];
  factorBreakdown: AppFactorBreakdownItem[];
  markdownPreview: string;
  financials: AppFinancialPoint[];
  marketCap: number | null;
  pe: number | null;
  pb: number | null;
  peg: number | null;
  dividendYield: number | null;
  beta: number | null;
  rsi: number | null;
  macd: string | null;
  technicalSignal: string | null;
  moatStrength: string | null;
  moatDescription: string | null;
  lynchCategory: string | null;
  grahamCriteria: AppGrahamCriteriaItem[];
  news: AppNewsItem[];
  catalysts: string[];
};

export type AppCompareCompany = {
  ticker: string;
  name: string;
  fullName: string;
  sector: string;
  country: string;
  logoColor: string;
  score: number | null;
  recommendation: string | null;
  price: number | null;
  priceChange: number | null;
  confidence: number | null;
  marketCap: number | null;
  pe: number | null;
  pb: number | null;
  peg: number | null;
  dividendYield: number | null;
  beta: number | null;
  lynchCategory: string | null;
  moatStrength: string | null;
  summary: string;
};

export type AppCompareResponse = {
  items: AppCompareCompany[];
  leaderTicker: string | null;
  recommendationText: string;
};

export type AcademyLessonProgress = {
  lesson_id: string;
  status: string;
  completion_percent: number;
  last_position_seconds: number | null;
  last_page: number | null;
  started_at: string | null;
  completed_at: string | null;
};

export type AcademyCourseProgress = {
  course_id: string;
  status: string;
  completion_percent: number;
  started_at: string | null;
  completed_at: string | null;
  last_lesson_id: string | null;
};

export type AcademyResource = {
  id: string;
  lesson_id: string;
  resource_type: string;
  title: string;
  description: string | null;
  url: string;
  mime_type: string | null;
  duration_seconds: number | null;
  order_index: number;
  is_downloadable: boolean;
  is_validation_resource: boolean;
};

export type AcademyLessonSummary = {
  id: string;
  slug: string;
  title: string;
  summary: string;
  estimated_duration_minutes: number;
  order_index: number;
  resource_count: number;
  resources: AcademyResource[];
  progress: AcademyLessonProgress | null;
};

export type AcademyCourseCard = {
  id: string;
  track_id: string;
  track_slug: string;
  track_title: string;
  slug: string;
  title: string;
  description: string;
  overview: string;
  cover_image_url: string | null;
  estimated_duration_minutes: number;
  order_index: number;
  lesson_count: number;
  completed_lesson_count: number;
  validation_resource_count: number;
  progress_percent: number;
  status: string;
  next_lesson_slug: string | null;
};

export type AcademyTrack = {
  id: string;
  slug: string;
  title: string;
  description: string;
  level: string;
  callout: string | null;
  order_index: number;
  course_count: number;
  total_duration_minutes: number;
  courses: AcademyCourseCard[];
};

export type AcademyTrackListResponse = {
  user_key: string;
  tracks: AcademyTrack[];
};

export type AcademyContinueLearning = {
  course_slug: string;
  course_title: string;
  lesson_slug: string;
  lesson_title: string;
  track_title: string;
  progress_percent: number;
};

export type AcademyDashboardSummary = {
  courses_started: number;
  courses_completed: number;
  lessons_completed: number;
  global_progress_percent: number;
};

export type AcademyDashboardResponse = {
  user_key: string;
  summary: AcademyDashboardSummary;
  continue_learning: AcademyContinueLearning | null;
  tracks: AcademyTrack[];
};

export type AcademyCourseDetailResponse = {
  user_key: string;
  track: AcademyTrack;
  course: AcademyCourseCard;
  progress: AcademyCourseProgress | null;
  lessons: AcademyLessonSummary[];
  first_lesson_slug: string | null;
  next_lesson_slug: string | null;
};

export type AcademyLessonDetailResponse = {
  user_key: string;
  track: AcademyTrack;
  course: AcademyCourseCard;
  course_progress: AcademyCourseProgress | null;
  lesson: AcademyLessonSummary;
  lesson_progress: AcademyLessonProgress | null;
  content_markdown: string;
  resources: AcademyResource[];
  lesson_navigation: AcademyLessonSummary[];
  previous_lesson_slug: string | null;
  next_lesson_slug: string | null;
};

export type AcademyProgressMutationResponse = {
  user_key: string;
  lesson_progress: AcademyLessonProgress | null;
  course_progress: AcademyCourseProgress | null;
};

export type AcademyLessonProgressPayload = {
  status?: string;
  completion_percent?: number;
  last_position_seconds?: number;
  last_page?: number;
};

export type AcademyCourseProgressPayload = {
  status?: string;
  completion_percent?: number;
  last_lesson_id?: string;
};

export type AcademyInvestorProfileHorizon = "moins_2" | "de_2_a_5" | "de_5_a_8" | "plus_8";
export type AcademyInvestorProfileReaction = "vendre" | "attendre" | "renforcer" | "acheter_plus";
export type AcademyInvestorProfileObjective = "dividendes" | "equilibre" | "croissance" | "opportunites";
export type AcademyInvestorProfileBudgetShare = "moins_10" | "de_10_a_20" | "de_20_a_35" | "plus_35";
export type AcademyInvestorProfileLiquidity = "evite" | "petite_ligne" | "attends" | "pas_bloquant";
export type AcademyInvestorProfileStyle = "revenu_regulier" | "bonne_affaire" | "croissance" | "occasion_tactique";

export type AcademyInvestorProfileAnswers = {
  horizon: AcademyInvestorProfileHorizon;
  reaction: AcademyInvestorProfileReaction;
  objective: AcademyInvestorProfileObjective;
  budget_share: AcademyInvestorProfileBudgetShare;
  liquidity: AcademyInvestorProfileLiquidity;
  style: AcademyInvestorProfileStyle;
};

export type AcademyInvestorProfileRecommendation = {
  slug: string;
  title: string;
  reason: string;
};

export type AcademyInvestorProfileAssessmentResponse = {
  answers: AcademyInvestorProfileAnswers;
  score: number;
  max_score: number;
  risk_profile: string;
  risk_profile_label: string;
  investment_style: string;
  investment_style_label: string;
  style_hint: string;
  recommendations: AcademyInvestorProfileRecommendation[];
  completed_at: string;
  saved: boolean;
};

export type AcademyInvestorProfileAssessmentStateResponse = {
  latest_assessment: AcademyInvestorProfileAssessmentResponse | null;
};

export type AcademyAdminResource = {
  id: string;
  lesson_id: string;
  resource_type: string;
  title: string;
  description: string | null;
  url: string;
  mime_type: string | null;
  duration_seconds: number | null;
  order_index: number;
  is_downloadable: boolean;
  is_published: boolean;
  is_validation_resource: boolean;
};

export type AcademyAdminLesson = {
  id: string;
  course_id: string;
  slug: string;
  title: string;
  summary: string;
  content_markdown: string;
  estimated_duration_minutes: number;
  order_index: number;
  is_published: boolean;
  resources: AcademyAdminResource[];
};

export type AcademyAdminCourse = {
  id: string;
  track_id: string;
  track_title: string;
  slug: string;
  title: string;
  description: string;
  overview: string;
  cover_image_url: string | null;
  estimated_duration_minutes: number;
  order_index: number;
  is_published: boolean;
  lessons: AcademyAdminLesson[];
};

export type AcademyAdminTrack = {
  id: string;
  slug: string;
  title: string;
  description: string;
  level: string;
  callout: string | null;
  order_index: number;
  is_published: boolean;
  courses: AcademyAdminCourse[];
};

export type AcademyAdminOverviewResponse = {
  tracks: AcademyAdminTrack[];
};

export type AcademyAdminTrackPayload = {
  slug: string;
  title: string;
  description: string;
  level: string;
  callout?: string | null;
  order_index?: number;
  is_published?: boolean;
};

export type AcademyAdminCoursePayload = {
  track_id: string;
  slug: string;
  title: string;
  description: string;
  overview: string;
  cover_image_url?: string | null;
  estimated_duration_minutes?: number;
  order_index?: number;
  is_published?: boolean;
};

export type AcademyAdminLessonPayload = {
  course_id: string;
  slug: string;
  title: string;
  summary: string;
  content_markdown: string;
  estimated_duration_minutes?: number;
  order_index?: number;
  is_published?: boolean;
};

export type AcademyAdminResourcePayload = {
  lesson_id: string;
  resource_type: string;
  title: string;
  description?: string | null;
  url: string;
  mime_type?: string | null;
  duration_seconds?: number | null;
  order_index?: number;
  is_downloadable?: boolean;
  is_published?: boolean;
};

export async function getAcademyInvestorProfileAssessment(
  options?: ApiRequestOptions,
): Promise<AcademyInvestorProfileAssessmentStateResponse> {
  return apiFetch<AcademyInvestorProfileAssessmentStateResponse>(
    "/api/v1/app/academy/investor-profile-assessment/latest",
    {},
    options,
  );
}

export async function submitAcademyInvestorProfileAssessment(
  payload: AcademyInvestorProfileAnswers,
  options?: ApiRequestOptions,
): Promise<AcademyInvestorProfileAssessmentResponse> {
  return apiFetch<AcademyInvestorProfileAssessmentResponse>(
    "/api/v1/app/academy/investor-profile-assessment",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function getCompanies(params?: {
  page?: number;
  pageSize?: number;
  search?: string;
  sector?: string;
  sort?: string;
  order?: "asc" | "desc";
}): Promise<CompanyListResponse> {
  const page = params?.page ?? 1;
  const pageSize = params?.pageSize ?? 20;
  const query = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });

  if (params?.search) query.set("search", params.search);
  if (params?.sector) query.set("sector", params.sector);
  if (params?.sort) query.set("sort", params.sort);
  if (params?.order) query.set("order", params.order);

  return apiFetch<CompanyListResponse>(`/api/v1/companies?${query.toString()}`);
}

export async function getCompany(ticker: string): Promise<CompanyItem> {
  return apiFetch<CompanyItem>(`/api/v1/companies/${encodeURIComponent(ticker.toUpperCase())}`);
}

export async function getCompanyPrices(
  ticker: string,
  params?: { page?: number; pageSize?: number },
): Promise<PriceListResponse> {
  const page = params?.page ?? 1;
  const pageSize = params?.pageSize ?? 50;
  return apiFetch<PriceListResponse>(
    `/api/v1/companies/${encodeURIComponent(ticker.toUpperCase())}/prices?page=${page}&page_size=${pageSize}`,
  );
}

export async function getCompanyDocuments(
  ticker: string,
  params?: { page?: number; pageSize?: number },
): Promise<DocumentListResponse> {
  const page = params?.page ?? 1;
  const pageSize = params?.pageSize ?? 30;
  return apiFetch<DocumentListResponse>(
    `/api/v1/companies/${encodeURIComponent(ticker.toUpperCase())}/documents?page=${page}&page_size=${pageSize}`,
  );
}

export async function getLatestAnalysis(ticker: string): Promise<AnalysisSummary> {
  return apiFetch<AnalysisSummary>(`/api/v1/analyses/latest/${encodeURIComponent(ticker.toUpperCase())}`);
}

export async function getAnalysisList(params?: {
  page?: number;
  pageSize?: number;
}): Promise<AnalysisSummaryListResponse> {
  const page = params?.page ?? 1;
  const pageSize = params?.pageSize ?? 20;
  return apiFetch<AnalysisSummaryListResponse>(`/api/v1/analyses?page=${page}&page_size=${pageSize}`);
}

export async function getAnalysisDetail(analysisId: string): Promise<AnalysisDetail> {
  return apiFetch<AnalysisDetail>(`/api/v1/analyses/${encodeURIComponent(analysisId)}`);
}

export type RunAnalysisPayload = {
  mode: "analysis_standard" | "analysis_premium";
  second_opinion?: boolean;
  payload: {
    symbol: string;
    data_coverage: number;
    financial: Record<string, number | null>;
    valuation: Record<string, number | null>;
    dividend: Record<string, number | null>;
    liquidity: Record<string, number | boolean | null>;
    technical: Record<string, number | null>;
    sentiment: Record<string, number | null>;
    growth_capital_score?: number;
    accounting_incoherence?: boolean;
    governance_red_flag?: boolean;
    measured_fields?: Record<string, number | string>;
    estimated_fields?: Record<string, number | string>;
    missing_fields?: string[];
  };
};

export async function runAnalysis(payload: RunAnalysisPayload): Promise<AnalysisDetail> {
  return apiFetch<AnalysisDetail>("/api/v1/analyses/run", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function askGroundedQuestion(payload: {
  ticker: string;
  question: string;
}): Promise<ChatResponse> {
  return apiFetch<ChatResponse>("/api/v1/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function runResearchWeb(payload: {
  ticker: string;
  question: string;
}): Promise<ResearchWebResponse> {
  return apiFetch<ResearchWebResponse>("/api/v1/research/web", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getRealtimeMarket(params?: {
  page?: number;
  pageSize?: number;
}): Promise<RealtimeMarketResponse> {
  const page = params?.page ?? 1;
  const pageSize = params?.pageSize ?? 50;
  return apiFetch<RealtimeMarketResponse>(`/api/v1/realtime/market?page=${page}&page_size=${pageSize}`);
}

export async function getRealtimeEvents(params?: {
  severity?: string;
  page?: number;
  pageSize?: number;
}): Promise<RealtimeEventsResponse> {
  const page = params?.page ?? 1;
  const pageSize = params?.pageSize ?? 50;
  const query = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });
  if (params?.severity) query.set("severity", params.severity);
  return apiFetch<RealtimeEventsResponse>(`/api/v1/realtime/events?${query.toString()}`);
}

export function getRealtimeSSEUrl(): string {
  return buildUrl("/realtime/events/stream");
}

export async function getAppTopCompanies(limit = 10): Promise<AppCompanyCardListResponse> {
  return apiFetch<AppCompanyCardListResponse>(`/api/v1/app/companies/top?limit=${limit}`);
}

export async function getAppCompanyProfile(ticker: string, options?: ApiRequestOptions): Promise<AppCompanyProfileResponse> {
  return apiFetch<AppCompanyProfileResponse>(`/api/v1/app/companies/${encodeURIComponent(ticker.toUpperCase())}/profile`, {}, options);
}

export async function getAppCompare(tickers: string[], options?: ApiRequestOptions): Promise<AppCompareResponse> {
  const query = new URLSearchParams({
    tickers: tickers.map((ticker) => ticker.toUpperCase()).join(","),
  });
  return apiFetch<AppCompareResponse>(`/api/v1/app/companies/compare?${query.toString()}`, {}, options);
}

export async function getAcademyTracks(options?: ApiRequestOptions): Promise<AcademyTrackListResponse> {
  return apiFetch<AcademyTrackListResponse>("/api/v1/app/academy/tracks", {}, options);
}

export async function getAcademyDashboard(options?: ApiRequestOptions): Promise<AcademyDashboardResponse> {
  return apiFetch<AcademyDashboardResponse>("/api/v1/app/academy/dashboard", {}, options);
}

export async function getAcademyCourse(
  courseSlug: string,
  options?: ApiRequestOptions,
): Promise<AcademyCourseDetailResponse> {
  return apiFetch<AcademyCourseDetailResponse>(
    `/api/v1/app/academy/courses/${encodeURIComponent(courseSlug)}`,
    {},
    options,
  );
}

export async function getAcademyLesson(
  courseSlug: string,
  lessonSlug: string,
  options?: ApiRequestOptions,
): Promise<AcademyLessonDetailResponse> {
  return apiFetch<AcademyLessonDetailResponse>(
    `/api/v1/app/academy/courses/${encodeURIComponent(courseSlug)}/lessons/${encodeURIComponent(lessonSlug)}`,
    {},
    options,
  );
}

export async function updateAcademyLessonProgress(
  lessonId: string,
  payload: AcademyLessonProgressPayload,
  options?: ApiRequestOptions,
): Promise<AcademyProgressMutationResponse> {
  return apiFetch<AcademyProgressMutationResponse>(
    `/api/v1/app/academy/progress/lessons/${encodeURIComponent(lessonId)}`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function updateAcademyCourseProgress(
  courseId: string,
  payload: AcademyCourseProgressPayload,
  options?: ApiRequestOptions,
): Promise<AcademyProgressMutationResponse> {
  return apiFetch<AcademyProgressMutationResponse>(
    `/api/v1/app/academy/progress/courses/${encodeURIComponent(courseId)}`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function getAdminAcademyOverview(options?: ApiRequestOptions): Promise<AcademyAdminOverviewResponse> {
  return apiFetch<AcademyAdminOverviewResponse>("/api/v1/admin/academy", {}, options);
}

export async function seedAdminAcademy(options?: ApiRequestOptions): Promise<AcademyAdminOverviewResponse> {
  return apiFetch<AcademyAdminOverviewResponse>("/api/v1/admin/academy/seed", { method: "POST" }, options);
}

export async function createAdminAcademyTrack(
  payload: AcademyAdminTrackPayload,
  options?: ApiRequestOptions,
): Promise<AcademyAdminTrack> {
  return apiFetch<AcademyAdminTrack>(
    "/api/v1/admin/academy/tracks",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function updateAdminAcademyTrack(
  trackId: string,
  payload: Partial<AcademyAdminTrackPayload>,
  options?: ApiRequestOptions,
): Promise<AcademyAdminTrack> {
  return apiFetch<AcademyAdminTrack>(
    `/api/v1/admin/academy/tracks/${encodeURIComponent(trackId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function deleteAdminAcademyTrack(
  trackId: string,
  options?: ApiRequestOptions,
): Promise<{ message: string; detail: string | null }> {
  return apiFetch<{ message: string; detail: string | null }>(
    `/api/v1/admin/academy/tracks/${encodeURIComponent(trackId)}`,
    { method: "DELETE" },
    options,
  );
}

export async function createAdminAcademyCourse(
  payload: AcademyAdminCoursePayload,
  options?: ApiRequestOptions,
): Promise<AcademyAdminCourse> {
  return apiFetch<AcademyAdminCourse>(
    "/api/v1/admin/academy/courses",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function updateAdminAcademyCourse(
  courseId: string,
  payload: Partial<AcademyAdminCoursePayload>,
  options?: ApiRequestOptions,
): Promise<AcademyAdminCourse> {
  return apiFetch<AcademyAdminCourse>(
    `/api/v1/admin/academy/courses/${encodeURIComponent(courseId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function deleteAdminAcademyCourse(
  courseId: string,
  options?: ApiRequestOptions,
): Promise<{ message: string; detail: string | null }> {
  return apiFetch<{ message: string; detail: string | null }>(
    `/api/v1/admin/academy/courses/${encodeURIComponent(courseId)}`,
    { method: "DELETE" },
    options,
  );
}

export async function createAdminAcademyLesson(
  payload: AcademyAdminLessonPayload,
  options?: ApiRequestOptions,
): Promise<AcademyAdminLesson> {
  return apiFetch<AcademyAdminLesson>(
    "/api/v1/admin/academy/lessons",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function updateAdminAcademyLesson(
  lessonId: string,
  payload: Partial<AcademyAdminLessonPayload>,
  options?: ApiRequestOptions,
): Promise<AcademyAdminLesson> {
  return apiFetch<AcademyAdminLesson>(
    `/api/v1/admin/academy/lessons/${encodeURIComponent(lessonId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function deleteAdminAcademyLesson(
  lessonId: string,
  options?: ApiRequestOptions,
): Promise<{ message: string; detail: string | null }> {
  return apiFetch<{ message: string; detail: string | null }>(
    `/api/v1/admin/academy/lessons/${encodeURIComponent(lessonId)}`,
    { method: "DELETE" },
    options,
  );
}

export async function createAdminAcademyResource(
  payload: AcademyAdminResourcePayload,
  options?: ApiRequestOptions,
): Promise<AcademyAdminResource> {
  return apiFetch<AcademyAdminResource>(
    "/api/v1/admin/academy/resources",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function updateAdminAcademyResource(
  resourceId: string,
  payload: Partial<AcademyAdminResourcePayload>,
  options?: ApiRequestOptions,
): Promise<AcademyAdminResource> {
  return apiFetch<AcademyAdminResource>(
    `/api/v1/admin/academy/resources/${encodeURIComponent(resourceId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function deleteAdminAcademyResource(
  resourceId: string,
  options?: ApiRequestOptions,
): Promise<{ message: string; detail: string | null }> {
  return apiFetch<{ message: string; detail: string | null }>(
    `/api/v1/admin/academy/resources/${encodeURIComponent(resourceId)}`,
    { method: "DELETE" },
    options,
  );
}

export function buildDefaultAnalysisPayload(symbol: string): RunAnalysisPayload {
  return {
    mode: "analysis_standard",
    second_opinion: false,
    payload: {
      symbol: symbol.toUpperCase(),
      data_coverage: 0.72,
      financial: {
        profit_margin: 0.11,
        return_on_equity: 0.16,
        debt_to_equity: 0.52,
        interest_coverage: 4.8,
        cash_conversion: 1.01,
        stability_score: 0.72,
      },
      valuation: {
        pe_ratio: 10.8,
        pb_ratio: 1.6,
        ev_ebitda: 6.4,
        margin_of_safety: 0.1,
        sector_relative_percentile: 48,
      },
      dividend: {
        dividend_yield: 0.056,
        payout_ratio: 0.44,
        growth_years: 5,
        continuity_ratio: 0.84,
      },
      liquidity: {
        avg_daily_volume: 92000,
        trading_frequency_ratio: 0.71,
        depth_score: 0.62,
        is_critical: false,
      },
      technical: {
        trend_score: 0.61,
        volatility_score: 0.59,
        relative_position_score: 0.6,
      },
      sentiment: {
        sentiment_score: 0.08,
        recency_days: 7,
      },
      growth_capital_score: 62,
      accounting_incoherence: false,
      governance_red_flag: false,
      measured_fields: {
        revenue: 1,
      },
      estimated_fields: {
        sentiment_proxy: 0.08,
      },
      missing_fields: ["free_float"],
    },
  };
}

export type WhatsAppVerificationStatus =
  | "unlinked"
  | "pending_verification"
  | "verified"
  | "expired"
  | "attempts_exhausted"
  | "cancelled"
  | "superseded"
  | "delivery_failed";

export type WhatsAppAccount = {
  id: string | null;
  phone_number: string | null;
  masked_phone_number: string | null;
  draft_phone_number: string | null;
  verification_status: WhatsAppVerificationStatus | string;
  verified: boolean;
  provider_name: string | null;
  verified_at: string | null;
  verification_requested_at: string | null;
  pending_challenge_id: string | null;
  pending_challenge_expires_at: string | null;
  plan_code: string;
  plan_allowed: boolean;
  can_send_messages: boolean;
  can_auto_send: boolean;
  opt_out_at: string | null;
  last_inbound_at: string | null;
  last_outbound_at: string | null;
};

export type WhatsAppHistoryItem = {
  id: string;
  ticker: string | null;
  company_name: string | null;
  assets: Array<"text" | "audio" | "video">;
  status: "queued" | "sent" | "error";
  provider_status: string;
  phone: string;
  trigger: "manual" | "auto" | "system";
  date: string;
  error_detail: string | null;
};

export type WhatsAppOverview = {
  account: WhatsAppAccount;
  history: WhatsAppHistoryItem[];
};

export type WhatsAppVerificationStartPayload = {
  phone_number: string;
  consent: boolean;
};

export type WhatsAppVerificationStartResponse = {
  message: string;
  account: WhatsAppAccount;
  challenge_id: string;
  expires_at: string;
  debug_code: string | null;
};

export type WhatsAppVerificationConfirmPayload = {
  challenge_id: string;
  code: string;
};

export type WhatsAppVerificationConfirmResponse = {
  message: string;
  account: WhatsAppAccount;
};

export type WhatsAppSendPackPayload = {
  analysis_id: string;
  asset_types: Array<"text" | "audio" | "video">;
  trigger?: "manual" | "auto";
};

export type WhatsAppSendPackResponse = {
  message: string;
  delivery: WhatsAppHistoryItem;
};

export async function getWhatsAppOverview(options?: ApiRequestOptions): Promise<WhatsAppOverview> {
  return apiFetch<WhatsAppOverview>("/api/v1/whatsapp/me", {}, options);
}

export async function startWhatsAppVerification(
  payload: WhatsAppVerificationStartPayload,
  options?: ApiRequestOptions,
): Promise<WhatsAppVerificationStartResponse> {
  return apiFetch<WhatsAppVerificationStartResponse>(
    "/api/v1/whatsapp/verification/start",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function confirmWhatsAppVerification(
  payload: WhatsAppVerificationConfirmPayload,
  options?: ApiRequestOptions,
): Promise<WhatsAppVerificationConfirmResponse> {
  return apiFetch<WhatsAppVerificationConfirmResponse>(
    "/api/v1/whatsapp/verification/confirm",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function unlinkWhatsAppAccount(
  options?: ApiRequestOptions,
): Promise<{ message: string; detail: string | null }> {
  return apiFetch<{ message: string; detail: string | null }>(
    "/api/v1/whatsapp/link",
    { method: "DELETE" },
    options,
  );
}

export async function sendWhatsAppPack(
  payload: WhatsAppSendPackPayload,
  options?: ApiRequestOptions,
): Promise<WhatsAppSendPackResponse> {
  return apiFetch<WhatsAppSendPackResponse>(
    "/api/v1/whatsapp/send-pack",
    {
      method: "POST",
      body: JSON.stringify({ ...payload, trigger: payload.trigger ?? "manual" }),
    },
    options,
  );
}
