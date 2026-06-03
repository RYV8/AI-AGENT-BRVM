"use client";

import { useEffect, useState, type FormEvent } from "react";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { signup } from "@/lib/auth";
import { getApiErrorMessage } from "@/lib/http";

function resolveNextPath(value: string | null): string {
  if (!value || !value.startsWith("/") || value.startsWith("//")) {
    return "/app";
  }
  return value;
}

export function SignupForm({ nextPath: rawNextPath }: { nextPath?: string | null }) {
  const router = useRouter();
  const nextPath = resolveNextPath(rawNextPath ?? null);

  const [isHydrated, setIsHydrated] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  useEffect(() => {
    setIsHydrated(true);
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isHydrated) {
      return;
    }

    const formData = new FormData(event.currentTarget);
    const fullName = String(formData.get("full_name") ?? "").trim();
    const email = String(formData.get("email") ?? "").trim();
    const password = String(formData.get("password") ?? "");

    setPending(true);
    setError(null);
    setInfo(null);

    try {
      const session = await signup({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
      });
      if (session.authenticated) {
        router.replace(nextPath);
        router.refresh();
        return;
      }
      if (session.message === "verification_email_sent") {
        setInfo("Compte cree. Verifiez votre e-mail pour activer la session.");
        return;
      }
      setError("Le compte a ete cree mais la session n'a pas pu etre ouverte.");
    } catch (currentError) {
      setError(getApiErrorMessage(currentError, "Creation de compte impossible. Verifiez vos informations et reessayez."));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mt-6 space-y-4">
      <div className="rounded-md border border-primary/20 bg-primary/5 p-3 text-sm text-foreground/85">
        A l'inscription, vous recevez 3 analyses gratuites pour tester la plateforme avant de choisir un plan payant.
      </div>
      <form className="space-y-4" onSubmit={handleSubmit}>
        <div>
          <Label htmlFor="signup-name">Nom complet</Label>
          <Input
            id="signup-name"
            name="full_name"
            autoComplete="name"
            placeholder="Awa Diop"
            className="mt-1"
            minLength={2}
            required
          />
        </div>
        <div>
          <Label htmlFor="signup-email">E-mail</Label>
          <Input
            id="signup-email"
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
          <Label htmlFor="signup-password">Mot de passe</Label>
          <Input
            id="signup-password"
            name="password"
            type="password"
            autoComplete="new-password"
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
          {pending ? "Creation..." : "Creer mon compte"}
        </Button>
      </form>

      <div className="text-center text-xs text-muted-foreground">
        Deja un compte ?{" "}
        <Link href="/connexion" className="text-primary hover:underline">
          Se connecter
        </Link>
      </div>

      <p className="rounded-md bg-muted/60 p-3 text-center text-[11px] text-muted-foreground">
        La session applicative est stockee dans un cookie HttpOnly gere par le backend, jamais dans le stockage navigateur.
      </p>
    </div>
  );
}
