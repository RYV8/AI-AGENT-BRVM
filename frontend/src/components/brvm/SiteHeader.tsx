"use client";

import { useState } from "react";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, Sparkles, TrendingUp } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Sheet, SheetClose, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { openOnboarding } from "@/lib/onboarding";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Accueil" },
  { href: "/agent", label: "L'Agent" },
  { href: "/methodologie", label: "Méthodologie" },
  { href: "/academie", label: "Académie" },
  { href: "/whatsapp", label: "WhatsApp" },
  { href: "/tarifs", label: "Tarifs" },
] as const;

function isActive(pathname: string, href: string) {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function SiteHeader() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 w-full border-b border-border/60 bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
        <Link href="/" className="flex min-w-0 items-center gap-2">
          <div className="gradient-hero flex h-9 w-9 shrink-0 items-center justify-center rounded-md">
            <TrendingUp className="h-5 w-5 text-cream" />
          </div>
          <div className="min-w-0 leading-tight">
            <div className="truncate font-display text-base font-semibold tracking-tight sm:text-lg">BRVM Insight</div>
            <div className="hidden text-[10px] uppercase tracking-[0.18em] text-muted-foreground sm:block">
              Agent IA · Bourse UEMOA
            </div>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={cn(
                "rounded-md px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground",
                isActive(pathname, link.href) && "bg-muted text-foreground",
              )}
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          <Button variant="outline" size="sm" onClick={openOnboarding}>
            <Sparkles className="h-4 w-4" /> Revoir le guide
          </Button>
          <Button asChild variant="ghost" size="sm">
            <Link href="/connexion">Se connecter</Link>
          </Button>
          <Button asChild size="sm" variant="heroGradient">
            <Link href="/app">Lancer l'agent</Link>
          </Button>
        </div>

        <Sheet open={open} onOpenChange={setOpen}>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" className="shrink-0 md:hidden">
              <Menu className="h-5 w-5" />
            </Button>
          </SheetTrigger>
          <SheetContent side="right" className="w-[88vw] max-w-72">
            <div className="mt-8 flex flex-col gap-1">
              {links.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={() => setOpen(false)}
                  className={cn(
                    "rounded-md px-3 py-3 text-base font-medium text-muted-foreground transition-colors hover:bg-muted hover:text-foreground",
                    isActive(pathname, link.href) && "bg-muted text-foreground",
                  )}
                >
                  {link.label}
                </Link>
              ))}

              <div className="mt-4 flex flex-col gap-2 border-t pt-4">
                <SheetClose asChild>
                  <Button variant="outline" onClick={openOnboarding}>
                    <Sparkles className="h-4 w-4" /> Revoir le guide
                  </Button>
                </SheetClose>
                <Button asChild variant="outline">
                  <Link href="/connexion" onClick={() => setOpen(false)}>
                    Se connecter
                  </Link>
                </Button>
                <Button asChild variant="heroGradient">
                  <Link href="/app" onClick={() => setOpen(false)}>
                    Lancer l'agent
                  </Link>
                </Button>
              </div>
            </div>
          </SheetContent>
        </Sheet>
      </div>
    </header>
  );
}
