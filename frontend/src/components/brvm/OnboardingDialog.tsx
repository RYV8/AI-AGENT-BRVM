"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";

import { ArrowRight, MessageCircle, Sparkles, Volume2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import {
  hasSeenOnboarding,
  markOnboardingSeen,
  ONBOARDING_OPEN_EVENT,
} from "@/lib/onboarding";

const APP_STEPS = [
  {
    icon: Sparkles,
    title: "Choisissez une entreprise",
    description:
      "Sélectionnez une valeur BRVM dans la liste. En un clic, l'agent charge le profil, le score, le verdict et le contexte de marché.",
    badge: "Étape 1 / 3",
    helper: "Cliquez sur une entreprise dans la colonne de gauche.",
  },
  {
    icon: MessageCircle,
    title: "Lancez votre analyse",
    description:
      "Tapez votre question ou utilisez une suggestion prête à l'emploi. Exemple : « Faut-il acheter SONATEL ? » ou « Quels sont les risques principaux ? ».",
    badge: "Étape 2 / 3",
    helper: "Commencez par une question simple pour obtenir une première lecture.",
  },
  {
    icon: Volume2,
    title: "Récupérez votre pack",
    description:
      "Une fois la réponse affichée, ouvrez le pack contenu pour télécharger le PDF ou consulter les aperçus texte, audio et vidéo présentés dans l'interface.",
    badge: "Étape 3 / 3",
    helper: "Le bouton de pack apparaît directement dans la réponse de l'agent.",
  },
] as const;

const PUBLIC_STEPS = [
  {
    icon: Sparkles,
    title: "Découvrez BRVM Insight",
    description:
      "Depuis l'accueil, vous pouvez comprendre la proposition de valeur: un expert BRVM conversationnel, orienté lecture rapide et décision claire.",
    badge: "Étape 1 / 3",
    helper: "Parcourez la page d'accueil pour voir les formats disponibles et les exemples d'usage.",
  },
  {
    icon: ArrowRight,
    title: "Ouvrez la console agent",
    description:
      "Le bouton « Lancer l'agent » vous amène vers la console d'analyse, là où commencent les vraies interactions avec les entreprises BRVM.",
    badge: "Étape 2 / 3",
    helper: "Cliquez sur « Lancer l'agent » dans le header ou dans le hero pour accéder à l'app.",
  },
  {
    icon: MessageCircle,
    title: "Posez votre première question",
    description:
      "Une fois dans la console, choisissez une entreprise puis demandez une synthèse, un risque, un comparatif ou un avis argumenté.",
    badge: "Étape 3 / 3",
    helper: "Exemple simple : « Faut-il acheter SONATEL ? » ou « Quels sont les risques principaux ? ».",
  },
] as const;

export function OnboardingDialog() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);
  const isAppRoute = pathname === "/app" || pathname.startsWith("/app/");
  const isAcademyRoute = pathname.startsWith("/app/academie");
  const canAutoOpen = pathname === "/" || (isAppRoute && !isAcademyRoute);
  const steps = isAppRoute ? APP_STEPS : PUBLIC_STEPS;

  useEffect(() => {
    if (canAutoOpen && !hasSeenOnboarding()) {
      setStep(0);
      setOpen(true);
    }
  }, [canAutoOpen]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    function handleOpenOnboarding() {
      setStep(0);
      setOpen(true);
    }

    window.addEventListener(ONBOARDING_OPEN_EVENT, handleOpenOnboarding);
    return () => window.removeEventListener(ONBOARDING_OPEN_EVENT, handleOpenOnboarding);
  }, []);

  function finish() {
    markOnboardingSeen();
    setOpen(false);
    setStep(0);
  }

  const current = steps[step];
  const Icon = current.icon;
  const isLast = step === steps.length - 1;

  return (
    <Dialog open={open} onOpenChange={(nextOpen) => (nextOpen ? setOpen(true) : finish())}>
      <DialogContent className="max-w-md overflow-hidden p-0">
        <div className="gradient-hero p-6 text-cream">
          <div className="inline-flex items-center gap-2 rounded-full border border-cream/25 bg-cream/10 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.18em]">
            {current.badge}
          </div>

          <div className="mt-4 flex h-12 w-12 items-center justify-center rounded-xl bg-cream/15 backdrop-blur">
            <Icon className="h-6 w-6 text-gold" />
          </div>

          <div className="mt-4 text-[11px] font-semibold uppercase tracking-[0.18em] text-cream/70">
            Démarrage guidé en 3 clics
          </div>
          <h2 className="font-display mt-4 text-xl font-semibold leading-tight">{current.title}</h2>
          <p className="mt-2 text-sm leading-relaxed text-cream/85">{current.description}</p>

          <div className="mt-4 rounded-xl border border-cream/15 bg-cream/10 p-3 text-xs leading-relaxed text-cream/85">
            <div className="font-semibold text-cream">À faire maintenant</div>
            <div className="mt-1">{current.helper}</div>
          </div>
        </div>

        <div className="flex items-center justify-between gap-4 border-t bg-card px-6 py-4">
          <div>
            <div className="flex items-center gap-1.5">
              {steps.map((_, index) => (
                <span
                  key={index}
                  className={`h-1.5 rounded-full transition-all ${index === step ? "w-6 bg-primary" : "w-1.5 bg-muted-foreground/30"}`}
                />
              ))}
            </div>
            <div className="mt-2 text-[11px] text-muted-foreground">
              Parcours simple : choisir, demander, partager.
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={finish}>
              Passer
            </Button>
            <Button size="sm" onClick={() => (isLast ? finish() : setStep((currentStep) => currentStep + 1))}>
              {isLast ? "Commencer" : "Suivant"}
              <ArrowRight className="ml-1 h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
