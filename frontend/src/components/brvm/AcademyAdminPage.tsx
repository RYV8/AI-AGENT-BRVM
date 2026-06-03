import Link from "next/link";
import {
  BookOpen,
  ExternalLink,
  FileText,
  GraduationCap,
  Layers3,
  Link2,
  RefreshCcw,
  ShieldCheck,
  Trash2,
} from "lucide-react";

import {
  createCourseAction,
  createLessonAction,
  createResourceAction,
  createTrackAction,
  deleteCourseAction,
  deleteLessonAction,
  deleteResourceAction,
  deleteTrackAction,
  seedAcademyAdminAction,
  updateCourseAction,
  updateLessonAction,
  updateResourceAction,
  updateTrackAction,
} from "@/app/app/academie/actions";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import type {
  AcademyAdminCourse,
  AcademyAdminLesson,
  AcademyAdminOverviewResponse,
  AcademyAdminResource,
  AcademyAdminTrack,
} from "@/lib/api";
import { academyResourceLabel, formatDurationMinutes, stripMarkdown } from "@/lib/academy";

function CheckboxField({
  name,
  defaultChecked,
  label,
}: {
  name: string;
  defaultChecked?: boolean;
  label: string;
}) {
  return (
    <label className="inline-flex items-center gap-2 text-sm text-foreground/85">
      <input type="checkbox" name={name} defaultChecked={defaultChecked} className="h-4 w-4 rounded border-input text-primary" />
      <span>{label}</span>
    </label>
  );
}

function Field({
  name,
  label,
  defaultValue,
  placeholder,
  type = "text",
}: {
  name: string;
  label: string;
  defaultValue?: string | number | null;
  placeholder?: string;
  type?: string;
}) {
  return (
    <div className="space-y-2">
      <Label htmlFor={name}>{label}</Label>
      <Input id={name} name={name} type={type} defaultValue={defaultValue ?? ""} placeholder={placeholder} />
    </div>
  );
}

function Area({
  name,
  label,
  defaultValue,
  placeholder,
  rows = 5,
}: {
  name: string;
  label: string;
  defaultValue?: string | null;
  placeholder?: string;
  rows?: number;
}) {
  return (
    <div className="space-y-2">
      <Label htmlFor={name}>{label}</Label>
      <Textarea id={name} name={name} defaultValue={defaultValue ?? ""} placeholder={placeholder} rows={rows} />
    </div>
  );
}

function CreateTrackForm() {
  return (
    <form action={createTrackAction} className="rounded-3xl border bg-card p-6 shadow-card">
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-secondary text-primary">
          <Layers3 className="h-5 w-5" />
        </div>
        <div>
          <h2 className="font-display text-xl font-semibold">Nouveau parcours</h2>
          <p className="text-sm text-muted-foreground">Creez un nouveau parcours avant d'y ajouter des cours.</p>
        </div>
      </div>

      <div className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Field name="slug" label="Slug" placeholder="analyse-brvm" />
        <Field name="title" label="Titre" placeholder="Parcours Analyse BRVM" />
        <Field name="level" label="Niveau" placeholder="Intermediaire" />
        <Field name="order_index" label="Ordre" type="number" defaultValue={0} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-[1.2fr_1fr]">
        <Area name="description" label="Description" placeholder="Positionnement du parcours" rows={4} />
        <Area name="callout" label="Accroche" placeholder="Promesse visible dans le catalogue" rows={4} />
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <CheckboxField name="is_published" defaultChecked label="Publie immediatement" />
        <Button type="submit">Ajouter le parcours</Button>
      </div>
    </form>
  );
}

function CreateCourseForm({ track }: { track: AcademyAdminTrack }) {
  return (
    <form action={createCourseAction} className="rounded-2xl border bg-secondary/20 p-5">
      <input type="hidden" name="track_id" value={track.id} />
      <div className="flex items-center gap-3">
        <BookOpen className="h-4 w-4 text-primary" />
        <div className="font-medium text-foreground">Ajouter un cours a {track.title}</div>
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Field name="slug" label="Slug" placeholder="lecture-financiere" />
        <Field name="title" label="Titre" placeholder="Lecture financiere" />
        <Field name="estimated_duration_minutes" label="Duree (min)" type="number" defaultValue={0} />
        <Field name="order_index" label="Ordre" type="number" defaultValue={0} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Area name="description" label="Description courte" placeholder="Presentation du cours" rows={3} />
        <Area name="overview" label="Overview" placeholder="Contenu, objectifs, vision du cours" rows={3} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-[1fr_auto] lg:items-end">
        <Field name="cover_image_url" label="Image de couverture" placeholder="https://..." />
        <div className="flex items-center justify-between gap-3 lg:justify-end">
          <CheckboxField name="is_published" defaultChecked label="Publie" />
          <Button type="submit">Ajouter le cours</Button>
        </div>
      </div>
    </form>
  );
}

function CreateLessonForm({ course }: { course: AcademyAdminCourse }) {
  return (
    <form action={createLessonAction} className="rounded-2xl border bg-secondary/15 p-5">
      <input type="hidden" name="course_id" value={course.id} />
      <div className="flex items-center gap-3">
        <GraduationCap className="h-4 w-4 text-primary" />
        <div className="font-medium text-foreground">Ajouter une lecon a {course.title}</div>
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Field name="slug" label="Slug" placeholder="lire-un-bilan" />
        <Field name="title" label="Titre" placeholder="Lire un bilan" />
        <Field name="estimated_duration_minutes" label="Duree (min)" type="number" defaultValue={0} />
        <Field name="order_index" label="Ordre" type="number" defaultValue={0} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Area name="summary" label="Resume" placeholder="Promesse pedagogique de la lecon" rows={3} />
        <Area
          name="content_markdown"
          label="Contenu markdown"
          placeholder="## Objectif\nVotre contenu detaille..."
          rows={8}
        />
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <CheckboxField name="is_published" defaultChecked label="Publie" />
        <Button type="submit">Ajouter la lecon</Button>
      </div>
    </form>
  );
}

function CreateResourceForm({ lesson }: { lesson: AcademyAdminLesson }) {
  return (
    <form action={createResourceAction} className="rounded-2xl border bg-secondary/10 p-5">
      <input type="hidden" name="lesson_id" value={lesson.id} />
      <div className="flex items-center gap-3">
        <Link2 className="h-4 w-4 text-primary" />
        <div className="font-medium text-foreground">Ajouter une ressource a {lesson.title}</div>
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Field name="resource_type" label="Type" placeholder="video, pdf, link" />
        <Field name="title" label="Titre" placeholder="Support de cours" />
        <Field name="duration_seconds" label="Duree (sec)" type="number" defaultValue={0} />
        <Field name="order_index" label="Ordre" type="number" defaultValue={0} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Area name="description" label="Description" placeholder="Ce que la ressource apporte" rows={3} />
        <div className="space-y-4">
          <Field name="url" label="URL" placeholder="https://..." />
          <Field name="mime_type" label="MIME type" placeholder="application/pdf" />
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-4">
          <CheckboxField name="is_downloadable" label="Telechargeable" />
          <CheckboxField name="is_published" defaultChecked label="Publie" />
        </div>
        <Button type="submit">Ajouter la ressource</Button>
      </div>
    </form>
  );
}

function ResourceEditor({ resource }: { resource: AcademyAdminResource }) {
  return (
    <div className="rounded-2xl border bg-background p-5">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">
            {academyResourceLabel(resource.resource_type)}
          </div>
          <h5 className="font-display mt-2 text-lg font-semibold">{resource.title}</h5>
          {resource.description ? <p className="mt-2 text-sm text-muted-foreground">{resource.description}</p> : null}
        </div>
        <a href={resource.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 text-sm text-primary hover:underline">
          <ExternalLink className="h-4 w-4" /> Ouvrir
        </a>
      </div>

      <form action={updateResourceAction} className="mt-5 space-y-4">
        <input type="hidden" name="resource_id" value={resource.id} />
        <input type="hidden" name="lesson_id" value={resource.lesson_id} />

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Field name="resource_type" label="Type" defaultValue={resource.resource_type} />
          <Field name="title" label="Titre" defaultValue={resource.title} />
          <Field name="duration_seconds" label="Duree (sec)" type="number" defaultValue={resource.duration_seconds ?? 0} />
          <Field name="order_index" label="Ordre" type="number" defaultValue={resource.order_index} />
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <Area name="description" label="Description" defaultValue={resource.description} rows={3} />
          <div className="space-y-4">
            <Field name="url" label="URL" defaultValue={resource.url} />
            <Field name="mime_type" label="MIME type" defaultValue={resource.mime_type} />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-4">
            <CheckboxField name="is_downloadable" defaultChecked={resource.is_downloadable} label="Telechargeable" />
            <CheckboxField name="is_published" defaultChecked={resource.is_published} label="Publie" />
          </div>
          <div className="flex gap-3">
            <Button type="submit" variant="outline">Mettre a jour</Button>
          </div>
        </div>
      </form>

      <form action={deleteResourceAction} className="mt-3">
        <input type="hidden" name="resource_id" value={resource.id} />
        <Button type="submit" variant="destructive" size="sm">
          <Trash2 className="h-4 w-4" /> Supprimer la ressource
        </Button>
      </form>
    </div>
  );
}

function LessonEditor({ lesson }: { lesson: AcademyAdminLesson }) {
  return (
    <details className="rounded-2xl border bg-card p-5" open>
      <summary className="cursor-pointer list-none">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Lecon</div>
            <h4 className="font-display mt-2 text-xl font-semibold">{lesson.title}</h4>
            <p className="mt-1 text-sm text-muted-foreground">{lesson.resources.length} ressources · {formatDurationMinutes(lesson.estimated_duration_minutes)}</p>
          </div>
          <div className="rounded-full bg-secondary px-3 py-1 text-xs text-muted-foreground">{lesson.is_published ? "Publiee" : "Brouillon"}</div>
        </div>
      </summary>

      <form action={updateLessonAction} className="mt-5 space-y-4">
        <input type="hidden" name="lesson_id" value={lesson.id} />
        <input type="hidden" name="course_id" value={lesson.course_id} />

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Field name="slug" label="Slug" defaultValue={lesson.slug} />
          <Field name="title" label="Titre" defaultValue={lesson.title} />
          <Field name="estimated_duration_minutes" label="Duree (min)" type="number" defaultValue={lesson.estimated_duration_minutes} />
          <Field name="order_index" label="Ordre" type="number" defaultValue={lesson.order_index} />
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <Area name="summary" label="Resume" defaultValue={lesson.summary} rows={3} />
          <Area name="content_markdown" label="Contenu markdown" defaultValue={lesson.content_markdown} rows={10} />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <CheckboxField name="is_published" defaultChecked={lesson.is_published} label="Publiee" />
          <Button type="submit" variant="outline">Mettre a jour la lecon</Button>
        </div>
      </form>

      <form action={deleteLessonAction} className="mt-3">
        <input type="hidden" name="lesson_id" value={lesson.id} />
        <Button type="submit" variant="destructive" size="sm">
          <Trash2 className="h-4 w-4" /> Supprimer la lecon
        </Button>
      </form>

      <div className="mt-6">
        <CreateResourceForm lesson={lesson} />
      </div>

      <div className="mt-5 space-y-4">
        {lesson.resources.map((resource) => (
          <ResourceEditor key={resource.id} resource={resource} />
        ))}
      </div>
    </details>
  );
}

function CourseEditor({ course }: { course: AcademyAdminCourse }) {
  return (
    <details className="rounded-2xl border bg-card p-5" open>
      <summary className="cursor-pointer list-none">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Cours</div>
            <h3 className="font-display mt-2 text-2xl font-semibold">{course.title}</h3>
            <p className="mt-1 text-sm text-muted-foreground">{course.lessons.length} lecons · {formatDurationMinutes(course.estimated_duration_minutes)}</p>
          </div>
          <div className="rounded-full bg-secondary px-3 py-1 text-xs text-muted-foreground">{course.is_published ? "Publie" : "Brouillon"}</div>
        </div>
      </summary>

      <form action={updateCourseAction} className="mt-5 space-y-4">
        <input type="hidden" name="course_id" value={course.id} />
        <input type="hidden" name="track_id" value={course.track_id} />

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Field name="slug" label="Slug" defaultValue={course.slug} />
          <Field name="title" label="Titre" defaultValue={course.title} />
          <Field name="estimated_duration_minutes" label="Duree (min)" type="number" defaultValue={course.estimated_duration_minutes} />
          <Field name="order_index" label="Ordre" type="number" defaultValue={course.order_index} />
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <Area name="description" label="Description courte" defaultValue={course.description} rows={3} />
          <Area name="overview" label="Overview" defaultValue={course.overview} rows={5} />
        </div>

        <div className="grid gap-4 lg:grid-cols-[1fr_auto] lg:items-end">
          <Field name="cover_image_url" label="Image de couverture" defaultValue={course.cover_image_url} />
          <div className="flex items-center justify-between gap-3 lg:justify-end">
            <CheckboxField name="is_published" defaultChecked={course.is_published} label="Publie" />
            <Button type="submit" variant="outline">Mettre a jour le cours</Button>
          </div>
        </div>
      </form>

      <div className="mt-5 rounded-2xl border bg-secondary/15 p-4 text-sm text-muted-foreground">
        {stripMarkdown(course.overview)}
      </div>

      <form action={deleteCourseAction} className="mt-3">
        <input type="hidden" name="course_id" value={course.id} />
        <Button type="submit" variant="destructive" size="sm">
          <Trash2 className="h-4 w-4" /> Supprimer le cours
        </Button>
      </form>

      <div className="mt-6">
        <CreateLessonForm course={course} />
      </div>

      <div className="mt-5 space-y-4">
        {course.lessons.map((lesson) => (
          <LessonEditor key={lesson.id} lesson={lesson} />
        ))}
      </div>
    </details>
  );
}

function TrackEditor({ track }: { track: AcademyAdminTrack }) {
  const lessonCount = track.courses.reduce((total, course) => total + course.lessons.length, 0);

  return (
    <details className="rounded-3xl border bg-card p-6 shadow-card" open>
      <summary className="cursor-pointer list-none">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">Parcours</div>
            <h2 className="font-display mt-2 text-3xl font-semibold">{track.title}</h2>
            <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted-foreground">{track.description}</p>
          </div>
          <div className="rounded-2xl border bg-secondary/35 px-4 py-3 text-sm text-muted-foreground">
            <div>{track.courses.length} cours</div>
            <div>{lessonCount} lecons</div>
            <div>{track.is_published ? "Publie" : "Brouillon"}</div>
          </div>
        </div>
      </summary>

      <form action={updateTrackAction} className="mt-5 space-y-4">
        <input type="hidden" name="track_id" value={track.id} />

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Field name="slug" label="Slug" defaultValue={track.slug} />
          <Field name="title" label="Titre" defaultValue={track.title} />
          <Field name="level" label="Niveau" defaultValue={track.level} />
          <Field name="order_index" label="Ordre" type="number" defaultValue={track.order_index} />
        </div>

        <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
          <Area name="description" label="Description" defaultValue={track.description} rows={4} />
          <Area name="callout" label="Accroche" defaultValue={track.callout} rows={4} />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <CheckboxField name="is_published" defaultChecked={track.is_published} label="Publie" />
          <Button type="submit" variant="outline">Mettre a jour le parcours</Button>
        </div>
      </form>

      <form action={deleteTrackAction} className="mt-3">
        <input type="hidden" name="track_id" value={track.id} />
        <Button type="submit" variant="destructive" size="sm">
          <Trash2 className="h-4 w-4" /> Supprimer le parcours
        </Button>
      </form>

      <div className="mt-6">
        <CreateCourseForm track={track} />
      </div>

      <div className="mt-5 space-y-4">
        {track.courses.map((course) => (
          <CourseEditor key={course.id} course={course} />
        ))}
      </div>
    </details>
  );
}

export function AcademyAdminPage({ overview }: { overview: AcademyAdminOverviewResponse }) {
  const totalCourses = overview.tracks.reduce((total, track) => total + track.courses.length, 0);
  const totalLessons = overview.tracks.reduce(
    (total, track) => total + track.courses.reduce((courseTotal, course) => courseTotal + course.lessons.length, 0),
    0,
  );
  const totalResources = overview.tracks.reduce(
    (total, track) =>
      total +
      track.courses.reduce(
        (courseTotal, course) => courseTotal + course.lessons.reduce((lessonTotal, lesson) => lessonTotal + lesson.resources.length, 0),
        0,
      ),
    0,
  );

  return (
    <div className="space-y-6 p-4 sm:p-6">
      <section className="rounded-3xl border bg-card p-6 shadow-card">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-primary">
              <ShieldCheck className="h-3.5 w-3.5" /> Administration academie
            </div>
            <h1 className="font-display mt-4 text-3xl font-semibold">Piloter les parcours de formation</h1>
            <p className="mt-2 max-w-3xl text-sm leading-relaxed text-muted-foreground">
              Gerer les parcours, les cours, les lecons et les ressources sans sortir du design actuel de la plateforme.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <form action={seedAcademyAdminAction}>
              <Button type="submit" variant="outline">
                <RefreshCcw className="h-4 w-4" /> Reseeder le catalogue
              </Button>
            </form>
            <Button asChild>
              <Link href="/app/academie">
                Voir l'espace apprenant <ExternalLink className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-4">
          {[
            { label: "Parcours", value: overview.tracks.length, icon: Layers3 },
            { label: "Cours", value: totalCourses, icon: BookOpen },
            { label: "Lecons", value: totalLessons, icon: GraduationCap },
            { label: "Ressources", value: totalResources, icon: FileText },
          ].map((item) => (
            <div key={item.label} className="rounded-2xl border bg-secondary/35 p-4">
              <item.icon className="h-5 w-5 text-primary" />
              <div className="font-display mt-4 text-2xl font-semibold">{item.value}</div>
              <div className="mt-1 text-sm text-muted-foreground">{item.label}</div>
            </div>
          ))}
        </div>
      </section>

      <CreateTrackForm />

      <section className="space-y-6">
        {overview.tracks.map((track) => (
          <TrackEditor key={track.id} track={track} />
        ))}
      </section>
    </div>
  );
}
