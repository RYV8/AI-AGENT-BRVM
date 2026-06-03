import { AcademyCourseCover } from "@/components/brvm/AcademyCourseCover";

type AcademyLevelHeaderProps = {
  coverImageUrl: string | null;
  levelLabel: string;
  title: string;
  description: string;
  callout?: string | null;
  courseTitles: string[];
  badgeClassName?: string;
  priority?: boolean;
};

export function AcademyLevelHeader({
  coverImageUrl,
  levelLabel,
  title,
  description,
  callout,
  courseTitles,
  badgeClassName,
  priority,
}: AcademyLevelHeaderProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-[1.05fr_0.95fr] lg:items-start">
      <AcademyCourseCover
        coverImageUrl={coverImageUrl}
        title={title}
        subtitle={levelLabel}
        className="rounded-3xl lg:min-h-[320px]"
        priority={priority}
      />

      <div className="flex flex-col justify-between gap-5 py-1">
        <div>
          <div
            className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wider ${badgeClassName ?? "bg-secondary text-secondary-foreground"}`}
          >
            {levelLabel}
          </div>
          <h2 className="font-display mt-4 text-3xl font-semibold tracking-tight">{title}</h2>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-muted-foreground">{description}</p>
          {callout ? <p className="mt-3 text-sm font-medium text-foreground/80">{callout}</p> : null}
        </div>

        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Au programme</div>
          <div className="mt-3 flex flex-wrap gap-2">
            {courseTitles.map((courseTitle) => (
              <span key={courseTitle} className="rounded-full bg-secondary px-3 py-1 text-xs text-muted-foreground">
                {courseTitle}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
