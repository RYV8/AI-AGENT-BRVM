"use client";

import { useState, useTransition } from "react";

import { buildDefaultAnalysisPayload, runAnalysis, type AnalysisDetail } from "@/lib/api";

const STEPS = ["Chargement des donnees", "Construction evidence pack", "Generation du rapport", "Validation des citations"];

export function AnalysisRunner({ defaultTicker = "SNTS" }: { defaultTicker?: string }) {
  const [ticker, setTicker] = useState(defaultTicker.toUpperCase());
  const [mode, setMode] = useState<"analysis_standard" | "analysis_premium">("analysis_standard");
  const [secondOpinion, setSecondOpinion] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const [result, setResult] = useState<AnalysisDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const activeStep = STEPS[Math.min(stepIndex, STEPS.length - 1)];

  async function onRun() {
    setResult(null);
    setError(null);
    setStepIndex(0);

    const timer = window.setInterval(() => {
      setStepIndex((prev) => (prev + 1 < STEPS.length ? prev + 1 : prev));
    }, 800);

    const payload = buildDefaultAnalysisPayload(ticker);
    payload.mode = mode;
    payload.second_opinion = secondOpinion;

    startTransition(() => {
      runAnalysis(payload)
        .then((data) => {
          setResult(data);
          setStepIndex(STEPS.length - 1);
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : "Echec de l'analyse");
        })
        .finally(() => {
          window.clearInterval(timer);
        });
    });
  }

  return (
    <section className="panel analysis-runner">
      <p className="section-kicker">Lancer une analyse</p>
      <div className="form-grid">
        <label className="field">
          <span>Ticker</span>
          <input
            value={ticker}
            onChange={(event) => setTicker(event.target.value.toUpperCase().slice(0, 8))}
            placeholder="SNTS"
            maxLength={8}
          />
        </label>
        <label className="field">
          <span>Mode</span>
          <select value={mode} onChange={(event) => setMode(event.target.value as "analysis_standard" | "analysis_premium")}> 
            <option value="analysis_standard">Standard</option>
            <option value="analysis_premium">Premium</option>
          </select>
        </label>
      </div>
      <label className="check-field">
        <input
          type="checkbox"
          checked={secondOpinion}
          onChange={(event) => setSecondOpinion(event.target.checked)}
        />
        <span>Activer seconde opinion (premium)</span>
      </label>
      <button type="button" className="primary-button" onClick={onRun} disabled={isPending || ticker.length < 2}>
        {isPending ? "Analyse en cours..." : "Executer"}
      </button>
      {isPending ? <p className="muted">Progression: {activeStep}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}
      {result ? (
        <div className="space-y-2">
          <p className="success-text">
            Analyse {result.analysis_id} terminee, modele {result.model ?? "n/a"}, fallback {result.fallback_count}.
          </p>
          {(() => {
            const metadata = result.metadata_json as Record<string, unknown> | null;
            const budgetNotice =
              typeof metadata?.budget_notice === "string"
                ? metadata.budget_notice
                : metadata?.second_opinion_blocked_by_budget
                  ? "La seconde opinion a été désactivée pour rester dans le budget du profil."
                  : null;
            return budgetNotice ? <p className="rounded-2xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-700">{budgetNotice}</p> : null;
          })()}
        </div>
      ) : null}
    </section>
  );
}
