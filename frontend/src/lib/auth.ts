import { apiFetch, type ApiRequestOptions } from "@/lib/http";

export type AuthUser = {
  id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  roles: string[];
  plan_code: string;
  email_verified: boolean;
};

export type UserPreferences = {
  risk_profile: string;
  whatsapp_number: string | null;
  whatsapp_confirmed: boolean;
  auto_send: boolean;
  audio_duration: number;
  video_duration: number;
  level: string;
  style: string;
};

export type AuthSession = {
  authenticated: boolean;
  user: AuthUser | null;
  preferences: UserPreferences | null;
  message: string | null;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type SignupPayload = {
  full_name: string;
  email: string;
  password: string;
};

export type PasswordResetPayload = {
  email: string;
};

export type UserPreferencesUpdatePayload = Partial<UserPreferences>;

export async function signup(payload: SignupPayload): Promise<AuthSession> {
  return apiFetch<AuthSession>("/api/v1/auth/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function login(payload: LoginPayload): Promise<AuthSession> {
  return apiFetch<AuthSession>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function logout(options?: ApiRequestOptions): Promise<AuthSession> {
  return apiFetch<AuthSession>("/api/v1/auth/logout", { method: "POST" }, options);
}

export async function requestPasswordReset(payload: PasswordResetPayload): Promise<{ message: string; detail: string | null }> {
  return apiFetch<{ message: string; detail: string | null }>("/api/v1/auth/password/reset", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getAuthSession(options?: ApiRequestOptions): Promise<AuthSession> {
  return apiFetch<AuthSession>("/api/v1/auth/session", {}, options);
}

export async function getAuthPreferences(options?: ApiRequestOptions): Promise<UserPreferences> {
  return apiFetch<UserPreferences>("/api/v1/auth/preferences", {}, options);
}

export async function updateAuthPreferences(
  payload: UserPreferencesUpdatePayload,
  options?: ApiRequestOptions,
): Promise<UserPreferences> {
  return apiFetch<UserPreferences>(
    "/api/v1/auth/preferences",
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
    options,
  );
}
