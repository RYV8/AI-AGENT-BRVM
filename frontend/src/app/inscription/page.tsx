import type { Metadata } from "next";

import { SignupForm } from "@/components/auth/SignupForm";
import { PublicLayout } from "@/components/brvm/PublicLayout";

export const metadata: Metadata = {
  title: "Creer un compte - BRVM Insight",
  description: "Creez votre compte BRVM Insight, recevez 3 analyses gratuites et accedez a la console d'analyse.",
};

type SignupPageProps = {
  searchParams?: {
    next?: string | string[];
  };
};

export default function SignupPage({ searchParams }: SignupPageProps) {
  const nextPath = Array.isArray(searchParams?.next) ? searchParams?.next[0] : searchParams?.next;

  return (
    <PublicLayout>
      <section className="mx-auto max-w-md px-4 py-16 sm:px-6">
        <div className="rounded-2xl border bg-card p-8 shadow-card">
          <h1 className="font-display text-2xl font-semibold">Creer un compte</h1>
          <p className="mt-1 text-sm text-muted-foreground">Accedez au plan Decouverte avec 3 analyses gratuites, puis ouvrez votre console BRVM Insight.</p>
          <SignupForm nextPath={nextPath ?? null} />
        </div>
      </section>
    </PublicLayout>
  );
}
