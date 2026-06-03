import type { Metadata } from "next";

import { LoginForm } from "@/components/auth/LoginForm";
import { PublicLayout } from "@/components/brvm/PublicLayout";

export const metadata: Metadata = {
  title: "Connexion - BRVM Insight",
  description: "Connectez-vous a votre console BRVM Insight.",
};

type LoginPageProps = {
  searchParams?: {
    next?: string | string[];
    reason?: string | string[];
  };
};

function resolveNotice(reason: string | null): string | null {
  switch (reason) {
    case "auth_required":
      return "Connectez-vous pour acceder a la page demandee.";
    case "session_expired":
      return "Votre session a expire. Reconnectez-vous pour continuer.";
    case "signed_out":
      return "Vous avez ete deconnecte avec succes.";
    default:
      return null;
  }
}

export default function LoginPage({ searchParams }: LoginPageProps) {
  const nextPath = Array.isArray(searchParams?.next) ? searchParams?.next[0] : searchParams?.next;
  const reason = Array.isArray(searchParams?.reason) ? searchParams?.reason[0] : searchParams?.reason;

  return (
    <PublicLayout>
      <section className="mx-auto max-w-md px-4 py-16 sm:px-6">
        <div className="rounded-2xl border bg-card p-8 shadow-card">
          <h1 className="font-display text-2xl font-semibold">Connexion</h1>
          <p className="mt-1 text-sm text-muted-foreground">Bon retour sur BRVM Insight.</p>
          <LoginForm nextPath={nextPath ?? null} initialInfo={resolveNotice(reason ?? null)} />
        </div>
      </section>
    </PublicLayout>
  );
}
