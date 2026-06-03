import { ArrowDown, ArrowRight, ArrowUp, Minus } from "lucide-react";

type VerdictBadgeProps = {
  verdict: string | null | undefined;
  size?: "sm" | "md" | "lg";
};

function configForVerdict(verdict: string | null | undefined) {
  switch (verdict) {
    case "ACHETER":
      return {
        label: "ACHETER",
        className: "border-[color:var(--bull)]/40 bg-[color:var(--bull)]/15 text-[color:var(--bull)]",
        icon: ArrowUp,
      };
    case "ACHAT_PRUDENT":
      return {
        label: "ACHAT PRUDENT",
        className: "border-[color:var(--gold-ink)]/40 bg-[color:var(--gold)]/20 text-[color:var(--gold-ink)]",
        icon: ArrowUp,
      };
    case "ATTENDRE":
    case "CONSERVER":
      return {
        label: verdict === "ATTENDRE" ? "ATTENDRE" : "CONSERVER",
        className: "border-[color:var(--gold-ink)]/40 bg-[color:var(--gold)]/20 text-[color:var(--gold-ink)]",
        icon: ArrowRight,
      };
    case "VENDRE":
    case "NE_PAS_ACHETER":
      return {
        label: verdict === "VENDRE" ? "VENDRE" : "NE PAS ACHETER",
        className: "border-[color:var(--bear)]/40 bg-[color:var(--bear)]/15 text-[color:var(--bear)]",
        icon: ArrowDown,
      };
    default:
      return {
        label: verdict ? verdict.replace(/_/g, " ") : "ANALYSE EN ATTENTE",
        className: "border-border bg-muted/60 text-muted-foreground",
        icon: Minus,
      };
  }
}

export function VerdictBadge({ verdict, size = "md" }: VerdictBadgeProps) {
  const config = configForVerdict(verdict);
  const sizeClass =
    size === "lg"
      ? "px-3 py-1.5 text-sm"
      : size === "sm"
        ? "px-2 py-0.5 text-[10px]"
        : "px-2.5 py-1 text-xs";
  const Icon = config.icon;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold uppercase tracking-wider ${config.className} ${sizeClass}`}
    >
      <Icon className="h-3 w-3" />
      {config.label}
    </span>
  );
}
