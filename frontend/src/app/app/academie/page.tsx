import Link from "next/link";
import type { Metadata } from "next";
import { ArrowRight, BookOpen, GraduationCap, PlayCircle, Sparkles, Target } from "lucide-react";

import { AcademyCourseCover } from "@/components/brvm/AcademyCourseCover";
import { AcademyLevelHeader } from "@/components/brvm/AcademyLevelHeader";
import { Button } from "@/components/ui/button";
import { getAcademyTrackCoverUrl, getAcademyCourseCoverUrl } from "@/lib/academy-covers";
import { getAcademyDashboard } from "@/lib/api";
import { academyStatusLabel, formatDurationMinutes, getAcademyInitials } from "@/lib/academy";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Academie - BRVM Insight",
};

function progressTone(value: number) {
  if (value >= 100) return "bg-[color:var(--bull)]";
  if (value > 0) return "bg-[color:var(--gold)]";
  return "bg-muted-foreground/30";
}

export default async function AppAcademyPage() {
  const session = await requireCurrentServerPageAccess("app.academy", "/app/academie");
  const dashboard = await getAcademyDashboard({ cookieHeader: getServerCookieHeader() });
  const totalCourses = dashboard.tracks.reduce((total, track) => total + track.courses.length, 0);
  const hasStartedCourses = dashboard.summary.courses_started > 0;
  const allCoursesCompleted = totalCourses > 0 && dashboard.summary.courses_completed >= totalCourses;
  const canResumeLesson = (dashboard.continue_learning?.progress_percent ?? 0) > 0;
  const profileLabel = session.user?.full_name || session.user?.email || dashboard.user_key;

  return (
    <>
      <div className="border-b bg-card px-4 py-5 sm:px-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Academie BRVM</div>
            <h1 className="font-display mt-2 text-2xl font-semibold">Votre parcours de formation</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Progression protegee par session serveur et reprise de lecture attachee a votre compte.
            </p>
          </div>

          <div className="rounded-2xl border bg-secondary/45 px-4 py-3 text-sm">
            <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Profil actif</div>
            <div className="mt-2 flex items-center gap-3">
              <div className="gradient-hero flex h-10 w-10 items-center justify-center rounded-full text-sm font-semibold text-cream">
                {getAcademyInitials(profileLabel)}
              </div>
              <div>
                <div className="font-medium text-foreground">{profileLabel}</div>
                <div className="text-xs text-muted-foreground">Session securisee par cookie HttpOnly</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="space-y-6 p-4 sm:p-6">
        <section className="grid gap-4 lg:grid-cols-[1.5fr_1fr]">
          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-wider text-primary">
                  <Sparkles className="h-3.5 w-3.5" /> Vue d'ensemble
                </div>
                <h2 className="font-display mt-4 text-2xl font-semibold">Un parcours structure pour investisseur BRVM</h2>
                <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted-foreground">
                  Travaillez les fondations, l'analyse financiere et la discipline de portefeuille dans un ordre logique.
                </p>
              </div>

              <div className="hidden rounded-2xl bg-secondary/55 px-4 py-3 text-right text-sm md:block">
                <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Progression globale</div>
                <div className="font-display mt-2 text-3xl font-semibold">{dashboard.summary.global_progress_percent}%</div>
              </div>
            </div>

            <div className="mt-6 grid gap-4 sm:grid-cols-3">
              {[
                {
                  label: "Cours commences",
                  value: dashboard.summary.courses_started,
                  icon: BookOpen,
                },
                {
                  label: "Cours termines",
                  value: dashboard.summary.courses_completed,
                  icon: GraduationCap,
                },
                {
                  label: "Lecons terminees",
                  value: dashboard.summary.lessons_completed,
                  icon: Target,
                },
              ].map((item) => (
                <div key={item.label} className="rounded-2xl border bg-secondary/35 p-4">
                  <item.icon className="h-5 w-5 text-primary" />
                  <div className="font-display mt-4 text-2xl font-semibold">{item.value}</div>
                  <div className="mt-1 text-sm text-muted-foreground">{item.label}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-3xl border bg-card p-6 shadow-card">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
              {allCoursesCompleted ? "Parcours" : hasStartedCourses ? (canResumeLesson ? "Continuer" : "Prochaine etape") : "Demarrer"}
            </div>
            {dashboard.continue_learning && hasStartedCourses ? (
              <>
                <h2 className="font-display mt-3 text-xl font-semibold">{dashboard.continue_learning.course_title}</h2>
                <p className="mt-2 text-sm text-muted-foreground">{dashboard.continue_learning.lesson_title}</p>
                <div className="mt-5 h-2 overflow-hidden rounded-full bg-muted">
                  <div
                    className="gradient-hero h-full"
                    style={{ width: `${Math.max(4, dashboard.continue_learning.progress_percent)}%` }}
                  />
                </div>
                <div className="mt-2 text-xs text-muted-foreground">
                  {dashboard.continue_learning.progress_percent}% du cours complete
                </div>
                <Button asChild className="mt-6 w-full">
                  <Link href={`/app/academie/${dashboard.continue_learning.course_slug}/${dashboard.continue_learning.lesson_slug}`}>
                    <PlayCircle className="h-4 w-4" /> {canResumeLesson ? "Reprendre la lecon" : "Demarrer la lecon"}
                  </Link>
                </Button>
              </>
            ) : allCoursesCompleted ? (
              <>
                <h2 className="font-display mt-3 text-xl font-semibold">Catalogue complete</h2>
                <p className="mt-2 text-sm text-muted-foreground">
                  Vous avez termine tous les cours publies. Vous pouvez revoir un parcours ou attendre de nouveaux contenus.
                </p>
                <Button asChild className="mt-6 w-full" variant="outline">
                  <Link href="/app/academie">Revoir le catalogue</Link>
                </Button>
              </>
            ) : (
              <>
                <h2 className="font-display mt-3 text-xl font-semibold">Aucun cours demarre</h2>
                <p className="mt-2 text-sm text-muted-foreground">
                  Commencez par le parcours debutant pour poser des bases saines avant de prendre position.
                </p>
                <Button asChild className="mt-6 w-full">
                  <Link href="/app/academie/fondations-brvm">Explorer le premier cours</Link>
                </Button>
              </>
            )}

            <div className="mt-6 border-t pt-5">
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Orientation</div>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                Faites le test de profil pour recevoir un parcours conseille avant d'aller plus loin.
              </p>
              <Button asChild variant="outline" className="mt-4 w-full">
                <Link href="/academie/profil">
                  Faire le test de profil <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
        </section>

        <section className="space-y-4">
          {dashboard.tracks.map((track, trackIndex) => (
            <article key={track.id} className="rounded-3xl border bg-card p-6 shadow-card">
              <AcademyLevelHeader
                coverImageUrl={getAcademyTrackCoverUrl(track.slug)}
                levelLabel={track.level}
                title={track.title}
                description={track.description}
                callout={track.callout}
                courseTitles={track.courses.map((course) => course.title)}
                badgeClassName="bg-secondary text-primary"
                priority={trackIndex === 0}
              />

              <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:max-w-[520px]">
                <div className="rounded-2xl border bg-secondary/35 px-4 py-3 text-sm text-muted-foreground">
                  <div>{track.course_count} cours</div>
                  <div>{formatDurationMinutes(track.total_duration_minutes)} de contenu</div>
                </div>
                <div className="rounded-2xl border bg-secondary/35 px-4 py-3 text-sm text-muted-foreground">
                  <div>Programme</div>
                  <div>{track.courses.reduce((total, course) => total + course.lesson_count, 0)} lecons</div>
                </div>
              </div>

              <div className="mt-6 grid gap-4 xl:grid-cols-2">
                {track.courses.map((course) => (
                  <div key={course.id} className="rounded-2xl border bg-background p-5">
                    <AcademyCourseCover
                      coverImageUrl={course.cover_image_url ?? getAcademyCourseCoverUrl(course.slug)}
                      title={course.title}
                      subtitle={track.title}
                      className="border-0 bg-transparent shadow-none"
                    />

                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-wider text-primary">
                          {academyStatusLabel(course.status)}
                        </div>
                        <h3 className="font-display mt-2 text-xl font-semibold">{course.title}</h3>
                      </div>
                      <div className="rounded-full bg-secondary px-3 py-1 text-xs text-muted-foreground">
                        {course.completed_lesson_count}/{course.lesson_count} lecons
                      </div>
                    </div>

                    <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{course.description}</p>

                    <div className="mt-4 h-2 overflow-hidden rounded-full bg-muted">
                      <div className={`h-full ${progressTone(course.progress_percent)}`} style={{ width: `${Math.max(course.progress_percent, course.progress_percent > 0 ? 6 : 0)}%` }} />
                    </div>

                    <div className="mt-2 flex items-center justify-between text-xs text-muted-foreground">
                      <span>{course.progress_percent}% complete</span>
                      <span>{formatDurationMinutes(course.estimated_duration_minutes)}</span>
                    </div>

                    <div className="mt-5 flex flex-wrap gap-3">
                      <Button asChild>
                        <Link href={`/app/academie/${course.slug}`}>
                          Voir le cours <ArrowRight className="h-4 w-4" />
                        </Link>
                      </Button>
                      {course.next_lesson_slug ? (
                        <Button asChild variant="outline">
                          <Link href={`/app/academie/${course.slug}/${course.next_lesson_slug}`}>
                            Continuer
                          </Link>
                        </Button>
                      ) : null}
                    </div>
                  </div>
                ))}
              </div>
            </article>
          ))}
        </section>
      </div>
    </>
  );
}
