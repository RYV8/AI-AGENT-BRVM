import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { URL } from "node:url";

import { academyStore } from "./academy-fixtures.mjs";

const FRONTEND_PORT = Number(process.env.E2E_FRONTEND_PORT ?? 3100);
const BACKEND_PORT = Number(process.env.E2E_BACKEND_PORT ?? 4100);
const FRONTEND_ORIGIN = process.env.E2E_FRONTEND_ORIGIN ?? `http://127.0.0.1:${FRONTEND_PORT}`;
const BACKEND_ORIGIN = process.env.E2E_BACKEND_ORIGIN ?? `http://127.0.0.1:${BACKEND_PORT}`;

const COMPANY_FIXTURES = {
  SNTCI: {
    ticker: "SNTCI",
    name: "Sonatel",
    fullName: "SONATEL",
    sector: "Telecoms",
    country: "Senegal",
    sourceDomain: "brvm.example",
    logoColor: "#1F4D3F",
    score: 76,
    confidence: 0.88,
    recommendation: "ACHETER",
    analysisId: "analysis-sntci",
    price: 24000,
    priceChange: 1.8,
    summary: "Leader telecom avec un historique solide et des flux defensifs.",
  },
  BOA: {
    ticker: "BOA",
    name: "Bank of Africa",
    fullName: "BANK OF AFRICA CI",
    sector: "Banque",
    country: "Cote d'Ivoire",
    sourceDomain: "brvm.example",
    logoColor: "#C8932B",
    score: 71,
    confidence: 0.81,
    recommendation: "ACHAT_PRUDENT",
    analysisId: "analysis-boa",
    price: 4200,
    priceChange: 0.9,
    summary: "Profil bancaire resilient avec une rentabilite correcte.",
  },
  ETIT: {
    ticker: "ETIT",
    name: "Ecobank CI",
    fullName: "ECOBANK CI",
    sector: "Banque",
    country: "Cote d'Ivoire",
    sourceDomain: "brvm.example",
    logoColor: "#0F766E",
    score: 64,
    confidence: 0.76,
    recommendation: "ATTENDRE",
    analysisId: "analysis-etit",
    price: 6200,
    priceChange: -0.4,
    summary: "Qualite correcte, mais execution et valuation appellent a la prudence.",
  },
  ORAC: {
    ticker: "ORAC",
    name: "Oragroup",
    fullName: "ORAGROUP",
    sector: "Banque",
    country: "Togo",
    sourceDomain: "brvm.example",
    logoColor: "#B45309",
    score: 58,
    confidence: 0.72,
    recommendation: "ATTENDRE",
    analysisId: "analysis-orac",
    price: 1425,
    priceChange: -1.2,
    summary: "Dossier bancaire plus cyclique avec des catalyseurs encore a confirmer.",
  },
};

function jsonResponse(res, statusCode, payload, extraHeaders = {}) {
  res.writeHead(statusCode, {
    "content-type": "application/json; charset=utf-8",
    "access-control-allow-origin": res.req.headers.origin || FRONTEND_ORIGIN,
    "access-control-allow-credentials": "true",
    "access-control-allow-methods": "GET,POST,PUT,DELETE,OPTIONS",
    "access-control-allow-headers": "Content-Type, Cookie, X-Service-Secret, Authorization",
    ...extraHeaders,
  });
  res.end(JSON.stringify(payload));
}

function parseCookies(header) {
  const cookies = {};
  if (!header) return cookies;
  for (const part of header.split(";")) {
    const index = part.indexOf("=");
    if (index === -1) continue;
    const name = part.slice(0, index).trim();
    const value = part.slice(index + 1).trim();
    if (name) cookies[name] = decodeURIComponent(value);
  }
  return cookies;
}

function getAcademyUserKey(req) {
  const cookies = parseCookies(req.headers.cookie);
  return cookies.brvm_session || "invite";
}

function resolveSessionProfile(sessionToken) {
  const token = String(sessionToken || "").toLowerCase();
  if (token.includes("admin")) {
    return {
      planCode: token.includes("pro") ? "pro" : "standard",
      roles: token.includes("pro") ? ["standard", "pro", "admin"] : ["standard", "admin"],
    };
  }
  if (token.includes("investisseur")) {
    return { planCode: "investisseur", roles: ["standard"] };
  }
  if (token.includes("pro")) {
    return { planCode: "pro", roles: ["standard", "pro"] };
  }
  return { planCode: "standard", roles: ["standard"] };
}

function buildSessionPayload(sessionToken, email = "awa@example.com", fullName = "Awa Diop") {
  const sessionProfile = resolveSessionProfile(sessionToken);
  return {
    authenticated: true,
    message: null,
    user: {
      id: `user-${sessionProfile.planCode}`,
      email,
      full_name: fullName,
      avatar_url: null,
      roles: sessionProfile.roles,
      plan_code: sessionProfile.planCode,
      email_verified: true,
    },
    preferences: {
      risk_profile: "equilibre",
      whatsapp_number: null,
      whatsapp_confirmed: false,
      auto_send: false,
      audio_duration: 3,
      video_duration: 90,
      level: "intermediaire",
      style: "concis",
    },
  };
}

function buildPublicSession() {
  return {
    authenticated: false,
    user: null,
    preferences: null,
    message: null,
  };
}

function buildCompanyProfile(symbol) {
  const base = COMPANY_FIXTURES[symbol] ?? COMPANY_FIXTURES.SNTCI;
  return {
    ...base,
    description: `${base.name} est integree au jeu de donnees de demo pour les tests E2E.`,
    prices: [
      { date: "2025-12-31", price: base.price - 300 },
      { date: "2026-03-31", price: base.price },
    ],
    latestPriceDate: "2026-03-31",
    documents: [],
    latestAnalysis: null,
    risks: ["Risque de marche", "Sensibilite macro"],
    positiveFactors: ["Base clients solide", "Marge resiliente"],
    limitations: ["Donnees de test simplifiees"],
    factorBreakdown: [
      { key: "fundamentals", label: "Fondamentaux", value: 78 },
      { key: "technical", label: "Technique", value: 64 },
      { key: "sentiment", label: "Sentiment", value: 69 },
      { key: "governance", label: "Gouvernance", value: 72 },
      { key: "valuation", label: "Valorisation", value: 61 },
    ],
    markdownPreview: "## Analyse de demo\n\nLes donnees sont mockees pour valider l'interface.",
    financials: [
      { year: 2024, revenue: 1000000, netIncome: 180000, margin: 18, roe: 14.5, dividend: 120 },
      { year: 2025, revenue: 1120000, netIncome: 205000, margin: 18.3, roe: 15.1, dividend: 126 },
    ],
    marketCap: 2000000000,
    pe: 12.4,
    pb: 2.1,
    peg: 1.3,
    dividendYield: 4.2,
    beta: 0.9,
    rsi: 54,
    macd: "bullish",
    technicalSignal: "Signal neutre a haussier",
    moatStrength: "solide",
    moatDescription: "Avantage concurrentiel stable dans la demo E2E.",
    lynchCategory: "blue_chip",
    grahamCriteria: [
      { label: "Ratio courant", passes: true, detail: "Conforme" },
      { label: "Dette moderee", passes: true, detail: "Conforme" },
    ],
    news: [],
    catalysts: ["Croissance regionale", "Dividende recurrent"],
  };
}

function buildTopCompanies() {
  return Object.values(COMPANY_FIXTURES).map((item) => ({
    ticker: item.ticker,
    name: item.name,
    fullName: item.fullName,
    sector: item.sector,
    country: item.country,
    sourceDomain: item.sourceDomain,
    logoColor: item.logoColor,
    score: item.score,
    confidence: item.confidence,
    recommendation: item.recommendation,
    analysisId: item.analysisId,
    price: item.price,
    priceChange: item.priceChange,
    summary: item.summary,
  }));
}

function buildCompareResponse(tickers) {
  const requested = tickers.length > 0 ? tickers : Object.keys(COMPANY_FIXTURES);
  const items = requested.slice(0, 4).map((ticker) => {
    const base = COMPANY_FIXTURES[ticker] ?? COMPANY_FIXTURES.SNTCI;
    return {
      ticker: base.ticker,
      name: base.name,
      fullName: base.fullName,
      sector: base.sector,
      country: base.country,
      logoColor: base.logoColor,
      score: base.score,
      recommendation: base.recommendation,
      price: base.price,
      priceChange: base.priceChange,
      confidence: base.confidence,
      marketCap: null,
      pe: null,
      pb: null,
      peg: null,
      dividendYield: null,
      beta: null,
      lynchCategory: "blue_chip",
      moatStrength: "solide",
      summary: base.summary,
    };
  });

  return {
    items,
    leaderTicker: items[0]?.ticker ?? null,
    recommendationText: "Les donnees de comparaison sont servies par le mock E2E.",
  };
}

function readBody(req) {
  return new Promise((resolve) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(Buffer.from(chunk)));
    req.on("end", () => {
      const raw = Buffer.concat(chunks).toString("utf8");
      if (!raw) {
        resolve(null);
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        resolve(raw);
      }
    });
  });
}

function setSessionCookie(res, token) {
  res.setHeader("set-cookie", `brvm_session=${encodeURIComponent(token)}; Path=/; HttpOnly; SameSite=Lax`);
}

let nextProcess = null;
const apiServer = createServer(async (req, res) => {
  const method = String(req.method || "GET").toUpperCase();
  const requestUrl = new URL(req.url || "/", BACKEND_ORIGIN);

  if (method === "OPTIONS") {
    jsonResponse(res, 204, {});
    return;
  }

  if (requestUrl.pathname === "/health") {
    jsonResponse(res, 200, { status: "ok" });
    return;
  }

  if (requestUrl.pathname === "/api/v1/auth/signup" && method === "POST") {
    const body = await readBody(req);
    const email = String(body?.email || "awa@example.com");
    const fullName = String(body?.full_name || body?.fullName || "Awa Diop");
    const token = "session-standard";
    setSessionCookie(res, token);
    jsonResponse(res, 201, {
      ...buildSessionPayload(token, email, fullName),
      authenticated: true,
      message: "signup_completed",
    });
    return;
  }

  if (requestUrl.pathname === "/api/v1/auth/login" && method === "POST") {
    const body = await readBody(req);
    const email = String(body?.email || "awa@example.com");
    const password = String(body?.password || "");
    if (password === "wrongpassword" || password === "badpassword") {
      jsonResponse(res, 401, {
        detail: {
          error: "auth_rejected",
          message: "Invalid login credentials",
        },
      });
      return;
    }
    const token = body?.email && String(body.email).includes("investisseur") ? "session-investisseur" : "session-standard";
    setSessionCookie(res, token);
    jsonResponse(res, 200, {
      ...buildSessionPayload(token, email, "Awa Diop"),
      authenticated: true,
      message: "login_completed",
    });
    return;
  }

  if (requestUrl.pathname === "/api/v1/auth/logout" && method === "POST") {
    res.setHeader("set-cookie", "brvm_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax");
    jsonResponse(res, 200, {
      authenticated: false,
      user: null,
      preferences: null,
      message: "logout_completed",
    });
    return;
  }

  if (requestUrl.pathname === "/api/v1/auth/session" && method === "GET") {
    const cookies = parseCookies(req.headers.cookie);
    const token = cookies.brvm_session;
    if (!token) {
      jsonResponse(res, 200, buildPublicSession());
      return;
    }
    jsonResponse(res, 200, buildSessionPayload(token));
    return;
  }

  if (requestUrl.pathname === "/api/v1/auth/preferences" && method === "GET") {
    const cookies = parseCookies(req.headers.cookie);
    const token = cookies.brvm_session;
    if (!token) {
      jsonResponse(res, 401, { detail: { error: "authentication_required" } });
      return;
    }
    jsonResponse(res, 200, buildSessionPayload(token).preferences);
    return;
  }

  if (requestUrl.pathname === "/api/v1/admin/academy" && method === "GET") {
    const cookies = parseCookies(req.headers.cookie);
    const token = String(cookies.brvm_session || "").toLowerCase();
    if (!token.includes("admin")) {
      jsonResponse(res, 401, { detail: { error: "authentication_required" } });
      return;
    }
    jsonResponse(res, 200, { tracks: [] });
    return;
  }

  if (requestUrl.pathname === "/api/v1/admin/academy/seed" && method === "POST") {
    const cookies = parseCookies(req.headers.cookie);
    const token = String(cookies.brvm_session || "").toLowerCase();
    if (!token.includes("admin")) {
      jsonResponse(res, 401, { detail: { error: "authentication_required" } });
      return;
    }
    jsonResponse(res, 200, { tracks: [] });
    return;
  }

  if (requestUrl.pathname === "/api/v1/app/academy/debug/reset" && method === "POST") {
    academyStore.reset();
    jsonResponse(res, 200, { status: "reset" });
    return;
  }

  if (requestUrl.pathname === "/api/v1/app/academy/tracks" && method === "GET") {
    jsonResponse(res, 200, academyStore.buildTracksResponse(getAcademyUserKey(req)));
    return;
  }

  if (requestUrl.pathname === "/api/v1/app/academy/dashboard" && method === "GET") {
    jsonResponse(res, 200, academyStore.buildDashboardResponse(getAcademyUserKey(req)));
    return;
  }

  const academyCourseMatch = requestUrl.pathname.match(/^\/api\/v1\/app\/academy\/courses\/([^/]+)$/);
  if (academyCourseMatch && method === "GET") {
    const courseSlug = decodeURIComponent(academyCourseMatch[1]);
    const payload = academyStore.buildCourseResponse(getAcademyUserKey(req), courseSlug);
    if (!payload) {
      jsonResponse(res, 404, { detail: { error: "academy_course_not_found" } });
      return;
    }
    jsonResponse(res, 200, payload);
    return;
  }

  const academyLessonMatch = requestUrl.pathname.match(/^\/api\/v1\/app\/academy\/courses\/([^/]+)\/lessons\/([^/]+)$/);
  if (academyLessonMatch && method === "GET") {
    const courseSlug = decodeURIComponent(academyLessonMatch[1]);
    const lessonSlug = decodeURIComponent(academyLessonMatch[2]);
    const payload = academyStore.buildLessonResponse(getAcademyUserKey(req), courseSlug, lessonSlug);
    if (!payload) {
      jsonResponse(res, 404, { detail: { error: "academy_lesson_not_found" } });
      return;
    }
    jsonResponse(res, 200, payload);
    return;
  }

  const academyLessonProgressMatch = requestUrl.pathname.match(/^\/api\/v1\/app\/academy\/progress\/lessons\/([^/]+)$/);
  if (academyLessonProgressMatch && method === "POST") {
    const body = await readBody(req);
    const payload = academyStore.updateLessonProgress(decodeURIComponent(academyLessonProgressMatch[1]), body || {});
    if (!payload) {
      jsonResponse(res, 404, { detail: { error: "academy_lesson_not_found" } });
      return;
    }
    jsonResponse(res, 200, { user_key: getAcademyUserKey(req), ...payload });
    return;
  }

  const academyCourseProgressMatch = requestUrl.pathname.match(/^\/api\/v1\/app\/academy\/progress\/courses\/([^/]+)$/);
  if (academyCourseProgressMatch && method === "POST") {
    const body = await readBody(req);
    const payload = academyStore.updateCourseProgress(decodeURIComponent(academyCourseProgressMatch[1]), body || {});
    if (!payload) {
      jsonResponse(res, 404, { detail: { error: "academy_course_not_found" } });
      return;
    }
    jsonResponse(res, 200, { user_key: getAcademyUserKey(req), course_progress: payload, lesson_progress: null });
    return;
  }

  if (requestUrl.pathname === "/api/v1/app/companies/top" && method === "GET") {
    jsonResponse(res, 200, { items: buildTopCompanies() });
    return;
  }

  if (requestUrl.pathname === "/api/v1/app/companies/compare" && method === "GET") {
    const tickers = String(requestUrl.searchParams.get("tickers") || "")
      .split(",")
      .map((value) => value.trim().toUpperCase())
      .filter(Boolean);
    jsonResponse(res, 200, buildCompareResponse(tickers));
    return;
  }

  const profileMatch = requestUrl.pathname.match(/^\/api\/v1\/app\/companies\/([^/]+)\/profile$/);
  if (profileMatch && method === "GET") {
    const ticker = decodeURIComponent(profileMatch[1]).toUpperCase();
    const profile = buildCompanyProfile(ticker);
    jsonResponse(res, 200, profile);
    return;
  }

  jsonResponse(res, 404, {
    detail: {
      error: "not_found",
      message: `No mock endpoint for ${requestUrl.pathname}`,
    },
  });
});

apiServer.on("clientError", (error, socket) => {
  socket.end(`HTTP/1.1 400 Bad Request\r\n\r\n${error.message}`);
});

async function shutdown(exitCode = 0) {
  if (nextProcess) {
    nextProcess.kill("SIGTERM");
  }
  await new Promise((resolve) => apiServer.close(resolve));
  process.exit(exitCode);
}

process.on("SIGTERM", () => {
  void shutdown(0);
});
process.on("SIGINT", () => {
  void shutdown(0);
});

apiServer.listen(BACKEND_PORT, "127.0.0.1", () => {
  nextProcess = spawn(
    "npm",
    ["run", "dev", "--", "--hostname", "127.0.0.1", "--port", String(FRONTEND_PORT)],
    {
      cwd: new URL("../..", import.meta.url).pathname,
      env: {
        ...process.env,
        APP_ENV: "test",
        NEXT_PUBLIC_API_BASE_URL: BACKEND_ORIGIN,
        API_BASE_URL_INTERNAL: BACKEND_ORIGIN,
        NEXT_PUBLIC_APP_SESSION_COOKIE_NAME: "brvm_session",
      },
      stdio: "inherit",
    },
  );

  nextProcess.on("exit", (code, signal) => {
    const exitCode = typeof code === "number" ? code : signal ? 1 : 0;
    void shutdown(exitCode);
  });
});
