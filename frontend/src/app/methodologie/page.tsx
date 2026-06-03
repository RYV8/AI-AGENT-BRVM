import type { Metadata } from "next";
import { CheckCircle2, Shield, TrendingUp } from "lucide-react";

import { PublicLayout } from "@/components/brvm/PublicLayout";

export const metadata: Metadata = {
  title: "Méthodologie - BRVM Insight",
  description:
    "Comment l'agent croise Graham, Buffett et Lynch avec les réalités de la BRVM pour produire un score composite et un verdict.",
};

export default function MethodologiePage() {
  return (
    <PublicLayout>
      <section className="bg-secondary/30 border-b">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Méthodologie</div>
          <h1 className="font-display mt-3 max-w-3xl text-4xl font-semibold tracking-tight md:text-5xl">
            La rigueur des maîtres value, adaptée à la BRVM
          </h1>
          <p className="mt-5 max-w-2xl text-muted-foreground">
            L'agent ne devine pas. Il applique un cadre d'analyse structuré inspiré de Graham, Buffett et Lynch, puis l'ajuste aux contraintes de liquidité, de gouvernance et de couverture documentaire du marché ouest-africain.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="grid gap-8 md:grid-cols-3">
          {[
            {
              icon: Shield,
              title: "Graham - la marge de sécurité",
              points: [
                "Solidité bilancielle et historique de bénéfices",
                "Attention portée à la continuité du dividende",
                "Lecture disciplinée de la valorisation disponible",
                "Poids des zones d'ombre dans la couverture",
                "Prudence si les preuves restent insuffisantes",
              ],
            },
            {
              icon: TrendingUp,
              title: "Buffett - la qualité du moat",
              points: [
                "Positionnement concurrentiel durable",
                "Régularité des facteurs positifs remontés",
                "Qualité perçue des documents et de la gouvernance",
                "Capacité à absorber les risques locaux",
                "Vision de long terme plutôt que réaction de court terme",
              ],
            },
            {
              icon: CheckCircle2,
              title: "Lynch - comprendre la catégorie",
              points: [
                "Lecture du profil d'entreprise avant la formule",
                "Découpage croissance, rendement et qualité",
                "Questions simples pour décider plus vite",
                "Lien entre terrain, documentation et marché",
                "Recherche d'une histoire compréhensible avant l'achat",
              ],
            },
          ].map((block) => (
            <div key={block.title} className="rounded-xl border bg-card p-6 shadow-sm">
              <block.icon className="h-7 w-7 text-primary" />
              <h3 className="font-display mt-4 text-xl font-semibold">{block.title}</h3>
              <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
                {block.points.map((point) => (
                  <li key={point} className="flex gap-2">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-secondary/40 border-t">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="grid gap-10 lg:grid-cols-2 lg:items-center">
            <div>
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Score composite 0-100</div>
              <h2 className="font-display mt-3 text-3xl font-semibold">5 dimensions, une note finale</h2>
              <p className="mt-4 text-muted-foreground">
                Le backend actuel expose déjà un score global, une recommandation, un niveau de confiance et un détail par facteurs. Le frontend importé transforme cela en lecture simple pour l'utilisateur.
              </p>
              <ul className="mt-6 space-y-3 text-sm">
                {[
                  ["Fondamentaux", "Qualité financière, bilan, rentabilité, stabilité"],
                  ["Valorisation", "Décote, rendement, lecture relative du prix"],
                  ["Dividende", "Continuité et attractivité du rendement"],
                  ["Technique", "Régime de marché et dynamique récente du titre"],
                  ["Sentiment", "Facteurs externes, contexte et preuves disponibles"],
                ].map(([title, description]) => (
                  <li key={title} className="rounded-lg border bg-card p-3">
                    <div className="font-semibold">{title}</div>
                    <div className="text-xs text-muted-foreground">{description}</div>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-2xl border bg-card p-8 shadow-card">
              <div className="text-xs uppercase tracking-wider text-muted-foreground">Adaptations BRVM</div>
              <h3 className="font-display mt-2 text-xl font-semibold">Pourquoi nos critères diffèrent</h3>
              <ul className="mt-4 space-y-3 text-sm text-muted-foreground">
                <li>• <strong>Liquidité limitée</strong> - l'interprétation des prix est plus prudente qu'en marchés profonds.</li>
                <li>• <strong>Reporting inégal</strong> - les documents disponibles sont pondérés selon leur fraîcheur et leur nature.</li>
                <li>• <strong>Risque pays</strong> - l'analyse reste contextualisée par la réalité UEMOA.</li>
                <li>• <strong>Devise CFA</strong> - certains groupes gardent une exposition externe importante.</li>
                <li>• <strong>Gouvernance</strong> - l'actionnariat et la transparence pèsent fortement dans le verdict final.</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
