import Link from "next/link";
import { TrendingUp } from "lucide-react";

export function SiteFooter() {
  return (
    <footer className="bg-secondary/40 border-t border-border/60">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-2 xl:grid-cols-4">
        <div className="md:col-span-1">
          <div className="flex items-center gap-2">
            <div className="gradient-hero flex h-8 w-8 items-center justify-center rounded-md">
              <TrendingUp className="h-4 w-4 text-cream" />
            </div>
            <span className="font-display text-base font-semibold">BRVM Insight</span>
          </div>
          <p className="mt-3 text-sm text-muted-foreground">
            L'intelligence boursière de la BRVM, à portée de décision. Pour investisseurs particuliers et conseillers UEMOA.
          </p>
        </div>

        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Produit</div>
          <ul className="mt-3 space-y-2 text-sm">
            <li>
              <Link href="/agent" className="hover:text-primary">
                L'Agent IA
              </Link>
            </li>
            <li>
              <Link href="/methodologie" className="hover:text-primary">
                Méthodologie
              </Link>
            </li>
            <li>
              <Link href="/whatsapp" className="hover:text-primary">
                WhatsApp
              </Link>
            </li>
            <li>
              <Link href="/tarifs" className="hover:text-primary">
                Tarifs
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Apprendre</div>
          <ul className="mt-3 space-y-2 text-sm">
            <li>
              <Link href="/academie" className="hover:text-primary">
                Académie BRVM
              </Link>
            </li>
            <li>
              <Link href="/methodologie" className="hover:text-primary">
                Graham · Buffett · Lynch
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Légal</div>
          <ul className="mt-3 space-y-2 text-sm">
            <li className="text-muted-foreground">Données API et démonstrations locales</li>
            <li className="text-muted-foreground">Pas un conseil en investissement</li>
          </ul>
        </div>
      </div>

      <div className="border-t border-border/60">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-2 px-4 py-5 text-xs text-muted-foreground sm:px-6 md:flex-row md:items-center">
          <div className="max-w-md">© {new Date().getFullYear()} BRVM Insight · Abidjan · Dakar · Cotonou</div>
          <div className="max-w-md">Bâti pour l'investisseur ouest-africain</div>
        </div>
      </div>
    </footer>
  );
}
