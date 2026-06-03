import Link from "next/link";
import type { Metadata } from "next";
import { ArrowLeft, LockKeyhole, ShieldAlert } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  formatPlanLabel,
  getPageDeniedState,
  isPageAccessKey,
  type PageAccessKey,
} from "@/lib/access-control";
import { requireCurrentServerSession } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Acces refuse - BRVM Insight",
};

type AccessDeniedPageProps = {
  searchParams?: {
    resource?: string | string[];
    next?: string | string[];
  };
};

function readParam(value: string | string[] | undefined): string | null {
  if (Array.isArray(value)) {
    return value[0] ?? null;
  }
  return value ?? null;
}

export default async function AccessDeniedPage({ searchParams }: AccessDeniedPageProps) {
  const session = await requireCurrentServerSession("/app/acces-refuse");
  const resourceParam = readParam(searchParams?.resource);
  const nextPath = readParam(searchParams?.next) ?? "/app";
  const resourceKey: PageAccessKey = resourceParam && isPageAccessKey(resourceParam) ? resourceParam : "app.console";
  const denied = getPageDeniedState(resourceKey, session.user!);

  return (
    <div className="mx-auto flex min-h-[70vh] w-full max-w-3xl items-center px-4 py-10 sm:px-6">
      <div className="w-full rounded-3xl border bg-card p-8 shadow-card">
        <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
          <ShieldAlert className="h-3.5 w-3.5" /> Controle d'acces
        </div>

        <h1 className="font-display mt-5 text-3xl font-semibold">{denied.title}</h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted-foreground">{denied.message}</p>

        <div className="mt-6 rounded-2xl border bg-secondary/35 p-4 text-sm text-muted-foreground">
          <div className="flex items-start gap-3">
            <LockKeyhole className="mt-0.5 h-4 w-4 text-primary" />
            <div>
              <div className="font-medium text-foreground">Session active</div>
              <div className="mt-1">Plan actuel: {formatPlanLabel(session.user?.plan_code)}</div>
              <div className="mt-1">Roles: {session.user?.roles.join(", ")}</div>
            </div>
          </div>
        </div>

        <div className="mt-7 flex flex-wrap gap-3">
          <Button asChild>
            <Link href={denied.ctaHref}>{denied.ctaLabel}</Link>
          </Button>
          <Button asChild variant="outline">
            <Link href={nextPath}>
              <ArrowLeft className="h-4 w-4" /> Revenir
            </Link>
          </Button>
        </div>
      </div>
    </div>
  );
}
