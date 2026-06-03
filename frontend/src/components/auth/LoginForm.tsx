"use client";

import { useEffect, useState, type FormEvent } from "react";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { login, requestPasswordReset } from "@/lib/auth";
import { getApiErrorMessage } from "@/lib/http";

function resolveNextPath(value: string | null): string {
  if (!value || !value.startsWith("/") || value.startsWith("//")) {
    return "/app";
  }
  return value;
}

export function LoginForm({
  nextPath: rawNextPath,
  initialInfo = null,
}: {
  nextPath?: string | null;
  initialInfo?: string | null;
}) {
  const router = useRouter();
  const nextPath = resolveNextPath(rawNextPath ?? null);

  const [isHydrated, setIsHydrated] = useState(false);
  const [pending, setPending] = useState(false);
  const [resetPending, setResetPending] = useState(false);
  const [showReset, setShowReset] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(initialInfo);

  useEffect(() => {
    setIsHydrated(true);
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isHydrated) {
      return;
    }

    const formData = new FormData(event.currentTarget);
    const email = String(formData.get("email") ?? "").trim();
    const password = String(formData.get("password") ?? "");

    setPending(true);
    setError(null);
    setInfo(null);

    try {
      const session = await login({ email: email.trim(), password });
      if (session.authenticated) {
        router.replace(nextPath);
        router.refresh();
        return;
      }
      if (session.message === "verification_email_sent") {
        setInfo("Confirmez votre adresse e-mail avant de vous connecter.");
        return;
      }
      setError("La session n'a pas pu etre etablie.");
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Connexion impossible. Verifiez vos informations et reessayez."));
    } finally {
      setPending(false);
    }
  }

  async function handlePasswordReset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isHydrated) {
      return;
    }

    const formData = new FormData(event.currentTarget);
    const email = String(formData.get("email") ?? "").trim();

    setResetPending(true);
    setError(null);
    setInfo(null);

    try {
      await requestPasswordReset({ email: email.trim() });
      setInfo("Si le compte existe, un e-mail de reinitialisation a ete envoye.");
      setShowReset(false);
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Impossible d'envoyer l'e-mail de reinitialisation."));
    } finally {
      setResetPending(false);
    }
  }

  return (
    <div className="mt-6 space-y-4">
      <form className="space-y-4" onSubmit={handleSubmit}>
        <div>
          <Label htmlFor="login-email">E-mail</Label>
          <Input
            id="login-email"
            name="email"
            type="email"
            autoComplete="email"
            placeholder="vous@exemple.com"
            className="mt-1"
            spellCheck={false}
            autoCapitalize="none"
            required
          />
        </div>
        <div>
          <Label htmlFor="login-password">Mot de passe</Label>
          <Input
            id="login-password"
            name="password"
            type="password"
            autoComplete="current-password"
            placeholder="••••••••"
            className="mt-1"
            minLength={8}
            required
          />
        </div>

        {error ? (
          <p aria-live="polite" className="rounded-md border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive">
            {error}
          </p>
        ) : null}
        {info ? (
          <p aria-live="polite" className="rounded-md border border-primary/20 bg-primary/5 p-3 text-sm text-foreground/85">
            {info}
          </p>
        ) : null}

        <Button type="submit" className="w-full" variant="heroGradient" disabled={pending || !isHydrated}>
          {pending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          {pending ? "Connexion..." : "Se connecter"}
        </Button>
      </form>

      <div className="flex items-center justify-between gap-3 text-xs text-muted-foreground">
        <button type="button" className="text-primary hover:underline" onClick={() => setShowReset((current) => !current)}>
          {showReset ? "Annuler" : "Mot de passe oublie ?"}
        </button>
        <span>
          Pas encore de compte ?{" "}
          <Link href="/inscription" className="text-primary hover:underline">
            Creer un compte
          </Link>
        </span>
      </div>

      {showReset ? (
        <form onSubmit={handlePasswordReset} className="rounded-md border bg-muted/30 p-4">
          <div className="text-sm font-medium text-foreground">Reinitialiser le mot de passe</div>
          <p className="mt-1 text-xs text-muted-foreground">
            Utilisez l'adresse e-mail du compte. Aucun detail sensible n'est renvoye au navigateur.
          </p>
          <div className="mt-3">
            <Label htmlFor="reset-email">E-mail</Label>
            <Input
              id="reset-email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="vous@exemple.com"
              className="mt-1"
              spellCheck={false}
              autoCapitalize="none"
              required
            />
          </div>
          <Button type="submit" variant="outline" className="mt-3 w-full" disabled={resetPending || !isHydrated}>
            {resetPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
            {resetPending ? "Envoi..." : "Envoyer le lien de reinitialisation"}
          </Button>
        </form>
      ) : null}
    </div>
  );
}
