import Image from "next/image";

import { cn } from "@/lib/utils";

type AcademyCourseCoverProps = {
  coverImageUrl: string | null;
  title: string;
  subtitle?: string | null;
  className?: string;
  priority?: boolean;
};

export function AcademyCourseCover({ coverImageUrl, title, subtitle, className, priority }: AcademyCourseCoverProps) {
  return (
    <div className={cn("relative overflow-hidden rounded-2xl border bg-secondary/35", className)} style={{ aspectRatio: "16 / 9" }}>
      {coverImageUrl ? (
        <Image
          src={coverImageUrl}
          alt={title}
          fill
          className="object-cover"
          sizes="(max-width: 768px) 100vw, 50vw"
          priority={priority}
          unoptimized={coverImageUrl.startsWith("/")}
        />
      ) : (
        <div className="flex h-full flex-col justify-between p-5">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">{subtitle ?? "Academie BRVM"}</div>
          <div className="max-w-xl">
            <div className="font-display text-xl font-semibold leading-tight text-foreground">{title}</div>
            <div className="mt-2 text-sm text-muted-foreground">Couverture disponible sur les cours concernes.</div>
          </div>
        </div>
      )}
    </div>
  );
}

