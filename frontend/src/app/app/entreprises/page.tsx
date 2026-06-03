import Link from "next/link";
import type { Metadata } from "next";

import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { UnavailableState } from "@/components/brvm/UnavailableState";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import { getBrvmDataErrorMessage, loadCompanyCards, type CompanyCardView } from "@/lib/brvm-data";
import { formatFCFA } from "@/lib/format";

export const metadata: Metadata = {
  title: "Entreprises BRVM - BRVM Insight",
};

function signedPercent(value: number | null) {
  if (value === null) return "n/a";
  return `${value >= 0 ? "+" : ""}${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(value)}%`;
}

export default async function CompaniesPage() {
  let companies: CompanyCardView[] = [];
  let companiesError: string | null = null;

  try {
    companies = await loadCompanyCards(10);
  } catch (error) {
    companiesError = getBrvmDataErrorMessage(error, "Les entreprises BRVM sont temporairement indisponibles.");
  }

  return (
    <>
      <div className="border-b bg-card px-4 py-5 sm:px-6">
        <h1 className="font-display text-2xl font-semibold">Top BRVM</h1>
        <p className="mt-1 text-sm text-muted-foreground">Les valeurs suivies par le backend actuel, mises en forme selon le frontend importé.</p>
      </div>

      <div className="grid gap-4 p-4 sm:p-6 md:grid-cols-2 xl:grid-cols-3">
        {companies.length === 0 ? (
          companiesError ? (
            <div className="md:col-span-2 xl:col-span-3">
              <UnavailableState title="Entreprises indisponibles" message={companiesError} href="/app" hrefLabel="Retour a la console" />
            </div>
          ) : (
            <div className="md:col-span-2 xl:col-span-3 rounded-xl border border-dashed bg-card p-8 text-center text-sm text-muted-foreground">
              Aucune entreprise n'a pu être chargée depuis l'API.
            </div>
          )
        ) : (
          companies.map((company) => (
            <Link
              key={company.ticker}
              href={`/app/entreprise/${company.ticker}`}
              className="group rounded-xl border bg-card p-5 shadow-sm transition-all hover:-translate-y-0.5 hover:shadow-lg"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <CompanyAvatar ticker={company.ticker} color={company.logoColor} />
                  <div>
                    <div className="font-display font-semibold">{company.name}</div>
                    <div className="text-xs text-muted-foreground">{company.sector} · {company.country}</div>
                  </div>
                </div>
                <ScoreGauge score={company.score} size="sm" />
              </div>
              <div className="mt-4 flex items-center justify-between border-t pt-3">
                <VerdictBadge verdict={company.recommendation} size="sm" />
                <div className="text-right">
                  <div className="font-display tabular text-base font-semibold">
                    {formatFCFA(company.price)}
                  </div>
                  <div className={`text-xs tabular ${company.priceChange !== null && company.priceChange >= 0 ? "text-[color:var(--bull)]" : "text-[color:var(--bear)]"}`}>
                    {signedPercent(company.priceChange)}
                  </div>
                </div>
              </div>
            </Link>
          ))
        )}
      </div>
    </>
  );
}
