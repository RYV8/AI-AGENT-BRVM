import type { Metadata } from "next";

import { PricingPlans } from "@/components/brvm/PricingPlans";
import { PublicLayout } from "@/components/brvm/PublicLayout";
import { getCurrentServerSession } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Tarifs - BRVM Insight",
  description:
    "Plans BRVM Insight alignés sur les fonctions réellement disponibles: découverte, comparateur 4 valeurs, résumé texte WhatsApp et PDF téléchargeable. Les aperçus audio et video restent des demonstrations.",
};

export default async function TarifsPage() {
  const session = await getCurrentServerSession();

  return (
    <PublicLayout>
      <section className="border-b bg-secondary/30">
        <div className="mx-auto max-w-7xl px-4 py-16 text-center sm:px-6">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Tarifs</div>
          <h1 className="font-display mt-3 text-4xl font-semibold tracking-tight md:text-5xl">Des offres alignées sur le produit réel</h1>
          <p className="mx-auto mt-4 max-w-2xl text-muted-foreground">
            Le plan Investisseur ouvre le comparateur 4 valeurs, l'envoi du résumé texte sur WhatsApp vers un numéro vérifié et le PDF téléchargeable. Les aperçus audio et vidéo visibles ailleurs restent des démonstrations. Le plan Pro reste hors souscription autonome tant que les fonctions entreprise promises ne sont pas entièrement livrées.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <PricingPlans authenticated={session.authenticated} currentPlanCode={session.user?.plan_code ?? null} />

        <div className="mt-10 text-center text-xs text-muted-foreground">
          Paiement Investisseur par Mobile Money ou carte via page FeexPay hébergée. Le pack livré aujourd'hui se limite au comparateur 4 valeurs, au résumé texte WhatsApp et au PDF; les aperçus audio et vidéo restent en démonstration.
        </div>
      </section>
    </PublicLayout>
  );
}
