"use server";

import { revalidatePath } from "next/cache";

import {
  createAdminAcademyCourse,
  createAdminAcademyLesson,
  createAdminAcademyResource,
  createAdminAcademyTrack,
  deleteAdminAcademyCourse,
  deleteAdminAcademyLesson,
  deleteAdminAcademyResource,
  deleteAdminAcademyTrack,
  seedAdminAcademy,
  updateAcademyLessonProgress,
  updateAdminAcademyCourse,
  updateAdminAcademyLesson,
  updateAdminAcademyResource,
  updateAdminAcademyTrack,
} from "@/lib/api";
import { getServerCookieHeader, requireCurrentServerRole, requireCurrentServerSession } from "@/lib/server-auth";

function optionalString(value: FormDataEntryValue | null): string | undefined {
  const raw = typeof value === "string" ? value.trim() : "";
  return raw || undefined;
}

function requiredString(formData: FormData, key: string): string {
  const value = optionalString(formData.get(key));
  if (!value) {
    throw new Error(`Le champ ${key} est requis.`);
  }
  return value;
}

function optionalInteger(value: FormDataEntryValue | null): number | undefined {
  const raw = optionalString(value);
  if (!raw) return undefined;
  const parsed = Number.parseInt(raw, 10);
  return Number.isFinite(parsed) ? parsed : undefined;
}

function optionalBoolean(value: FormDataEntryValue | null): boolean | undefined {
  if (typeof value !== "string") return undefined;
  return value === "on" || value === "true";
}

async function learnerCookieHeader(nextPath: string): Promise<string> {
  await requireCurrentServerSession(nextPath);
  return getServerCookieHeader();
}

async function adminCookieHeader(nextPath = "/app/admin/academie"): Promise<string> {
  await requireCurrentServerRole("admin", nextPath);
  return getServerCookieHeader();
}

export async function markLessonInProgressAction(formData: FormData) {
  const lessonId = requiredString(formData, "lesson_id");
  const courseSlug = requiredString(formData, "course_slug");
  const lessonSlug = requiredString(formData, "lesson_slug");
  const cookieHeader = await learnerCookieHeader(`/app/academie/${courseSlug}/${lessonSlug}`);

  await updateAcademyLessonProgress(
    lessonId,
    { status: "in_progress", completion_percent: 25 },
    { cookieHeader },
  );
  revalidatePath("/app/academie");
  revalidatePath(`/app/academie/${courseSlug}`);
  revalidatePath(`/app/academie/${courseSlug}/${lessonSlug}`);
}

export async function completeLessonAction(formData: FormData) {
  const lessonId = requiredString(formData, "lesson_id");
  const courseSlug = requiredString(formData, "course_slug");
  const lessonSlug = requiredString(formData, "lesson_slug");
  const cookieHeader = await learnerCookieHeader(`/app/academie/${courseSlug}/${lessonSlug}`);

  await updateAcademyLessonProgress(
    lessonId,
    { status: "completed", completion_percent: 100 },
    { cookieHeader },
  );
  revalidatePath("/app/academie");
  revalidatePath(`/app/academie/${courseSlug}`);
  revalidatePath(`/app/academie/${courseSlug}/${lessonSlug}`);
}

export async function seedAcademyAdminAction() {
  const cookieHeader = await adminCookieHeader();
  await seedAdminAcademy({ cookieHeader });
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function createTrackAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await createAdminAcademyTrack(
    {
      slug: requiredString(formData, "slug"),
      title: requiredString(formData, "title"),
      description: requiredString(formData, "description"),
      level: requiredString(formData, "level"),
      callout: optionalString(formData.get("callout")) ?? null,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function updateTrackAction(formData: FormData) {
  const trackId = requiredString(formData, "track_id");
  const cookieHeader = await adminCookieHeader();
  await updateAdminAcademyTrack(
    trackId,
    {
      slug: requiredString(formData, "slug"),
      title: requiredString(formData, "title"),
      description: requiredString(formData, "description"),
      level: requiredString(formData, "level"),
      callout: optionalString(formData.get("callout")) ?? null,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function deleteTrackAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await deleteAdminAcademyTrack(requiredString(formData, "track_id"), { cookieHeader });
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function createCourseAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await createAdminAcademyCourse(
    {
      track_id: requiredString(formData, "track_id"),
      slug: requiredString(formData, "slug"),
      title: requiredString(formData, "title"),
      description: requiredString(formData, "description"),
      overview: requiredString(formData, "overview"),
      cover_image_url: optionalString(formData.get("cover_image_url")) ?? null,
      estimated_duration_minutes: optionalInteger(formData.get("estimated_duration_minutes")) ?? 0,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function updateCourseAction(formData: FormData) {
  const courseId = requiredString(formData, "course_id");
  const cookieHeader = await adminCookieHeader();
  await updateAdminAcademyCourse(
    courseId,
    {
      track_id: requiredString(formData, "track_id"),
      slug: requiredString(formData, "slug"),
      title: requiredString(formData, "title"),
      description: requiredString(formData, "description"),
      overview: requiredString(formData, "overview"),
      cover_image_url: optionalString(formData.get("cover_image_url")) ?? null,
      estimated_duration_minutes: optionalInteger(formData.get("estimated_duration_minutes")) ?? 0,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function deleteCourseAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await deleteAdminAcademyCourse(requiredString(formData, "course_id"), { cookieHeader });
  revalidatePath("/app/admin/academie");
  revalidatePath("/academie");
  revalidatePath("/app/academie");
}

export async function createLessonAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await createAdminAcademyLesson(
    {
      course_id: requiredString(formData, "course_id"),
      slug: requiredString(formData, "slug"),
      title: requiredString(formData, "title"),
      summary: requiredString(formData, "summary"),
      content_markdown: requiredString(formData, "content_markdown"),
      estimated_duration_minutes: optionalInteger(formData.get("estimated_duration_minutes")) ?? 0,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/app/academie");
}

export async function updateLessonAction(formData: FormData) {
  const lessonId = requiredString(formData, "lesson_id");
  const cookieHeader = await adminCookieHeader();
  await updateAdminAcademyLesson(
    lessonId,
    {
      course_id: requiredString(formData, "course_id"),
      slug: requiredString(formData, "slug"),
      title: requiredString(formData, "title"),
      summary: requiredString(formData, "summary"),
      content_markdown: requiredString(formData, "content_markdown"),
      estimated_duration_minutes: optionalInteger(formData.get("estimated_duration_minutes")) ?? 0,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/app/academie");
}

export async function deleteLessonAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await deleteAdminAcademyLesson(requiredString(formData, "lesson_id"), { cookieHeader });
  revalidatePath("/app/admin/academie");
  revalidatePath("/app/academie");
}

export async function createResourceAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await createAdminAcademyResource(
    {
      lesson_id: requiredString(formData, "lesson_id"),
      resource_type: requiredString(formData, "resource_type"),
      title: requiredString(formData, "title"),
      description: optionalString(formData.get("description")) ?? null,
      url: requiredString(formData, "url"),
      mime_type: optionalString(formData.get("mime_type")) ?? null,
      duration_seconds: optionalInteger(formData.get("duration_seconds")) ?? null,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_downloadable: optionalBoolean(formData.get("is_downloadable")) ?? false,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/app/academie");
}

export async function updateResourceAction(formData: FormData) {
  const resourceId = requiredString(formData, "resource_id");
  const cookieHeader = await adminCookieHeader();
  await updateAdminAcademyResource(
    resourceId,
    {
      lesson_id: requiredString(formData, "lesson_id"),
      resource_type: requiredString(formData, "resource_type"),
      title: requiredString(formData, "title"),
      description: optionalString(formData.get("description")) ?? null,
      url: requiredString(formData, "url"),
      mime_type: optionalString(formData.get("mime_type")) ?? null,
      duration_seconds: optionalInteger(formData.get("duration_seconds")) ?? null,
      order_index: optionalInteger(formData.get("order_index")) ?? 0,
      is_downloadable: optionalBoolean(formData.get("is_downloadable")) ?? false,
      is_published: optionalBoolean(formData.get("is_published")) ?? false,
    },
    { cookieHeader },
  );
  revalidatePath("/app/admin/academie");
  revalidatePath("/app/academie");
}

export async function deleteResourceAction(formData: FormData) {
  const cookieHeader = await adminCookieHeader();
  await deleteAdminAcademyResource(requiredString(formData, "resource_id"), { cookieHeader });
  revalidatePath("/app/admin/academie");
  revalidatePath("/app/academie");
}
