import Link from "next/link";
import type { Metadata } from "next";
import {
  Check,
  MessageCircle,
  Phone,
  QrCode,
  ShieldCheck,
  Volume2,
  Video,
} from "lucide-react";

import { PackHistorySection } from "@/components/brvm/PackHistorySection";
import { PublicLayout } from "@/components/brvm/PublicLayout";
import { Button } from "@/components/ui/button";
import type { PackDelivery } from "@/lib/pack-history";

export const metadata: Metadata = {
  title: "Agent WhatsApp - BRVM Insight",
  description:
    "Recevez vos analyses BRVM directement sur WhatsApp : texte, lien vers la fiche complète et activation sécurisée par OTP.",
};

const DEMO_HISTORY: PackDelivery[] = [
  {
    id: "wa_demo_1",
    ticker: "SNTS",
    companyName: "Sonatel",
    assets: ["text"],
    status: "sent",
    date: "2026-04-24T14:10:00.000Z",
    phone: "+221 ** ** 12",
    trigger: "manual",
  },
  {
    id: "wa_demo_2",
    ticker: "BOAC",
    companyName: "BOA Côte d'Ivoire",
    assets: ["text"],
    status: "queued",
    date: "2026-04-24T17:35:00.000Z",
    phone: "+225 ** ** 12",
    trigger: "auto",
  },
  {
    id: "wa_demo_3",
    ticker: "ETIT",
    companyName: "Ecobank Transnational",
    assets: ["text"],
    status: "error",
    date: "2026-04-23T11:05:00.000Z",
    phone: "+228 ** ** 12",
    trigger: "manual",
  },
];

export default function WhatsAppPage() {
  return (
    <PublicLayout>
      <section className="bg-secondary/30 border-b">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 md:py-16 lg:grid-cols-12 lg:items-center lg:gap-12">
          <div className="lg:col-span-7">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">WhatsApp</div>
            <h1 className="font-display mt-3 text-3xl font-semibold tracking-tight sm:text-4xl md:text-5xl">
              L'agent BRVM, dans la conversation que vous utilisez chaque jour
            </h1>
            <p className="mt-5 max-w-2xl text-muted-foreground">
              L'activation se fait depuis votre espace authentifié: saisie du numéro, OTP envoyé sur WhatsApp, confirmation côté serveur puis envoi du message texte avec lien vers la fiche complète. Les aperçus audio et vidéo restent des démonstrations. Le canal est disponible à partir du plan Investisseur.
            </p>

            <ul className="mt-8 space-y-3 text-sm">
              {[
                "Activation sécurisée par code OTP côté backend",
                "Historique réel des envois texte et statuts du service",
                "Aperçus audio et vidéo en simple démonstration",
                "Lien direct vers la fiche complète du pack généré",
              ].map((benefit) => (
                <li key={benefit} className="flex items-center gap-2">
                  <div className="flex h-5 w-5 items-center justify-center rounded-full bg-[color:var(--bull)]/20 text-[color:var(--bull)]">
                    <Check className="h-3 w-3" />
                  </div>
                  {benefit}
                </li>
              ))}
            </ul>

            <div className="mt-8 rounded-xl border bg-card p-5">
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Activer l'intégration</div>
              <div className="mt-3 grid gap-3 sm:grid-cols-[1fr_auto] sm:items-center">
                <div className="rounded-md border bg-background px-4 py-3">
                  <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
                    <ShieldCheck className="h-4 w-4 text-primary" /> Vérification OTP côté serveur
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Un seul numéro vérifié par compte en V1. Les envois manuels et automatiques utilisent ensuite ce numéro confirmé.
                  </p>
                </div>
                <Button asChild variant="heroGradient" className="w-full sm:w-auto">
                  <Link href="/connexion?next=/app/parametres">Activer WhatsApp</Link>
                </Button>
              </div>
              <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
                <Phone className="h-3.5 w-3.5" /> Inclus sur les plans Investisseur et Pro.
              </div>
            </div>

            <div className="mt-6 rounded-xl border bg-card p-5">
              <div className="flex flex-col items-start justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Alternative</div>
                  <h2 className="font-display mt-2 text-lg font-semibold">Télécharger PDF</h2>
                </div>
                <Button asChild variant="outline" size="sm" className="w-full sm:w-auto">
                  <Link href="/app">Créer un pack web</Link>
                </Button>
              </div>
              <p className="mt-2 text-sm text-muted-foreground">
                Pour les utilisateurs qui ne veulent pas envoyer sur WhatsApp, le pack reste téléchargeable en PDF depuis l'espace web.
              </p>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="mx-auto w-full max-w-sm">
              <div className="rounded-[2.5rem] border-8 border-charcoal/90 bg-charcoal p-2 shadow-2xl">
                <div className="whatsapp-shell rounded-[2rem] p-3 text-slate-900">
                  <div className="overflow-hidden rounded-[1.45rem] border border-[#d7d1c7] bg-[#efeae2] shadow-inner">
                    <div className="-mx-0 -mt-0 flex items-center gap-3 border-b border-[#d8d2c7] bg-[#f7f2ea] px-4 py-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-[#25d366] text-charcoal shadow-sm">
                        <MessageCircle className="h-5 w-5" />
                      </div>
                      <div className="min-w-0 leading-tight">
                        <div className="truncate text-[15px] font-semibold tracking-tight text-slate-900">BRVM Insight</div>
                        <div className="text-[11px] text-slate-500">assistant WhatsApp · lecture mobile</div>
                      </div>
                    </div>
                    <div className="whatsapp-pattern space-y-3 bg-[#efeae2] p-3 text-[13px] leading-snug sm:p-4">
                      <div className="ml-auto max-w-[84%] rounded-[18px] rounded-tr-sm bg-[#d9fdd3] px-3 py-2 text-slate-900 shadow-sm ring-1 ring-[#c3e6bf]">
                        <div className="font-medium">SNTS</div>
                        <div className="mt-0.5 text-right text-[10px] text-slate-500">10:24 ✓✓</div>
                      </div>
                      <div className="max-w-[92%] rounded-[18px] rounded-tl-sm bg-white px-3 py-3 text-slate-800 shadow-sm ring-1 ring-black/5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="whatsapp-badge inline-flex items-center rounded-full bg-[color:var(--bull)]/15 px-2.5 py-1 text-[10px] font-bold uppercase text-[color:var(--bull)]">
                            Acheter
                          </span>
                          <span className="whatsapp-badge inline-flex items-center rounded-full bg-amber-100 px-2.5 py-1 text-[10px] font-semibold uppercase text-amber-800">
                            Score 84/100
                          </span>
                        </div>
                        <div className="mt-2 font-semibold text-slate-950">SONATEL</div>
                        <div className="mt-1 text-slate-700">
                          Synthèse disponible, facteurs positifs, risque principal et lien direct vers la fiche complète.
                        </div>
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          <span className="whatsapp-badge inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-1 text-[10px] font-medium text-slate-700">
                            <Volume2 className="h-3 w-3" /> Aperçu audio 3 min (démo)
                          </span>
                          <span className="whatsapp-badge inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-1 text-[10px] font-medium text-slate-700">
                            <Video className="h-3 w-3" /> Aperçu vidéo 90 s (démo)
                          </span>
                        </div>
                        <div className="mt-3 rounded-xl bg-slate-50 px-3 py-2 text-[11px] leading-relaxed text-slate-600 ring-1 ring-slate-200">
                          Lecture courte adaptée au mobile, avec traçabilité des envois texte et activation OTP.
                        </div>
                        <div className="mt-1.5 text-right text-[10px] text-slate-400">10:24</div>
                      </div>
                      <div className="ml-auto max-w-[84%] rounded-[18px] rounded-tr-sm bg-[#d9fdd3] px-3 py-2 text-slate-900 shadow-sm ring-1 ring-[#c3e6bf]">
                        <div>Compare avec BOAC</div>
                        <div className="mt-0.5 text-right text-[10px] text-slate-500">10:25 ✓✓</div>
                      </div>
                      <div className="max-w-[92%] rounded-[18px] rounded-tl-sm bg-white px-3 py-3 text-slate-800 shadow-sm ring-1 ring-black/5">
                        <div className="font-medium text-slate-900">Comparatif prêt</div>
                        <div className="mt-1 text-slate-700">
                          Le comparatif reprend les mêmes repères que la console web avec un format plus lisible pour WhatsApp mobile.
                        </div>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          <span className="whatsapp-badge inline-flex rounded-full bg-rose-50 px-2 py-1 text-[10px] font-semibold uppercase text-rose-700">
                            Risque modéré
                          </span>
                          <span className="whatsapp-badge inline-flex rounded-full bg-emerald-50 px-2 py-1 text-[10px] font-semibold uppercase text-emerald-700">
                            Cash-flow stable
                          </span>
                        </div>
                        <div className="mt-1.5 text-right text-[10px] text-slate-400">10:25</div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="grid gap-8 md:grid-cols-3">
          {[
            { icon: QrCode, title: "Associez le numéro", description: "Activez WhatsApp depuis votre espace et recevez un OTP sur le numéro choisi." },
            { icon: MessageCircle, title: "Lancez l'analyse", description: "Depuis la console web, générez l'analyse puis envoyez le résumé texte manuellement ou automatiquement." },
            { icon: Volume2, title: "Recevez le pack", description: "Le texte et le lien vers la fiche complète arrivent ensuite dans la conversation validée. Les aperçus audio et vidéo restent indiqués à titre de démonstration." },
          ].map((step, index) => (
            <div key={step.title} className="rounded-xl border bg-card p-6 text-center shadow-sm">
              <div className="mx-auto inline-flex h-10 w-10 items-center justify-center rounded-md bg-primary/10 text-primary">
                <step.icon className="h-5 w-5" />
              </div>
              <div className="mt-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Étape {index + 1}</div>
              <div className="font-display mt-1 text-lg font-semibold">{step.title}</div>
              <div className="mt-1 text-sm text-muted-foreground">{step.description}</div>
            </div>
          ))}
        </div>
        <div className="mt-10 text-center">
          <Button asChild variant="outline" size="lg" className="w-full sm:w-auto">
            <Link href="/app">Tester d'abord dans la console web</Link>
          </Button>
        </div>
      </section>

        <PackHistorySection
        items={DEMO_HISTORY}
        eyebrow="WhatsApp"
        title="Exemples de packs suivis"
        description="Aperçu du type d'historique disponible une fois le numéro vérifié dans l'application. Les packs livrés en V1 sont en texte, avec PDF côté web."
        actionHref="/connexion?next=/app/parametres"
        actionLabel="Configurer mon numéro"
      />
    </PublicLayout>
  );
}
