"use client";

import { useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Loader2, RotateCcw, ShieldCheck, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  submitAcademyInvestorProfileAssessment,
  type AcademyInvestorProfileAnswers,
  type AcademyInvestorProfileAssessmentResponse,
} from "@/lib/api";
import { getApiErrorMessage } from "@/lib/http";
import { cn } from "@/lib/utils";

type QuestionKey = keyof AcademyInvestorProfileAnswers;

type DraftAnswers = {
  [K in QuestionKey]: AcademyInvestorProfileAnswers[K] | "";
};

type QuestionOption = {
  value: string;
  label: string;
  hint: string;
};

type QuestionConfig = {
  key: QuestionKey;
  title: string;
  helper: string;
  options: readonly QuestionOption[];
};

const QUESTIONS: readonly QuestionConfig[] = [
  {
    key: "horizon",
    title: "Combien de temps voulez-vous garder vos positions ?",
    helper: "Le temps que vous acceptez avant de juger un investissement.",
    options: [
      { value: "moins_2", label: "Moins de 2 ans", hint: "Je veux aller vite et je n'aime pas attendre." },
      { value: "de_2_a_5", label: "2 à 5 ans", hint: "Je peux laisser le temps au dossier de se construire." },
      { value: "de_5_a_8", label: "5 à 8 ans", hint: "Je vise un cycle plus large et plus calme." },
      { value: "plus_8", label: "Plus de 8 ans", hint: "Je pense long terme et je peux patienter." },
    ],
  },
  {
    key: "reaction",
    title: "Que faites-vous si un titre baisse juste après l'achat ?",
    helper: "Cette réponse montre votre réflexe naturel face à la pression.",
    options: [
      { value: "vendre", label: "Je vends vite", hint: "Je coupe l'idée si le marché tourne mal." },
      { value: "attendre", label: "J'attends de voir", hint: "Je laisse passer le bruit avant d'agir." },
      { value: "renforcer", label: "Je renforce un peu", hint: "Je garde confiance si la thèse tient encore." },
      { value: "acheter_plus", label: "J'achète plus", hint: "Je profite de la baisse si je crois au dossier." },
    ],
  },
  {
    key: "objective",
    title: "Votre objectif principal ?",
    helper: "Ce que vous cherchez en premier quand vous investissez.",
    options: [
      { value: "dividendes", label: "Des dividendes", hint: "Je veux surtout des revenus réguliers." },
      { value: "equilibre", label: "Un bon équilibre", hint: "Je cherche un compromis simple et solide." },
      { value: "croissance", label: "La croissance", hint: "Je veux voir la société grandir dans le temps." },
      { value: "opportunites", label: "Des opportunités", hint: "Je cherche les écarts de prix intéressants." },
    ],
  },
  {
    key: "budget_share",
    title: "Quelle part de votre argent voulez-vous mettre à la BRVM ?",
    helper: "Le poids que la BRVM peut prendre dans votre patrimoine.",
    options: [
      { value: "moins_10", label: "Moins de 10%", hint: "Je préfère rester très prudent." },
      { value: "de_10_a_20", label: "10% à 20%", hint: "Je veux rester présent sans me surexposer." },
      { value: "de_20_a_35", label: "20% à 35%", hint: "Je peux donner une place sérieuse à la BRVM." },
      { value: "plus_35", label: "Plus de 35%", hint: "La BRVM prend une grande place dans ma stratégie." },
    ],
  },
  {
    key: "liquidity",
    title: "Les titres peu échangés vous mettent comment à l'aise ?",
    helper: "La liquidité compte beaucoup à la BRVM.",
    options: [
      { value: "evite", label: "Je les évite", hint: "Je veux pouvoir entrer et sortir facilement." },
      { value: "petite_ligne", label: "Seulement en petite ligne", hint: "Je limite la taille quand le marché est étroit." },
      { value: "attends", label: "J'attends le bon moment", hint: "Je prends le temps d'entrer au bon prix." },
      { value: "pas_bloquant", label: "Ce n'est pas bloquant", hint: "Je regarde surtout l'idée et la valorisation." },
    ],
  },
  {
    key: "style",
    title: "Quand vous regardez une action, vous êtes plutôt...",
    helper: "Ce style ajuste la recommandation de cours, pas le score.",
    options: [
      { value: "revenu_regulier", label: "Revenu régulier", hint: "Je cherche d'abord le flux et la constance." },
      { value: "bonne_affaire", label: "Bonne affaire", hint: "J'aime acheter quand le prix paraît trop bas." },
      { value: "croissance", label: "Croissance", hint: "Je vise les sociétés qui montent en puissance." },
      { value: "occasion_tactique", label: "Occasion tactique", hint: "J'aime les fenêtres d'entrée bien choisies." },
    ],
  },
] as const;

const PROFILE_GUIDE = [
  {
    key: "prudent",
    badge: "bg-[color:var(--bull)]/15 text-[color:var(--bull)]",
    title: "Prudent",
    description: "Vous cherchez la stabilité, des repères simples et peu de surprise.",
  },
  {
    key: "equilibre",
    badge: "bg-[color:var(--gold)]/20 text-[color:var(--gold-ink)]",
    title: "Équilibré",
    description: "Vous acceptez un peu de variation pour viser un meilleur compromis.",
  },
  {
    key: "dynamique",
    badge: "bg-[color:var(--terracotta)]/15 text-[color:var(--terracotta)]",
    title: "Dynamique",
    description: "Vous tolérez plus de mouvement pour aller chercher davantage de potentiel.",
  },
] as const;

function createEmptyDraft(): DraftAnswers {
  return {
    horizon: "",
    reaction: "",
    objective: "",
    budget_share: "",
    liquidity: "",
    style: "",
  };
}

function buildDraftFromAssessment(assessment: AcademyInvestorProfileAssessmentResponse | null | undefined): DraftAnswers {
  if (!assessment) {
    return createEmptyDraft();
  }
  return { ...assessment.answers };
}

function isCompleteDraft(value: DraftAnswers): value is AcademyInvestorProfileAnswers {
  return QUESTIONS.every((question) => value[question.key] !== "");
}

function formatCompletedAt(value: string): string {
  try {
    return new Intl.DateTimeFormat("fr-FR", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(value));
  } catch {
    return value;
  }
}

export function InvestorProfileAssessmentTool({
  initialAssessment,
  loggedIn,
}: {
  initialAssessment: AcademyInvestorProfileAssessmentResponse | null;
  loggedIn: boolean;
}) {
  const [answers, setAnswers] = useState<DraftAnswers>(() => buildDraftFromAssessment(initialAssessment));
  const [result, setResult] = useState<AcademyInvestorProfileAssessmentResponse | null>(initialAssessment);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(initialAssessment?.saved ? "Votre dernier résultat est déjà enregistré." : null);

  const completedCount = useMemo(
    () => QUESTIONS.reduce((count, question) => count + (answers[question.key] !== "" ? 1 : 0), 0),
    [answers],
  );
  const isComplete = completedCount === QUESTIONS.length;
  const remaining = QUESTIONS.length - completedCount;

  function setAnswer<K extends QuestionKey>(key: K, value: AcademyInvestorProfileAnswers[K]) {
    setAnswers((current) => ({ ...current, [key]: value }));
    setResult(null);
    setError(null);
    setNotice(null);
  }

  function resetForm() {
    const draft = buildDraftFromAssessment(initialAssessment);
    setAnswers(draft);
    setResult(initialAssessment);
    setError(null);
    setNotice(initialAssessment?.saved ? "Votre dernier résultat est déjà enregistré." : null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isCompleteDraft(answers)) {
      setError(`Répondez aux ${remaining} questions restantes.`);
      return;
    }

    setBusy(true);
    setError(null);
    setNotice(null);

    try {
      const response = await submitAcademyInvestorProfileAssessment(answers);
      setResult(response);
      setNotice(response.saved ? "Résultat enregistré dans votre profil." : "Résultat calculé. Connectez-vous pour le sauvegarder.");
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "L'envoi du test est impossible."));
    } finally {
      setBusy(false);
    }
  }

  const actionHref = loggedIn ? "/app/academie" : "/connexion?next=/academie/profil";

  return (
    <section className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      {error ? <div className="mb-4 rounded-2xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</div> : null}
      {notice ? <div className="mb-4 rounded-2xl border border-primary/20 bg-primary/5 px-4 py-3 text-sm text-foreground/85">{notice}</div> : null}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.55fr)_minmax(320px,0.95fr)]">
        <form onSubmit={handleSubmit} className="overflow-hidden rounded-3xl border bg-card shadow-card">
          <div className="flex flex-col gap-4 border-b px-5 py-5 sm:flex-row sm:items-start sm:justify-between">
            <div className="max-w-3xl">
              <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                <Sparkles className="h-3.5 w-3.5" /> Test de profil
              </div>
              <h2 className="font-display mt-3 text-2xl font-semibold">6 questions pour situer votre manière d'investir</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                Le test peut être fait sans compte. Si vous êtes connecté, le résultat est enregistré et votre profil de risque est mis à jour.
              </p>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              <Button type="button" variant="ghost" size="sm" onClick={resetForm}>
                <RotateCcw className="h-4 w-4" /> Réinitialiser
              </Button>
            </div>
          </div>

          <div className="divide-y">
            {QUESTIONS.map((question, questionIndex) => {
              const selected = answers[question.key];
              return (
                <div key={question.key} className="px-5 py-5">
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    <div className="min-w-0">
                      <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                        {question.key === "style" ? "Préférence" : `Question ${questionIndex + 1}`}
                      </div>
                      <h3 className="font-display mt-2 text-lg font-semibold leading-tight">{question.title}</h3>
                      <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{question.helper}</p>
                    </div>
                    <div className="rounded-full border bg-secondary/35 px-3 py-1 text-xs text-muted-foreground">
                      {selected ? "Choix fait" : "A choisir"}
                    </div>
                  </div>

                  <div className="mt-4 grid gap-2 md:grid-cols-2 xl:grid-cols-4">
                    {question.options.map((option) => {
                      const active = selected === option.value;
                      return (
                        <button
                          key={option.value}
                          type="button"
                          aria-pressed={active}
                          onClick={() => setAnswer(question.key, option.value as AcademyInvestorProfileAnswers[typeof question.key])}
                          className={cn(
                            "flex min-h-20 items-start gap-3 rounded-lg border px-3 py-3 text-left transition-colors",
                            active ? "border-primary bg-primary/5" : "bg-background hover:bg-muted/60",
                          )}
                        >
                          <span
                            className={cn(
                              "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border text-[10px]",
                              active ? "border-primary bg-primary text-primary-foreground" : "border-muted-foreground/30 bg-background text-transparent",
                            )}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" />
                          </span>
                          <span className="min-w-0">
                            <span className="block text-sm font-medium leading-snug text-foreground">{option.label}</span>
                            <span className="mt-1 block text-xs leading-relaxed text-muted-foreground">{option.hint}</span>
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>

          <div className="flex flex-col gap-3 border-t px-5 py-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="text-sm text-muted-foreground">
              {isComplete ? (
                <span className="inline-flex items-center gap-2 text-foreground">
                  <ShieldCheck className="h-4 w-4 text-primary" /> Test prêt à être envoyé.
                </span>
              ) : (
                <span>{remaining} question{remaining > 1 ? "s" : ""} restante{remaining > 1 ? "s" : ""}.</span>
              )}
            </div>

            <Button type="submit" disabled={busy || !isComplete}>
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />} Voir mon profil
            </Button>
          </div>
        </form>

        <aside className="space-y-6">
          <div className="rounded-3xl border bg-card p-5 shadow-card">
            {result ? (
              <>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Résultat</div>
                    <h3 className="font-display mt-2 text-2xl font-semibold">{result.risk_profile_label}</h3>
                  </div>
                  <div className="rounded-2xl border bg-secondary/35 px-4 py-3 text-right">
                    <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Score</div>
                    <div className="font-display mt-1 text-3xl font-semibold text-foreground">
                      {result.score}
                      <span className="text-base text-muted-foreground">/{result.max_score}</span>
                    </div>
                  </div>
                </div>

                <div className="mt-4 rounded-2xl border bg-secondary/30 p-4 text-sm leading-6 text-foreground/90">{result.style_hint}</div>

                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  <div className="rounded-2xl border bg-background p-4">
                    <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Style</div>
                    <div className="mt-2 font-medium text-foreground">{result.investment_style_label}</div>
                  </div>
                  <div className="rounded-2xl border bg-background p-4">
                    <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Sauvegarde</div>
                    <div className="mt-2 font-medium text-foreground">{result.saved ? "Enregistré" : "Calculé seulement"}</div>
                  </div>
                </div>

                <div className="mt-4 text-xs text-muted-foreground">Terminé le {formatCompletedAt(result.completed_at)}</div>

                <div className="mt-5 space-y-3">
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Cours conseillés</div>
                  {result.recommendations.map((recommendation) => {
                    const href = loggedIn ? `/app/academie/${recommendation.slug}` : `/connexion?next=/app/academie/${recommendation.slug}`;
                    return (
                      <div key={recommendation.slug} className="rounded-2xl border bg-background p-4">
                        <div className="font-medium text-foreground">{recommendation.title}</div>
                        <div className="mt-1 text-sm leading-relaxed text-muted-foreground">{recommendation.reason}</div>
                        <div className="mt-3">
                          <Button asChild size="sm" variant="outline">
                            <Link href={href}>Ouvrir le cours</Link>
                          </Button>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="mt-5 flex flex-wrap gap-3">
                  <Button asChild>
                    <Link href={actionHref}>{loggedIn ? "Aller à l'académie" : "Se connecter"}</Link>
                  </Button>
                  {!loggedIn ? (
                    <Button asChild variant="outline">
                      <Link href="/academie">Retour à l'académie publique</Link>
                    </Button>
                  ) : null}
                </div>
              </>
            ) : (
              <>
                <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                  <ShieldCheck className="h-3.5 w-3.5" /> Lecture simple
                </div>
                <h3 className="font-display mt-4 text-xl font-semibold">Aucun résultat pour le moment</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                  Répondez aux questions puis validez pour obtenir un profil lisible et des cours conseillés.
                </p>
                <div className="mt-4 rounded-2xl border bg-secondary/30 p-4 text-sm text-muted-foreground">
                  Le score classe surtout votre niveau de prudence. Le style affine seulement les recommandations de cours.
                </div>
                <div className="mt-5 flex flex-wrap gap-3">
                  <Button asChild variant="outline">
                    <Link href={actionHref}>{loggedIn ? "Voir l'académie" : "Se connecter"}</Link>
                  </Button>
                </div>
              </>
            )}
          </div>

          <div className="rounded-3xl border bg-card p-5 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Profils expliqués</div>
            <div className="mt-4 space-y-3">
              {PROFILE_GUIDE.map((profile) => (
                <div key={profile.key} className="rounded-2xl border bg-background p-4">
                  <div className={cn("inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em]", profile.badge)}>{profile.title}</div>
                  <div className="mt-2 text-sm leading-relaxed text-muted-foreground">{profile.description}</div>
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </section>
  );
}
