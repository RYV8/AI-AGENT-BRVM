import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { ContentPackPage } from "@/components/brvm/ContentPackPage";
import { UnavailableState } from "@/components/brvm/UnavailableState";
import {
  getBrvmDataErrorMessage,
  isBrvmDataNotFound,
  loadCompanyProfile,
  type CompanyProfileView,
} from "@/lib/brvm-data";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

type PageProps = {
  params: {
    ticker: string;
  };
};

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  return {
    title: `Pack contenu - ${params.ticker.toUpperCase()} - BRVM Insight`,
  };
}

export default async function CompanyContentPage({ params }: PageProps) {
  const nextPath = `/app/contenu/${params.ticker.toUpperCase()}`;
  const session = await requireCurrentServerPageAccess("app.content_pack", nextPath);
  const cookieHeader = getServerCookieHeader();
  let company: CompanyProfileView | null = null;

  try {
    company = await loadCompanyProfile(params.ticker, { cookieHeader });
  } catch (error) {
    if (isBrvmDataNotFound(error)) {
      notFound();
    }
    return (
      <div className="p-4 sm:p-6">
        <UnavailableState
          title="Pack contenu indisponible"
          message={getBrvmDataErrorMessage(error, "Les donnees necessaires au pack WhatsApp sont temporairement indisponibles.")}
          href="/app"
          hrefLabel="Retour a la console"
        />
      </div>
    );
  }

  if (!company) {
    notFound();
  }

  return <ContentPackPage company={company} initialPreferences={session.preferences} />;
}
