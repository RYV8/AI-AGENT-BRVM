import type { Metadata } from "next";

import { SettingsPage } from "@/components/brvm/SettingsPage";
import { requireCurrentServerPageAccess } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Parametres - BRVM Insight",
};

type AppSettingsPageProps = {
  searchParams?: {
    checkout?: string | string[];
  };
};

export default async function AppSettingsPage({ searchParams }: AppSettingsPageProps) {
  const session = await requireCurrentServerPageAccess("app.settings", "/app/parametres");
  const checkoutSessionId = Array.isArray(searchParams?.checkout) ? searchParams?.checkout[0] : searchParams?.checkout;

  return (
    <SettingsPage
      user={session.user!}
      initialPreferences={session.preferences}
      checkoutSessionId={checkoutSessionId ?? null}
    />
  );
}
