import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ArrowLeft, Check, MessageSquare, Share2, Video, Volume2, X } from "lucide-react";

import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { FinancialsChart } from "@/components/brvm/FinancialsChart";
import { PriceChart } from "@/components/brvm/PriceChart";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { UnavailableState } from "@/components/brvm/UnavailableState";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { hasPageAccess } from "@/lib/access-control";
import {
  getBrvmDataErrorMessage,
  isBrvmDataNotFound,
  loadCompanyProfile,
  type CompanyProfileView,
} from "@/lib/brvm-data";
import { formatFCFA, formatNumber, formatPercent } from "@/lib/format";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

type PageProps = {
  params: {
    ticker: string;
  };
};

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  return {
    title: `${params.ticker.toUpperCase()} - Fiche analyse - BRVM Insight`,
  };
}

function confidenceLabel(value: number | null) {
  if (value === null) return "n/a";
  return `${Math.round(value * 100)}%`;
}

function shortDate(value: string | null) {
  if (!value) return "n/a";
  return new Date(value).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" });
}

function lynchLabel(value: string | null) {
  if (!value) return "n/a";
  return value.replace(/-/g, " ");
}

export default async function CompanyPage({ params }: PageProps) {
  const nextPath = `/app/entreprise/${params.ticker.toUpperCase()}`;
  const session = await requireCurrentServerPageAccess("app.company_detail", nextPath);
  const cookieHeader = getServerCookieHeader();
  let company: CompanyProfileView | null = null;
  const canAccessContentPack = hasPageAccess(session.user, "app.content_pack");

  try {
    company = await loadCompanyProfile(params.ticker, { cookieHeader });
  } catch (error) {
    if (isBrvmDataNotFound(error)) {
      notFound();
    }
    return (
      <div className="p-4 sm:p-6">
        <UnavailableState
          title="Fiche entreprise indisponible"
          message={getBrvmDataErrorMessage(error, "La fiche entreprise est temporairement indisponible.")}
          href="/app/entreprises"
          hrefLabel="Retour aux entreprises"
        />
      </div>
    );
  }

  if (!company) {
    notFound();
  }

  return (
    <>
      <div className="border-b bg-card">
        <div className="px-4 pt-4 sm:px-6">
          <Link href="/app/entreprises" className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-primary">
            <ArrowLeft className="h-3 w-3" /> Toutes les entreprises
          </Link>
        </div>
        <div className="flex flex-wrap items-start gap-5 px-4 py-5 sm:px-6">
          <CompanyAvatar ticker={company.ticker} color={company.logoColor} size="lg" />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="font-display text-2xl font-semibold">{company.name}</h1>
              <span className="rounded bg-muted px-2 py-0.5 font-mono text-xs">{company.ticker}</span>
              <VerdictBadge verdict={company.recommendation} />
            </div>
            <p className="mt-1 text-sm text-muted-foreground">
              {company.fullName} · {company.sector} · {company.country}
            </p>
            <p className="mt-3 max-w-3xl text-sm">{company.description}</p>
          </div>
          <div className="w-full sm:w-auto">
            <ScoreGauge score={company.score} size="lg" label="Score composite" />
          </div>
        </div>
        <div className="grid grid-cols-2 gap-4 border-t bg-secondary/40 px-4 py-3 text-sm sm:px-6 md:grid-cols-3 xl:grid-cols-5">
          <Stat label="Cours" value={formatFCFA(company.price)} />
          <Stat label="Variation" value={formatPercent(company.priceChange)} color={company.priceChange !== null && company.priceChange >= 0 ? "var(--bull)" : "var(--bear)"} />
          <Stat label="Capitalisation" value={company.marketCap !== null ? `${formatNumber(company.marketCap)} Mds` : "n/a"} />
          <Stat label="P/E" value={company.pe !== null ? formatNumber(company.pe) : "n/a"} />
          <Stat label="Yield" value={company.dividendYield !== null ? `${formatNumber(company.dividendYield)}%` : "n/a"} />
        </div>
        <div className="flex flex-wrap gap-2 px-4 py-3 sm:px-6">
          <Button asChild>
            <Link href="/app">
              <MessageSquare className="mr-2 h-4 w-4" /> Discuter avec l'agent
            </Link>
          </Button>
          {canAccessContentPack ? (
            <Button asChild variant="outline">
              <Link href={`/app/contenu/${company.ticker}`}>
                <Share2 className="mr-2 h-4 w-4" /> Générer & envoyer sur WhatsApp
              </Link>
            </Button>
          ) : (
            <Button asChild variant="outline">
              <Link href="/tarifs">
                <Share2 className="mr-2 h-4 w-4" /> Debloquer le pack contenu
              </Link>
            </Button>
          )}
          <Button variant="outline">
            <Volume2 className="mr-2 h-4 w-4" /> Écouter résumé
          </Button>
          <Button variant="outline">
            <Video className="mr-2 h-4 w-4" /> Vidéo récap 90s
          </Button>
        </div>
      </div>

      <div className="p-4 sm:p-6">
        <Tabs defaultValue="overview">
          <TabsList className="flex h-auto flex-nowrap sm:flex-wrap">
            <TabsTrigger value="overview">Vue d'ensemble</TabsTrigger>
            <TabsTrigger value="financials">Fondamentaux 10 ans</TabsTrigger>
            <TabsTrigger value="graham">Graham</TabsTrigger>
            <TabsTrigger value="moat">Moat Buffett</TabsTrigger>
            <TabsTrigger value="lynch">Lynch</TabsTrigger>
            <TabsTrigger value="technical">Technique</TabsTrigger>
            <TabsTrigger value="news">Sentiment</TabsTrigger>
            <TabsTrigger value="risks">Risques BRVM</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="mt-6 grid gap-6 lg:grid-cols-3">
            <div className="rounded-xl border bg-card p-5 lg:col-span-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Cours 10 ans</div>
              <div className="mt-3">
                <PriceChart data={company.prices} />
              </div>
            </div>
            <div className="rounded-xl border bg-card p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Verdict de l'agent</div>
              <p className="mt-3 text-sm leading-relaxed">{company.summary}</p>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{company.longTermAnalysis}</p>
              <div className="mt-4 grid grid-cols-2 gap-2 text-center text-xs sm:grid-cols-3 xl:grid-cols-5">
                {company.factorBreakdown.map((factor) => (
                  <div key={factor.key} className="rounded-md border bg-background p-2">
                    <div className="font-display tabular text-base">{Math.round(factor.value)}</div>
                    <div className="text-[10px] uppercase text-muted-foreground">{factor.label}</div>
                  </div>
                ))}
              </div>
            </div>
          </TabsContent>

          <TabsContent value="financials" className="mt-6 rounded-xl border bg-card p-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Revenus & bénéfice net (M FCFA)</div>
            <div className="mt-3">
              <FinancialsChart data={company.financials} />
            </div>
            <div className="mt-6 overflow-x-auto">
              <table className="w-full text-sm tabular">
                <thead className="border-b text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="py-2 text-left">Année</th>
                    <th className="py-2 text-right">Revenus</th>
                    <th className="py-2 text-right">Bénéfice</th>
                    <th className="py-2 text-right">Marge</th>
                    <th className="py-2 text-right">ROE</th>
                    <th className="py-2 text-right">Dividende</th>
                  </tr>
                </thead>
                <tbody>
                  {company.financials.map((row) => (
                    <tr key={row.year} className="border-b last:border-0">
                      <td className="py-2 text-left">{row.year}</td>
                      <td className="py-2 text-right">{formatNumber(row.revenue)}</td>
                      <td className="py-2 text-right">{formatNumber(row.netIncome)}</td>
                      <td className="py-2 text-right">{formatNumber(row.margin)}%</td>
                      <td className="py-2 text-right">{formatNumber(row.roe)}%</td>
                      <td className="py-2 text-right">{formatNumber(row.dividend)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </TabsContent>

          <TabsContent value="graham" className="mt-6 rounded-xl border bg-card p-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">7 critères de Benjamin Graham</div>
            <ul className="mt-4 space-y-2">
              {company.grahamCriteria.length > 0 ? company.grahamCriteria.map((criterion) => (
                <li key={criterion.label} className="flex flex-col gap-2 rounded-md border bg-background p-3 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
                  <div className="flex items-start gap-2">
                    <div className={`mt-0.5 flex h-5 w-5 items-center justify-center rounded-full ${criterion.passes ? "bg-[color:var(--bull)]/20 text-[color:var(--bull)]" : "bg-[color:var(--bear)]/20 text-[color:var(--bear)]"}`}>
                      {criterion.passes ? <Check className="h-3 w-3" /> : <X className="h-3 w-3" />}
                    </div>
                    <span className="text-sm font-medium">{criterion.label}</span>
                  </div>
                  <span className="text-xs text-muted-foreground sm:max-w-[42%] sm:text-right">{criterion.detail}</span>
                </li>
              )) : (
                <li className="text-sm text-muted-foreground">Aucun critère Graham structuré n'est disponible.</li>
              )}
            </ul>
          </TabsContent>

          <TabsContent value="moat" className="mt-6 rounded-xl border bg-card p-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Avantage concurrentiel</div>
            <div className="mt-2 font-display text-xl font-semibold">Moat {company.moatStrength ?? "n/a"}</div>
            <p className="mt-3 text-sm leading-relaxed">{company.moatDescription}</p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              <MetricCard label="Score gouvernance" value={String(company.scoreBreakdown.governance)} />
              <MetricCard label="Score valorisation" value={String(company.scoreBreakdown.valuation)} />
            </div>
          </TabsContent>

          <TabsContent value="lynch" className="mt-6 rounded-xl border bg-card p-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Catégorie Peter Lynch</div>
            <div className="mt-2 font-display text-xl font-semibold capitalize">{lynchLabel(company.lynchCategory)}</div>
            <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
              <MetricCard label="PEG" value={company.peg !== null ? formatNumber(company.peg) : "n/a"} />
              <MetricCard label="P/B" value={company.pb !== null ? formatNumber(company.pb) : "n/a"} />
              <MetricCard label="Liquidité" value={company.liquidity ?? "n/a"} />
            </div>
          </TabsContent>

          <TabsContent value="technical" className="mt-6 rounded-xl border bg-card p-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Indicateurs techniques</div>
            <div className="mt-3 grid gap-3 text-sm sm:grid-cols-4">
              <MetricCard label="RSI" value={company.rsi !== null ? formatNumber(company.rsi) : "n/a"} />
              <MetricCard label="MACD" value={company.macd ?? "n/a"} />
              <MetricCard label="Beta" value={company.beta !== null ? formatNumber(company.beta) : "n/a"} />
              <MetricCard label="Confiance" value={confidenceLabel(company.confidence)} />
            </div>
            <p className="mt-4 text-sm">{company.technicalSignal}</p>
          </TabsContent>

          <TabsContent value="news" className="mt-6 rounded-xl border bg-card p-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Actualités & sentiment</div>
            <ul className="mt-4 space-y-2">
              {company.news.length > 0 ? company.news.map((item) => (
                <li key={`${item.date}-${item.title}`} className="flex flex-col gap-2 rounded-md border bg-background p-3 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
                  <div>
                    <div className="text-sm font-medium">{item.title}</div>
                    <div className="text-xs text-muted-foreground">{item.date} · {item.source}</div>
                  </div>
                  <span className={`text-xs font-semibold sm:text-right ${item.sentiment > 0.2 ? "text-[color:var(--bull)]" : item.sentiment < -0.2 ? "text-[color:var(--bear)]" : "text-muted-foreground"}`}>
                    {item.sentiment > 0 ? "+" : ""}{item.sentiment.toFixed(2)}
                  </span>
                </li>
              )) : (
                <li className="text-sm text-muted-foreground">Aucune actualité structurée n'est disponible.</li>
              )}
            </ul>
          </TabsContent>

          <TabsContent value="risks" className="mt-6 grid gap-6 md:grid-cols-2">
            <div className="rounded-xl border bg-card p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[color:var(--bear)]">Risques</div>
              <ul className="mt-3 space-y-2 text-sm">
                {company.risks.length > 0 ? company.risks.map((risk) => (
                  <li key={risk} className="flex gap-2">
                    <X className="mt-0.5 h-4 w-4 text-[color:var(--bear)]" /> {risk}
                  </li>
                )) : (
                  <li className="text-muted-foreground">Aucun risque détaillé disponible.</li>
                )}
              </ul>
            </div>
            <div className="rounded-xl border bg-card p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[color:var(--bull)]">Catalyseurs</div>
              <ul className="mt-3 space-y-2 text-sm">
                {company.catalysts.length > 0 ? company.catalysts.map((item) => (
                  <li key={item} className="flex gap-2">
                    <Check className="mt-0.5 h-4 w-4 text-[color:var(--bull)]" /> {item}
                  </li>
                )) : (
                  <li className="text-muted-foreground">Aucun catalyseur détaillé disponible.</li>
                )}
              </ul>
              <div className="mt-6 border-t pt-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Lecture backend</div>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  <MetricCard label="Dernier prix" value={shortDate(company.latestPriceDate)} />
                  <MetricCard label="Documents" value={String(company.documents.length)} />
                </div>
              </div>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </>
  );
}

function Stat({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className="font-display tabular text-base font-semibold" style={color ? { color } : undefined}>{value}</div>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border bg-background p-3">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="font-display tabular text-lg capitalize">{value}</div>
    </div>
  );
}
