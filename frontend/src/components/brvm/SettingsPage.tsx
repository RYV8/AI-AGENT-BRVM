"use client";

import { useEffect, useState } from "react";

import {
  Check,
  Loader2,
  MessageCircle,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";

import { BillingPanel } from "@/components/brvm/BillingPanel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { type AuthUser, type UserPreferences, updateAuthPreferences } from "@/lib/auth";
import { hasMinimumPlanCode } from "@/lib/access-control";
import {
  confirmWhatsAppVerification,
  getWhatsAppOverview,
  startWhatsAppVerification,
  unlinkWhatsAppAccount,
  type WhatsAppAccount,
  type WhatsAppHistoryItem,
  type WhatsAppOverview,
} from "@/lib/api";
import { getApiErrorMessage } from "@/lib/http";
import { openOnboarding } from "@/lib/onboarding";
import {
  LEVEL_LABELS,
  STYLE_LABELS,
  packPrefsFromAuth,
  packPrefsToAuthPayload,
  type PackPrefs,
} from "@/lib/pack-prefs";

type SettingsPageProps = {
  user: AuthUser;
  initialPreferences: UserPreferences | null;
  checkoutSessionId?: string | null;
};

const RISK_PROFILES = [
  { value: "prudent", label: "Prudent" },
  { value: "equilibre", label: "Equilibre" },
  { value: "dynamique", label: "Dynamique" },
] as const;

function ChoiceButton({
  active,
  label,
  onClick,
}: {
  active: boolean;
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-full border px-4 py-2 text-sm transition-colors ${
        active ? "border-primary bg-primary text-primary-foreground" : "bg-background hover:bg-muted"
      }`}
    >
      {label}
    </button>
  );
}

export function SettingsPage({ user, initialPreferences, checkoutSessionId = null }: SettingsPageProps) {
  const initialPrefs = packPrefsFromAuth(initialPreferences);
  const [currentPlanCode, setCurrentPlanCode] = useState(user.plan_code);
  const [prefs, setPrefs] = useState<PackPrefs>(initialPrefs);
  const [phone, setPhone] = useState(initialPrefs.whatsappNumber ?? "");
  const [verificationCode, setVerificationCode] = useState("");
  const [consent, setConsent] = useState(true);
  const [whatsappOverview, setWhatsappOverview] = useState<WhatsAppOverview | null>(null);
  const [saving, setSaving] = useState(false);
  const [loadingWhatsApp, setLoadingWhatsApp] = useState(true);
  const [whatsappBusy, setWhatsappBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [debugCode, setDebugCode] = useState<string | null>(null);

  async function persist(patch: Partial<PackPrefs>, successMessage?: string) {
    setSaving(true);
    setError(null);

    try {
      const updated = packPrefsFromAuth(await updateAuthPreferences(packPrefsToAuthPayload(patch)));
      setPrefs(updated);
      if (successMessage) {
        setNotice(successMessage);
        window.setTimeout(() => setNotice(null), 2500);
      }
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Enregistrement impossible."));
    } finally {
      setSaving(false);
    }
  }

  async function loadWhatsAppOverview(syncPhone = false) {
    if (!syncPhone && whatsappOverview === null) {
      setLoadingWhatsApp(true);
    }

    try {
      const overview = await getWhatsAppOverview();
      setError(null);
      setWhatsappOverview(overview);
      setPrefs((current) => ({
        ...current,
        whatsappNumber: overview.account.phone_number,
        whatsappConfirmed: overview.account.verified,
        autoSend: overview.account.can_auto_send ? current.autoSend : false,
      }));
      if (syncPhone || !phone.trim()) {
        setPhone(overview.account.draft_phone_number ?? overview.account.phone_number ?? "");
      }
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Etat WhatsApp indisponible."));
    } finally {
      setLoadingWhatsApp(false);
    }
  }

  useEffect(() => {
    void loadWhatsAppOverview(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function startVerification() {
    if (!phone.trim()) return;
    setWhatsappBusy(true);
    setError(null);

    try {
      const response = await startWhatsAppVerification({
        phone_number: phone.trim(),
        consent,
      });
      setDebugCode(response.debug_code);
      setVerificationCode("");
      setPhone(response.account.draft_phone_number ?? response.account.phone_number ?? phone.trim());
      await loadWhatsAppOverview();
      setNotice("Code de verification envoye sur WhatsApp.");
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Envoi du code impossible."));
    } finally {
      setWhatsappBusy(false);
    }
  }

  async function confirmVerification() {
    const challengeId = whatsappOverview?.account.pending_challenge_id;
    if (!challengeId || !verificationCode.trim()) return;
    setWhatsappBusy(true);
    setError(null);

    try {
      const response = await confirmWhatsAppVerification({
        challenge_id: challengeId,
        code: verificationCode.trim(),
      });
      setPrefs((current) => ({
        ...current,
        whatsappNumber: response.account.phone_number,
        whatsappConfirmed: response.account.verified,
      }));
      setVerificationCode("");
      setDebugCode(null);
      await loadWhatsAppOverview(true);
      setNotice("Numero WhatsApp verifie.");
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Verification impossible."));
    } finally {
      setWhatsappBusy(false);
    }
  }

  async function unlinkNumber() {
    setWhatsappBusy(true);
    setError(null);

    try {
      await unlinkWhatsAppAccount();
      setPrefs((current) => ({
        ...current,
        autoSend: false,
        whatsappNumber: null,
        whatsappConfirmed: false,
      }));
      setVerificationCode("");
      setDebugCode(null);
      await loadWhatsAppOverview(true);
      setNotice("Numero WhatsApp retire.");
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Suppression impossible."));
    } finally {
      setWhatsappBusy(false);
    }
  }

  const planAllowed = whatsappOverview?.account.plan_allowed ?? hasMinimumPlanCode(user.plan_code, "investisseur");
  const whatsappAccount = whatsappOverview?.account ?? null;
  const whatsappHistory = whatsappOverview?.history ?? [];
  const whatsappReady = Boolean(whatsappAccount?.can_auto_send || (whatsappAccount?.verified && planAllowed));
  const pendingChallengeId = whatsappAccount?.pending_challenge_id ?? null;

  return (
    <>
      <div className="border-b bg-card px-6 py-5">
        <h1 className="font-display text-2xl font-semibold">Parametres</h1>
      </div>

      <div className="grid max-w-4xl gap-6 p-6">
        {error ? <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{error}</div> : null}
        {notice ? <div className="rounded-lg border border-primary/20 bg-primary/5 p-4 text-sm text-foreground/85">{notice}</div> : null}
        {saving || whatsappBusy ? <div className="text-xs text-muted-foreground">Operation en cours...</div> : null}

        <section className="rounded-xl border bg-card p-5">
          <h2 className="font-display text-lg font-semibold">Profil</h2>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <div>
              <Label>Nom</Label>
              <Input value={user.full_name ?? ""} className="mt-1" readOnly />
            </div>
            <div>
              <Label>E-mail</Label>
              <Input value={user.email} className="mt-1" readOnly />
            </div>
          </div>
          <div className="mt-3 text-xs text-muted-foreground">
            Roles: {user.roles.join(", ")} · Plan {currentPlanCode}
          </div>
        </section>

        <BillingPanel currentPlanCode={currentPlanCode} checkoutSessionId={checkoutSessionId} onPlanChange={setCurrentPlanCode} />

        <section className="rounded-xl border bg-card p-5">
          <h2 className="font-display text-lg font-semibold">Profil de risque</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {RISK_PROFILES.map((profile) => (
              <ChoiceButton
                key={profile.value}
                active={prefs.riskProfile === profile.value}
                label={profile.label}
                onClick={() => void persist({ riskProfile: profile.value })}
              />
            ))}
          </div>
        </section>

        <section className="rounded-xl border bg-card p-5">
          <h2 className="font-display text-lg font-semibold">Preferences de pack</h2>
          <div className="mt-4 space-y-4">
            <div>
              <Label className="text-xs text-muted-foreground">Duree audio</Label>
              <div className="mt-2 flex flex-wrap gap-2">
                {[1, 3, 5].map((value) => (
                  <ChoiceButton
                    key={value}
                    active={prefs.audioDuration === value}
                    label={`${value} min`}
                    onClick={() => void persist({ audioDuration: value })}
                  />
                ))}
              </div>
            </div>

            <div>
              <Label className="text-xs text-muted-foreground">Duree video</Label>
              <div className="mt-2 flex flex-wrap gap-2">
                {[60, 90, 180].map((value) => (
                  <ChoiceButton
                    key={value}
                    active={prefs.videoDuration === value}
                    label={value === 180 ? "3 min" : `${value} s`}
                    onClick={() => void persist({ videoDuration: value })}
                  />
                ))}
              </div>
            </div>

            <div>
              <Label className="text-xs text-muted-foreground">Niveau</Label>
              <div className="mt-2 flex flex-wrap gap-2">
                {Object.entries(LEVEL_LABELS).map(([value, label]) => (
                  <ChoiceButton
                    key={value}
                    active={prefs.level === value}
                    label={label}
                    onClick={() => void persist({ level: value as PackPrefs["level"] })}
                  />
                ))}
              </div>
            </div>

            <div>
              <Label className="text-xs text-muted-foreground">Style</Label>
              <div className="mt-2 flex flex-wrap gap-2">
                {Object.entries(STYLE_LABELS).map(([value, label]) => (
                  <ChoiceButton
                    key={value}
                    active={prefs.style === value}
                    label={label}
                    onClick={() => void persist({ style: value as PackPrefs["style"] })}
                  />
                ))}
              </div>
            </div>
          </div>
        </section>

        <section className="rounded-xl border bg-card p-5">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 text-primary">
              <Sparkles className="h-4 w-4" />
            </div>
            <h2 className="font-display text-lg font-semibold">Prise en main</h2>
          </div>

          <p className="mt-3 max-w-xl text-sm text-muted-foreground">
            L'onboarding s'affiche automatiquement uniquement lors du premier passage. Vous pouvez le relancer ici a tout moment.
          </p>

          <div className="mt-4 flex flex-wrap gap-3">
            <Button variant="outline" onClick={openOnboarding}>
              Revoir l'onboarding
            </Button>
          </div>
        </section>

        <section className="rounded-xl border bg-card p-5">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#25d366] text-charcoal">
              <MessageCircle className="h-4 w-4" />
            </div>
            <h2 className="font-display text-lg font-semibold">Integration WhatsApp</h2>
          </div>

          {loadingWhatsApp ? (
            <div className="mt-4 flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" /> Chargement de l'etat WhatsApp...
            </div>
          ) : null}

          {!planAllowed ? (
            <div className="mt-4 rounded-lg border border-[color:var(--gold)]/30 bg-[color:var(--gold)]/10 p-4 text-sm text-foreground/85">
              WhatsApp est disponible a partir du plan Investisseur. Votre plan actuel ne peut ni verifier un numero ni activer l'envoi automatique.
            </div>
          ) : null}

          <div className="mt-4 space-y-4">
            <div>
              <Label className="text-xs text-muted-foreground">Numero WhatsApp</Label>
              <div className="mt-1 flex flex-wrap gap-3">
                <Input
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  placeholder="+221 77 000 00 00"
                  className="max-w-xs"
                  disabled={!planAllowed || whatsappBusy}
                />
                <Button onClick={() => void startVerification()} disabled={!planAllowed || !phone.trim() || !consent || whatsappBusy}>
                  {whatsappBusy ? (
                    <>
                      <Loader2 className="mr-1 h-4 w-4 animate-spin" /> Envoi...
                    </>
                  ) : (
                    <>
                      <RefreshCw className="mr-1 h-4 w-4" /> Recevoir le code
                    </>
                  )}
                </Button>
                {whatsappAccount?.phone_number ? (
                  <Button variant="outline" onClick={() => void unlinkNumber()} disabled={whatsappBusy}>
                    <Trash2 className="mr-1 h-4 w-4" /> Retirer
                  </Button>
                ) : null}
              </div>
              <label className="mt-3 flex items-start gap-2 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(event) => setConsent(event.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-border"
                  disabled={!planAllowed || whatsappBusy}
                />
                <span>J'autorise BRVM Insight a envoyer des analyses et codes de verification sur ce numero WhatsApp.</span>
              </label>
            </div>

            <div className={`rounded-lg border p-4 text-sm ${statusToneClass(whatsappAccount)}`}>
              <div className="flex items-center gap-2 font-semibold">
                <ShieldCheck className="h-4 w-4" /> {statusLabel(whatsappAccount)}
              </div>
              <p className="mt-1 text-xs text-foreground/80">{statusDescription(whatsappAccount)}</p>
              {whatsappAccount?.masked_phone_number ? (
                <div className="mt-2 text-xs text-muted-foreground">Numero lie: {whatsappAccount.masked_phone_number}</div>
              ) : null}
            </div>

            {pendingChallengeId ? (
              <div className="rounded-lg border bg-muted/30 p-4">
                <Label className="text-xs text-muted-foreground">Code recu sur WhatsApp</Label>
                <div className="mt-1 flex flex-wrap gap-3">
                  <Input
                    value={verificationCode}
                    onChange={(event) => setVerificationCode(event.target.value)}
                    placeholder="000000"
                    className="max-w-[10rem]"
                    disabled={whatsappBusy}
                  />
                  <Button onClick={() => void confirmVerification()} disabled={!verificationCode.trim() || whatsappBusy}>
                    {whatsappBusy ? (
                      <>
                        <Loader2 className="mr-1 h-4 w-4 animate-spin" /> Verification...
                      </>
                    ) : (
                      <>
                        <Check className="mr-1 h-4 w-4" /> Valider le code
                      </>
                    )}
                  </Button>
                </div>
                {whatsappAccount?.pending_challenge_expires_at ? (
                  <div className="mt-2 text-xs text-muted-foreground">
                    Expire le {formatDateTime(whatsappAccount.pending_challenge_expires_at)}.
                  </div>
                ) : null}
                {debugCode ? (
                  <div className="mt-2 rounded-md border border-primary/20 bg-primary/5 px-3 py-2 text-xs text-foreground/85">
                    Code visible dans cet environnement de developpement: <strong>{debugCode}</strong>
                  </div>
                ) : null}
              </div>
            ) : null}

            <div className="flex items-start justify-between gap-4 rounded-lg border bg-muted/30 p-3">
              <div>
                <div className="text-sm font-semibold">Envoi automatique apres analyse</div>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  Des qu'une nouvelle analyse est generee, le pack est envoye sur votre WhatsApp verifie.
                  {!whatsappReady ? " Verifiez d'abord un numero admissible pour activer cette option." : ""}
                </p>
              </div>
              <Switch
                checked={prefs.autoSend}
                disabled={!whatsappReady || saving}
                onCheckedChange={(value) => void persist({ autoSend: value }, value ? "Envoi automatique active." : "Envoi automatique desactive.")}
              />
            </div>
          </div>
        </section>

        <section className="rounded-xl border bg-card p-5">
          <h2 className="font-display text-lg font-semibold">Historique WhatsApp</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Les envois reels de résumés texte sont traces ici avec leur statut provider.
          </p>

          <div className="mt-4 space-y-3">
            {whatsappHistory.length === 0 ? (
              <div className="rounded-lg border bg-muted/20 p-4 text-sm text-muted-foreground">
                Aucun pack WhatsApp envoye pour le moment.
              </div>
            ) : (
              whatsappHistory.map((item) => <HistoryRow key={item.id} item={item} />)
            )}
          </div>
        </section>
      </div>
    </>
  );
}

function statusLabel(account: WhatsAppAccount | null) {
  if (!account) return "Aucun numero lie";
  if (account.verified) return "Numero verifie";
  if (account.pending_challenge_id) return "Verification en attente";
  if (account.verification_status === "delivery_failed") return "Envoi du code a relancer";
  return "Aucun numero lie";
}

function statusDescription(account: WhatsAppAccount | null) {
  if (!account) return "Ajoutez un numero, recevez un OTP sur WhatsApp puis confirmez-le cote serveur.";
  if (account.verified) return "Le numero est valide cote serveur. Les envois manuels et automatiques sont de nouveau autorises.";
  if (account.pending_challenge_id) return "Le numero est en attente de confirmation. Saisissez le code OTP recu sur WhatsApp.";
  return "Aucun numero WhatsApp verifie n'est disponible sur ce compte.";
}

function statusToneClass(account: WhatsAppAccount | null) {
  if (account?.verified) {
    return "border-[color:var(--bull)]/30 bg-[color:var(--bull)]/10 text-foreground";
  }
  if (account?.pending_challenge_id) {
    return "border-[color:var(--gold)]/30 bg-[color:var(--gold)]/10 text-foreground";
  }
  return "bg-muted/30 text-muted-foreground";
}

function HistoryRow({ item }: { item: WhatsAppHistoryItem }) {
  return (
    <article className="rounded-lg border bg-background p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="font-semibold text-foreground">{item.company_name ?? item.ticker ?? "Pack BRVM"}</div>
          <div className="text-xs text-muted-foreground">
            {item.ticker ?? "-"} · {formatDateTime(item.date)} · {item.phone}
          </div>
        </div>
        <span className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${historyStatusClass(item.status)}`}>
          {historyStatusLabel(item.status)}
        </span>
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5 text-[11px] text-muted-foreground">
        {item.assets.map((asset) => (
          <span key={asset} className="rounded-full bg-muted px-2 py-1 text-foreground/80">
            {asset === "text" ? "Texte" : asset === "audio" ? "Audio" : "Video"}
          </span>
        ))}
        <span className="rounded-full bg-primary/10 px-2 py-1 text-primary">
          {item.trigger === "auto" ? "Auto" : item.trigger === "system" ? "Systeme" : "Manuel"}
        </span>
      </div>
      {item.error_detail ? <div className="mt-2 text-xs text-destructive">{item.error_detail}</div> : null}
    </article>
  );
}

function historyStatusClass(status: WhatsAppHistoryItem["status"]) {
  if (status === "sent") {
    return "bg-[color:var(--bull)]/15 text-[color:var(--bull)]";
  }
  if (status === "queued") {
    return "bg-[color:var(--gold)]/20 text-[color:var(--gold-ink)]";
  }
  return "bg-destructive/15 text-destructive";
}

function historyStatusLabel(status: WhatsAppHistoryItem["status"]) {
  if (status === "sent") return "Envoye";
  if (status === "queued") return "En file";
  return "Erreur";
}

function formatDateTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}
