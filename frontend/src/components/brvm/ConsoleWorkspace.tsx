"use client";

import { useEffect, useRef, useState } from "react";

import Link from "next/link";
import {
  BarChart3,
  Bot,
  Loader2,
  Mic,
  MicOff,
  PanelRight,
  Plus,
  Save,
  Send,
  Share2,
  Sparkles,
  Video,
  Volume2,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { askGroundedQuestion, type Citation } from "@/lib/api";
import {
  getBrvmDataErrorMessage,
  loadCompanyProfile,
  type CompanyCardView,
  type CompanyProfileView,
} from "@/lib/brvm-data";
import { formatFCFA, formatPercent } from "@/lib/format";
import { getApiErrorMessage } from "@/lib/http";

type ChatMessage = {
  id: string;
  role: "user" | "agent";
  content: string;
  citations?: Citation[];
  variant?: "default" | "service_error";
};

type AnalysisMode = "senior" | "vulgarisation" | "rapide";

type SpeechRecognitionAlternativeLike = {
  transcript: string;
};

type SpeechRecognitionResultLike = ArrayLike<SpeechRecognitionAlternativeLike>;

type SpeechRecognitionEventLike = {
  resultIndex: number;
  results: ArrayLike<SpeechRecognitionResultLike>;
};

type SpeechRecognitionLike = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};

type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

declare global {
  interface Window {
    SpeechRecognition?: SpeechRecognitionConstructor;
    webkitSpeechRecognition?: SpeechRecognitionConstructor;
  }
}

const MODE_META: Record<AnalysisMode, { label: string; prompt: string; helper: string }> = {
  senior: {
    label: "Analyste senior",
    prompt: "Réponds comme un analyste senior: structuré, précis, orienté ratios, risques et catalyseurs.",
    helper: "Réponse détaillée, ratios et nuances de marché.",
  },
  vulgarisation: {
    label: "Vulgarisation",
    prompt: "Réponds de manière pédagogique et claire, avec des phrases simples et très peu de jargon.",
    helper: "Version simple à lire, adaptée à un investisseur débutant.",
  },
  rapide: {
    label: "Décision rapide",
    prompt: "Réponds en format décision rapide: verdict, 3 raisons clés, 3 risques maximum.",
    helper: "Version synthétique, centrée sur la décision.",
  },
};

function welcomeMessage(company: CompanyCardView | null, mode: AnalysisMode): ChatMessage[] {
  if (!company) {
    return [
      {
        id: "welcome",
        role: "agent",
        content:
          "Les données BRVM ne sont pas encore disponibles dans cette session. Vérifiez le backend FastAPI puis rechargez la console.",
      },
    ];
  }

  return [
    {
      id: `welcome-${company.ticker}-${mode}`,
      role: "agent",
      content: `Bonjour. ${company.name} est chargé comme contexte actif. Mode ${MODE_META[mode].label.toLowerCase()} prêt. Posez votre question sur son historique, ses risques ou son dernier verdict disponible.`,
    },
  ];
}

function serviceUnavailableResponse(company: CompanyCardView | null, detail: string): string {
  return [
    `Le service de reponse BRVM est actuellement indisponible${company ? ` pour ${company.name}` : ""}.`,
    detail,
    "Aucune reponse agent n'a ete generee. Reessayez dans un instant ou consultez la fiche entreprise pour voir la derniere analyse enregistree.",
  ].join("\n\n");
}

function saveConversation(ticker: string, messages: ChatMessage[], mode: AnalysisMode) {
  if (typeof window === "undefined") return;

  const payload = {
    ticker,
    mode,
    exportedAt: new Date().toISOString(),
    messages,
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `brvm-console-${ticker.toLowerCase()}-${Date.now()}.json`;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function ConsoleWorkspace({
  companies,
  initialLoadError = null,
}: {
  companies: CompanyCardView[];
  initialLoadError?: string | null;
}) {
  const [activeTicker, setActiveTicker] = useState(companies[0]?.ticker ?? "");
  const [mode, setMode] = useState<AnalysisMode>("senior");
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>(welcomeMessage(companies[0] ?? null, "senior"));
  const [activeProfile, setActiveProfile] = useState<CompanyProfileView | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [loadingProfile, setLoadingProfile] = useState(Boolean(companies[0]));
  const [pendingReply, setPendingReply] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [saved, setSaved] = useState(false);
  const requestIdRef = useRef(0);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  const activeCard = companies.find((company) => company.ticker === activeTicker) ?? companies[0] ?? null;

  useEffect(() => {
    requestIdRef.current += 1;
    setPendingReply(false);
    setMessages(welcomeMessage(activeCard, mode));
    setSaved(false);

    if (!activeTicker) {
      setActiveProfile(null);
      setProfileError(null);
      setLoadingProfile(false);
      return;
    }

    let alive = true;
    setLoadingProfile(true);
    setProfileError(null);

    loadCompanyProfile(activeTicker)
      .then((profile) => {
        if (!alive) return;
        setActiveProfile(profile);
      })
      .catch((error) => {
        if (!alive) return;
        setActiveProfile(null);
        setProfileError(
          getBrvmDataErrorMessage(error, "Le profil detaille de cette entreprise est temporairement indisponible."),
        );
      })
      .finally(() => {
        if (!alive) return;
        setLoadingProfile(false);
      });

    return () => {
      alive = false;
    };
  }, [activeTicker, activeCard, mode]);

  useEffect(() => {
    if (typeof window === "undefined") return;

    const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition;
    if (!Recognition) {
      setSpeechSupported(false);
      return;
    }

    setSpeechSupported(true);
    const recognition = new Recognition();
    recognition.lang = "fr-FR";
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.onresult = (event) => {
      const transcript = Array.from({ length: event.results.length - event.resultIndex }, (_, index) => {
        const result = event.results[event.resultIndex + index];
        return result?.[0]?.transcript ?? "";
      })
        .join(" ")
        .trim();

      if (!transcript) return;

      setInput((current) => {
        const prefix = current.trim() ? `${current.trim()} ` : "";
        return `${prefix}${transcript}`;
      });
    };
    recognition.onerror = () => {
      setIsListening(false);
    };
    recognition.onend = () => {
      setIsListening(false);
    };
    recognitionRef.current = recognition;

    return () => {
      recognition.abort();
      recognitionRef.current = null;
    };
  }, []);

  function toggleVoiceInput() {
    const recognition = recognitionRef.current;
    if (!recognition) return;

    if (isListening) {
      recognition.stop();
      setIsListening(false);
      return;
    }

    setIsListening(true);
    recognition.start();
  }

  async function submitQuestion(question: string) {
    const trimmed = question.trim();
    if (!trimmed || !activeTicker || pendingReply) return;

    const currentRequestId = requestIdRef.current + 1;
    requestIdRef.current = currentRequestId;
    setPendingReply(true);
    setMessages((current) => [...current, { id: `user-${currentRequestId}`, role: "user", content: trimmed }]);
    setInput("");
    setSaved(false);

    try {
      const response = await askGroundedQuestion({
        ticker: activeTicker,
        question: `${MODE_META[mode].prompt}\n\nQuestion utilisateur: ${trimmed}`,
      });
      if (requestIdRef.current !== currentRequestId) return;

      setMessages((current) => [
        ...current,
        {
          id: `agent-${currentRequestId}`,
          role: "agent",
          content: response.answer,
          citations: response.citations,
        },
      ]);
    } catch (error) {
      if (requestIdRef.current !== currentRequestId) return;

      setMessages((current) => [
        ...current,
        {
          id: `agent-${currentRequestId}`,
          role: "agent",
          content: serviceUnavailableResponse(
            activeCard,
            getApiErrorMessage(error, "Le service est temporairement indisponible. Reessayez dans un instant."),
          ),
          variant: "service_error",
        },
      ]);
    } finally {
      if (requestIdRef.current === currentRequestId) {
        setPendingReply(false);
      }
    }
  }

  if (!activeCard) {
    return (
      <div className="flex min-h-[calc(100vh-3rem)] items-center justify-center p-6">
        <div className="max-w-lg rounded-2xl border bg-card p-8 text-center shadow-card">
          <h1 className="font-display text-2xl font-semibold">Console indisponible</h1>
          <p className="mt-3 text-sm text-muted-foreground">
            {initialLoadError ?? "Aucune entreprise n'a pu être chargée depuis l'API actuelle. Vérifiez le backend puis rechargez la page."}
          </p>
        </div>
      </div>
    );
  }

  const suggestions = [
    `Parle-moi de ${activeCard.name} sur 10 ans`,
    `Quels sont les risques de ${activeCard.name} ?`,
    `Faut-il acheter ${activeCard.name} maintenant ?`,
  ];

  const contextPanel = (
    <div className="flex h-full flex-col gap-4">
      <div>
        <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Contexte actif</div>
        <div className="mt-3 rounded-xl border bg-card p-4 shadow-sm">
          <div className="flex items-center gap-3">
            <CompanyAvatar ticker={activeCard.ticker} color={activeCard.logoColor} size="sm" />
            <div>
              <div className="font-display text-sm font-semibold">{activeCard.name}</div>
              <div className="text-xs text-muted-foreground">{activeCard.sector} · {activeCard.country}</div>
            </div>
          </div>
          <div className="mt-4 flex items-center gap-3">
            <ScoreGauge score={activeCard.score} size="sm" />
            <div>
              <VerdictBadge verdict={activeCard.recommendation} size="sm" />
              <div className="mt-1 text-xs text-muted-foreground">
                {activeCard.price !== null ? formatFCFA(activeCard.price) : "Prix indisponible"}
                {activeCard.priceChange !== null ? ` · ${formatPercent(activeCard.priceChange)}` : ""}
              </div>
            </div>
          </div>
          <p className="mt-3 text-sm leading-relaxed">{activeCard.summary}</p>
        </div>
      </div>

      <div>
        <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Cartes intégrées</div>
        <div className="mt-3 space-y-3">
          <div className="rounded-xl border bg-card p-4 shadow-sm">
            <div className="flex items-center justify-between gap-3">
              <span className="text-sm font-medium">Mini comparatif</span>
              <Link href="/app/comparer" className="text-xs text-primary hover:underline">
                Ouvrir
              </Link>
            </div>
            <div className="mt-3 space-y-2 text-sm">
              {companies.slice(0, 3).map((company) => (
                <div key={company.ticker} className="flex items-center justify-between rounded-md bg-background px-3 py-2">
                  <span>{company.ticker}</span>
                  <span className="tabular text-muted-foreground">{company.score ?? "n/a"}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border bg-card p-4 shadow-sm">
            <div className="text-sm font-medium">Analyse active</div>
            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
              <ContextMetric label="Mode" value={MODE_META[mode].label} />
              <ContextMetric label="Confiance" value={activeProfile?.confidence !== null && activeProfile?.confidence !== undefined ? `${Math.round(activeProfile.confidence * 100)}%` : "n/a"} />
              <ContextMetric label="P/E" value={activeProfile?.pe !== null && activeProfile?.pe !== undefined ? String(activeProfile.pe) : activeCard.pe !== null ? String(activeCard.pe) : "n/a"} />
              <ContextMetric label="Yield" value={activeProfile?.dividendYield !== null && activeProfile?.dividendYield !== undefined ? `${activeProfile.dividendYield}%` : activeCard.dividendYield !== null ? `${activeCard.dividendYield}%` : "n/a"} />
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              {(activeProfile?.factorBreakdown ?? []).slice(0, 5).map((factor) => (
                <span key={factor.key} className="rounded-full border bg-background px-2.5 py-1 text-[11px] text-muted-foreground">
                  {factor.label} · {Math.round(factor.value)}
                </span>
              ))}
            </div>
          </div>

          <div className="rounded-xl border bg-card p-4 shadow-sm">
            <div className="text-sm font-medium">Actions rapides</div>
            <div className="mt-3 grid gap-2">
              <ActionGhost icon={Volume2} label="Écouter la synthèse" />
              <ActionGhost icon={Video} label="Vidéo récap 90 s" />
              <ActionGhost icon={Save} label={saved ? "Conversation exportee" : "Exporter la conversation"} onClick={() => {
                saveConversation(activeCard.ticker, messages, mode);
                setSaved(true);
              }} />
              <Link href={`/app/entreprise/${activeCard.ticker}`} className="inline-flex items-center gap-2 rounded-md border bg-background px-3 py-2 text-sm hover:bg-muted">
                <BarChart3 className="h-4 w-4" /> Fiche complète
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <div className="flex min-h-[calc(100vh-57px)] bg-background">
        <div className="hidden w-64 shrink-0 flex-col border-r bg-sidebar/40 2xl:flex">
          <div className="flex items-center justify-between border-b p-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Conversations</span>
            <Button size="icon" variant="ghost" className="h-7 w-7">
              <Plus className="h-3.5 w-3.5" />
            </Button>
          </div>

          <div className="flex-1 overflow-auto p-2 text-sm">
            <div className="rounded-md bg-accent/40 p-2">
              <div className="font-medium">Analyse {activeCard.name}</div>
              <div className="mt-1 text-xs text-muted-foreground">
                {activeCard.summary.slice(0, 90)}
                {activeCard.summary.length > 90 ? "…" : ""}
              </div>
            </div>
          </div>

          <div className="border-t p-3">
            <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Entreprise active</div>
            <select
              value={activeTicker}
              onChange={(event) => setActiveTicker(event.target.value)}
              className="w-full rounded-md border bg-background p-2 text-sm"
            >
              {companies.map((company) => (
                <option key={company.ticker} value={company.ticker}>
                  {company.ticker} · {company.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex min-w-0 flex-1 flex-col border-r">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b bg-card px-5 py-3">
            <div className="flex items-center gap-3">
              <CompanyAvatar ticker={activeCard.ticker} color={activeCard.logoColor} size="sm" />
              <div>
                <div className="font-display text-sm font-semibold">{activeCard.name}</div>
                <div className="text-xs text-muted-foreground">{activeCard.sector} · {activeCard.country}</div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <VerdictBadge verdict={activeCard.recommendation} size="sm" />
              <Button asChild size="sm" variant="outline">
                <Link href={`/app/entreprise/${activeCard.ticker}`}>Fiche</Link>
              </Button>
              <Button asChild size="sm" variant="outline">
                <Link href={`/app/contenu/${activeCard.ticker}`}>WhatsApp</Link>
              </Button>
              <Sheet>
                <SheetTrigger asChild>
                  <Button size="sm" variant="outline" className="2xl:hidden">
                    <PanelRight className="h-4 w-4" /> Contexte
                  </Button>
                </SheetTrigger>
                <SheetContent side="right" className="w-[92vw] max-w-md overflow-y-auto bg-card p-5">
                  {contextPanel}
                </SheetContent>
              </Sheet>
            </div>
          </div>

          <div className="border-b bg-card px-4 py-3 sm:px-5">
            <div className="flex flex-wrap items-center gap-2">
              {(Object.keys(MODE_META) as AnalysisMode[]).map((entry) => (
                <button
                  key={entry}
                  type="button"
                  onClick={() => setMode(entry)}
                  className={`rounded-full border px-3 py-1 text-xs transition ${mode === entry ? "border-primary bg-primary text-primary-foreground" : "bg-background hover:bg-muted"}`}
                >
                  {MODE_META[entry].label}
                </button>
              ))}
              <span className="text-xs text-muted-foreground">{MODE_META[mode].helper}</span>
            </div>
          </div>

          <div className="bogolan-bg flex-1 overflow-auto p-4 sm:p-5">
            <div className="mx-auto max-w-3xl space-y-4">
              {loadingProfile ? (
                <div className="rounded-2xl border bg-card p-4 text-sm text-muted-foreground shadow-sm">
                  <div className="flex items-center gap-2">
                    <Loader2 className="h-4 w-4 animate-spin text-primary" />
                    Chargement du profil {activeCard.name}…
                  </div>
                </div>
              ) : profileError ? (
                <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950 shadow-sm">
                  <div className="font-medium">Profil detaille indisponible</div>
                  <div className="mt-1">{profileError}</div>
                </div>
              ) : activeProfile ? (
                <div className="rounded-2xl border bg-card p-4 shadow-sm">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div className="flex items-center gap-3">
                      <ScoreGauge score={activeProfile.score} size="sm" />
                      <div>
                        <VerdictBadge verdict={activeProfile.recommendation} size="sm" />
                        <div className="mt-1 text-xs text-muted-foreground">
                          {activeProfile.price ? formatFCFA(activeProfile.price) : "Prix indisponible"}
                          {activeProfile.priceChange !== null ? ` · ${formatPercent(activeProfile.priceChange)}` : ""}
                        </div>
                      </div>
                    </div>
                    <div className="text-xs text-muted-foreground">Source {activeProfile.sourceDomain}</div>
                  </div>

                  <p className="mt-3 text-sm leading-relaxed">{activeProfile.summary}</p>

                  <div className="mt-3 flex flex-wrap gap-2">
                    {activeProfile.factorBreakdown.slice(0, 4).map((factor) => (
                      <span key={factor.key} className="rounded-full border bg-background px-2.5 py-1 text-[11px] text-muted-foreground">
                        {factor.label} · {Math.round(factor.value)}
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}

              {messages.map((message) =>
                message.role === "user" ? (
                  <div key={message.id} className="flex justify-end">
                    <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-3.5 py-2 text-sm text-primary-foreground">
                      {message.content}
                    </div>
                  </div>
                ) : (
                  <div key={message.id} className="flex">
                    <div className={`max-w-full rounded-2xl rounded-bl-sm px-4 py-3 text-sm shadow-sm sm:max-w-[92%] ${message.variant === "service_error" ? "border border-amber-300 bg-amber-50" : "border bg-card"}`}>
                      <div className={`border-b pb-2 text-xs ${message.variant === "service_error" ? "text-amber-900" : "text-muted-foreground"}`}>
                        <span className="inline-flex items-center gap-2">
                          {message.variant === "service_error" ? "Service BRVM" : <><Bot className="h-3.5 w-3.5 text-primary" /> Agent BRVM</>}
                        </span>
                      </div>

                      <div className="mt-2 whitespace-pre-line leading-relaxed">{message.content}</div>

                      {message.variant !== "service_error" && message.citations && message.citations.length > 0 ? (
                        <div className="mt-3 border-t pt-3">
                          <div className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">Sources</div>
                          <div className="mt-2 space-y-2">
                            {message.citations.slice(0, 3).map((citation) => (
                              <div key={citation.citation_id} className="rounded-md border bg-background p-2 text-xs text-muted-foreground">
                                <div className="font-medium text-foreground">{citation.source_domain}</div>
                                <div className="mt-1 line-clamp-3">{citation.excerpt}</div>
                              </div>
                            ))}
                          </div>
                        </div>
                      ) : null}

                      {message.variant !== "service_error" && activeProfile ? (
                        <div className="mt-3 flex flex-wrap gap-2">
                          <ActionGhost icon={Volume2} label="Écouter" compact />
                          <ActionGhost icon={Video} label="Vidéo récap" compact />
                          <Link
                            href={`/app/entreprise/${activeProfile.ticker}`}
                            className="inline-flex items-center gap-1 rounded-md border bg-background px-2.5 py-1 text-[11px] hover:bg-muted"
                          >
                            <BarChart3 className="h-3 w-3" /> Fiche complète
                          </Link>
                          <ActionGhost icon={Save} label={saved ? "Exporte" : "Exporter"} compact onClick={() => {
                            saveConversation(activeCard.ticker, messages, mode);
                            setSaved(true);
                          }} />
                          <Link
                            href={`/app/contenu/${activeProfile.ticker}`}
                            className="inline-flex items-center gap-1 rounded-md border border-primary/40 bg-primary/5 px-2.5 py-1 text-[11px] font-medium text-primary hover:bg-primary/10"
                          >
                            <Share2 className="h-3 w-3" /> Envoyer sur WhatsApp
                          </Link>
                        </div>
                      ) : null}
                    </div>
                  </div>
                ),
              )}

              {pendingReply ? (
                <div className="flex">
                  <div className="max-w-full rounded-2xl rounded-bl-sm border bg-card px-4 py-3 text-sm shadow-sm sm:max-w-[92%]">
                    <div className="flex items-center gap-2 text-muted-foreground">
                      <Loader2 className="h-4 w-4 animate-spin text-primary" />
                      L'agent prépare sa réponse…
                    </div>
                  </div>
                </div>
              ) : null}

              {messages.length === 1 ? (
                <div className="mt-4 flex flex-wrap gap-2">
                  {suggestions.map((question) => (
                    <button
                      key={question}
                      onClick={() => void submitQuestion(question)}
                      className="rounded-full border bg-background px-3 py-1.5 text-xs hover:bg-muted"
                    >
                      {question}
                    </button>
                  ))}
                </div>
              ) : null}
            </div>
          </div>

          <div className="border-t bg-card p-4">
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void submitQuestion(input);
              }}
              className="mx-auto max-w-3xl"
            >
              <div className="mb-2 flex flex-wrap items-center justify-between gap-3 text-xs text-muted-foreground">
                <span>{speechSupported ? "Saisie texte + dictée vocale FR" : "Saisie texte FR"}</span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={toggleVoiceInput}
                    disabled={!speechSupported}
                    className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 ${isListening ? "border-primary bg-primary/10 text-primary" : "bg-background"}`}
                  >
                    {isListening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
                    {!speechSupported ? "Dictée non supportée" : isListening ? "Dictée active" : "Activer la dictée"}
                  </button>
                </div>
              </div>
              <div className="flex items-center gap-2 rounded-lg border bg-background px-3 py-2">
                <Sparkles className="h-4 w-4 text-muted-foreground" />
                <input
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  className="flex-1 bg-transparent text-sm outline-none"
                  placeholder={`Posez votre question sur ${activeCard.name}…`}
                />
                <Button type="button" size="sm" variant="outline" className="h-8" onClick={toggleVoiceInput} disabled={!speechSupported}>
                  {isListening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
                </Button>
                <Button type="submit" size="sm" className="h-8" disabled={pendingReply || !input.trim()}>
                  <Send className="h-3.5 w-3.5" />
                </Button>
              </div>
            </form>
          </div>
        </div>

        <div className="hidden w-[320px] shrink-0 bg-secondary/20 p-5 2xl:block xl:w-[340px]">
          {contextPanel}
        </div>
      </div>
    </>
  );
}

function ActionGhost({
  icon: Icon,
  label,
  compact = false,
  onClick,
}: {
  icon: LucideIcon;
  label: string;
  compact?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`inline-flex items-center gap-2 rounded-md border bg-background hover:bg-muted ${compact ? "px-2.5 py-1 text-[11px]" : "px-3 py-2 text-sm"}`}
    >
      <Icon className={compact ? "h-3 w-3" : "h-4 w-4"} />
      {label}
    </button>
  );
}

function ContextMetric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border bg-background p-3">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="font-display tabular text-base capitalize">{value}</div>
    </div>
  );
}
