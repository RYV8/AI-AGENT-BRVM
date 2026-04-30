import Link from "next/link";
import type { Metadata } from "next";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  MessageCircle,
  Mic,
  Sparkles,
  Video,
  Volume2,
} from "lucide-react";

import { CTA } from "@/components/brvm/CTA";
import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { PublicLayout } from "@/components/brvm/PublicLayout";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import { Button } from "@/components/ui/button";
import { getBrvmDataErrorMessage, loadCompanyCards, type CompanyCardView } from "@/lib/brvm-data";
import { formatFCFA } from "@/lib/format";

export const metadata: Metadata = {
  title: "BRVM Insight - Discutez avec l'expert BRVM",
  description:
    "Un agent IA qui analyse 10 ans d'historique de chaque entreprise cotée à la BRVM. Décidez en confiance avec des synthèses texte, un PDF et des aperçus de démonstration.",
};

function signedPercent(value: number | null) {
  if (value === null) return "n/a";
  return `${value >= 0 ? "+" : ""}${new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 2 }).format(value)}%`;
}

const steps = [
  {
    id: "01",
    title: "Choisissez une entreprise",
    description:
      "Sélectionnez une valeur BRVM et l'agent charge immédiatement son historique, son score et son dernier verdict disponible.",
  },
  {
    id: "02",
    title: "Posez votre question",
    description:
      "Demandez une lecture value, un risque majeur, une comparaison sectorielle ou un résumé exécutif en français clair.",
  },
  {
    id: "03",
    title: "Recevez votre synthèse",
    description:
      "Le moteur renvoie une réponse texte, avec aperçus enrichis dans la démo, structurée pour une décision rapide et compréhensible.",
  },
] as const;

const masters = [
  {
    name: "Benjamin Graham",
    role: "Père de l'investissement value",
    quote: "« Le marché à court terme est une machine à voter ; à long terme, une balance. »",
  },
  {
    name: "Warren Buffett",
    role: "Investisseur dans la durée",
    quote:
      "« Mieux vaut une entreprise extraordinaire à un prix correct qu'une entreprise correcte à un prix extraordinaire. »",
  },
  {
    name: "Peter Lynch",
    role: "Génie de la croissance",
    quote:
      "« Investissez dans ce que vous comprenez. La meilleure entreprise est celle que vous voyez tous les jours. »",
  },
] as const;

export default async function HomePage() {
  let topCompanies: CompanyCardView[] = [];
  let companiesError: string | null = null;

  try {
    topCompanies = await loadCompanyCards(4);
  } catch (error) {
    companiesError = getBrvmDataErrorMessage(error, "Les cartes d'entreprises BRVM sont temporairement indisponibles.");
  }

  return (
    <PublicLayout>
      <section className="relative overflow-hidden">
        <div className="gradient-hero absolute inset-0 -z-10" />
        <div
          className="absolute inset-0 -z-10 opacity-15 mix-blend-overlay"
          style={{
            backgroundImage:
              "repeating-linear-gradient(45deg, rgba(255,255,255,0.08) 0 1px, transparent 1px 18px), repeating-linear-gradient(-45deg, rgba(255,255,255,0.08) 0 1px, transparent 1px 18px)",
          }}
        />

        <div className="mx-auto grid max-w-7xl gap-12 px-4 py-20 sm:px-6 md:py-28 lg:grid-cols-12 lg:gap-8">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-cream/25 bg-cream/10 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] ">
              <Sparkles className="h-3 w-3 font-display  font-semibold tracking-tight" /> Bourse · UEMOA · Intelligence
            </div>
            <h1 className="mt-6 font-display text-4xl font-semibold   leading-[1.05] tracking-tight sm:text-5xl md:text-6xl lg:text-[68px]">
              Discutez avec <span className="text-gradient-gold">l'expert BRVM</span> qui connaît 10 ans d'histoire de chaque entreprise.
            </h1>
            <p className="mt-6 max-w-xl text-base font-semibold  md:text-lg">
              BRVM Insight est un agent IA conversationnel entraîné sur la décennie financière des entreprises cotées à la Bourse Régionale. Posez vos questions, recevez des analyses claires, un PDF téléchargeable et des aperçus de démonstration. Décidez en connaissance de cause.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3 text-muted-foreground">
              <CTA to="/app" tone="dark" intent="primary" size="lg">
                Lancer l'agent <ArrowRight className="ml-2 h-4 w-4" />
              </CTA>
              <CTA to="/agent" tone="dark" intent="secondary" size="lg" className="gradient-hero">
                Voir une démo
              </CTA>
            </div>

            <div className="mt-12 grid grid-cols-1 gap-6 border-t border-cream/15 pt-6 sm:grid-cols-3 ">
              <div>
                <div className="font-display tabular text-3xl font-semibold text-gold">10</div>
                <div className="mt-1 text-xs uppercase tracking-wider text-cream/60 text-slate-900">années d'historique</div>
              </div>
              <div>
                <div className="font-display tabular text-3xl font-semibold text-gold">46</div>
                <div className="mt-1 text-xs uppercase tracking-wider text-cream/60 text-slate-900">entreprises BRVM</div>
              </div>
              <div>
                <div className="font-display tabular text-3xl font-semibold text-gold">3</div>
                <div className="mt-1 text-xs uppercase tracking-wider text-cream/60 text-slate-900">formats : texte · PDF · démo</div>
              </div>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="relative rounded-2xl border border-cream/20 bg-charcoal/40 p-1.5 shadow-2xl backdrop-blur">
              <div className="rounded-xl bg-card p-5">
                <div className="flex items-center justify-between border-b pb-3">
                  <div className="flex items-center gap-2">
                    <div className="h-2 w-2 rounded-full bg-bull" />
                    <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                      Agent BRVM · démonstration
                    </span>
                  </div>
                  <span className="text-xs text-muted-foreground">SONATEL</span>
                </div>

                <div className="mt-4 space-y-4 text-sm">
                  <div className="flex justify-end">
                    <div className="max-w-[85%] rounded-lg bg-primary px-3 py-2 text-primary-foreground">
                      Parle-moi de SONATEL sur 10 ans.
                    </div>
                  </div>

                  <div className="rounded-lg border bg-secondary/35 p-4">
                    <p className="leading-relaxed text-foreground/90">
                      SONATEL ressort comme une valeur disciplinée, avec une rentabilité robuste, une distribution suivie et une exécution opérationnelle régulière sur la décennie.
                    </p>

                    <div className="mt-3 flex items-center gap-3 rounded-md border bg-card p-3">
                      <CompanyAvatar ticker="SNTS" color="#1F4D3F" />
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <div className="font-display font-semibold">SONATEL</div>
                          <VerdictBadge verdict="ACHETER" size="sm" />
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">
                          Stalwart · Moat fort · Dividende suivi
                        </div>
                      </div>
                      <ScoreGauge score={84} size="sm" />
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2">
                      <button className="inline-flex items-center gap-1 rounded-md border bg-background px-2 py-1 text-[11px] text-foreground hover:bg-muted">
                        <MessageCircle className="h-3.5 w-3.5" /> Synthèse
                      </button>
                      <button className="inline-flex items-center gap-1 rounded-md border bg-background px-2 py-1 text-[11px] text-foreground hover:bg-muted">
                        <Volume2 className="h-3.5 w-3.5" /> Aperçu audio (démo)
                      </button>
                      <button className="inline-flex items-center gap-1 rounded-md border bg-background px-2 py-1 text-[11px] text-foreground hover:bg-muted">
                        <Video className="h-3.5 w-3.5" /> Aperçu vidéo (démo)
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Comment ça marche</div>
          <h2 className="font-display mt-3 text-3xl font-semibold tracking-tight md:text-4xl">
            Une conversation guidée, pas un tableau de bord illisible
          </h2>
          <p className="mt-4 text-muted-foreground">
            L'interface a été pensée pour la décision: peu de friction, des réponses nettes, et des sorties prêtes à lire ou à partager.
          </p>
        </div>

        <div className="mt-12 grid gap-6 md:grid-cols-3">
          {steps.map((step) => (
            <div key={step.id} className="relative rounded-xl border bg-card p-6 shadow-sm">
              <div className="absolute -top-3 left-6 rounded-full border bg-background px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                Étape {step.id}
              </div>
              <div className="font-display text-xl font-semibold">{step.title}</div>
              <p className="mt-2 text-sm text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-y bg-secondary/30">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
          <div className="flex flex-col gap-5 md:flex-row md:items-end md:justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Entreprises suivies</div>
              <h2 className="font-display mt-3 text-3xl font-semibold tracking-tight md:text-4xl">
                Décennie disséquée pour vous
              </h2>
              <p className="mt-3 max-w-2xl text-muted-foreground">
                Chaque entreprise est reliée au backend d'analyse actuel : prix, synthèse, verdict et score sont tirés des endpoints FastAPI déjà en place.
              </p>
            </div>
            <Button asChild variant="outline">
              <Link href="/app/entreprises">
                Voir les entreprises <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
          </div>

          <div className="mt-10 grid gap-5 md:grid-cols-2 lg:grid-cols-4">
            {topCompanies.length === 0 ? (
              <div className="col-span-full rounded-xl border border-dashed bg-card p-8 text-center text-sm text-muted-foreground">
                {companiesError ?? "Les cartes d'entreprises s'afficheront ici dès que l'API BRVM sera joignable."}
              </div>
            ) : (
              topCompanies.map((company) => (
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
                        <div className="text-xs text-muted-foreground">
                          {company.sector} · {company.country}
                        </div>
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
                      <div className={`text-xs tabular ${company.priceChange !== null && company.priceChange >= 0 ? "text-bull" : "text-bear"}`}>
                        {signedPercent(company.priceChange)}
                      </div>
                    </div>
                  </div>
                </Link>
              ))
            )}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
        <div className="grid gap-12 lg:grid-cols-2 lg:items-center">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
              Texte · PDF · Démonstration
            </div>
            <h2 className="font-display mt-3 text-3xl font-semibold tracking-tight md:text-4xl">
              L'analyse, dans le format qui vous parle
            </h2>
            <p className="mt-4 text-muted-foreground">
              Lecture en transport, PDF partageable et aperçus audio/vidéo de démonstration. L'agent s'adapte à votre rythme.
            </p>
            <ul className="mt-6 space-y-4 text-sm">
              <li className="flex gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-primary/10 text-primary">
                  <BarChart3 className="h-4 w-4" />
                </div>
                <div>
                  <div className="font-semibold">Synthèse texte enrichie</div>
                  <div className="text-muted-foreground">Tableaux, graphiques, facteurs et citations.</div>
                </div>
              </li>
              <li className="flex gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-(--gold)/2 text-gold-in">
                  <Volume2 className="h-4 w-4" />
                </div>
                <div>
                  <div className="font-semibold">Résumé audio FR (démo)</div>
                  <div className="text-muted-foreground">Format mobile présenté à titre d'aperçu.</div>
                </div>
              </li>
              <li className="flex gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-(--terracotta)/15 text-terracotta">
                  <Video className="h-4 w-4" />
                </div>
                <div>
                  <div className="font-semibold">Vidéo récap 90 secondes (démo)</div>
                  <div className="text-muted-foreground">Slides animées montrées dans l'interface de démonstration.</div>
                </div>
              </li>
              <li className="flex gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-primary/10 text-primary">
                  <Mic className="h-4 w-4" />
                </div>
                <div>
                  <div className="font-semibold">Dictée vocale française (aperçu)</div>
                  <div className="text-muted-foreground">Interface montrée en attendant la mise en service complète.</div>
                </div>
              </li>
            </ul>
          </div>

          <div className="rounded-2xl border bg-card p-8 shadow-card">
            <div className="flex items-center justify-between border-b pb-4">
              <div>
                <div className="text-xs uppercase tracking-wider text-muted-foreground">Démo · Aperçu vidéo</div>
                <div className="font-display mt-1 text-lg font-semibold">SONATEL - 2015 → 2024</div>
              </div>
              <VerdictBadge verdict="ACHETER" />
            </div>
            <div className="gradient-hero relative mt-6 flex aspect-video items-center justify-center overflow-hidden rounded-lg">
              <div
                className="absolute inset-0 opacity-20"
                style={{
                  backgroundImage:
                    "repeating-linear-gradient(45deg, rgba(255,255,255,0.1) 0 1px, transparent 1px 12px)",
                }}
              />
                <div className="relative text-center text-cream">
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-cream/15 backdrop-blur">
                    <Video className="h-7 w-7" />
                  </div>
                <div className="mt-3 text-sm">Lecteur vidéo présenté à titre de démo dans la console</div>
                </div>
              </div>
            <div className="mt-4 grid grid-cols-1 gap-2 text-center text-xs text-muted-foreground sm:grid-cols-3">
              <div className="rounded-md border bg-background p-2"><div className="font-display tabular text-base text-foreground">+102%</div>CA 10 ans</div>
              <div className="rounded-md border bg-background p-2"><div className="font-display tabular text-base text-foreground">21%</div>Marge nette</div>
              <div className="rounded-md border bg-background p-2"><div className="font-display tabular text-base text-foreground">7,4%</div>Yield</div>
            </div>
          </div>
        </div>
      </section>

      <section className="bg-secondary/40 border-t">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
          <div className="mx-auto max-w-2xl text-center">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Méthodologie</div>
            <h2 className="font-display mt-3 text-3xl font-semibold tracking-tight md:text-4xl">
              Trois maîtres. Une réalité africaine.
            </h2>
          </div>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {masters.map((master) => (
              <figure key={master.name} className="rounded-xl border bg-card p-6 shadow-sm">
                <div className="text-xs font-semibold uppercase tracking-wider text-gold-in">
                  {master.role}
                </div>
                <div className="font-display mt-2 text-xl font-semibold">{master.name}</div>
                <blockquote className="font-display mt-4 border-l-2 border-gold-ink pl-4 italic leading-relaxed text-foreground/85">
                  {master.quote}
                </blockquote>
              </figure>
            ))}
          </div>
          <div className="mt-10 flex justify-center">
            <Button asChild variant="outline">
              <Link href="/methodologie">
                Découvrir la méthodologie complète <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
          </div>
        </div>
      </section>

      <section className="relative overflow-hidden">
        <div className="gradient-hero absolute inset-0 -z-10" />
        <div className="mx-auto max-w-4xl px-4 py-20 text-center sm:px-6">
          <h2 className="font-display text-3xl font-semibold tracking-tight  md:text-5xl">
            Prêt à parler à votre <span className="text-gradient-gold">analyste IA</span> ?
          </h2>
          <p className="mx-auto mt-5 max-w-xl">
            Lancez la console agent, choisissez une entreprise, posez votre première question. La base frontend est déjà connectée au backend FastAPI existant.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <CTA to="/app" tone="dark" intent="primary" size="lg">
              Lancer l'agent <ArrowRight className="ml-2 h-4 w-4" />
            </CTA>
            <CTA to="/academie" tone="dark" intent="secondary" size="lg" className="gradient-hero">
              <BookOpen className="mr-2 h-4 w-4" /> Suivre une formation
            </CTA>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
