import type { AuthUser } from "@/lib/auth";

const PLAN_ORDER = {
  standard: 0,
  investisseur: 1,
  pro: 2,
} as const;

export type PageAccessKey =
  | "app.console"
  | "app.companies"
  | "app.company_detail"
  | "app.compare"
  | "app.content_pack"
  | "app.academy"
  | "app.academy_course"
  | "app.academy_lesson"
  | "app.academy_support"
  | "app.settings"
  | "app.admin_academy"
  | "app.access_denied";

type PlanCode = keyof typeof PLAN_ORDER;

type PageAccessRule = {
  key: PageAccessKey;
  label: string;
  authRequired: boolean;
  minimumPlan?: PlanCode;
  requiredRoles?: readonly string[];
  deniedTitle?: string;
  deniedMessage?: string;
  ctaHref?: string;
  ctaLabel?: string;
};

const PAGE_ACCESS_RULES: Record<PageAccessKey, PageAccessRule> = {
  "app.console": { key: "app.console", label: "Console agent", authRequired: true },
  "app.companies": { key: "app.companies", label: "Entreprises", authRequired: true },
  "app.company_detail": { key: "app.company_detail", label: "Fiche entreprise", authRequired: true },
  "app.compare": {
    key: "app.compare",
    label: "Comparateur",
    authRequired: true,
    minimumPlan: "investisseur",
    deniedTitle: "Comparateur reserve au plan Investisseur",
    deniedMessage: "Le comparateur 4 valeurs est active a partir du plan Investisseur.",
    ctaHref: "/tarifs",
    ctaLabel: "Voir les plans",
  },
  "app.content_pack": {
    key: "app.content_pack",
    label: "Pack contenu",
    authRequired: true,
    minimumPlan: "investisseur",
    deniedTitle: "Pack contenu reserve au plan Investisseur",
    deniedMessage: "Le pack audio, video et WhatsApp est disponible a partir du plan Investisseur.",
    ctaHref: "/tarifs",
    ctaLabel: "Debloquer cette fonction",
  },
  "app.academy": { key: "app.academy", label: "Academie", authRequired: true },
  "app.academy_course": { key: "app.academy_course", label: "Cours academie", authRequired: true },
  "app.academy_lesson": { key: "app.academy_lesson", label: "Lecon academie", authRequired: true },
  "app.academy_support": { key: "app.academy_support", label: "Support academie", authRequired: true },
  "app.settings": { key: "app.settings", label: "Parametres", authRequired: true },
  "app.admin_academy": {
    key: "app.admin_academy",
    label: "Admin academie",
    authRequired: true,
    requiredRoles: ["admin"],
    deniedTitle: "Acces reserve a l'administration",
    deniedMessage: "Cette page est reservee aux administrateurs academie.",
    ctaHref: "/app",
    ctaLabel: "Retour a la console",
  },
  "app.access_denied": { key: "app.access_denied", label: "Acces refuse", authRequired: true },
};

export function normalizePlanCode(value: string | null | undefined): string {
  const normalized = (value ?? "standard").trim().toLowerCase();
  return normalized || "standard";
}

export function hasMinimumPlanCode(planCode: string | null | undefined, minimumPlan: PlanCode): boolean {
  const candidate = PLAN_ORDER[normalizePlanCode(planCode) as PlanCode];
  const minimum = PLAN_ORDER[minimumPlan];
  return typeof candidate === "number" && candidate >= minimum;
}

export function formatPlanLabel(value: string | null | undefined): string {
  const normalized = normalizePlanCode(value);
  if (normalized === "standard") return "Decouverte";
  if (normalized === "investisseur") return "Investisseur";
  if (normalized === "pro") return "Pro";
  return normalized.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function getPageAccessRule(pageKey: PageAccessKey): PageAccessRule {
  return PAGE_ACCESS_RULES[pageKey];
}

export function isPageAccessKey(value: string): value is PageAccessKey {
  return value in PAGE_ACCESS_RULES;
}

export function hasPageAccess(
  user: Pick<AuthUser, "roles" | "plan_code"> | null | undefined,
  pageKey: PageAccessKey,
): boolean {
  const rule = getPageAccessRule(pageKey);
  if (!rule.authRequired) {
    return true;
  }
  if (!user) {
    return false;
  }
  if (user.roles.includes("admin")) {
    return true;
  }
  if (rule.requiredRoles && !rule.requiredRoles.some((role) => user.roles.includes(role))) {
    return false;
  }
  if (rule.minimumPlan && !hasMinimumPlanCode(user.plan_code, rule.minimumPlan)) {
    return false;
  }
  return true;
}

export function buildPageDeniedUrl(pageKey: PageAccessKey, nextPath: string): string {
  const params = new URLSearchParams({
    resource: pageKey,
    next: nextPath,
  });
  return `/app/acces-refuse?${params.toString()}`;
}

export function getPageDeniedState(
  pageKey: PageAccessKey,
  user: Pick<AuthUser, "roles" | "plan_code">,
): { title: string; message: string; ctaHref: string; ctaLabel: string } {
  const rule = getPageAccessRule(pageKey);

  if (rule.minimumPlan && !hasMinimumPlanCode(user.plan_code, rule.minimumPlan)) {
    return {
      title: rule.deniedTitle ?? `Fonction reservee au plan ${formatPlanLabel(rule.minimumPlan)}`,
      message:
        rule.deniedMessage ??
        `Votre plan actuel (${formatPlanLabel(user.plan_code)}) ne permet pas encore d'acceder a cette fonctionnalite.`,
      ctaHref: rule.ctaHref ?? "/tarifs",
      ctaLabel: rule.ctaLabel ?? "Voir les plans",
    };
  }

  if (rule.requiredRoles && !rule.requiredRoles.some((role) => user.roles.includes(role))) {
    return {
      title: rule.deniedTitle ?? "Acces reserve",
      message: rule.deniedMessage ?? "Cette page est reservee aux administrateurs.",
      ctaHref: rule.ctaHref ?? "/app",
      ctaLabel: rule.ctaLabel ?? "Retour a la console",
    };
  }

  return {
    title: "Acces refuse",
    message: "Vous n'avez pas les droits necessaires pour acceder a cette page.",
    ctaHref: "/app",
    ctaLabel: "Retour a la console",
  };
}
