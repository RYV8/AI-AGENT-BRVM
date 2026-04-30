import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource/fraunces/400.css";
import "@fontsource/fraunces/500.css";
import "@fontsource/fraunces/600.css";
import "@fontsource/fraunces/700.css";
import "@fontsource/fraunces/800.css";
import "@fontsource/inter/300.css";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";

import { OnboardingDialog } from "@/components/brvm/OnboardingDialog";

import "./globals.css";

export const metadata: Metadata = {
  title: "BRVM Insight",
  description: "Plateforme conversationnelle d'analyse boursiere BRVM",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body>
        <OnboardingDialog />
        {children}
      </body>
    </html>
  );
}
