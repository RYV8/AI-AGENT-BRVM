import Link from "next/link";
import type { Metadata } from "next";
import { ArrowLeft, ShieldCheck, Sparkles } from "lucide-react";

import { InvestorProfileAssessmentTool } from "@/components/brvm/InvestorProfileAssessmentTool";
import { PublicLayout } from "@/components/brvm/PublicLayout";
import { getAcademyInvestorProfileAssessment } from "@/lib/api";
import { getCurrentServerSession, getServerCookieHeader } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Test de profil investisseur - Académie BRVM",
  description:
    "Test simple pour identifier votre profil investisseur BRVM et recevoir des cours conseillés selon votre manière de penser.",
};

export default async function AcademyProfilePage() {
  const session = await getCurrentServerSession();
  const assessment = await getAcademyInvestorProfileAssessment({ cookieHeader: getServerCookieHeader() });

  return (
    <PublicLayout>
      <section className="border-b bg-secondary/20">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
          <Link href="/academie" className="inline-flex items-center gap-2 text-sm text-primary hover:underline">
            <ArrowLeft className="h-4 w-4" /> Retour à l'académie
          </Link>

          <div className="mt-5 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                <Sparkles className="h-3.5 w-3.5" /> Test de profil investisseur
              </div>
              <h1 className="font-display mt-3 text-4xl font-semibold tracking-tight md:text-5xl">
                Trouver votre profil avant de choisir vos cours
              </h1>
              <p className="mt-4 max-w-3xl text-sm leading-relaxed text-muted-foreground md:text-base">
                Répondez à 6 questions simples. Le test reste ouvert à tous. Si vous êtes connecté, le résultat est enregistré et votre profil de risque est mis à jour.
              </p>
            </div>

            <div className="rounded-2xl border bg-card px-4 py-3 text-sm text-muted-foreground shadow-card">
              <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Compte</div>
              <div className="mt-2 font-medium text-foreground">{session.authenticated ? "Connecté" : "Visiteur"}</div>
              <div className="mt-1">Le test reste accessible sans inscription.</div>
            </div>
          </div>
        </div>
      </section>

      <InvestorProfileAssessmentTool initialAssessment={assessment.latest_assessment} loggedIn={session.authenticated} />

      <section className="border-t bg-secondary/20">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
          <div className="flex flex-col gap-3 rounded-2xl border bg-card px-5 py-5 shadow-card md:flex-row md:items-center md:justify-between">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                <ShieldCheck className="h-3.5 w-3.5" /> Utilité du test
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Le résultat ne sert pas à vous enfermer dans une case. Il sert à vous orienter vers les bons cours et le bon niveau d'approche.
              </p>
            </div>
            <Link href="/academie" className="text-sm font-medium text-primary hover:underline">
              Revenir au catalogue de l'académie
            </Link>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
