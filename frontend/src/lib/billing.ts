import { apiFetch, type ApiRequestOptions } from "@/lib/http";

export type BillingPlan = {
  code: string;
  label: string;
  description: string;
  price_minor: number;
  currency_iso: string;
  checkout_enabled: boolean;
  contact_only: boolean;
};

export type BillingSubscription = {
  plan_code: string;
  status: string;
  lifecycle_state: string;
  starts_at: string | null;
  ends_at: string | null;
  grace_until: string | null;
  is_in_grace_period: boolean;
  provider: string | null;
  cancel_requested_at: string | null;
  canceled_at: string | null;
  cancel_at_period_end: boolean;
  analysis_quota: number | null;
  analysis_used: number | null;
  analysis_remaining: number | null;
};

export type BillingCheckoutSession = {
  id: string;
  target_plan_code: string;
  status: string;
  amount_minor: number;
  currency_iso: string;
  payment_url: string | null;
  expires_at: string | null;
  created_at: string;
  approved_at: string | null;
};

export type BillingStatus = {
  current_plan: string;
  current_plan_label: string;
  current_subscription: BillingSubscription;
  available_plans: BillingPlan[];
  checkout_session: BillingCheckoutSession | null;
};

export type BillingCheckoutPayload = {
  plan_code: string;
};

export type BillingSubscriptionCancelPayload = {
  cancel_at_period_end: boolean;
};

export type BillingCheckoutResponse = {
  message: string;
  payment_url: string;
  target_plan: BillingPlan;
  checkout_session: BillingCheckoutSession;
};

export async function getBillingStatus(options?: ApiRequestOptions): Promise<BillingStatus> {
  return apiFetch<BillingStatus>("/api/v1/billing/me", {}, options);
}

export async function createBillingCheckout(
  payload: BillingCheckoutPayload,
  options?: ApiRequestOptions,
): Promise<BillingCheckoutResponse> {
  return apiFetch<BillingCheckoutResponse>(
    "/api/v1/billing/checkout",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function cancelBillingSubscription(
  payload: BillingSubscriptionCancelPayload,
  options?: ApiRequestOptions,
): Promise<BillingStatus> {
  return apiFetch<BillingStatus>(
    "/api/v1/billing/subscription/cancel",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    options,
  );
}

export async function reactivateBillingSubscription(options?: ApiRequestOptions): Promise<BillingStatus> {
  return apiFetch<BillingStatus>(
    "/api/v1/billing/subscription/reactivate",
    {
      method: "POST",
    },
    options,
  );
}
