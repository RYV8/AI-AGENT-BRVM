import Link from "next/link";
import type { Metadata } from "next";
import { ArrowLeft, ArrowRight, BadgeCheck, BookOpen, Clock3, Download, PlayCircle } from "lucide-react";

import { AcademyCourseCover } from "@/components/brvm/AcademyCourseCover";
import { Button } from "@/components/ui/button";
import { getAcademyCourseCoverUrl } from "@/lib/academy-covers";
import { getAcademyCourse } from "@/lib/api";
import { academyStatusLabel, buildAcademyResourceHref, formatDurationMinutes, getAcademyCourseSupportPdfUrl, isAcademySupportHref } from "@/lib/academy";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

type CoursePageProps = {
  params: { courseSlug: string };
};

export async function generateMetadata({ params }: CoursePageProps): Promise<Metadata> {
  const { courseSlug } = params;
  return {
    title: `Cours ${courseSlug} - Academie BRVM`,
  };
}

export default async function AcademyCoursePage({ params }: CoursePageProps) {
  const { courseSlug } = params;
  await requireCurrentServerPageAccess("app.academy_course", `/app/academie/${courseSlug}`);
  const data = await getAcademyCourse(courseSlug, { cookieHeader: getServerCookieHeader() });
  const validationResources = data.lessons.flatMap((lesson) =>
    lesson.resources
      .filter((resource) => resource.is_validation_resource)
      .map((resource) => ({
        ...resource,
        lesson_title: lesson.title,
      })),
  );
  const supportPdfUrl = getAcademyCourseSupportPdfUrl(data.course.slug);

  return (
    <>
      <div className="border-b bg-card px-4 py-5 sm:px-6">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <Link href="/app/academie" className="inline-flex items-center gap-2 text-sm text-primary hover:underline">
              <ArrowLeft className="h-4 w-4" /> Retour au tableau de bord
            </Link>
            <div className="mt-3 text-xs font-semibold uppercase tracking-[0.18em] text-primary">{data.track.title}</div>
            <h1 className="font-display mt-2 text-3xl font-semibold">{data.course.title}</h1>
            <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted-foreground">{data.course.description}</p>
          </div>

          <div className="rounded-2xl border bg-secondary/35 px-4 py-3 text-sm text-muted-foreground">
            <div>{academyStatusLabel(data.course.status)}</div>
            <div>{data.course.progress_percent}% complete</div>
            <div>{formatDurationMinutes(data.course.estimated_duration_minutes)}</div>
            <div>{data.course.validation_resource_count} validation{data.course.validation_resource_count > 1 ? "s" : ""}</div>
          </div>
        </div>
      </div>

      <div className="grid gap-6 p-4 sm:p-6 xl:grid-cols-[1.6fr_0.9fr]">
        <section className="space-y-6">
          <AcademyCourseCover
            coverImageUrl={data.course.cover_image_url ?? getAcademyCourseCoverUrl(data.course.slug)}
            title={data.course.title}
            subtitle={data.track.title}
            priority
          />

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Vue du cours</div>
            <p className="mt-4 text-sm leading-7 text-foreground/90">{data.course.overview}</p>

            <div className="mt-6 h-2 overflow-hidden rounded-full bg-muted">
              <div className="gradient-hero h-full" style={{ width: `${Math.max(4, data.course.progress_percent)}%` }} />
            </div>

            <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1">
                <BookOpen className="h-3.5 w-3.5" /> {data.course.lesson_count} lecons
              </span>
              <span className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1">
                <Clock3 className="h-3.5 w-3.5" /> {formatDurationMinutes(data.course.estimated_duration_minutes)}
              </span>
            </div>

            <div className="mt-6 flex flex-wrap gap-3">
              {data.next_lesson_slug ? (
                <Button asChild>
                  <Link href={`/app/academie/${data.course.slug}/${data.next_lesson_slug}`}>
                    <PlayCircle className="h-4 w-4" /> Continuer le cours
                  </Link>
                </Button>
              ) : null}
              {supportPdfUrl ? (
                <Button asChild variant="outline">
                  <a href={supportPdfUrl} target="_blank" rel="noreferrer">
                    <Download className="h-4 w-4" /> Support PDF pilote
                  </a>
                </Button>
              ) : null}
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Plan du cours</div>
            <div className="mt-5 space-y-4">
              {data.lessons.map((lesson, index) => {
                const canContinue = lesson.progress?.status === "in_progress" || lesson.progress?.status === "completed" || index === 0 || data.lessons[index - 1]?.progress?.status === "completed";
                const validationCount = lesson.resources.filter((resource) => resource.is_validation_resource).length;

                return (
                  <div key={lesson.id} className="rounded-2xl border bg-background p-5">
                    <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-wider text-primary">
                          Lecon {index + 1} · {academyStatusLabel(lesson.progress?.status ?? "not_started")}
                        </div>
                        <h2 className="font-display mt-2 text-xl font-semibold">{lesson.title}</h2>
                        <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{lesson.summary}</p>
                      </div>

                      <div className="rounded-2xl bg-secondary/45 px-3 py-2 text-xs text-muted-foreground">
                        <div>{formatDurationMinutes(lesson.estimated_duration_minutes)}</div>
                        <div>{lesson.resource_count} ressources</div>
                        <div>{validationCount} validation{validationCount > 1 ? "s" : ""}</div>
                        <div>{lesson.progress?.completion_percent ?? 0}%</div>
                      </div>
                    </div>

                    <div className="mt-4 h-2 overflow-hidden rounded-full bg-muted">
                      <div
                        className="gradient-hero h-full"
                        style={{ width: `${Math.max(lesson.progress?.completion_percent ?? 0, lesson.progress?.completion_percent ? 6 : 0)}%` }}
                      />
                    </div>

                    <div className="mt-5 flex gap-3">
                      <Button asChild>
                        <Link href={`/app/academie/${data.course.slug}/${lesson.slug}`}>
                          {canContinue ? "Ouvrir la lecon" : "Voir la lecon"} <ArrowRight className="h-4 w-4" />
                        </Link>
                      </Button>
                    </div>
              </div>
            );
          })}
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Tests et validation</div>
            {validationResources.length > 0 ? (
              <div className="mt-5 grid gap-4 sm:grid-cols-2">
                {validationResources.map((resource) => (
                  <a
                    key={resource.id}
                    href={buildAcademyResourceHref(resource.url, resource.title, resource.description)}
                    target={isAcademySupportHref(resource.url) ? undefined : "_blank"}
                    rel={isAcademySupportHref(resource.url) ? undefined : "noreferrer"}
                    className="rounded-2xl border bg-background p-4 transition-colors hover:bg-secondary/30"
                  >
                    <div className="flex items-start gap-3">
                      <BadgeCheck className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-wider text-primary">Validation</div>
                        <div className="mt-1 font-medium text-foreground">{resource.title}</div>
                        <div className="mt-1 text-xs text-muted-foreground">{resource.lesson_title}</div>
                      </div>
                    </div>
                  </a>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-sm text-muted-foreground">Aucune ressource de validation pour ce cours.</p>
            )}
          </div>
        </section>

        <aside className="space-y-6">
          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Resume</div>
            <div className="mt-4 space-y-4 text-sm text-muted-foreground">
              <div className="rounded-2xl border bg-secondary/35 p-4">
                <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Parcours</div>
                <div className="mt-2 font-medium text-foreground">{data.track.title}</div>
              </div>
              <div className="rounded-2xl border bg-secondary/35 p-4">
                <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Progression</div>
                <div className="font-display mt-2 text-3xl font-semibold text-foreground">{data.course.progress_percent}%</div>
              </div>
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Sequence</div>
            <ol className="mt-4 space-y-3 text-sm">
              {data.lessons.map((lesson, index) => (
                <li key={lesson.id} className="flex gap-3 rounded-2xl border bg-secondary/25 p-4">
                  <span className="font-display text-lg font-semibold text-primary">{index + 1}</span>
                  <div>
                    <div className="font-medium text-foreground">{lesson.title}</div>
                    <div className="mt-1 text-muted-foreground">{lesson.progress?.completion_percent ?? 0}% complete</div>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </aside>
      </div>
    </>
  );
}
