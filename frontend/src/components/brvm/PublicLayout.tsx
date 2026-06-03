import type { ReactNode } from "react";

import { SiteFooter } from "@/components/brvm/SiteFooter";
import { SiteHeader } from "@/components/brvm/SiteHeader";

export function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <div className="bogolan-bg flex min-h-screen flex-col bg-background">
      <SiteHeader />
      <main className="flex-1">{children}</main>
      <SiteFooter />
    </div>
  );
}
