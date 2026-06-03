export type MockVerdict = "ACHETER" | "CONSERVER" | "VENDRE";
export type MockLynchCategory =
  | "slow-grower"
  | "stalwart"
  | "fast-grower"
  | "cyclical"
  | "turnaround"
  | "asset-play";

export type MockLiquidity = "haute" | "moyenne" | "faible";
export type MockMoatStrength = "fort" | "modéré" | "faible";
export type MockMacd = "haussier" | "baissier" | "neutre";

export type MockFinancialPoint = {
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

export type MockPricePoint = {
  date: string;
  price: number;
};

export type MockNewsItem = {
  date: string;
  title: string;
  source: string;
  sentiment: number;
};

export type MockGrahamCriterion = {
  label: string;
  passes: boolean;
  detail: string;
};

export type MockCompany = {
  ticker: string;
  name: string;
  fullName: string;
  sector: string;
  country: string;
  description: string;
  logoColor: string;
  marketCap: number;
  currentPrice: number;
  priceChange: number;
  pe: number;
  peg: number;
  pb: number;
  dividendYield: number;
  beta: number;
  liquidity: MockLiquidity;
  verdict: MockVerdict;
  score: number;
  scoreBreakdown: {
    fundamentals: number;
    technical: number;
    sentiment: number;
    governance: number;
    valuation: number;
  };
  lynchCategory: MockLynchCategory;
  moatStrength: MockMoatStrength;
  moatDescription: string;
  grahamCriteria: MockGrahamCriterion[];
  rsi: number;
  macd: MockMacd;
  technicalSignal: string;
  risks: string[];
  catalysts: string[];
  summary: string;
  longTermAnalysis: string;
  financials: MockFinancialPoint[];
  prices: MockPricePoint[];
  news: MockNewsItem[];
};

function oscillator(index: number, phase: number): number {
  return Math.sin(index * 0.72 + phase) + Math.cos(index * 0.37 + phase * 0.5) * 0.35;
}

function generatePrices(start: number, end: number, volatility = 0.06, phase = 0): MockPricePoint[] {
  const points: MockPricePoint[] = [];
  const months = 120;
  let price = start;
  const trend = Math.pow(end / start, 1 / months);

  for (let index = 0; index < months; index += 1) {
    const year = 2015 + Math.floor(index / 12);
    const month = (index % 12) + 1;
    const movement = 1 + oscillator(index, phase) * volatility * 0.55;
    price = Math.max(1, price * trend * Math.max(0.88, movement));
    points.push({
      date: `${year}-${String(month).padStart(2, "0")}`,
      price: Math.round(price),
    });
  }

  const finalPrice = points[points.length - 1]?.price ?? end;
  const ratio = finalPrice > 0 ? end / finalPrice : 1;

  return points.map((point) => ({
    ...point,
    price: Math.max(1, Math.round(point.price * ratio)),
  }));
}

function generateFinancials(
  base: { revenue: number; margin: number; roe: number; dividend: number; eps: number; bookValue: number; debt: number },
  growth: number,
  marginTrend = 0,
  phase = 0,
): MockFinancialPoint[] {
  const points: MockFinancialPoint[] = [];

  for (let index = 0; index < 10; index += 1) {
    const year = 2015 + index;
    const factor = Math.pow(1 + growth, index);
    const margin = Math.max(2, base.margin + marginTrend * index + Math.sin(index * 0.82 + phase) * 0.6);
    const revenue = Math.round(base.revenue * factor);
    const netIncome = Math.round((revenue * margin) / 100);

    points.push({
      year,
      revenue,
      netIncome,
      ebitda: Math.round(netIncome * 1.6),
      margin: Number(margin.toFixed(1)),
      roe: Number((base.roe + (index - 4.5) * 0.35 + Math.sin(index * 0.55 + phase)).toFixed(1)),
      dividend: Math.round(base.dividend * Math.pow(1 + growth * 0.72, index)),
      eps: Math.round(base.eps * factor),
      bookValue: Math.round(base.bookValue * Math.pow(1 + growth * 0.58, index)),
      debt: Math.round(base.debt * Math.pow(1 + growth * 0.28, index)),
      cashflow: Math.round(netIncome * 1.2),
    });
  }

  return points;
}

export const topBrvmCompanies: MockCompany[] = [
  {
    ticker: "SNTS",
    name: "Sonatel",
    fullName: "Société Nationale des Télécommunications du Sénégal",
    sector: "Télécommunications",
    country: "Sénégal",
    description:
      "Premier opérateur télécom de l'Afrique de l'Ouest francophone, présent au Sénégal, Mali, Guinée, Sierra Leone et Guinée-Bissau via la marque Orange.",
    logoColor: "#FF7900",
    marketCap: 2150,
    currentPrice: 21500,
    priceChange: 1.4,
    pe: 11.2,
    peg: 0.9,
    pb: 3.1,
    dividendYield: 7.4,
    beta: 0.85,
    liquidity: "haute",
    verdict: "ACHETER",
    score: 84,
    scoreBreakdown: { fundamentals: 88, technical: 76, sentiment: 82, governance: 90, valuation: 78 },
    lynchCategory: "stalwart",
    moatStrength: "fort",
    moatDescription:
      "Réseau massif, leader sur plusieurs pays, marque Orange et coûts de switching élevés sur la data, le mobile money et la fibre.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "2 150 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Tous les exercices rentables" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Distribution continue depuis 2010" },
      { label: "Croissance EPS > 33% sur 10 ans", passes: true, detail: "+118% sur la décennie" },
      { label: "P/E < 15", passes: true, detail: "P/E = 11,2" },
      { label: "P/B < 1,5", passes: false, detail: "P/B = 3,1, premium lié au moat" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Ratio D/E = 0,42" },
    ],
    rsi: 58,
    macd: "haussier",
    technicalSignal: "Tendance haussière de fond, support solide à 19 800 FCFA, résistance à 22 500 FCFA.",
    risks: [
      "Pression réglementaire sur les tarifs data au Sénégal",
      "Concurrence accrue sur le mobile grand public",
      "Exposition franc CFA / euro sur certains coûts d'investissement",
    ],
    catalysts: ["Croissance Orange Money", "Déploiement 5G", "Extension fibre B2B"],
    summary:
      "Sonatel reste le pilier le plus liquide et le plus rentable de la BRVM. Croissance régulière, dividende solide et gouvernance reconnue.",
    longTermAnalysis:
      "Sur 10 ans, Sonatel a doublé son chiffre d'affaires, maintenu une marge nette élevée et combiné rendement cash et croissance disciplinée. La diversification mobile money et fibre compense l'érosion de la voix.",
    financials: generateFinancials(
      { revenue: 850000, margin: 22, roe: 24, dividend: 1200, eps: 1850, bookValue: 6500, debt: 280000 },
      0.075,
      -0.05,
      0.1,
    ),
    prices: generatePrices(13500, 21500, 0.04, 0.1),
    news: [
      { date: "2025-03-12", title: "Sonatel lance la 5G en pilote à Dakar", source: "Jeune Afrique", sentiment: 0.7 },
      { date: "2025-02-08", title: "Résultats 2024 : bénéfice net en hausse", source: "Sika Finance", sentiment: 0.8 },
    ],
  },
  {
    ticker: "BOAC",
    name: "BOA Côte d'Ivoire",
    fullName: "Bank of Africa - Côte d'Ivoire",
    sector: "Banque",
    country: "Côte d'Ivoire",
    description:
      "Filiale ivoirienne du groupe BOA, banque universelle avec un réseau dense et une forte exposition PME et entreprises.",
    logoColor: "#003DA5",
    marketCap: 195,
    currentPrice: 6250,
    priceChange: -0.6,
    pe: 6.8,
    peg: 0.7,
    pb: 1.2,
    dividendYield: 9.1,
    beta: 1.05,
    liquidity: "haute",
    verdict: "ACHETER",
    score: 78,
    scoreBreakdown: { fundamentals: 82, technical: 68, sentiment: 72, governance: 80, valuation: 88 },
    lynchCategory: "stalwart",
    moatStrength: "modéré",
    moatDescription:
      "Base de dépôts solide, franchise entreprise installée et soutien d'un groupe panafricain, avec un avantage compétitif réel mais moins défensif que les leaders télécoms.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "195 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Croissance régulière" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Yield 9,1%" },
      { label: "Croissance EPS > 33% sur 10 ans", passes: true, detail: "+95%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 6,8" },
      { label: "P/B < 1,5", passes: true, detail: "P/B = 1,2" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Solvabilité conforme Bâle III" },
    ],
    rsi: 47,
    macd: "neutre",
    technicalSignal: "Consolidation entre 6 000 et 6 500 FCFA. Cassure haussière au-dessus de 6 600 FCFA.",
    risks: ["Cycle du crédit UEMOA", "Exposition souveraine", "Concurrence fintech"],
    catalysts: ["Hausse du PNB digital", "Reprise du crédit PME", "Dividende potentiellement revalorisé"],
    summary:
      "Banque value avec dividende attractif. La décote sur fonds propres paraît excessive au regard de la rentabilité et de la régularité opérationnelle.",
    longTermAnalysis:
      "BOA CI a doublé son PNB sur 10 ans et traversé les phases de marché sans rupture durable du dividende. Le profil reste orienté rendement avec marge de re-rating modérée.",
    financials: generateFinancials(
      { revenue: 75000, margin: 28, roe: 18, dividend: 470, eps: 720, bookValue: 5200, debt: 95000 },
      0.068,
      0,
      0.8,
    ),
    prices: generatePrices(4200, 6250, 0.05, 0.8),
    news: [
      { date: "2025-03-05", title: "BOA CI propose un dividende de 570 FCFA", source: "Sika Finance", sentiment: 0.6 },
      { date: "2025-02-15", title: "PNB 2024 en progression à deux chiffres", source: "Jeune Afrique", sentiment: 0.7 },
    ],
  },
  {
    ticker: "ETIT",
    name: "Ecobank Transnational",
    fullName: "Ecobank Transnational Incorporated",
    sector: "Banque",
    country: "Togo",
    description:
      "Groupe bancaire panafricain présent dans 33 pays africains, coté à la BRVM avec un profil plus international et plus volatil que les banques domestiques.",
    logoColor: "#0033A0",
    marketCap: 480,
    currentPrice: 18,
    priceChange: 2.1,
    pe: 4.2,
    peg: 0.5,
    pb: 0.6,
    dividendYield: 6.5,
    beta: 1.35,
    liquidity: "haute",
    verdict: "CONSERVER",
    score: 64,
    scoreBreakdown: { fundamentals: 70, technical: 62, sentiment: 55, governance: 60, valuation: 92 },
    lynchCategory: "turnaround",
    moatStrength: "modéré",
    moatDescription:
      "Plateforme de paiements transfrontaliers et empreinte panafricaine uniques, mais gouvernance plus complexe et exposition forte aux marchés les plus risqués du groupe.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "480 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: false, detail: "Pertes en 2016 et 2020" },
      { label: "Dividende continu 10 ans", passes: false, detail: "Interruption entre 2017 et 2019" },
      { label: "Croissance EPS > 33% sur 10 ans", passes: false, detail: "Décennie trop volatile" },
      { label: "P/E < 15", passes: true, detail: "P/E = 4,2" },
      { label: "P/B < 1,5", passes: true, detail: "P/B = 0,6" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Conforme Bâle III" },
    ],
    rsi: 62,
    macd: "haussier",
    technicalSignal: "Reprise technique après longue base. Objectif 22 FCFA si la cassure au-dessus de 19 FCFA tient.",
    risks: ["Exposition au naira", "Gouvernance complexe", "Qualité du portefeuille inégale"],
    catalysts: ["Plan stratégique 2024-2026", "Décote historique sur fonds propres", "Restructuring déjà avancé"],
    summary:
      "Pari value contrarian. La décote est profonde, mais la qualité de la décennie passée reste trop irrégulière pour une conviction forte.",
    longTermAnalysis:
      "ETI a traversé une décennie de fortes secousses puis un retour progressif à la profitabilité. La thèse repose surtout sur l'amélioration de l'exécution et sur le re-rating d'un actif très décoté.",
    financials: generateFinancials(
      { revenue: 950000, margin: 12, roe: 11, dividend: 1, eps: 4, bookValue: 28, debt: 1850000 },
      0.04,
      0,
      1.5,
    ),
    prices: generatePrices(22, 18, 0.09, 1.5),
    news: [
      { date: "2025-03-10", title: "ETI confirme son retour à la rentabilité", source: "Financial Afrik", sentiment: 0.5 },
      { date: "2025-01-18", title: "Plan stratégique 2024-2026 présenté au marché", source: "Reuters Africa", sentiment: 0.4 },
    ],
  },
  {
    ticker: "SLBC",
    name: "Solibra",
    fullName: "Société de Limonaderies et Brasseries d'Afrique",
    sector: "Boissons",
    country: "Côte d'Ivoire",
    description:
      "Brasseur historique ivoirien, leader sur la bière et les boissons gazeuses, avec des marques installées et une distribution capillaire dense.",
    logoColor: "#C8102E",
    marketCap: 410,
    currentPrice: 92500,
    priceChange: 0.3,
    pe: 14.5,
    peg: 1.4,
    pb: 4.8,
    dividendYield: 5.2,
    beta: 0.65,
    liquidity: "moyenne",
    verdict: "CONSERVER",
    score: 72,
    scoreBreakdown: { fundamentals: 80, technical: 65, sentiment: 70, governance: 78, valuation: 60 },
    lynchCategory: "stalwart",
    moatStrength: "fort",
    moatDescription:
      "Marques fortes, réseau de distribution étendu, économies d'échelle et barrières à l'entrée élevées sur le marché ivoirien des boissons.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "410 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Historique rentable" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Yield 5,2%" },
      { label: "Croissance EPS > 33%", passes: true, detail: "+62%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 14,5" },
      { label: "P/B < 1,5", passes: false, detail: "P/B = 4,8" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Endettement maîtrisé" },
    ],
    rsi: 51,
    macd: "neutre",
    technicalSignal: "Range étroit autour de 92 000 FCFA avec faible volatilité. Valeur plus défensive que momentum.",
    risks: ["Pression sur les matières premières", "Fiscalité alcool", "Concurrence informelle"],
    catalysts: ["Gamme sans alcool", "Expansion sous-régionale"],
    summary:
      "Valeur défensive de qualité avec un moat clair, mais une valorisation qui laisse peu de marge d'erreur sur le prix d'entrée.",
    longTermAnalysis:
      "Solibra a délivré une trajectoire régulière avec un rendement total stable, au prix d'une valorisation plus exigeante que la moyenne du marché.",
    financials: generateFinancials(
      { revenue: 180000, margin: 14, roe: 19, dividend: 4800, eps: 6300, bookValue: 19000, debt: 35000 },
      0.05,
      0,
      2.2,
    ),
    prices: generatePrices(72000, 92500, 0.03, 2.2),
    news: [
      { date: "2025-02-28", title: "Solibra surveille ses coûts de matières premières", source: "Sika Finance", sentiment: -0.2 },
      { date: "2025-01-30", title: "La demande reste soutenue sur les marques phares", source: "Financial Afrik", sentiment: 0.4 },
    ],
  },
  {
    ticker: "SGBC",
    name: "SGB Côte d'Ivoire",
    fullName: "Société Générale Côte d'Ivoire",
    sector: "Banque",
    country: "Côte d'Ivoire",
    description:
      "Banque universelle premium appuyée par le groupe Société Générale, très forte sur le segment corporate et la clientèle de qualité.",
    logoColor: "#E60028",
    marketCap: 380,
    currentPrice: 14250,
    priceChange: 0.9,
    pe: 7.2,
    peg: 0.8,
    pb: 1.4,
    dividendYield: 8.3,
    beta: 0.95,
    liquidity: "haute",
    verdict: "ACHETER",
    score: 76,
    scoreBreakdown: { fundamentals: 80, technical: 72, sentiment: 70, governance: 85, valuation: 82 },
    lynchCategory: "stalwart",
    moatStrength: "fort",
    moatDescription:
      "Franchise corporate solide, discipline de risque et marque institutionnelle reconnue. Le moat est moins réglementaire que relationnel et opérationnel.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "380 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Résultats réguliers" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Yield 8,3%" },
      { label: "Croissance EPS > 33%", passes: true, detail: "+88%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 7,2" },
      { label: "P/B < 1,5", passes: true, detail: "P/B = 1,4" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Bâle III conforme" },
    ],
    rsi: 55,
    macd: "haussier",
    technicalSignal: "Tendance haussière avec moyenne mobile 50 jours au-dessus de la 200 jours.",
    risks: ["Cycle du crédit", "Possible réallocation du groupe SG en Afrique"],
    catalysts: ["Hausse des marges d'intérêt", "Bancarisation accélérée"],
    summary:
      "Banque de qualité à valorisation raisonnable. Bon compromis entre robustesse opérationnelle, rendement et potentiel de rerating.",
    longTermAnalysis:
      "SGBCI a fortement accru son résultat net en 10 ans tout en gardant un profil de risque discipliné. C'est une valeur bancaire premium, moins explosive mais plus régulière.",
    financials: generateFinancials(
      { revenue: 120000, margin: 30, roe: 19, dividend: 1100, eps: 1700, bookValue: 9800, debt: 180000 },
      0.07,
      0,
      3,
    ),
    prices: generatePrices(9500, 14250, 0.04, 3),
    news: [
      { date: "2025-03-01", title: "SGBCI affiche une forte croissance du crédit", source: "Jeune Afrique", sentiment: 0.6 },
      { date: "2025-02-11", title: "Le marché salue la discipline de risque de la banque", source: "Sika Finance", sentiment: 0.5 },
    ],
  },
  {
    ticker: "BICC",
    name: "BICICI",
    fullName: "Banque Internationale pour le Commerce et l'Industrie de la Côte d'Ivoire",
    sector: "Banque",
    country: "Côte d'Ivoire",
    description:
      "Banque corporate historique, encore pénalisée par l'incertitude actionnariale liée à la sortie du groupe BNP Paribas.",
    logoColor: "#009639",
    marketCap: 145,
    currentPrice: 7100,
    priceChange: -1.2,
    pe: 9.5,
    peg: 1.6,
    pb: 0.95,
    dividendYield: 5.8,
    beta: 1.1,
    liquidity: "moyenne",
    verdict: "CONSERVER",
    score: 58,
    scoreBreakdown: { fundamentals: 65, technical: 50, sentiment: 45, governance: 60, valuation: 75 },
    lynchCategory: "turnaround",
    moatStrength: "modéré",
    moatDescription:
      "Franchise corporate historique encore crédible, mais le moat est fragilisé par la transition d'actionnariat et la perte possible de clients attachés à l'ancienne maison mère.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "145 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Avec un creux marqué en 2020" },
      { label: "Dividende continu 10 ans", passes: false, detail: "Interruption en 2020" },
      { label: "Croissance EPS > 33%", passes: false, detail: "Décennie trop molle" },
      { label: "P/E < 15", passes: true, detail: "P/E = 9,5" },
      { label: "P/B < 1,5", passes: true, detail: "P/B = 0,95" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Conforme" },
    ],
    rsi: 41,
    macd: "baissier",
    technicalSignal: "Tendance fragilisée, support 6 800 FCFA testé à plusieurs reprises.",
    risks: ["Sortie de BNP Paribas", "Perte de clients historiques", "Restructuration de l'offre"],
    catalysts: ["Nouveau tour de table", "Décote sur fonds propres"],
    summary:
      "La valeur reste surtout un dossier de transition. La décote attire, mais le marché attend encore une nouvelle histoire actionnariale crédible.",
    longTermAnalysis:
      "BICICI a connu une décennie plus heurtée que ses pairs avec peu de croissance organique et une visibilité réduite. Le dossier dépend d'abord de la qualité de l'exécution post-cession.",
    financials: generateFinancials(
      { revenue: 55000, margin: 20, roe: 12, dividend: 410, eps: 740, bookValue: 7500, debt: 78000 },
      0.03,
      -0.08,
      3.8,
    ),
    prices: generatePrices(8200, 7100, 0.06, 3.8),
    news: [
      { date: "2025-02-20", title: "Un repreneur africain est encore évoqué pour BICICI", source: "Reuters", sentiment: 0.1 },
      { date: "2025-01-24", title: "Le marché reste prudent sur la transition actionnariale", source: "Financial Afrik", sentiment: -0.2 },
    ],
  },
  {
    ticker: "ONTBF",
    name: "Onatel",
    fullName: "Office National des Télécommunications du Burkina Faso",
    sector: "Télécommunications",
    country: "Burkina Faso",
    description:
      "Opérateur historique du Burkina Faso et filiale de Maroc Telecom, avec une base d'actifs de réseau encore dominante.",
    logoColor: "#E30613",
    marketCap: 320,
    currentPrice: 4850,
    priceChange: 0.4,
    pe: 9.8,
    peg: 1.1,
    pb: 2.4,
    dividendYield: 8.1,
    beta: 0.78,
    liquidity: "moyenne",
    verdict: "ACHETER",
    score: 73,
    scoreBreakdown: { fundamentals: 78, technical: 70, sentiment: 65, governance: 75, valuation: 80 },
    lynchCategory: "stalwart",
    moatStrength: "fort",
    moatDescription:
      "Opérateur historique avec infrastructures stratégiques et support de Maroc Telecom. Le moat reste élevé malgré un risque pays nettement supérieur.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "320 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Historique solide" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Yield 8,1%" },
      { label: "Croissance EPS > 33%", passes: true, detail: "+72%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 9,8" },
      { label: "P/B < 1,5", passes: false, detail: "P/B = 2,4" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Conforme" },
    ],
    rsi: 53,
    macd: "neutre",
    technicalSignal: "Consolidation latérale. Profil plus rendement que momentum tant que le catalyseur macro n'accélère pas.",
    risks: ["Contexte sécuritaire au Burkina Faso", "Risque pays", "Concurrence locale"],
    catalysts: ["Croissance mobile money", "Extension de la fibre"],
    summary:
      "Bonne valeur de rendement, mais la prime de risque pays doit rester au centre de la décision d'investissement.",
    longTermAnalysis:
      "Onatel a conservé une rentabilité honorable malgré un environnement sécuritaire dégradé. La thèse repose sur le cash-flow et le dividende plus que sur une expansion rapide des multiples.",
    financials: generateFinancials(
      { revenue: 200000, margin: 18, roe: 22, dividend: 380, eps: 495, bookValue: 2050, debt: 75000 },
      0.06,
      0,
      4.5,
    ),
    prices: generatePrices(3600, 4850, 0.05, 4.5),
    news: [
      { date: "2025-02-10", title: "Onatel accélère sur le mobile money", source: "Sika Finance", sentiment: 0.6 },
      { date: "2025-01-15", title: "Le marché reste attentif au risque pays burkinabè", source: "Jeune Afrique", sentiment: -0.1 },
    ],
  },
  {
    ticker: "CFAC",
    name: "CFAO Motors CI",
    fullName: "CFAO Motors Côte d'Ivoire",
    sector: "Distribution automobile",
    country: "Côte d'Ivoire",
    description:
      "Leader ivoirien de la distribution automobile neuve avec l'exclusivité de marques structurantes comme Toyota et un réseau après-vente reconnu.",
    logoColor: "#EB0A1E",
    marketCap: 88,
    currentPrice: 720,
    priceChange: 1.8,
    pe: 8.5,
    peg: 0.9,
    pb: 1.8,
    dividendYield: 6.2,
    beta: 1.2,
    liquidity: "moyenne",
    verdict: "ACHETER",
    score: 70,
    scoreBreakdown: { fundamentals: 75, technical: 68, sentiment: 72, governance: 70, valuation: 78 },
    lynchCategory: "cyclical",
    moatStrength: "modéré",
    moatDescription:
      "Exclusivités de distribution et réseau de service solides, mais exposition marquée au cycle économique et à la capacité d'achat des ménages et entreprises.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: false, detail: "88 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Historique cyclique mais positif" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Yield 6,2%" },
      { label: "Croissance EPS > 33%", passes: true, detail: "+58%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 8,5" },
      { label: "P/B < 1,5", passes: false, detail: "P/B = 1,8" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Bilan correct" },
    ],
    rsi: 60,
    macd: "haussier",
    technicalSignal: "Momentum favorable. Le titre joue la reprise économique ivoirienne plus qu'une histoire défensive.",
    risks: ["Cycle économique", "Dépendance aux importations", "Sensibilité au pouvoir d'achat"],
    catalysts: ["Montée des ventes Toyota", "Déploiement de gammes hybrides"],
    summary:
      "Dossier cyclique bien positionné sur la reprise ivoirienne. Le momentum est meilleur que la profondeur du moat.",
    longTermAnalysis:
      "CFAO Motors CI suit de près le cycle macro ivoirien, avec une reprise nette depuis la sortie du choc COVID. La création de valeur dépend surtout de la dynamique de volumes et du mix produit.",
    financials: generateFinancials(
      { revenue: 145000, margin: 6, roe: 16, dividend: 45, eps: 85, bookValue: 400, debt: 65000 },
      0.055,
      0.03,
      5.1,
    ),
    prices: generatePrices(520, 720, 0.07, 5.1),
    news: [
      { date: "2025-03-08", title: "CFAO Motors CI affiche une bonne dynamique de ventes", source: "Jeune Afrique", sentiment: 0.6 },
      { date: "2025-02-12", title: "Le marché anticipe une amélioration du mix de produits", source: "Sika Finance", sentiment: 0.4 },
    ],
  },
  {
    ticker: "PALC",
    name: "Palmci",
    fullName: "Palmindustrie Côte d'Ivoire",
    sector: "Agro-industrie",
    country: "Côte d'Ivoire",
    description:
      "Acteur intégré de l'huile de palme avec plantations, extraction et transformation, mais très exposé au cycle des commodités.",
    logoColor: "#7BA428",
    marketCap: 165,
    currentPrice: 9800,
    priceChange: -0.8,
    pe: 12.4,
    peg: 1.8,
    pb: 2.1,
    dividendYield: 4.8,
    beta: 1.4,
    liquidity: "faible",
    verdict: "CONSERVER",
    score: 62,
    scoreBreakdown: { fundamentals: 68, technical: 58, sentiment: 60, governance: 65, valuation: 60 },
    lynchCategory: "cyclical",
    moatStrength: "modéré",
    moatDescription:
      "Intégration verticale utile et base d'actifs agricole réelle, mais avantage compétitif limité par la volatilité des prix mondiaux et les aléas climatiques.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "165 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: false, detail: "Pertes sur plusieurs exercices" },
      { label: "Dividende continu 10 ans", passes: false, detail: "Historique irrégulier" },
      { label: "Croissance EPS > 33%", passes: true, detail: "+45%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 12,4" },
      { label: "P/B < 1,5", passes: false, detail: "P/B = 2,1" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Conforme" },
    ],
    rsi: 48,
    macd: "neutre",
    technicalSignal: "Range latéral. Le dossier attend surtout un meilleur contexte sur la commodity pour se réévaluer.",
    risks: ["Cours mondiaux de l'huile de palme", "Aléas climatiques", "Contraintes environnementales"],
    catalysts: ["Rebond des cours de la palme", "Programme de replantation"],
    summary:
      "Valeur cyclique, plus exposée au prix de la matière première qu'à un vrai moat structurel. Dossier à manier avec discipline.",
    longTermAnalysis:
      "Palmci a connu un cycle défavorable puis un redressement partiel. La qualité des résultats reste beaucoup plus variable que celle des leaders télécoms ou bancaires du Top 10.",
    financials: generateFinancials(
      { revenue: 95000, margin: 8, roe: 14, dividend: 380, eps: 790, bookValue: 4500, debt: 42000 },
      0.045,
      -0.04,
      5.8,
    ),
    prices: generatePrices(7800, 9800, 0.08, 5.8),
    news: [
      { date: "2025-02-25", title: "Les cours de l'huile de palme restent volatils", source: "Reuters", sentiment: -0.1 },
      { date: "2025-01-19", title: "Le marché surveille la campagne agricole", source: "Financial Afrik", sentiment: 0.2 },
    ],
  },
  {
    ticker: "NSBC",
    name: "NSIA Banque",
    fullName: "NSIA Banque Côte d'Ivoire",
    sector: "Banque",
    country: "Côte d'Ivoire",
    description:
      "Banque universelle ivoirienne en croissance rapide avec des synergies bancassurance et une base digitale plus moderne que plusieurs pairs locaux.",
    logoColor: "#003875",
    marketCap: 220,
    currentPrice: 8950,
    priceChange: 2.4,
    pe: 10.2,
    peg: 0.7,
    pb: 1.6,
    dividendYield: 6.8,
    beta: 1,
    liquidity: "moyenne",
    verdict: "ACHETER",
    score: 75,
    scoreBreakdown: { fundamentals: 78, technical: 80, sentiment: 75, governance: 72, valuation: 70 },
    lynchCategory: "fast-grower",
    moatStrength: "modéré",
    moatDescription:
      "La différenciation vient de la bancassurance, de la distribution et du digital plus que d'une rente structurelle historique. Moat réel mais encore en construction.",
    grahamCriteria: [
      { label: "Capitalisation > 100 Mds FCFA", passes: true, detail: "220 Mds FCFA" },
      { label: "Bénéfices positifs 10 ans", passes: true, detail: "Croissance régulière" },
      { label: "Dividende continu 10 ans", passes: true, detail: "Yield 6,8%" },
      { label: "Croissance EPS > 33%", passes: true, detail: "+145%" },
      { label: "P/E < 15", passes: true, detail: "P/E = 10,2" },
      { label: "P/B < 1,5", passes: false, detail: "P/B = 1,6" },
      { label: "Dette < Capitaux propres", passes: true, detail: "Ratios conformes" },
    ],
    rsi: 64,
    macd: "haussier",
    technicalSignal: "Breakout confirmé. La force relative est meilleure que la plupart des valeurs bancaires locales.",
    risks: ["Risque crédit d'une croissance rapide", "Concurrence bancaire intense"],
    catalysts: ["Synergies bancassurance", "Montée en puissance du mobile banking"],
    summary:
      "Banque en croissance avec un profil Peter Lynch de fast-grower. Le dossier est moins défensif que SGBCI mais plus dynamique.",
    longTermAnalysis:
      "NSIA Banque a fortement accéléré sur 10 ans. Le scénario haussier dépend d'une poursuite de la croissance rentable sans dégradation du coût du risque.",
    financials: generateFinancials(
      { revenue: 35000, margin: 24, roe: 17, dividend: 410, eps: 720, bookValue: 5600, debt: 48000 },
      0.105,
      0.04,
      6.4,
    ),
    prices: generatePrices(5200, 8950, 0.06, 6.4),
    news: [
      { date: "2025-03-14", title: "NSIA Banque publie une forte progression de son PNB", source: "Sika Finance", sentiment: 0.8 },
      { date: "2025-02-05", title: "Lancement de NSIA Pay et montée du digital", source: "Financial Afrik", sentiment: 0.7 },
    ],
  },
];

export function findMockCompany(ticker: string): MockCompany | undefined {
  return topBrvmCompanies.find((company) => company.ticker.toLowerCase() === ticker.toLowerCase());
}
