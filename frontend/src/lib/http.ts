export type ApiRequestOptions = {
  cookieHeader?: string;
};

export class ApiError extends Error {
  status: number;
  payload: unknown;

  constructor(message: string, status: number, payload: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

type ApiErrorPayload = {
  detail?: unknown;
  message?: unknown;
  error?: unknown;
};

type ValidationIssue = {
  loc?: unknown;
  msg?: unknown;
};

const PUBLIC_API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const INTERNAL_API_BASE_URL = process.env.API_BASE_URL_INTERNAL ?? PUBLIC_API_BASE_URL;

const DIRECT_ERROR_MESSAGES: Record<string, string> = {
  authentication_required: "Connectez-vous pour acceder a cette page.",
  forbidden: "Vous n'avez pas les droits necessaires pour cette action.",
  plan_upgrade_required: "Votre plan actuel ne permet pas cette fonctionnalite.",
  whatsapp_plan_upgrade_required: "WhatsApp est disponible a partir du plan Investisseur.",
  admin_required: "Cette zone est reservee aux administrateurs.",
  auth_unavailable: "Le service de connexion est indisponible pour le moment.",
  auth_upstream_unreachable: "Impossible de joindre le service de connexion pour le moment.",
  auth_invalid_response: "Le service de connexion a renvoye une reponse invalide.",
  auth_rejected: "La demande de connexion a ete refusee. Verifiez vos informations et reessayez.",
  session_issue_failed: "La connexion a reussi mais la session n'a pas pu etre ouverte. Reessayez.",
  service_secret_invalid: "Authentification invalide.",
  billing_provider_unavailable: "Le service de paiement est temporairement indisponible.",
  billing_provider_unreachable: "Impossible de joindre le service de paiement pour le moment.",
  billing_provider_invalid_response: "Le provider de paiement a renvoye une reponse invalide.",
  billing_provider_rejected: "Le provider de paiement a refuse la demande. Reessayez dans quelques instants.",
  billing_plan_unavailable: "Ce plan n'est pas disponible pour une souscription en ligne.",
  billing_contact_required: "Cette offre n'est pas encore ouverte en souscription autonome.",
  billing_plan_already_active: "Ce plan est deja actif sur votre compte.",
  billing_subscription_not_cancelable: "Aucun abonnement payant actif n'est disponible pour une résiliation.",
  billing_subscription_not_reactivatable: "Aucune résiliation programmée n'est disponible à annuler.",
  billing_subscription_sync_failed: "La synchronisation de l'abonnement a échoué. Rechargez la page et réessayez.",
  analysis_quota_exhausted: "Vos 3 analyses gratuites sont deja utilisees. Passez au plan Investisseur pour continuer.",
  llm_budget_exceeded: "Le plafond de coût de l'analyse a été atteint. La seconde opinion a été désactivée pour éviter un surcoût.",
  llm_second_opinion_blocked_by_budget: "La seconde opinion a été désactivée pour rester dans le budget du profil.",
};

function trimTrailingSlash(value: string): string {
  if (value.length > 1 && value.endsWith("/")) {
    return value.slice(0, -1);
  }
  return value;
}

function resolveApiBaseUrl(): string {
  const target = typeof window === "undefined" ? INTERNAL_API_BASE_URL : PUBLIC_API_BASE_URL;
  return trimTrailingSlash(target);
}

export function buildUrl(path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://")) {
    return path;
  }
  return `${resolveApiBaseUrl()}${path}`;
}

function shouldSetJsonContentType(body: BodyInit | null | undefined): boolean {
  if (body == null) {
    return false;
  }
  if (typeof FormData !== "undefined" && body instanceof FormData) {
    return false;
  }
  return true;
}

function formatFieldLabel(field: string): string {
  switch (field) {
    case "email":
      return "l'adresse e-mail";
    case "password":
      return "le mot de passe";
    case "full_name":
      return "le nom complet";
    default:
      return "ce champ";
  }
}

function translateValidationMessage(field: string, message: string): string | null {
  const normalized = message.trim();
  const lower = normalized.toLowerCase();

  if (field === "email") {
    if (lower.includes("valid email") || lower.includes("value is not a valid email")) {
      return "L'adresse e-mail est invalide.";
    }
    if (lower.includes("field required")) {
      return "Veuillez renseigner votre adresse e-mail.";
    }
  }

  if (field === "password") {
    if (lower.includes("at least") || lower.includes("too short")) {
      return "Le mot de passe doit contenir au moins 8 caracteres.";
    }
    if (lower.includes("field required")) {
      return "Veuillez renseigner votre mot de passe.";
    }
  }

  if (field === "full_name") {
    if (lower.includes("at least") || lower.includes("too short")) {
      return "Le nom complet doit contenir au moins 2 caracteres.";
    }
    if (lower.includes("field required")) {
      return "Veuillez renseigner votre nom complet.";
    }
  }

  if (lower.includes("field required")) {
    return `Veuillez renseigner ${formatFieldLabel(field)}.`;
  }

  return null;
}

function mapKnownMessage(value: string): string | null {
  const normalized = value.trim();
  if (!normalized) {
    return null;
  }

  const lower = normalized.toLowerCase();
  if (DIRECT_ERROR_MESSAGES[lower]) {
    return DIRECT_ERROR_MESSAGES[lower];
  }

  if (lower.includes("invalid login credentials")) {
    return "E-mail ou mot de passe incorrect.";
  }
  if (lower.includes("email not confirmed")) {
    return "Confirmez votre adresse e-mail avant de vous connecter.";
  }
  if (lower.includes("user already registered")) {
    return "Un compte existe deja avec cette adresse e-mail.";
  }
  if (lower.includes("password should be at least") || lower.includes("password is too short")) {
    return "Le mot de passe doit contenir au moins 8 caracteres.";
  }
  if (lower.includes("unable to validate email address") || lower.includes("valid email") || lower.includes("invalid email")) {
    return "L'adresse e-mail est invalide.";
  }
  if (lower.includes("signup is disabled")) {
    return "La creation de compte est temporairement indisponible.";
  }
  if (lower.includes("email rate limit exceeded") || lower.includes("rate limit")) {
    return "Trop de tentatives. Attendez quelques minutes avant de reessayer.";
  }
  if (lower.includes("supabase auth is not configured") || lower.includes("auth provider response") || lower.includes("auth provider")) {
    return "Le service de connexion est indisponible pour le moment.";
  }
  if (lower.includes("unable to reach the auth provider")) {
    return "Impossible de joindre le service de connexion pour le moment.";
  }

  return null;
}

function toUserMessage(value: string): string {
  return mapKnownMessage(value) ?? value.trim();
}

function extractValidationMessage(detail: unknown): string | null {
  if (!Array.isArray(detail) || detail.length === 0) {
    return null;
  }

  const firstIssue = detail[0] as ValidationIssue;
  const field = Array.isArray(firstIssue.loc)
    ? String(firstIssue.loc[firstIssue.loc.length - 1] ?? "")
    : "";
  const message = typeof firstIssue.msg === "string" ? firstIssue.msg.trim() : "";

  if (!message) {
    return null;
  }

  return translateValidationMessage(field, message) ?? toUserMessage(message);
}

function extractErrorMessage(payload: unknown, status: number, statusText: string, fallbackText: string): string {
  if (payload && typeof payload === "object") {
    const data = payload as ApiErrorPayload;
    const validationMessage = extractValidationMessage(data.detail);
    if (validationMessage) {
      return validationMessage;
    }

    if (typeof data.detail === "string" && data.detail.trim()) {
      return toUserMessage(data.detail);
    }

    if (data.detail && typeof data.detail === "object") {
      const detail = data.detail as { message?: unknown; error?: unknown };
      if (typeof detail.message === "string" && detail.message.trim()) {
        return toUserMessage(detail.message);
      }
      if (typeof detail.error === "string" && detail.error.trim()) {
        return toUserMessage(detail.error);
      }
    }

    if (typeof data.message === "string" && data.message.trim()) {
      return toUserMessage(data.message);
    }
    if (typeof data.error === "string" && data.error.trim()) {
      return toUserMessage(data.error);
    }
  }

  if (typeof payload === "string") {
    const trimmed = payload.trim();
    if (trimmed && !trimmed.startsWith("{") && !trimmed.startsWith("[")) {
      return toUserMessage(trimmed);
    }
  }

  const safeFallback = fallbackText.trim();
  if (safeFallback && !safeFallback.startsWith("{") && !safeFallback.startsWith("[")) {
    return toUserMessage(safeFallback);
  }

  if (status === 401) {
    return "Acces refuse. Verifiez vos informations et reessayez.";
  }
  if (status === 403) {
    return "Vous n'avez pas les droits necessaires pour cette action.";
  }
  if (status >= 500) {
    return "Le service est temporairement indisponible. Reessayez dans un instant.";
  }

  return `API ${status} ${statusText}`;
}

export function getApiErrorMessage(error: unknown, fallback = "Une erreur est survenue."): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof TypeError || (error instanceof Error && /fetch/i.test(error.message))) {
    return "Impossible de joindre le serveur. Verifiez votre connexion et reessayez.";
  }
  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }
  return fallback;
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
  options?: ApiRequestOptions,
): Promise<T> {
  const headers = new Headers(init.headers ?? {});
  if (shouldSetJsonContentType(init.body) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (options?.cookieHeader) {
    headers.set("Cookie", options.cookieHeader);
  }

  const response = await fetch(buildUrl(path), {
    ...init,
    headers,
    cache: "no-store",
    credentials: "include",
  });

  if (!response.ok) {
    const rawText = await response.text();
    let payload: unknown = rawText;
    if (rawText) {
      try {
        payload = JSON.parse(rawText) as unknown;
      } catch {
        payload = rawText;
      }
    }

    throw new ApiError(
      extractErrorMessage(payload, response.status, response.statusText, rawText),
      response.status,
      payload,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
