import Link from "next/link";
import { AlertCircle, Clock, FileText, Send, Video, Volume2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import type { PackAssetType, PackDelivery, PackStatus } from "@/lib/pack-history";

export function PackHistorySection({
  items = [],
  title = "Résumés envoyés sur WhatsApp",
  eyebrow = "Historique",
  description = "Suivez le statut de chaque envoi texte : en file, livré ou en erreur.",
  actionHref = "/app/parametres",
  actionLabel = "Gérer le numéro",
}: {
  items?: PackDelivery[];
  title?: string;
  eyebrow?: string;
  description?: string;
  actionHref?: string;
  actionLabel?: string;
}) {
  return (
    <section className="border-t bg-secondary/30">
      <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-primary">{eyebrow}</div>
            <h2 className="font-display mt-2 text-2xl font-semibold tracking-tight md:text-3xl">{title}</h2>
            <p className="mt-1.5 max-w-xl text-sm text-muted-foreground">{description}</p>
          </div>
          <Button asChild variant="outline" size="sm">
            <Link href={actionHref}>{actionLabel}</Link>
          </Button>
        </div>

        <div className="mt-6 overflow-hidden rounded-xl border bg-card shadow-sm">
          {items.length === 0 ? (
            <div className="px-6 py-10 text-center text-sm text-muted-foreground">Aucun pack envoyé pour l'instant.</div>
          ) : (
            <>
              <div className="grid gap-3 p-4 md:hidden">
                {items.map((item) => (
                  <article key={item.id} className="rounded-xl border bg-background p-4 shadow-sm">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="font-semibold text-foreground">{item.companyName}</div>
                        <div className="text-[11px] text-muted-foreground">{item.ticker} · {formatDate(item.date)}</div>
                      </div>
                      <StatusChip status={item.status} />
                    </div>

                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {item.assets.map((asset) => (
                        <AssetBadge key={asset} type={asset} />
                      ))}
                    </div>

                    <div className="mt-3 grid grid-cols-2 gap-2 text-[11px] text-muted-foreground">
                      <div className="rounded-lg bg-muted/40 px-3 py-2">
                        <div className="uppercase tracking-wider">Numéro</div>
                        <div className="mt-1 font-mono text-foreground">{item.phone}</div>
                      </div>
                      <div className="rounded-lg bg-muted/40 px-3 py-2">
                        <div className="uppercase tracking-wider">Déclenchement</div>
                        <div className="mt-1 text-foreground">{item.trigger === "auto" ? "Auto" : "Manuel"}</div>
                      </div>
                    </div>
                  </article>
                ))}
              </div>

              <table className="hidden w-full text-sm md:table">
                <thead className="bg-muted/40 text-left text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                  <tr>
                    <th className="px-4 py-3">Date</th>
                    <th className="px-4 py-3">Entreprise</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Numéro</th>
                    <th className="px-4 py-3">Déclenchement</th>
                    <th className="px-4 py-3 text-right">Statut</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id} className="border-t">
                      <td className="px-4 py-3 align-middle text-muted-foreground">{formatDate(item.date)}</td>
                      <td className="px-4 py-3 align-middle">
                        <div className="font-semibold">{item.companyName}</div>
                        <div className="text-[11px] text-muted-foreground">{item.ticker}</div>
                      </td>
                      <td className="px-4 py-3 align-middle">
                        <div className="flex flex-wrap gap-1.5">
                          {item.assets.map((asset) => (
                            <AssetBadge key={asset} type={asset} />
                          ))}
                        </div>
                      </td>
                      <td className="px-4 py-3 align-middle font-mono text-xs text-muted-foreground">{item.phone}</td>
                      <td className="px-4 py-3 align-middle">
                        <span className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${item.trigger === "auto" ? "bg-primary/10 text-primary" : "bg-muted text-muted-foreground"}`}>
                          {item.trigger === "auto" ? "Auto" : "Manuel"}
                        </span>
                      </td>
                      <td className="px-4 py-3 align-middle text-right">
                        <StatusChip status={item.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      </div>
    </section>
  );
}

function AssetBadge({ type }: { type: PackAssetType }) {
  const map = {
    text: { icon: FileText, label: "Texte" },
    audio: { icon: Volume2, label: "Audio (démo)" },
    video: { icon: Video, label: "Vidéo (démo)" },
  } as const;
  const { icon: Icon, label } = map[type];

  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium text-foreground/80">
      <Icon className="h-3 w-3" /> {label}
    </span>
  );
}

function StatusChip({ status }: { status: PackStatus }) {
  if (status === "queued") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-[color:var(--gold)]/20 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-[color:var(--gold-ink)]">
        <Clock className="h-3 w-3" /> En file
      </span>
    );
  }

  if (status === "sent") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-[color:var(--bull)]/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-[color:var(--bull)]">
        <Send className="h-3 w-3" /> Envoyé
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-destructive/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-destructive">
      <AlertCircle className="h-3 w-3" /> Erreur
    </span>
  );
}

function formatDate(value: string) {
  const date = new Date(value);
  return date.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}
