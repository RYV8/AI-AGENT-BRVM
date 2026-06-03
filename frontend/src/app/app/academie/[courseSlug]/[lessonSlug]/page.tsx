import Link from "next/link";
import type { Metadata } from "next";
import { ArrowLeft, ArrowRight, BadgeCheck, CheckCircle2, Clock3, Download, ExternalLink, PlayCircle } from "lucide-react";

import { completeLessonAction, markLessonInProgressAction } from "@/app/app/academie/actions";
import { AcademyMarkdown } from "@/components/brvm/AcademyMarkdown";
import { AcademyCourseCover } from "@/components/brvm/AcademyCourseCover";
import { AcademyLessonRecap } from "@/components/brvm/AcademyLessonRecap";
import { Button } from "@/components/ui/button";
import { getAcademyLessonCoverUrl } from "@/lib/academy-covers";
import { getAcademyLesson } from "@/lib/api";
import { academyResourceLabel, academyStatusLabel, buildAcademyResourceHref, formatDurationMinutes, isAcademySupportHref } from "@/lib/academy";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

type LessonPageProps = {
  params: { courseSlug: string; lessonSlug: string };
};

export async function generateMetadata({ params }: LessonPageProps): Promise<Metadata> {
  const { lessonSlug } = params;
  return {
    title: `Lecon ${lessonSlug} - Academie BRVM`,
  };
}

export default async function AcademyLessonPage({ params }: LessonPageProps) {
  const { courseSlug, lessonSlug } = params;
  await requireCurrentServerPageAccess("app.academy_lesson", `/app/academie/${courseSlug}/${lessonSlug}`);
  const data = await getAcademyLesson(courseSlug, lessonSlug, { cookieHeader: getServerCookieHeader() });
  const levelSlug = data.track.slug as "debutant" | "intermediaire" | "expert";
  const lessonProgress = data.lesson_progress ?? data.lesson.progress;
  const isCompleted = lessonProgress?.status === "completed" || (lessonProgress?.completion_percent ?? 0) >= 100;
  const validationResources = data.resources.filter((resource) => resource.is_validation_resource);

  return (
    <>
      <div className="border-b bg-card px-4 py-5 sm:px-6">
        <Link href={`/app/academie/${data.course.slug}`} className="inline-flex items-center gap-2 text-sm text-primary hover:underline">
          <ArrowLeft className="h-4 w-4" /> Retour au cours
        </Link>

        <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">{data.track.title}</div>
            <h1 className="font-display mt-2 text-3xl font-semibold">{data.lesson.title}</h1>
            <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted-foreground">{data.lesson.summary}</p>
          </div>

          <div className="rounded-2xl border bg-secondary/35 px-4 py-3 text-sm text-muted-foreground">
            <div>{academyStatusLabel(lessonProgress?.status ?? "not_started")}</div>
            <div>{lessonProgress?.completion_percent ?? 0}% complete</div>
            <div>{formatDurationMinutes(data.lesson.estimated_duration_minutes)}</div>
          </div>
        </div>
      </div>

      <div className="grid gap-6 p-4 sm:p-6 xl:grid-cols-[1.55fr_0.95fr]">
        <section className="space-y-6">
          <AcademyCourseCover
            coverImageUrl={getAcademyLessonCoverUrl(data.lesson.slug) ?? data.course.cover_image_url}
            title={data.lesson.title}
            subtitle={data.course.title}
            priority
          />

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1">
                <Clock3 className="h-3.5 w-3.5" /> {formatDurationMinutes(data.lesson.estimated_duration_minutes)}
              </span>
              <span className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1">
                <PlayCircle className="h-3.5 w-3.5" /> {data.resources.length} ressources
              </span>
            </div>

            <div className="mt-6">
              <AcademyMarkdown content={data.content_markdown} />
            </div>
          </div>

          <AcademyLessonRecap levelSlug={levelSlug} lessonTitle={data.lesson.title} lessonSummary={data.lesson.summary} />

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Ressources</div>
            <div className="mt-5 space-y-4">
              {data.resources.map((resource) => (
                <a
                  key={resource.id}
                  href={buildAcademyResourceHref(resource.url, resource.title, resource.description)}
                  target={isAcademySupportHref(resource.url) ? undefined : "_blank"}
                  rel={isAcademySupportHref(resource.url) ? undefined : "noreferrer"}
                  className="block rounded-2xl border bg-background p-5 transition-colors hover:bg-secondary/30"
                >
                  <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                    <div>
                      <div className="text-xs font-semibold uppercase tracking-wider text-primary">
                        {academyResourceLabel(resource.resource_type)}
                      </div>
                      <h2 className="font-display mt-2 text-xl font-semibold">{resource.title}</h2>
                      {resource.description ? (
                        <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{resource.description}</p>
                      ) : null}
                    </div>

                    <div className="flex shrink-0 items-center gap-2 text-sm text-primary">
                      {resource.is_downloadable ? <Download className="h-4 w-4" /> : <ExternalLink className="h-4 w-4" />}
                      Ouvrir
                    </div>
                  </div>
                </a>
              ))}
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Tests et validation</div>
            {validationResources.length > 0 ? (
              <div className="mt-5 space-y-3">
                {validationResources.map((resource) => (
                  <a
                    key={resource.id}
                    href={buildAcademyResourceHref(resource.url, resource.title, resource.description)}
                    target={isAcademySupportHref(resource.url) ? undefined : "_blank"}
                    rel={isAcademySupportHref(resource.url) ? undefined : "noreferrer"}
                    className="flex items-start gap-3 rounded-2xl border bg-background p-4 transition-colors hover:bg-secondary/30"
                  >
                    <BadgeCheck className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    <div>
                      <div className="text-xs font-semibold uppercase tracking-wider text-primary">Validation</div>
                      <div className="mt-1 font-medium text-foreground">{resource.title}</div>
                      {resource.description ? <div className="mt-1 text-xs text-muted-foreground">{resource.description}</div> : null}
                    </div>
                  </a>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-sm text-muted-foreground">Aucune ressource de validation pour cette leçon.</p>
            )}
          </div>
        </section>

        <aside className="space-y-6">
          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Actions</div>

            <form action={markLessonInProgressAction} className="mt-5">
              <input type="hidden" name="lesson_id" value={data.lesson.id} />
              <input type="hidden" name="course_slug" value={data.course.slug} />
              <input type="hidden" name="lesson_slug" value={data.lesson.slug} />
              <Button type="submit" variant="outline" className="w-full justify-start">
                <PlayCircle className="h-4 w-4" /> Marquer comme en cours
              </Button>
            </form>

            <form action={completeLessonAction} className="mt-3">
              <input type="hidden" name="lesson_id" value={data.lesson.id} />
              <input type="hidden" name="course_slug" value={data.course.slug} />
              <input type="hidden" name="lesson_slug" value={data.lesson.slug} />
              <Button type="submit" className="w-full justify-start">
                <CheckCircle2 className="h-4 w-4" /> {isCompleted ? "Lecon terminee" : "Valider cette lecon"}
              </Button>
            </form>

            <div className="mt-5 rounded-2xl border bg-secondary/35 p-4 text-sm text-muted-foreground">
              <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Progression</div>
              <div className="font-display mt-2 text-3xl font-semibold text-foreground">{lessonProgress?.completion_percent ?? 0}%</div>
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Navigation du cours</div>
            <ol className="mt-4 space-y-3">
              {data.lesson_navigation.map((lesson, index) => {
                const active = lesson.id === data.lesson.id;
                return (
                  <li key={lesson.id} className={`rounded-2xl border p-4 ${active ? "bg-secondary/45" : "bg-background"}`}>
                    <div className="flex gap-3">
                      <span className="font-display text-lg font-semibold text-primary">{index + 1}</span>
                      <div className="min-w-0">
                        <div className="font-medium text-foreground">{lesson.title}</div>
                        <div className="mt-1 text-xs text-muted-foreground">{lesson.progress?.completion_percent ?? 0}% complete</div>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ol>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="flex flex-col gap-3">
              {data.previous_lesson_slug ? (
                <Button asChild variant="outline" className="justify-start">
                  <Link href={`/app/academie/${data.course.slug}/${data.previous_lesson_slug}`}>
                    <ArrowLeft className="h-4 w-4" /> Lecon precedente
                  </Link>
                </Button>
              ) : null}
              {data.next_lesson_slug ? (
                <Button asChild className="justify-start">
                  <Link href={`/app/academie/${data.course.slug}/${data.next_lesson_slug}`}>
                    Lecon suivante <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              ) : (
                <Button asChild className="justify-start">
                  <Link href={`/app/academie/${data.course.slug}`}>
                    Revenir au cours <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              )}
            </div>
          </div>
        </aside>
      </div>
    </>
  );
}
