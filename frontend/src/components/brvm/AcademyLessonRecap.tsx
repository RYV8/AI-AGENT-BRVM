const RECAP_BY_LEVEL = {
  debutant: {
    retain:
      "Regardez toujours le prix, la liquidite, l'horizon et le contexte avant de decider.",
    avoid:
      "N'agissez pas si vous ne pouvez pas expliquer l'achat ou la vente en une phrase claire.",
    decide:
      "Le debutant decide avec une regle simple: comprendre, verifier, dimensionner, puis agir sans se precipiter.",
  },
  intermediaire: {
    retain:
      "Reliez les comptes, la gouvernance, la valorisation et le secteur avant de donner un avis.",
    avoid:
      "N'entrez pas si le bilan, le cash-flow ou la gouvernance contredisent le cas d'investissement.",
    decide:
      "L'investisseur intermediaire tranche en comparant le dossier au secteur, au prix paye et a la qualite des flux.",
  },
  expert: {
    retain:
      "Testez la these avec des scenarios, la sensibilite, la liquidite et la discipline de sortie.",
    avoid:
      "N'insistez pas si une simple variation d'hypothese casse la valeur ou rend la sortie difficile.",
    decide:
      "L'expert decide apres avoir verifie la marge de securite, la robustesse du portefeuille et la regle d'invalidation.",
  },
} as const;

type AcademyLessonRecapProps = {
  levelSlug: keyof typeof RECAP_BY_LEVEL;
  lessonTitle: string;
  lessonSummary: string;
};

export function AcademyLessonRecap({ levelSlug, lessonTitle, lessonSummary }: AcademyLessonRecapProps) {
  const copy = RECAP_BY_LEVEL[levelSlug] ?? RECAP_BY_LEVEL.debutant;

  return (
    <section aria-labelledby="lesson-recap" className="space-y-4">
      <div>
        <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Synthese pedagogique</div>
        <h2 id="lesson-recap" className="font-display mt-2 text-2xl font-semibold">
          {lessonTitle}
        </h2>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted-foreground">
          {lessonSummary} Cette synthese fixe les reflexes a garder avant de passer a la suite.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <div className="rounded-2xl border bg-card p-5">
          <div className="text-xs font-semibold uppercase tracking-wider text-primary">Ce qu'il faut retenir</div>
          <p className="mt-3 text-sm leading-6 text-foreground/90">{copy.retain}</p>
        </div>

        <div className="rounded-2xl border bg-card p-5">
          <div className="text-xs font-semibold uppercase tracking-wider text-primary">Quand ne pas agir</div>
          <p className="mt-3 text-sm leading-6 text-foreground/90">{copy.avoid}</p>
        </div>

        <div className="rounded-2xl border bg-card p-5">
          <div className="text-xs font-semibold uppercase tracking-wider text-primary">Comment l'investisseur decide</div>
          <p className="mt-3 text-sm leading-6 text-foreground/90">{copy.decide}</p>
        </div>
      </div>
    </section>
  );
}

