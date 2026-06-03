import type { Metadata } from "next";

import { ConsoleWorkspace } from "@/components/brvm/ConsoleWorkspace";
import { getBrvmDataErrorMessage, loadCompanyCards, type CompanyCardView } from "@/lib/brvm-data";
import { requireCurrentServerPageAccess } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Console agent - BRVM Insight",
};

export default async function ConsolePage() {
  await requireCurrentServerPageAccess("app.console", "/app");

  let companies: CompanyCardView[] = [];
  let initialLoadError: string | null = null;

  try {
    companies = await loadCompanyCards(10);
  } catch (error) {
    initialLoadError = getBrvmDataErrorMessage(error, "La console BRVM est temporairement indisponible.");
  }

  return <ConsoleWorkspace companies={companies} initialLoadError={initialLoadError} />;
}
