import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { getAuthSession, type AuthSession } from "@/lib/auth";
import { buildPageDeniedUrl, hasPageAccess, type PageAccessKey } from "@/lib/access-control";

const SESSION_COOKIE_NAME = process.env.NEXT_PUBLIC_APP_SESSION_COOKIE_NAME ?? "brvm_session";

function buildLoginUrl(nextPath: string, reason: string): string {
  const params = new URLSearchParams({
    next: nextPath,
    reason,
  });
  return `/connexion?${params.toString()}`;
}

export function getAppSessionCookieName(): string {
  return SESSION_COOKIE_NAME;
}

export function getServerCookieHeader(): string {
  const store = cookies();
  return store
    .getAll()
    .map(({ name, value }) => `${name}=${value}`)
    .join("; ");
}

export async function getCurrentServerSession(): Promise<AuthSession> {
  const store = cookies();
  if (!store.get(SESSION_COOKIE_NAME)?.value) {
    return {
      authenticated: false,
      user: null,
      preferences: null,
      message: null,
    };
  }
  return getAuthSession({ cookieHeader: getServerCookieHeader() });
}

export async function requireCurrentServerSession(nextPath = "/app"): Promise<AuthSession> {
  const hasSessionCookie = Boolean(cookies().get(SESSION_COOKIE_NAME)?.value);
  const session = await getCurrentServerSession();
  if (!session.authenticated || !session.user) {
    redirect(buildLoginUrl(nextPath, hasSessionCookie ? "session_expired" : "auth_required"));
  }
  return session;
}

export async function requireCurrentServerRole(role: string, nextPath = "/app"): Promise<AuthSession> {
  const session = await requireCurrentServerSession(nextPath);
  if (!session.user?.roles.includes(role)) {
    redirect("/app");
  }
  return session;
}

export async function requireCurrentServerPageAccess(pageKey: PageAccessKey, nextPath: string): Promise<AuthSession> {
  const session = await requireCurrentServerSession(nextPath);
  if (!hasPageAccess(session.user, pageKey)) {
    redirect(buildPageDeniedUrl(pageKey, nextPath));
  }
  return session;
}
