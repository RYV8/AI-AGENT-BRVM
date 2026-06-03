"use client";

import { useState, useTransition } from "react";

import { askGroundedQuestion, runResearchWeb, type Citation } from "@/lib/api";
import { CitationList } from "@/components/citation-list";

export function ChatPanel({ defaultTicker = "SNTS" }: { defaultTicker?: string }) {
  const [ticker, setTicker] = useState(defaultTicker.toUpperCase());
  const [question, setQuestion] = useState("Quels sont les risques principaux sur ce titre ?");
  const [answer, setAnswer] = useState<string>("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [researchSummary, setResearchSummary] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function onAsk() {
    setError(null);
    startTransition(() => {
      askGroundedQuestion({ ticker, question })
        .then((data) => {
          setAnswer(data.answer);
          setCitations(data.citations);
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : "Erreur Q&A");
        });
    });
  }

  function onResearchWeb() {
    setError(null);
    startTransition(() => {
      runResearchWeb({ ticker, question })
        .then((data) => {
          setResearchSummary(data.summary);
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : "Erreur research web");
        });
    });
  }

  return (
    <section className="panel chat-panel">
      <p className="section-kicker">Q&A grounded</p>
      <div className="form-grid">
        <label className="field">
          <span>Ticker</span>
          <input value={ticker} onChange={(event) => setTicker(event.target.value.toUpperCase().slice(0, 8))} maxLength={8} />
        </label>
      </div>
      <label className="field">
        <span>Question</span>
        <textarea
          rows={4}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Pose une question sur les facteurs, risques ou limitations"
        />
      </label>
      <div className="button-row">
        <button type="button" className="primary-button" onClick={onAsk} disabled={isPending || question.trim().length < 3}>
          Poser la question
        </button>
        <button type="button" className="ghost-button" onClick={onResearchWeb} disabled={isPending || question.trim().length < 3}>
          Recherche web isolee
        </button>
      </div>
      {error ? <p className="error-text">{error}</p> : null}
      {answer ? (
        <article className="answer-box">
          <h3>Reponse</h3>
          <p>{answer}</p>
          <CitationList citations={citations} />
        </article>
      ) : null}
      {researchSummary ? (
        <article className="answer-box answer-web">
          <h3>Mode research_web</h3>
          <p>{researchSummary}</p>
          <p className="muted">Ce bloc est separe du scoring automatique.</p>
        </article>
      ) : null}
    </section>
  );
}
