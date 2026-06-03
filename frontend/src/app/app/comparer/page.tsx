import type { Metadata } from "next";
import type { ReactNode } from "react";

import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { UnavailableState } from "@/components/brvm/UnavailableState";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import {
  getBrvmDataErrorMessage,
  loadCompanyCards,
  loadCompareCompanies,
  type CompanyCardView,
  type CompareCompaniesView,
} from "@/lib/brvm-data";
import { formatFCFA, formatNumber } from "@/lib/format";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Comparateur - BRVM Insight",
};

function moatLabel(value: string | null) {
  return value ?? "n/a";
}

function lynchLabel(value: string | null) {
  return value ? value.replace(/-/g, " ") : "n/a";
}

export default async function ComparePage() {
  await requireCurrentServerPageAccess("app.compare", "/app/comparer");
  const cookieHeader = getServerCookieHeader();
  let seedCompanies: CompanyCardView[] = [];
  let comparisonError: string | null = null;

  try {
    seedCompanies = await loadCompanyCards(4);
  } catch (error) {
    comparisonError = getBrvmDataErrorMessage(error, "Le comparateur BRVM est temporairement indisponible.");
  }

  let comparison: CompareCompaniesView = { items: [], leaderTicker: null, recommendationText: "" };
  if (!comparisonError && seedCompanies.length > 0) {
    try {
      comparison = await loadCompareCompanies(seedCompanies.map((company) => company.ticker), { cookieHeader });
    } catch (error) {
      comparisonError = getBrvmDataErrorMessage(error, "Le moteur de comparaison BRVM est temporairement indisponible.");
    }
  }

  const companies = comparison.items;

  return (
    <>
      <div className="border-b bg-card px-4 py-5 sm:px-6">
        <h1 className="font-display text-2xl font-semibold">Comparateur</h1>
        <p className="mt-1 text-sm text-muted-foreground">Jusqu'à 4 valeurs côte-à-côte. Recommandation IA en bas de page.</p>
      </div>

      <div className="p-4 sm:p-6">
        {companies.length === 0 ? (
          comparisonError ? (
            <UnavailableState
              title="Comparateur indisponible"
              message={comparisonError}
              href="/app"
              hrefLabel="Retour a la console"
            />
          ) : (
            <div className="rounded-xl border border-dashed bg-card p-8 text-center text-sm text-muted-foreground">
              Le comparateur sera disponible dès qu'au moins quatre cartes entreprises seront chargées.
            </div>
          )
        ) : (
          <>
            <div className="overflow-x-auto rounded-xl border bg-card">
              <table className="min-w-[720px] w-full text-sm">
                <thead className="border-b bg-muted/40 text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="p-3 text-left">Critère</th>
                    {companies.map((company) => (
                      <th key={company.ticker} className="p-3 text-center">
                        <div className="flex flex-col items-center gap-2">
                          <CompanyAvatar ticker={company.ticker} color={company.logoColor} size="sm" />
                          <span className="font-display text-sm font-semibold normal-case text-foreground">{company.name}</span>
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="tabular">
                  <Row label="Score" cells={companies.map((company) => <ScoreGauge key={company.ticker} score={company.score} size="sm" />)} />
                  <Row label="Verdict" cells={companies.map((company) => <VerdictBadge key={company.ticker} verdict={company.recommendation} size="sm" />)} />
                  <Row label="Cours (FCFA)" cells={companies.map((company) => formatFCFA(company.price))} />
                  <Row label="P/E" cells={companies.map((company) => company.pe !== null ? formatNumber(company.pe) : "n/a")} />
                  <Row label="P/B" cells={companies.map((company) => company.pb !== null ? formatNumber(company.pb) : "n/a")} />
                  <Row label="PEG" cells={companies.map((company) => company.peg !== null ? formatNumber(company.peg) : "n/a")} />
                  <Row label="Yield" cells={companies.map((company) => company.dividendYield !== null ? `${formatNumber(company.dividendYield)}%` : "n/a")} />
                  <Row label="Beta" cells={companies.map((company) => company.beta !== null ? formatNumber(company.beta) : "n/a")} />
                  <Row label="Catégorie Lynch" cells={companies.map((company) => lynchLabel(company.lynchCategory))} />
                  <Row label="Moat" cells={companies.map((company) => moatLabel(company.moatStrength))} />
                </tbody>
              </table>
            </div>

            <div className="mt-6 rounded-xl border bg-card p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-primary">Recommandation IA</div>
              <p className="mt-2 text-sm leading-relaxed">{comparison.recommendationText}</p>
            </div>
          </>
        )}
      </div>
    </>
  );
}

function Row({ label, cells }: { label: string; cells: ReactNode[] }) {
  return (
    <tr className="border-b last:border-0">
      <td className="p-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">{label}</td>
      {cells.map((cell, index) => (
        <td key={`${label}-${index}`} className="p-3 text-center">{cell}</td>
      ))}
    </tr>
  );
}
