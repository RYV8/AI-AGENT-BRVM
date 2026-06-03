"use client";

import { useEffect, useState } from "react";

import Link from "next/link";
import {
  ArrowLeft,
  Check,
  Download,
  FileText,
  Loader2,
  MessageCircle,
  Settings2,
  Share2,
  Sparkles,
  Video,
  Volume2,
} from "lucide-react";

import { CompanyAvatar } from "@/components/brvm/CompanyAvatar";
import { ScoreGauge } from "@/components/brvm/ScoreGauge";
import { VerdictBadge } from "@/components/brvm/VerdictBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { type UserPreferences, updateAuthPreferences } from "@/lib/auth";
import { downloadCompanyPdf } from "@/lib/company-pdf";
import type { CompanyProfileView } from "@/lib/brvm-data";
import {
  getWhatsAppOverview,
  sendWhatsAppPack,
  type WhatsAppOverview,
} from "@/lib/api";
import { getApiErrorMessage } from "@/lib/http";
import {
  LEVEL_LABELS,
  STYLE_LABELS,
  packPrefsFromAuth,
  packPrefsToAuthPayload,
  type PackPrefs,
} from "@/lib/pack-prefs";

type Asset = "text" | "audio" | "video";
type Status = "idle" | "loading" | "ready";
type Step = "customize" | "generate";

export function ContentPackPage({
  company,
  initialPreferences,
}: {
  company: CompanyProfileView;
  initialPreferences: UserPreferences | null;
}) {
  const initialPrefs = packPrefsFromAuth(initialPreferences);
  const [prefs, setPrefsState] = useState<PackPrefs>(initialPrefs);
  const [step, setStep] = useState<Step>("customize");
  const [selected, setSelected] = useState<Record<Asset, boolean>>({
    text: true,
    audio: true,
    video: true,
  });
  const [status, setStatus] = useState<Record<Asset, Status>>({
    text: "idle",
    audio: "idle",
    video: "idle",
  });
  const [saveError, setSaveError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [sendBusy, setSendBusy] = useState(false);
  const [loadingWhatsApp, setLoadingWhatsApp] = useState(true);
  const [whatsappOverview, setWhatsappOverview] = useState<WhatsAppOverview | null>(null);

  async function updatePrefs(patch: Partial<PackPrefs>) {
    setSaveError(null);

    try {
      const updated = packPrefsFromAuth(await updateAuthPreferences(packPrefsToAuthPayload(patch)));
      setPrefsState(updated);
    } catch (error) {
      setSaveError(getApiErrorMessage(error, "Mise a jour impossible."));
    }
  }

  async function refreshWhatsAppOverview() {
    try {
      const overview = await getWhatsAppOverview();
      setSendError(null);
      setWhatsappOverview(overview);
    } catch (error) {
      setSendError(getApiErrorMessage(error, "Etat WhatsApp indisponible."));
    } finally {
      setLoadingWhatsApp(false);
    }
  }

  useEffect(() => {
    void refreshWhatsAppOverview();
  }, []);

  function generate() {
    return new Promise<void>((resolve) => {
      const keys = (Object.keys(selected) as Asset[]).filter((key) => selected[key]);
      if (keys.length === 0) {
        resolve();
        return;
      }

      let completed = 0;
      keys.forEach((key, index) => {
        setStatus((current) => ({ ...current, [key]: "loading" }));
        window.setTimeout(() => {
          setStatus((current) => ({ ...current, [key]: "ready" }));
          completed += 1;
          if (completed === keys.length) {
            resolve();
          }
        }, 1200 + index * 900);
      });
    });
  }

  async function send(trigger: "manual" | "auto" = "manual") {
    const analysisId = company.latestAnalysis?.analysis_id ?? company.analysisId ?? null;
    const assets = (Object.keys(selected) as Asset[]).filter((key) => selected[key]);
    if (!analysisId) {
      setSendError("Aucune analyse persistante n'est disponible pour cet envoi. Relancez d'abord une analyse depuis la console.");
      return;
    }
    if (assets.length === 0) {
      setSendError("Selectionnez au moins un format avant l'envoi.");
      return;
    }

    setSendBusy(true);
    setSendError(null);

    try {
      await sendWhatsAppPack({
        analysis_id: analysisId,
        asset_types: assets,
        trigger,
      });
      setNotice("Pack envoye sur WhatsApp.");
      await refreshWhatsAppOverview();
    } catch (error) {
      setSendError(getApiErrorMessage(error, "Envoi WhatsApp impossible."));
    } finally {
      setSendBusy(false);
    }
  }

  const selectedAssets = (Object.keys(selected) as Asset[]).filter((key) => selected[key]);
  const allReady = selectedAssets.every((key) => status[key] === "ready") && selectedAssets.length > 0;
  const analysisId = company.latestAnalysis?.analysis_id ?? company.analysisId ?? null;
  const whatsappAccount = whatsappOverview?.account ?? null;
  const whatsappReady = Boolean(whatsappAccount?.can_send_messages);
  const customizationSummary = `Aperçu audio ${prefs.audioDuration} min · Aperçu vidéo ${prefs.videoDuration} s · ${LEVEL_LABELS[prefs.level]} · ${STYLE_LABELS[prefs.style]} · aperçus de démonstration`;

  return (
    <>
      <div className="border-b bg-card px-4 py-5 sm:px-6">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Link href={`/app/entreprise/${company.ticker}`} className="inline-flex items-center gap-1 hover:text-foreground">
            <ArrowLeft className="h-3 w-3" /> Fiche {company.ticker}
          </Link>
          <span>·</span>
          <span>Génération de contenu</span>
        </div>

        <div className="mt-3 flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <CompanyAvatar ticker={company.ticker} color={company.logoColor} />
            <div>
              <h1 className="font-display text-2xl font-semibold leading-tight">Pack contenu - {company.name}</h1>
              <p className="text-sm text-muted-foreground">
                Synthèse de l'analyse actuelle · prête à partager sur WhatsApp en texte, avec PDF téléchargeable et aperçus visuels de démonstration
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-lg border bg-muted/30 px-4 py-2">
            <ScoreGauge score={company.score} size="sm" />
            <div>
              <VerdictBadge verdict={company.recommendation} size="sm" />
              <div className="mt-0.5 text-[11px] text-muted-foreground">
                {company.sector} · {company.sourceDomain}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-6 p-4 sm:p-6 lg:grid-cols-12">
        {saveError ? <div className="lg:col-span-12 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{saveError}</div> : null}
        {sendError ? <div className="lg:col-span-12 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{sendError}</div> : null}
        {notice ? <div className="lg:col-span-12 rounded-lg border border-primary/20 bg-primary/5 p-4 text-sm text-foreground/85">{notice}</div> : null}
        <div className="lg:col-span-7">
          <div className="mb-6 rounded-xl border bg-card p-4 shadow-sm sm:p-5">
            <div className="mb-5 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">
              <span className={`rounded-full px-2 py-1 ${step === "customize" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}>1. Personnaliser</span>
              <span className="text-muted-foreground/60">→</span>
              <span className={`rounded-full px-2 py-1 ${step === "generate" ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}>2. Générer le pack</span>
            </div>

            <div className="flex items-center justify-between gap-4">
              <div>
                <h2 className="font-display text-lg font-semibold">Écran de personnalisation</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  Ajustez la durée des contenus, le niveau et le ton avant de générer. Les formats audio et vidéo restent présentés comme aperçus dans cette V1.
                </p>
              </div>
              <Settings2 className="h-5 w-5 text-primary" />
            </div>

            <div className="mt-5 grid gap-5 sm:grid-cols-2">
              <SegmentField
                label="Durée de l'aperçu audio"
                value={String(prefs.audioDuration)}
                options={[
                  { v: "1", l: "1 min" },
                  { v: "3", l: "3 min" },
                  { v: "5", l: "5 min" },
                ]}
                onChange={(value) => updatePrefs({ audioDuration: Number(value) as PackPrefs["audioDuration"] })}
              />
              <SegmentField
                label="Durée de l'aperçu vidéo"
                value={String(prefs.videoDuration)}
                options={[
                  { v: "60", l: "60 s" },
                  { v: "90", l: "90 s" },
                  { v: "180", l: "3 min" },
                ]}
                onChange={(value) => updatePrefs({ videoDuration: Number(value) as PackPrefs["videoDuration"] })}
              />
              <SegmentField
                label="Niveau"
                value={prefs.level}
                options={[
                  { v: "debutant", l: "Débutant" },
                  { v: "intermediaire", l: "Intermédiaire" },
                  { v: "expert", l: "Expert" },
                ]}
                onChange={(value) => updatePrefs({ level: value as PackPrefs["level"] })}
              />
              <SegmentField
                label="Style de résumé"
                value={prefs.style}
                options={[
                  { v: "concis", l: "Concis" },
                  { v: "narratif", l: "Narratif" },
                  { v: "analytique", l: "Analytique" },
                ]}
                onChange={(value) => updatePrefs({ style: value as PackPrefs["style"] })}
              />
            </div>

            <div className="mt-4 rounded-lg bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
              {customizationSummary}
            </div>

            <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t pt-5">
              <div className="text-xs text-muted-foreground">
                Cette étape prépare le pack texte et les aperçus audio/vidéo avant toute génération.
              </div>
              <Button onClick={() => setStep("generate")}>Continuer vers “Générer le pack”</Button>
            </div>
          </div>

          <div className={`rounded-xl border bg-card p-4 shadow-sm sm:p-5 ${step === "generate" ? "" : "opacity-60"}`}>
            <div className="flex items-center justify-between gap-4">
              <div>
                <h2 className="font-display text-lg font-semibold">Choisissez les formats à générer</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  L'agent assemble le score, les facteurs et les risques dans un pack prêt à envoyer.
                </p>
              </div>
              <Sparkles className="h-5 w-5 text-gold" />
            </div>

            <div className="mt-5 space-y-3">
              <FormatRow
                icon={FileText}
                label="Résumé texte enrichi"
                hint={`≈ 600 mots · ${LEVEL_LABELS[prefs.level]} · ${STYLE_LABELS[prefs.style]}`}
                accent="bg-primary/10 text-primary"
                checked={selected.text}
                status={status.text}
                onToggle={() => setSelected((current) => ({ ...current, text: !current.text }))}
              />
              <FormatRow
                icon={Volume2}
                label={`Aperçu audio FR (${prefs.audioDuration} min)`}
                hint="Aperçu visuel · module présenté à titre de démonstration"
                accent="bg-[color:var(--gold)]/20 text-[color:var(--gold-ink)]"
                checked={selected.audio}
                status={status.audio}
                onToggle={() => setSelected((current) => ({ ...current, audio: !current.audio }))}
              />
              <FormatRow
                icon={Video}
                label={`Aperçu vidéo récap ${prefs.videoDuration} s`}
                hint="Aperçu visuel · synthèse courte présentée en démo"
                accent="bg-[color:var(--terracotta)]/15 text-[color:var(--terracotta)]"
                checked={selected.video}
                status={status.video}
                onToggle={() => setSelected((current) => ({ ...current, video: !current.video }))}
              />
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t pt-5">
              <div className="text-xs text-muted-foreground">Génération IA · environ 30 secondes selon la sélection · audio/vidéo en mode démonstration</div>
              <Button
                onClick={() => void generate()}
                disabled={step !== "generate" || selectedAssets.length === 0 || Object.values(status).some((value) => value === "loading")}
              >
                <Sparkles className="mr-1 h-4 w-4" />
                Générer le pack
              </Button>
            </div>
          </div>

          <div className="mt-6 rounded-xl border bg-card p-4 shadow-sm sm:p-5">
            <div className="flex items-center gap-2 border-b pb-3">
              <FileText className="h-4 w-4 text-primary" />
              <span className="text-sm font-semibold">Aperçu - Résumé texte</span>
            </div>
            <div className="mt-3 space-y-2 text-sm leading-relaxed text-foreground/85">
              <p>
                <strong>{company.name}</strong> · Score <span className="tabular text-gold">{company.score ?? "n/a"}/100</span> · Verdict <strong>{company.recommendation ? company.recommendation.replace(/_/g, " ") : "en attente"}</strong>.
              </p>
              <p>{company.summary}</p>
              <p className="text-muted-foreground">{company.markdownPreview}</p>
            </div>
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="rounded-xl border bg-card p-4 shadow-sm sm:p-5 lg:sticky lg:top-6">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#25d366] text-charcoal">
                <MessageCircle className="h-4 w-4" />
              </div>
              <div>
                <h2 className="font-display text-base font-semibold leading-tight">Envoyer sur WhatsApp</h2>
                <p className="text-[11px] text-muted-foreground">Le résumé texte part depuis votre numéro vérifié côté serveur</p>
              </div>
            </div>

            <label className="mt-5 block text-xs font-medium text-muted-foreground">Etat du numero WhatsApp</label>
            <Input value={whatsappAccount?.masked_phone_number ?? ""} readOnly placeholder={loadingWhatsApp ? "Chargement..." : "Aucun numero verifie"} className="mt-1" />
            <div className="mt-3 flex gap-2">
              <Button asChild variant="outline" size="sm" className="flex-1">
                <Link href="/app/parametres">Gerer le numero</Link>
              </Button>
              <Button asChild variant="ghost" size="sm" className="flex-1">
                <Link href="/whatsapp">En savoir plus</Link>
              </Button>
            </div>

            <div className={`mt-3 rounded-lg border p-3 text-[11px] ${whatsappReady ? "border-[color:var(--bull)]/30 bg-[color:var(--bull)]/10 text-foreground" : "bg-muted/30 text-muted-foreground"}`}>
              {loadingWhatsApp
                ? "Verification de l'etat WhatsApp en cours..."
                : whatsappReady
                  ? `Numero verifie · l'envoi peut partir vers ${whatsappAccount?.masked_phone_number}.`
                  : "Aucun numero WhatsApp verifie et admissible n'est disponible pour cet envoi."}
            </div>

            <div className="mt-4 rounded-lg border bg-muted/30 p-3 text-xs">
              <div className="font-semibold text-foreground">Contenu du pack</div>
              <ul className="mt-2 space-y-1.5">
                {(Object.keys(selected) as Asset[]).map((key) => (
                  <li key={key} className={`flex items-center justify-between ${selected[key] ? "" : "opacity-40"}`}>
                    <span className="capitalize">
                      {key === "text"
                        ? "Résumé texte"
                        : key === "audio"
                          ? `Aperçu audio ${prefs.audioDuration} min`
                          : `Aperçu vidéo ${prefs.videoDuration} s`}
                    </span>
                    <StatusPill status={selected[key] ? status[key] : "idle"} />
                  </li>
                ))}
              </ul>
            </div>

            {!analysisId ? (
              <div className="mt-4 rounded-lg border border-[color:var(--gold)]/30 bg-[color:var(--gold)]/10 p-3 text-[11px] text-foreground/85">
                Cette page ne dispose pas encore d'une analyse persistante exploitable. Relancez une analyse depuis la console avant l'envoi WhatsApp.
              </div>
            ) : null}

            <Button onClick={() => void send("manual")} disabled={!allReady || !whatsappReady || !analysisId || sendBusy} className="mt-5 w-full">
              {sendBusy ? (
                <>
                  <Loader2 className="mr-1 h-4 w-4 animate-spin" /> Envoi en cours
                </>
              ) : (
                <>
                  <Share2 className="mr-1 h-4 w-4" /> Envoyer sur WhatsApp
                </>
              )}
            </Button>

            <div className="mt-3 flex items-center justify-center gap-2">
              <Button onClick={() => downloadCompanyPdf(company, prefs)} variant="outline" size="sm" className="flex-1">
                <Download className="mr-1 h-3.5 w-3.5" /> Télécharger PDF
              </Button>
              <Button asChild variant="ghost" size="sm" className="flex-1">
                <Link href="/whatsapp">Canal WhatsApp</Link>
              </Button>
            </div>

            <p className="mt-2 text-[11px] text-muted-foreground">
              Le PDF inclut le résumé, les indicateurs clés, les facteurs positifs et les risques, sans dépendre du canal WhatsApp.
            </p>

            {prefs.autoSend && whatsappAccount?.can_auto_send ? (
              <div className="mt-4 rounded-lg border border-[color:var(--bull)]/30 bg-[color:var(--bull)]/10 p-3 text-[11px] text-foreground">
                <div className="font-semibold">Envoi automatique actif</div>
                <div className="mt-0.5 text-muted-foreground">
                  Les prochaines analyses générées depuis la console seront automatiquement poussées vers {whatsappAccount.masked_phone_number}. Gérez cette option dans{" "}
                  <Link href="/app/parametres" className="underline">
                    Paramètres
                  </Link>
                  .
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </>
  );
}

function SegmentField({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: { v: string; l: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <div>
      <div className="mb-1.5 text-xs font-medium text-muted-foreground">{label}</div>
      <div className="inline-flex w-full rounded-md border bg-background p-0.5">
        {options.map((option) => {
          const active = option.v === value;
          return (
            <button
              key={option.v}
              type="button"
              onClick={() => onChange(option.v)}
              className={`flex-1 rounded px-2 py-1.5 text-xs font-medium transition ${active ? "bg-primary text-primary-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"}`}
            >
              {option.l}
            </button>
          );
        })}
      </div>
    </div>
  );
}

function StatusPill({ status }: { status: Status }) {
  if (status === "loading") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
        <Loader2 className="h-2.5 w-2.5 animate-spin" /> Génération…
      </span>
    );
  }

  if (status === "ready") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-[color:var(--bull)]/15 px-2 py-0.5 text-[10px] font-medium text-[color:var(--bull)]">
        <Check className="h-2.5 w-2.5" /> Prêt
      </span>
    );
  }

  return (
    <span className="inline-flex items-center rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
      En attente
    </span>
  );
}

function FormatRow({
  icon: Icon,
  label,
  hint,
  accent,
  checked,
  status,
  onToggle,
}: {
  icon: typeof FileText;
  label: string;
  hint: string;
  accent: string;
  checked: boolean;
  status: Status;
  onToggle: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onToggle}
      className={`flex w-full items-center gap-4 rounded-lg border p-3 text-left transition ${checked ? "border-primary/40 bg-primary/5" : "border-border bg-background hover:bg-muted/40"}`}
    >
      <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-md ${accent}`}>
        <Icon className="h-4 w-4" />
      </div>
      <div className="min-w-0 flex-1">
        <div className="text-sm font-semibold">{label}</div>
        <div className="text-xs text-muted-foreground">{hint}</div>
      </div>
      <StatusPill status={checked ? status : "idle"} />
      <div className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border ${checked ? "border-primary bg-primary text-primary-foreground" : "border-border bg-background"}`}>
        {checked ? <Check className="h-3 w-3" /> : null}
      </div>
    </button>
  );
}
