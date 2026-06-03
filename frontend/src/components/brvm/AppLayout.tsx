"use client";

import { useState, type ReactNode } from "react";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  Building2,
  GitCompare,
  GraduationCap,
  Loader2,
  LogOut,
  Menu,
  MessageSquare,
  ShieldCheck,
  Settings,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Sheet, SheetClose, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { logout, type AuthUser } from "@/lib/auth";
import { hasPageAccess, type PageAccessKey } from "@/lib/access-control";
import { getApiErrorMessage } from "@/lib/http";
import { openOnboarding } from "@/lib/onboarding";
import { cn } from "@/lib/utils";

type NavItem = {
  href: string;
  label: string;
  icon: typeof MessageSquare;
  exact?: boolean;
  accessKey: PageAccessKey;
};

const nav: NavItem[] = [
  { href: "/app", label: "Console agent", icon: MessageSquare, exact: true, accessKey: "app.console" },
  { href: "/app/entreprises", label: "Entreprises", icon: Building2, accessKey: "app.companies" },
  { href: "/app/comparer", label: "Comparateur", icon: GitCompare, accessKey: "app.compare" },
  { href: "/app/academie", label: "Academie", icon: GraduationCap, accessKey: "app.academy" },
  { href: "/app/admin/academie", label: "Admin academie", icon: ShieldCheck, accessKey: "app.admin_academy" },
  { href: "/app/parametres", label: "Parametres", icon: Settings, accessKey: "app.settings" },
];

function isActive(pathname: string, href: string, exact?: boolean) {
  if (exact) return pathname === href;
  return pathname === href || pathname.startsWith(`${href}/`);
}

function formatPlanCode(value: string): string {
  return value.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function NavLink({
  href,
  label,
  icon: Icon,
  exact,
  pathname,
  onClick,
}: {
  href: string;
  label: string;
  icon: typeof MessageSquare;
  exact?: boolean;
  pathname: string;
  onClick?: () => void;
}) {
  const active = isActive(pathname, href, exact);

  return (
    <Link
      href={href}
      onClick={onClick}
      className={cn(
        "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium text-sidebar-foreground/80 transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
        active && "bg-sidebar-accent text-sidebar-accent-foreground",
      )}
    >
      <Icon className="h-4 w-4" />
      {label}
    </Link>
  );
}

export function AppLayout({ children, authUser }: { children: ReactNode; authUser: AuthUser }) {
  const pathname = usePathname();
  const [loggingOut, setLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);

  const visibleNav = nav.filter((item) => hasPageAccess(authUser, item.accessKey));
  const profileLabel = authUser.full_name || authUser.email;
  const roleLabel = authUser.roles.includes("admin") ? "Admin" : "Utilisateur";

  async function handleLogout() {
    setLoggingOut(true);
    setLogoutError(null);

    try {
      await logout();
      window.location.assign("/connexion?reason=signed_out");
    } catch (error) {
      setLogoutError(getApiErrorMessage(error, "Deconnexion impossible."));
      setLoggingOut(false);
    }
  }

  function renderUserCard() {
    return (
      <div className="rounded-md bg-sidebar-accent/50 p-3 text-[11px] text-muted-foreground">
        <div className="font-semibold text-foreground">{profileLabel}</div>
        <div className="mt-1 truncate">{authUser.email}</div>
        <div className="mt-2 uppercase tracking-[0.18em]">{roleLabel} · Plan {formatPlanCode(authUser.plan_code)}</div>
        <Button type="button" variant="outline" className="mt-3 w-full justify-start" onClick={handleLogout} disabled={loggingOut}>
          {loggingOut ? <Loader2 className="h-4 w-4 animate-spin" /> : <LogOut className="h-4 w-4" />} Se deconnecter
        </Button>
        {logoutError ? <div className="mt-2 text-destructive">{logoutError}</div> : null}
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-background">
      <aside className="hidden w-60 shrink-0 flex-col border-r bg-sidebar lg:flex">
        <Link href="/" className="flex items-center gap-2 border-b px-5 py-4">
          <div className="gradient-hero flex h-8 w-8 items-center justify-center rounded-md">
            <TrendingUp className="h-4 w-4 text-cream" />
          </div>
          <span className="font-display text-base font-semibold">BRVM Insight</span>
        </Link>

        <nav className="flex-1 space-y-1 p-3">
          {visibleNav.map((item) => (
            <NavLink key={item.href} pathname={pathname} {...item} />
          ))}

          <div className="pt-3">
            <Button variant="outline" className="w-full justify-start" onClick={openOnboarding}>
              <Sparkles className="h-4 w-4" /> Revoir le guide
            </Button>
          </div>
        </nav>

        <div className="border-t p-3 text-[11px] text-muted-foreground">
          <div className="mb-3 flex items-center gap-2 rounded-md bg-sidebar-accent/50 p-2">
            <BarChart3 className="h-4 w-4 text-primary" />
            <div>
              <div className="font-semibold text-foreground">Plan {formatPlanCode(authUser.plan_code)}</div>
              <Link href="/tarifs" className="text-primary hover:underline">
                Voir les offres
              </Link>
            </div>
          </div>
          {renderUserCard()}
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="sticky top-0 z-30 border-b bg-background/90 px-4 py-3 backdrop-blur lg:hidden">
          <div className="flex items-center justify-between gap-3">
            <Link href="/" className="flex items-center gap-2">
              <div className="gradient-hero flex h-8 w-8 items-center justify-center rounded-md">
                <TrendingUp className="h-4 w-4 text-cream" />
              </div>
              <span className="font-display text-sm font-semibold sm:text-base">BRVM Insight</span>
            </Link>

            <Sheet>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" className="shrink-0">
                  <Menu className="h-5 w-5" />
                </Button>
              </SheetTrigger>
              <SheetContent side="right" className="w-[88vw] max-w-72 bg-sidebar">
                <div className="mt-6">
                  <div className="mb-4 flex items-center gap-2">
                    <div className="gradient-hero flex h-8 w-8 items-center justify-center rounded-md">
                      <TrendingUp className="h-4 w-4 text-cream" />
                    </div>
                    <div>
                      <div className="font-display text-base font-semibold">BRVM Insight</div>
                      <div className="text-[10px] uppercase tracking-[0.18em] text-muted-foreground">Console BRVM</div>
                    </div>
                  </div>

                  <nav className="space-y-1">
                    {visibleNav.map((item) => (
                      <NavLink key={item.href} pathname={pathname} {...item} />
                    ))}
                  </nav>

                  <SheetClose asChild>
                    <Button variant="outline" className="mt-4 w-full justify-start" onClick={openOnboarding}>
                      <Sparkles className="h-4 w-4" /> Revoir le guide
                    </Button>
                  </SheetClose>

                  <div className="mt-6 space-y-3">
                    {renderUserCard()}
                    <div className="rounded-md border bg-sidebar-accent/60 p-3 text-xs text-muted-foreground">
                      <div className="font-semibold text-foreground">Plan {formatPlanCode(authUser.plan_code)}</div>
                      <p className="mt-1 leading-relaxed">Authentification geree par cookie HttpOnly et controle d'acces cote serveur.</p>
                      <Button asChild size="sm" variant="outline" className="mt-3 w-full">
                        <Link href="/tarifs">Voir les plans</Link>
                      </Button>
                    </div>
                  </div>
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>

        {children}
      </div>
    </div>
  );
}
