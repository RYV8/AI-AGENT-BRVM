"use client";

import { useEffect, useState } from "react";

import { CheckCircle2, Clock3, CreditCard, ExternalLink, Loader2, Lock, RotateCcw, ShieldAlert } from "lucide-react";

import { Button } from "@/components/ui/button";
import { formatPlanLabel, hasMinimumPlanCode } from "@/lib/access-control";
import {
  BillingStatus,
  cancelBillingSubscription,
  createBillingCheckout,
  getBillingStatus,
  reactivateBillingSubscription,
} from "@/lib/billing";
import { getApiErrorMessage } from "@/lib/http";

type BillingPanelProps = {
  currentPlanCode: string;
  checkoutSessionId?: string | null;
  onPlanChange?: (planCode: string) => void;
};

function formatPriceFcfa(amountMinor: number): string {
  return `${new Intl.NumberFormat("fr-FR").format(amountMinor)} FCFA`;
}

function describeStatus(status: BillingStatus | null): string {
  if (!status) {
    return "Chargement de l'abonnement...";
  }

  const subscription = status.current_subscription;
  if (status.current_plan === "standard") {
    const remaining = subscription.analysis_remaining ?? 3;
    const used = subscription.analysis_used ?? 0;
    return `Plan Découverte actif. ${remaining} analyse(s) gratuite(s) restante(s) sur 3, ${used} déjà utilisée(s).`;
  }
  if (subscription.lifecycle_state === "pending_cancellation" || subscription.cancel_at_period_end) {
    return subscription.ends_at
      ? `Résiliation programmée. Le plan reste actif jusqu'au ${formatDateTime(subscription.ends_at)}.`
      : "Résiliation programmée. Le plan restera actif jusqu'a la fin de la période en cours.";
  }
  if (subscription.status === "grace_period") {
    return subscription.grace_until
      ? `Période de grâce active jusqu'au ${formatDateTime(subscription.grace_until)}.`
      : "Période de grâce active.";
  }
  if (subscription.ends_at) {
    return `Plan actif jusqu'au ${formatDateTime(subscription.ends_at)}.`;
  }
  return "Plan actif sans échéance en cours.";
}

function formatDateTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function BillingPanel({ currentPlanCode, checkoutSessionId = null, onPlanChange }: BillingPanelProps) {
  const [billingStatus, setBillingStatus] = useState<BillingStatus | null>(null);
  const [loadingBilling, setLoadingBilling] = useState(true);
  const [billingBusyAction, setBillingBusyAction] = useState<"checkout" | "cancel" | "reactivate" | null>(null);
  const [billingError, setBillingError] = useState<string | null>(null);
  const [billingNotice, setBillingNotice] = useState<string | null>(null);

  async function loadStatus(showCheckoutNotice = false) {
    if (billingStatus === null) {
      setLoadingBilling(true);
    }

    try {
      const status = await getBillingStatus();
      setBillingStatus(status);
      setBillingError(null);
      onPlanChange?.(status.current_plan);

      if (showCheckoutNotice && checkoutSessionId && status.checkout_session?.id === checkoutSessionId) {
        if (hasMinimumPlanCode(status.current_plan, "investisseur")) {
          setBillingNotice(`Paiement confirmé. Votre plan ${status.current_plan_label} est actif.`);
        } else if (status.checkout_session.status === "pending_payment") {
          setBillingNotice("Paiement lancé. Le plan sera mis à jour dès confirmation du provider.");
        }
      }
    } catch (currentError) {
      setBillingError(getApiErrorMessage(currentError, "Etat de l'abonnement indisponible."));
    } finally {
      setLoadingBilling(false);
    }
  }

  useEffect(() => {
    void loadStatus(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [checkoutSessionId]);

  async function startCheckout() {
    setBillingBusyAction("checkout");
    setBillingError(null);
    setBillingNotice(null);

    try {
      const response = await createBillingCheckout({ plan_code: "investisseur" });
      window.location.assign(response.payment_url);
      return;
    } catch (currentError) {
      setBillingError(getApiErrorMessage(currentError, "Paiement temporairement indisponible."));
    }

    setBillingBusyAction(null);
  }

  async function cancelSubscription(cancelAtPeriodEnd: boolean) {
    setBillingBusyAction("cancel");
    setBillingError(null);
    setBillingNotice(null);

    try {
      const status = await cancelBillingSubscription({ cancel_at_period_end: cancelAtPeriodEnd });
      setBillingStatus(status);
      onPlanChange?.(status.current_plan);
      setBillingNotice(
        cancelAtPeriodEnd
          ? "Résiliation programmée enregistrée. Le plan reste actif jusqu'à l'échéance."
          : "Résiliation immédiate effectuée. Votre accès est revenu au plan Découverte.",
      );
    } catch (currentError) {
      setBillingError(getApiErrorMessage(currentError, "Résiliation temporairement indisponible."));
    } finally {
      setBillingBusyAction(null);
    }
  }

  async function reactivateSubscription() {
    setBillingBusyAction("reactivate");
    setBillingError(null);
    setBillingNotice(null);

    try {
      const status = await reactivateBillingSubscription();
      setBillingStatus(status);
      onPlanChange?.(status.current_plan);
      setBillingNotice("La résiliation a été annulée. Le plan reste actif jusqu'à son échéance initiale.");
    } catch (currentError) {
      setBillingError(getApiErrorMessage(currentError, "Annulation de résiliation temporairement indisponible."));
    } finally {
      setBillingBusyAction(null);
    }
  }

  function resumeCheckout() {
    const paymentUrl = billingStatus?.checkout_session?.payment_url;
    if (!paymentUrl) {
      return;
    }
    window.location.assign(paymentUrl);
  }

  const investisseurPlan = billingStatus?.available_plans.find((plan) => plan.code === "investisseur") ?? null;
  const checkoutSession = billingStatus?.checkout_session ?? null;
  const hasInvestisseurAccess = hasMinimumPlanCode(billingStatus?.current_plan ?? currentPlanCode, "investisseur");
  const subscription = billingStatus?.current_subscription ?? null;
  const currentPlan = billingStatus?.current_plan ?? currentPlanCode;
  const isPaidPlan = currentPlan !== "standard";
  const hasPendingCancellation = subscription?.lifecycle_state === "pending_cancellation" || Boolean(subscription?.cancel_at_period_end);
  const checkoutBusy = billingBusyAction === "checkout";
  const cancelBusy = billingBusyAction === "cancel";
  const reactivateBusy = billingBusyAction === "reactivate";

  return (
    <section className="rounded-xl border bg-card p-5">
      <div className="flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 text-primary">
          <CreditCard className="h-4 w-4" />
        </div>
        <div>
          <h2 className="font-display text-lg font-semibold">Abonnement</h2>
          <p className="text-sm text-muted-foreground">Paiement Mobile Money ou carte via page FeexPay hébergée.</p>
        </div>
      </div>

      {billingError ? <div className="mt-4 rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{billingError}</div> : null}
      {billingNotice ? <div className="mt-4 rounded-lg border border-primary/20 bg-primary/5 p-4 text-sm text-foreground/85">{billingNotice}</div> : null}

      {loadingBilling ? (
        <div className="mt-4 flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> Chargement de l'état de l'abonnement...
        </div>
      ) : (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <div className="rounded-lg border bg-muted/20 p-4">
            <div className="text-xs font-medium uppercase tracking-[0.18em] text-muted-foreground">Plan actif</div>
            <div className="mt-2 font-display text-2xl font-semibold">{billingStatus?.current_plan_label ?? formatPlanLabel(currentPlanCode)}</div>
            <div className="mt-2 text-sm text-muted-foreground">{describeStatus(billingStatus)}</div>
            {billingStatus?.current_plan === "standard" ? (
              <div className="mt-3 rounded-md border border-primary/20 bg-primary/5 p-3 text-xs text-foreground/85">
                {billingStatus.current_subscription.analysis_remaining ?? 3} analyse(s) gratuite(s) restante(s). Le compteur se met à jour à chaque lancement d'analyse.
              </div>
            ) : null}
            {checkoutSession?.status === "pending_payment" ? (
              <div className="mt-3 rounded-md border border-[color:var(--gold)]/30 bg-[color:var(--gold)]/10 p-3 text-xs text-foreground/85">
                Checkout en attente. Reprenez le paiement ou attendez la confirmation du service de paiement.
              </div>
            ) : null}
            {hasPendingCancellation ? (
              <div className="mt-3 rounded-md border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-foreground/85">
                La résiliation est déjà programmée. Vous pouvez l'annuler avant l'échéance.
              </div>
            ) : null}
          </div>

        <div className="rounded-lg border bg-background p-4">
            <div className="text-xs font-medium uppercase tracking-[0.18em] text-muted-foreground">Upgrade Investisseur</div>
            <div className="mt-2 font-display text-2xl font-semibold">
              {investisseurPlan ? formatPriceFcfa(investisseurPlan.price_minor) : "9 900 FCFA"}
              <span className="ml-2 text-sm font-normal text-muted-foreground">/ mois</span>
            </div>
            <div className="mt-2 text-sm text-muted-foreground">
              Comparateur 4 valeurs, résumé texte WhatsApp, PDF téléchargeable et envoi conditionnel après vérification du numéro.
            </div>
            <div className="mt-4 flex flex-wrap gap-3">
              {hasInvestisseurAccess ? (
                <Button variant="outline" disabled>
                  Plan déjà actif
                </Button>
              ) : (
                <Button onClick={() => void startCheckout()} disabled={checkoutBusy}>
                  {checkoutBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CreditCard className="h-4 w-4" />}
                  {checkoutBusy ? "Redirection..." : "Payer maintenant"}
                </Button>
              )}
              {checkoutSession?.status === "pending_payment" && checkoutSession.payment_url ? (
                <Button variant="outline" onClick={resumeCheckout}>
                  <ExternalLink className="h-4 w-4" /> Reprendre le checkout
                </Button>
              ) : null}
            </div>

            {isPaidPlan ? (
              <div className="mt-5 rounded-lg border bg-muted/20 p-4">
                <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
                  <ShieldAlert className="h-4 w-4" /> Gestion de la résiliation
                </div>
                <p className="mt-2 text-sm text-muted-foreground">
                  Vous pouvez programmer l'arrêt en fin de période ou couper l'accès immédiatement.
                </p>
                <div className="mt-4 flex flex-wrap gap-3">
                  <Button onClick={() => void cancelSubscription(true)} disabled={cancelBusy || reactivateBusy} variant="outline">
                    {cancelBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Clock3 className="h-4 w-4" />}
                    Résilier en fin de période
                  </Button>
                  <Button onClick={() => void cancelSubscription(false)} disabled={cancelBusy || reactivateBusy} variant="destructive">
                    {cancelBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
                    Résilier maintenant
                  </Button>
                  {hasPendingCancellation ? (
                    <Button onClick={() => void reactivateSubscription()} disabled={reactivateBusy || cancelBusy} variant="secondary">
                      {reactivateBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}
                      Annuler la résiliation
                    </Button>
                  ) : null}
                </div>
              </div>
            ) : null}
          </div>

          <div className="rounded-lg border bg-muted/20 p-4 lg:col-span-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
              <Lock className="h-4 w-4" /> Plan Pro
            </div>
            <div className="mt-2 text-sm text-muted-foreground">
              Le plan Pro reste hors souscription autonome dans cette version. Les fonctions entreprises annoncées sont encore en cours de livraison et ne sont donc pas ouvertes en self-service.
            </div>
          </div>
        </div>
      )}

      <div className="mt-4 rounded-lg border bg-muted/30 p-4 text-xs text-muted-foreground">
        Le paiement s'effectue sur une page FeexPay hébergée. Aucun moyen de paiement n'est saisi ni stocké dans le navigateur côté application.
      </div>
    </section>
  );
}
