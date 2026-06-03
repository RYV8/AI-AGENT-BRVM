import Link from "next/link";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { ArrowRight, BarChart3, Bot, Send, Sparkles, Video, Volume2 } from "lucide-react";

import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { PublicLayout } from "@/components/brvm/PublicLayout";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import { Button } from "@/components/ui/button";
import { getBrvmDataErrorMessage, loadCompanyCards, type CompanyCardView } from "@/lib/brvm-data";

export const metadata: Metadata = {
  title: "L'Agent IA - BRVM Insight",
  description:
    "Découvrez la console conversationnelle BRVM Insight : synthèse texte, export PDF et aperçus de démonstration.",
};

export default async function AgentPage() {
  let companies: CompanyCardView[] = [];
  let demoNotice: string | null = null;

  try {
    companies = await loadCompanyCards(1);
  } catch (error) {
    demoNotice = getBrvmDataErrorMessage(
      error,
      "Les données BRVM ne sont pas disponibles pour le moment. Cette page affiche une démonstration statique.",
    );
  }

  const featured = companies[0];

  const demo = {
    ticker: featured?.ticker ?? "SNTS",
    name: featured?.name ?? "SONATEL",
    logoColor: featured?.logoColor ?? "#1F4D3F",
    sector: featured?.sector ?? "Télécoms",
    country: featured?.country ?? "UEMOA",
    score: featured?.score ?? 84,
    recommendation: featured?.recommendation ?? "ACHETER",
  };

  return (
    <PublicLayout>
      <section className="bg-secondary/30 border-b">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">L'agent</div>
          <h1 className="font-display mt-3 max-w-3xl text-4xl font-semibold tracking-tight md:text-5xl">
            Une console conversationnelle au service de vos décisions
          </h1>
          <p className="mt-5 max-w-2xl text-muted-foreground">
            La console agent est l'interface principale de BRVM Insight. Elle met en avant la synthèse texte, le PDF téléchargeable et le partage WhatsApp texte. Les boutons audio et vidéo visibles ici restent des aperçus tant que la génération complète n'est pas livrée.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="grid gap-8 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">3 modes de réponse</div>
            <h2 className="font-display mt-2 text-3xl font-semibold">Adaptez l'agent à votre profil</h2>
            <ul className="mt-6 space-y-4">
              {[
                { title: "Analyste senior", description: "Détaillé, technique, ratios financiers, vocabulaire professionnel." },
                { title: "Vulgarisation", description: "Pédagogique, plus simple à lire, parfait pour débutants." },
                { title: "Décision rapide", description: "Verdict + raisons clés. Pas de bavardage." },
              ].map((mode) => (
                <li key={mode.title} className="rounded-lg border bg-card p-4">
                  <div className="font-display font-semibold">{mode.title}</div>
                  <div className="mt-1 text-sm text-muted-foreground">{mode.description}</div>
                </li>
              ))}
            </ul>

            <div className="mt-8 rounded-lg border bg-card p-5">
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Suggestions de questions</div>
              <div className="mt-3 flex flex-wrap gap-2">
                {[
                  "Faut-il acheter SONATEL maintenant ?",
                  "Compare BOA CI et SGBCI",
                  "Quelles sont les valeurs à dividende sur la BRVM ?",
                  "Quels sont les risques sur Ecobank ?",
                  "Prépare un pack WhatsApp sur NSIA Banque",
                ].map((question) => (
                  <span key={question} className="rounded-full border bg-background px-3 py-1 text-xs text-muted-foreground">
                    {question}
                  </span>
                ))}
              </div>
            </div>

            <div className="mt-8">
              <Button asChild size="lg" variant="heroGradient">
                <Link href="/app">
                  Ouvrir la console <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>

          <div className="lg:col-span-7">
            <div className="rounded-2xl border bg-card shadow-card">
              <div className="flex items-center justify-between border-b px-5 py-3">
                <div className="flex items-center gap-2">
                  <Bot className="h-4 w-4 text-primary" />
                  <span className="font-display text-sm font-semibold">Conversation démo</span>
                </div>
                <div className="flex items-center gap-2">
                  <CompanyAvatar ticker={demo.ticker} color={demo.logoColor} size="sm" />
                  <span className="text-xs text-muted-foreground">{demo.name} · contexte actif</span>
                </div>
              </div>

              {demoNotice ? (
                <div className="border-b border-amber-300 bg-amber-50 px-5 py-3 text-sm text-amber-950">
                  {demoNotice}
                </div>
              ) : null}

              <div className="space-y-4 p-5 text-sm">
                <UserBubble>Salam, parle-moi de SONATEL sur les 10 dernières années. Est-ce un bon achat aujourd'hui ?</UserBubble>
                <AgentBubble>
                  <p className="leading-relaxed">
                    <strong>{demo.name}</strong> reste l'une des valeurs de référence de la BRVM. L'agent s'appuie ici sur le score global, les facteurs positifs, les risques et les documents déjà disponibles dans la plateforme.
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-foreground/85">
                    <li>Lecture des derniers rapports et documents associés</li>
                    <li>Résultat synthétique sous forme de score 0-100</li>
                    <li>Recommandation issue de l'analyse la plus récente</li>
                    <li>Export PDF réel et partage WhatsApp texte selon le plan actif</li>
                  </ul>
                  <div className="mt-4 flex items-center gap-3 rounded-lg border bg-background p-3">
                    <ScoreGauge score={demo.score} size="sm" />
                    <div className="flex-1">
                      <VerdictBadge verdict={demo.recommendation} />
                      <div className="mt-1 text-xs text-muted-foreground">{demo.sector} · {demo.country}</div>
                    </div>
                  </div>
                  <ActionRow />
                </AgentBubble>

                <UserBubble>Quels sont les principaux risques ?</UserBubble>
                <AgentBubble>
                  <p className="leading-relaxed">Trois angles sont systématiquement remontés par la console :</p>
                  <ol className="mt-2 list-decimal space-y-1 pl-5 text-foreground/85">
                    <li><strong>Risques métier</strong> - points de fragilité remontés dans le rapport.</li>
                    <li><strong>Liquidité et marché</strong> - comportement du titre et profondeur disponible.</li>
                    <li><strong>Limites de couverture</strong> - zones où les données restent partielles.</li>
                  </ol>
                  <p className="mt-2 leading-relaxed text-muted-foreground">La fiche entreprise et les citations permettent ensuite de vérifier ces points rapidement.</p>
                </AgentBubble>
              </div>

              <div className="border-t p-4">
                <div className="flex items-center gap-2 rounded-lg border bg-background px-3 py-2">
                  <Sparkles className="h-4 w-4 text-muted-foreground" />
                  <input className="flex-1 bg-transparent text-sm outline-none" placeholder="Posez votre question à l'agent…" disabled />
                  <Button size="sm" className="h-8" disabled>
                    <Send className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}

function UserBubble({ children }: { children: ReactNode }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-3.5 py-2 text-primary-foreground">{children}</div>
    </div>
  );
}

function AgentBubble({ children }: { children: ReactNode }) {
  return (
    <div className="flex">
      <div className="max-w-[92%] rounded-2xl rounded-bl-sm border bg-muted/40 px-4 py-3">{children}</div>
    </div>
  );
}

function ActionRow() {
  return (
    <div className="mt-3 flex flex-wrap gap-2">
      <button className="inline-flex items-center gap-1 rounded-md border bg-background px-2.5 py-1 text-[11px] hover:bg-muted">
        <Volume2 className="h-3 w-3" /> Aperçu audio (démo)
      </button>
      <button className="inline-flex items-center gap-1 rounded-md border bg-background px-2.5 py-1 text-[11px] hover:bg-muted">
        <Video className="h-3 w-3" /> Aperçu vidéo (démo)
      </button>
      <button className="inline-flex items-center gap-1 rounded-md border bg-background px-2.5 py-1 text-[11px] hover:bg-muted">
        <BarChart3 className="h-3 w-3" /> Fiche complète
      </button>
    </div>
  );
}
