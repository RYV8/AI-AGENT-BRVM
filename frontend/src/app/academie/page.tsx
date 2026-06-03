import Link from "next/link";
import type { Metadata } from "next";
import { ArrowRight, Award, BookOpen, Clock, GraduationCap, PlayCircle, ShieldCheck } from "lucide-react";

import { AcademyCourseCover } from "@/components/brvm/AcademyCourseCover";
import { AcademyLevelHeader } from "@/components/brvm/AcademyLevelHeader";
import { PublicLayout } from "@/components/brvm/PublicLayout";
import { Button } from "@/components/ui/button";
import { getAcademyTrackCoverUrl } from "@/lib/academy-covers";
import { getAcademyTracks } from "@/lib/api";
import { formatDurationMinutes } from "@/lib/academy";

export const metadata: Metadata = {
  title: "Académie BRVM - Formez-vous de débutant à expert",
  description:
    "Parcours BRVM structurés pour apprendre l'investissement, suivre sa progression et accéder aux ressources clés du marché UEMOA.",
};

const badgeTone: Record<string, string> = {
  debutant: "bg-[color:var(--bull)]/15 text-[color:var(--bull)]",
  intermediaire: "bg-[color:var(--gold)]/20 text-[color:var(--gold-ink)]",
  expert: "bg-[color:var(--terracotta)]/15 text-[color:var(--terracotta)]",
};

export default async function AcademiePage() {
  const data = await getAcademyTracks();

  return (
    <PublicLayout>
      <section className="border-b bg-secondary/30">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Académie BRVM</div>
          <h1 className="font-display mt-3 max-w-3xl text-4xl font-semibold tracking-tight md:text-5xl">
            Des parcours concrets pour passer de curieux a investisseur structure
          </h1>
          <p className="mt-5 max-w-3xl text-muted-foreground">
            Cours video, fiches PDF et lecons actionnables pour comprendre la BRVM, lire les entreprises et piloter un portefeuille avec methode.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button asChild>
              <Link href="/app/academie">
                Acceder a l'academie <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/academie/profil">
                <ShieldCheck className="mr-2 h-4 w-4" /> Faire le test de profil
              </Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/connexion">Se connecter</Link>
            </Button>
          </div>
        </div>
      </section>

      <section className="border-b bg-background">
        <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
          <div className="flex flex-col gap-4 rounded-2xl border bg-card px-5 py-5 shadow-card md:flex-row md:items-center md:justify-between">
            <div className="max-w-3xl">
              <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
                <ShieldCheck className="h-3.5 w-3.5" /> Profil investisseur
              </div>
              <h2 className="font-display mt-3 text-2xl font-semibold">Mieux situer votre façon d'investir avant de suivre les cours</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                6 questions simples pour identifier un profil prudent, équilibré ou dynamique, puis orienter la formation vers les cours les plus utiles.
              </p>
            </div>

            <Button asChild variant="outline">
              <Link href="/academie/profil">
                <ShieldCheck className="mr-2 h-4 w-4" /> Passer le test
              </Link>
            </Button>
          </div>
        </div>
      </section>

      <div className="border-t bg-background">
        {data.tracks.map((track, trackIndex) => (
          <section key={track.id} className={trackIndex % 2 === 0 ? "bg-background" : "bg-secondary/20"}>
            <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
              <AcademyLevelHeader
                coverImageUrl={getAcademyTrackCoverUrl(track.slug)}
                levelLabel={track.level}
                title={track.title}
                description={track.description}
                callout={track.callout}
                courseTitles={track.courses.map((course) => course.title)}
                badgeClassName={badgeTone[track.slug] ?? "bg-secondary text-secondary-foreground"}
                priority={trackIndex === 0}
              />

              <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:max-w-[520px]">
                <div className="rounded-2xl border bg-card p-4 shadow-card">
                  <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Cours</div>
                  <div className="font-display mt-2 text-3xl font-semibold text-foreground">{track.course_count}</div>
                  <div className="mt-1 text-sm text-muted-foreground">{track.courses.reduce((total, course) => total + course.lesson_count, 0)} lecons</div>
                </div>
                <div className="rounded-2xl border bg-card p-4 shadow-card">
                  <div className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Duree</div>
                  <div className="font-display mt-2 text-3xl font-semibold text-foreground">{formatDurationMinutes(track.total_duration_minutes)}</div>
                  <div className="mt-1 text-sm text-muted-foreground">Sequence complete du niveau</div>
                </div>
              </div>

              <div className="mt-8 grid gap-5 md:grid-cols-2">
                {track.courses.map((course) => {
                  const courseCoverUrl = course.cover_image_url ?? getAcademyCourseCoverUrl(course.slug);

                  return (
                    <article key={course.id} className="overflow-hidden rounded-2xl border bg-card shadow-card">
                      <AcademyCourseCover
                        coverImageUrl={courseCoverUrl}
                        title={course.title}
                        subtitle={track.title}
                        className="rounded-none border-0 bg-transparent shadow-none"
                      />
                      <div className="flex h-full flex-col p-5">
                        <div className="flex items-start justify-between gap-4">
                          <div>
                            <div className="text-xs font-semibold uppercase tracking-wider text-primary">{track.title}</div>
                            <h3 className="font-display mt-2 text-xl font-semibold text-foreground">{course.title}</h3>
                          </div>
                          <div className="rounded-full bg-secondary px-3 py-1 text-xs text-muted-foreground">{course.lesson_count} lecons</div>
                        </div>

                        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{course.description}</p>

                        <div className="mt-4 flex flex-wrap gap-3 text-xs text-muted-foreground">
                          <span className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1">
                            <Clock className="h-3.5 w-3.5" /> {formatDurationMinutes(course.estimated_duration_minutes)}
                          </span>
                          {course.validation_resource_count > 0 ? (
                            <span className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1">
                              <ShieldCheck className="h-3.5 w-3.5" /> {course.validation_resource_count} validation{course.validation_resource_count > 1 ? "s" : ""}
                            </span>
                          ) : null}
                        </div>

                        <div className="mt-6 flex-1" />

                        <Button asChild className="w-full">
                          <Link href={`/app/academie/${course.slug}`}>
                            <PlayCircle className="mr-2 h-4 w-4" /> Voir le cours
                          </Link>
                        </Button>
                      </div>
                    </article>
                  );
                })}
              </div>
            </div>
          </section>
        ))}
      </div>

      <section className="border-t bg-secondary/40">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="grid gap-8 md:grid-cols-3">
            {[
              { icon: BookOpen, title: "Contenus BRVM ciblés", description: "Des parcours conçus pour le contexte UEMOA, pas un contenu générique recyclé." },
              { icon: GraduationCap, title: "Progression visible", description: "Leçons, progression et reprise de lecture sont conservées dans la plateforme." },
              { icon: Award, title: "Pilotage admin", description: "L'équipe peut ajouter, mettre à jour et retirer les ressources selon la vision du site." },
            ].map((block) => (
              <div key={block.title} className="rounded-xl border bg-card p-5 text-center">
                <block.icon className="mx-auto h-7 w-7 text-primary" />
                <div className="font-display mt-3 text-lg font-semibold">{block.title}</div>
                <div className="mt-1 text-sm text-muted-foreground">{block.description}</div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
