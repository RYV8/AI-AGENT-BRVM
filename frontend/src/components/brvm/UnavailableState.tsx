import Link from "next/link";

import { Button } from "@/components/ui/button";

type UnavailableStateProps = {
  title: string;
  message: string;
  href?: string;
  hrefLabel?: string;
};

export function UnavailableState({ title, message, href, hrefLabel }: UnavailableStateProps) {
  return (
    <div className="rounded-2xl border bg-card p-8 text-center shadow-sm">
      <h1 className="font-display text-2xl font-semibold">{title}</h1>
      <p className="mx-auto mt-3 max-w-2xl text-sm text-muted-foreground">{message}</p>
      {href && hrefLabel ? (
        <Button asChild variant="outline" className="mt-5">
          <Link href={href}>{hrefLabel}</Link>
        </Button>
      ) : null}
    </div>
  );
}
