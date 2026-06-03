import Link from "next/link";
import type { Metadata } from "next";
import { ArrowLeft, FileText, GraduationCap } from "lucide-react";

import { AcademyMarkdown } from "@/components/brvm/AcademyMarkdown";
import { Button } from "@/components/ui/button";
import { loadAcademySupportDocument } from "@/lib/academy-supports";
import { requireCurrentServerPageAccess } from "@/lib/server-auth";

type SupportPageProps = {
  params: { supportSlug: string };
  searchParams?: {
    title?: string | string[];
    description?: string | string[];
  };
};

function readParam(value: string | string[] | undefined): string | null {
  if (Array.isArray(value)) {
    return value[0] ?? null;
  }
  return value ?? null;
}

export async function generateMetadata({ params, searchParams }: SupportPageProps): Promise<Metadata> {
  const document = await loadAcademySupportDocument(
    params.supportSlug,
    readParam(searchParams?.title),
    readParam(searchParams?.description),
  );

  return {
    title: `${document.title} - Academie BRVM`,
    description: document.description,
  };
}

export default async function AcademySupportPage({ params, searchParams }: SupportPageProps) {
  await requireCurrentServerPageAccess("app.academy_support", "/app/academie");
  const document = await loadAcademySupportDocument(
    params.supportSlug,
    readParam(searchParams?.title),
    readParam(searchParams?.description),
  );

  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:px-6 lg:py-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link href="/app/academie" className="inline-flex items-center gap-2 text-sm text-primary hover:underline">
          <ArrowLeft className="h-4 w-4" /> Retour a l'academie
        </Link>
        <div className="inline-flex items-center gap-2 rounded-full border bg-secondary/35 px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
          <GraduationCap className="h-3.5 w-3.5" /> {document.source_label}
        </div>
      </div>

      <div className="rounded-3xl border bg-card p-6 shadow-card">
        <div className="flex items-start gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-secondary text-primary">
            <FileText className="h-5 w-5" />
          </div>
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Support de cours</div>
            <h1 className="font-display mt-2 text-3xl font-semibold">{document.title}</h1>
            <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted-foreground">{document.description}</p>
          </div>
        </div>

        <div className="mt-6 rounded-2xl border bg-secondary/20 p-4 text-xs text-muted-foreground">
          {document.is_fallback
            ? "Le document source est indisponible. Une version de secours est affichee pour conserver la continuité de la formation."
            : "Document interne de l'academie."
          }
        </div>

        <div className="mt-6">
          <AcademyMarkdown content={document.content} />
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <Button asChild variant="outline">
            <Link href="/app/academie">
              <ArrowLeft className="h-4 w-4" /> Revenir au tableau de bord
            </Link>
          </Button>
        </div>
      </div>
    </div>
  );
}

