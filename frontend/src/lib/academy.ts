const COURSE_SUPPORT_PDF_URLS = {
  "fondations-brvm": "/academy/support-pdfs/pilote/fondations-brvm-v7.pdf",
} as const;

export function getAcademyCourseSupportPdfUrl(courseSlug: string): string | null {
  return COURSE_SUPPORT_PDF_URLS[courseSlug as keyof typeof COURSE_SUPPORT_PDF_URLS] ?? null;
}

export function getAcademyInitials(value: string): string {
  return value
    .split(/[\s._-]+/g)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("") || "BI";
}

export function formatDurationMinutes(value: number): string {
  if (value <= 0) return "0 min";
  if (value < 60) return `${value} min`;
  const hours = Math.floor(value / 60);
  const minutes = value % 60;
  if (minutes === 0) return `${hours}h`;
  return `${hours}h${String(minutes).padStart(2, "0")}`;
}

export function academyStatusLabel(value: string): string {
  if (value === "completed") return "Termine";
  if (value === "in_progress") return "En cours";
  return "A demarrer";
}

export function academyResourceLabel(value: string): string {
  if (value === "video") return "Video";
  if (value === "pdf") return "PDF";
  if (value === "audio") return "Audio";
  if (value === "file") return "Support";
  return "Lien";
}

export function buildAcademyResourceHref(url: string, title: string, description?: string | null): string {
  if (!url.startsWith("/app/academie/supports/")) {
    return url;
  }

  const parsed = new URL(url, "http://localhost");
  parsed.searchParams.set("title", title);
  if (description) {
    parsed.searchParams.set("description", description);
  }
  return `${parsed.pathname}${parsed.search}`;
}

export function isAcademySupportHref(url: string): boolean {
  return url.startsWith("/app/academie/supports/");
}

export function stripMarkdown(value: string): string {
  return value
    .replace(/[#>*_`~-]/g, " ")
    .replace(/\[(.*?)\]\((.*?)\)/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}
