"use client";

import { useState } from "react";

import Link from "next/link";
import { ArrowRight, Check, Loader2, Lock } from "lucide-react";

import { Button } from "@/components/ui/button";
import { formatPlanLabel, hasMinimumPlanCode } from "@/lib/access-control";
import { createBillingCheckout } from "@/lib/billing";
import { getApiErrorMessage } from "@/lib/http";

type PricingPlansProps = {
  authenticated: boolean;
  currentPlanCode: string | null;
};

type PlanCard = {
  code: "standard" | "investisseur" | "pro";
  name: string;
  price: string;
  currency?: string;
  sub: string;
  features: string[];
  highlight?: boolean;
  checkoutEnabled?: boolean;
  contactOnly?: boolean;
};

const plans: PlanCard[] = [
  {
    code: "standard",
    name: "Découverte",
    price: "Gratuit",
    sub: "Pour découvrir la console BRVM",
    features: [
      "Console web sécurisée",
      "Fiches entreprises et 3 analyses gratuites à l'inscription",
      "Paramètres profil, risque et préférences",
      "Académie BRVM",
    ],
  },
  {
    code: "investisseur",
    name: "Investisseur",
    price: "9 900",
    currency: "FCFA / mois",
    sub: "Pour l'investisseur qui veut comparer, exporter et partager ses analyses",
    features: [
      "Tout Découverte",
      "Comparateur de 4 valeurs",
      "Résumé texte partageable sur WhatsApp après vérification du numéro",
      "PDF téléchargeable depuis l'espace web",
      "Envoi WhatsApp conditionnel si le numéro est vérifié et l'option d'envoi est activée",
    ],
    highlight: true,
    checkoutEnabled: true,
  },
  {
    code: "pro",
    name: "Pro",
    price: "Sur activation",
    sub: "Périmètre entreprise activé sur demande, hors self-service en V1",
    features: [
      "Activation accompagnée uniquement",
      "Pas de checkout autonome dans cette version",
      "Fonctions entreprise encore en cours de livraison",
      "Cadrage commercial et technique avant ouverture",
    ],
    contactOnly: true,
  },
];

function loginHref(nextPath: string): string {
  return `/connexion?next=${encodeURIComponent(nextPath)}`;
}

function inscriptionHref(nextPath: string): string {
  return `/inscription?next=${encodeURIComponent(nextPath)}`;
}

function formatPriceMinor(priceMinor: number, currencyIso: string): string {
  return `${new Intl.NumberFormat("fr-FR").format(priceMinor)} ${currencyIso}`;
}

export function PricingPlans({ authenticated, currentPlanCode }: PricingPlansProps) {
  const [busyPlan, setBusyPlan] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function startInvestisseurCheckout() {
    setBusyPlan("investisseur");
    setError(null);

    try {
      const response = await createBillingCheckout({ plan_code: "investisseur" });
      window.location.assign(response.payment_url);
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Paiement temporairement indisponible."));
      setBusyPlan(null);
    }
  }

  function renderCta(plan: PlanCard) {
    if (plan.code === "standard") {
      if (authenticated) {
        return (
          <Button asChild className="mt-6 w-full" variant="outline">
            <Link href="/app">Ouvrir la console</Link>
          </Button>
        );
      }
      return (
        <Button asChild className="mt-6 w-full" variant="outline">
          <Link href={inscriptionHref("/app")}>Créer un compte</Link>
        </Button>
      );
    }

    if (plan.code === "investisseur") {
      if (authenticated && hasMinimumPlanCode(currentPlanCode, "investisseur")) {
        return (
          <Button asChild className="mt-6 w-full" variant="heroGradient">
            <Link href="/app/parametres">Gérer mon abonnement</Link>
          </Button>
        );
      }
      if (!authenticated) {
        return (
          <Button asChild className="mt-6 w-full" variant="heroGradient">
            <Link href={loginHref("/tarifs")}>Se connecter pour activer Investisseur</Link>
          </Button>
        );
      }
      return (
        <Button className="mt-6 w-full" variant="heroGradient" disabled={busyPlan === "investisseur"} onClick={() => void startInvestisseurCheckout()}>
          {busyPlan === "investisseur" ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
          {busyPlan === "investisseur" ? "Redirection..." : "Activer Investisseur"}
        </Button>
      );
    }

    return (
      <Button className="mt-6 w-full" variant="outline" disabled>
        <Lock className="h-4 w-4" /> Activation sur demande
      </Button>
    );
  }

  return (
    <>
      {authenticated ? (
        <div className="mb-6 rounded-2xl border bg-card/80 p-4 text-sm text-muted-foreground shadow-sm">
          Plan actuel: <span className="font-semibold text-foreground">{formatPlanLabel(currentPlanCode)}</span>. Le paiement Investisseur se fait via une page FeexPay hébergée; les fonctions réellement livrées sont le comparateur de 4 valeurs, le résumé texte WhatsApp et le PDF téléchargeable. L'audio et la vidéo restent des démonstrations.
        </div>
      ) : (
        <div className="mb-6 rounded-2xl border bg-card/80 p-4 text-sm text-muted-foreground shadow-sm">
          Le checkout Investisseur s'ouvre après connexion, depuis une page FeexPay hébergée et sécurisée. Les 3 analyses gratuites à l'inscription restent disponibles sur le plan Découverte.
        </div>
      )}

      {error ? <div className="mb-6 rounded-2xl border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{error}</div> : null}

      <div className="grid gap-6 lg:grid-cols-3">
        {plans.map((plan) => (
          <div key={plan.code} className={`relative rounded-2xl border bg-card p-7 shadow-sm ${plan.highlight ? "ring-2 ring-primary shadow-elegant" : ""}`}>
            {plan.highlight ? (
              <div className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full bg-[color:var(--gold)] px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-charcoal">
                Self-service V1
              </div>
            ) : null}
            <div className="font-display text-lg font-semibold">{plan.name}</div>
            <div className="mt-1 text-xs text-muted-foreground">{plan.sub}</div>
            <div className="mt-5 flex items-baseline gap-1">
              <span className="font-display tabular text-4xl font-semibold">{plan.price}</span>
              {plan.currency ? <span className="text-sm text-muted-foreground">{plan.currency}</span> : null}
            </div>

            <ul className="mt-6 space-y-2 text-sm">
              {plan.features.map((feature) => (
                <li key={feature} className="flex gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" /> <span>{feature}</span>
                </li>
              ))}
            </ul>

            {renderCta(plan)}

            {plan.code === "investisseur" ? (
              <div className="mt-3 text-xs text-muted-foreground">
                {formatPriceMinor(9900, "XOF")} · période mensuelle · confirmation d'accès après validation du provider.
              </div>
            ) : null}
            {plan.code === "pro" ? (
              <div className="mt-3 text-xs text-muted-foreground">
                Cette offre n'est pas encore commercialisée en autonomie car les fonctions entreprises annoncées ne sont pas toutes livrées.
              </div>
            ) : null}
          </div>
        ))}
      </div>
    </>
  );
}
