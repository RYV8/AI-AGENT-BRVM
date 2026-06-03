# 🎨 Script complet - Reproduire le design « Bloomberg Africain »

> Ce document contient **tout le code nécessaire** pour reproduire le design system de BRVM Insight dans n'importe quel outil : Tailwind CSS v4, CSS pur, Figma tokens (W3C), Style Dictionary, ou même un nouveau projet React from scratch.

---

## Sommaire

1. [Tokens W3C (universels - Figma, Style Dictionary)](#1-tokens-w3c)
2. [CSS pur (HTML / vanilla / autre framework)](#2-css-pur)
3. [Tailwind CSS v4 (recommandé)](#3-tailwind-css-v4)
4. [Tailwind v3 (legacy)](#4-tailwind-v3-legacy)
5. [Polices Google Fonts](#5-polices-google-fonts)
6. [Composants de référence (HTML+CSS)](#6-composants-de-référence)
7. [Script bash d'installation complète](#7-script-bash-installation)

---

## 1. Tokens W3C

Format universel (Figma Tokens, Style Dictionary, Tokens Studio).

```json
{
  "$schema": "https://design-tokens.github.io/community-group/format/",
  "color": {
    "background":   { "$type": "color", "$value": "oklch(0.972 0.012 85)"  },
    "foreground":   { "$type": "color", "$value": "oklch(0.21 0.005 60)"   },
    "card":         { "$type": "color", "$value": "oklch(0.985 0.008 85)"  },
    "primary":      { "$type": "color", "$value": "oklch(0.41 0.07 160)"   },
    "primary-fg":   { "$type": "color", "$value": "oklch(0.98 0.01 85)"    },
    "accent":       { "$type": "color", "$value": "oklch(0.72 0.14 75)"    },
    "gold":         { "$type": "color", "$value": "oklch(0.72 0.14 75)"    },
    "gold-ink":     { "$type": "color", "$value": "oklch(0.52 0.13 70)"    },
    "terracotta":   { "$type": "color", "$value": "oklch(0.52 0.16 38)"    },
    "bull":         { "$type": "color", "$value": "oklch(0.55 0.13 155)"   },
    "bear":         { "$type": "color", "$value": "oklch(0.52 0.18 28)"    },
    "neutral":      { "$type": "color", "$value": "oklch(0.65 0.04 80)"    },
    "muted":        { "$type": "color", "$value": "oklch(0.94 0.012 80)"   },
    "muted-fg":     { "$type": "color", "$value": "oklch(0.45 0.015 70)"   },
    "border":       { "$type": "color", "$value": "oklch(0.88 0.015 80)"   }
  },
  "font": {
    "display":      { "$type": "fontFamily", "$value": "Fraunces, ui-serif, Georgia, serif" },
    "body":         { "$type": "fontFamily", "$value": "Inter, ui-sans-serif, system-ui, sans-serif" }
  },
  "radius": {
    "sm": { "$type": "dimension", "$value": "0.25rem" },
    "md": { "$type": "dimension", "$value": "0.375rem" },
    "lg": { "$type": "dimension", "$value": "0.5rem" },
    "xl": { "$type": "dimension", "$value": "0.75rem" }
  },
  "shadow": {
    "card":    { "$type": "shadow", "$value": "0 1px 3px oklch(0.21 0.005 60 / 0.08), 0 4px 12px oklch(0.21 0.005 60 / 0.04)" },
    "elegant": { "$type": "shadow", "$value": "0 10px 40px -10px oklch(0.41 0.07 160 / 0.18)" }
  }
}
```

> **Équivalents HEX** (pour outils sans support oklch) :
> bg `#FAF7F2` · fg `#1A1A1A` · primary `#1F4D3F` · gold `#C8932B` · gold-ink `#8A6A1F` · terracotta `#A24E1F` · bull `#2F7D5C` · bear `#B0322A` · border `#E6DFD2` · charcoal-dark `#0E0F11`.

---

## 2. CSS pur

Copier-coller dans un `<style>` ou un fichier `.css`. Utilisable dans n'importe quel projet HTML.

```css
/* --- BRVM Insight - Design system v1 --- */
@import url("https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@300;400;500;600;700&display=swap");

:root {
  --radius: 0.5rem;

  /* Couleurs */
  --background:    oklch(0.972 0.012 85);
  --foreground:    oklch(0.21 0.005 60);
  --card:          oklch(0.985 0.008 85);
  --card-fg:       oklch(0.21 0.005 60);
  --primary:       oklch(0.41 0.07 160);   /* Vert savane */
  --primary-fg:    oklch(0.98 0.01 85);
  --accent:        oklch(0.72 0.14 75);    /* Ocre doré */
  --gold:          oklch(0.72 0.14 75);
  --gold-ink:      oklch(0.52 0.13 70);    /* Ocre AA pour TEXTE sur fond clair */
  --terracotta:    oklch(0.52 0.16 38);
  --bull:          oklch(0.55 0.13 155);
  --bear:          oklch(0.52 0.18 28);
  --neutral:       oklch(0.65 0.04 80);
  --muted:         oklch(0.94 0.012 80);
  --muted-fg:      oklch(0.45 0.015 70);
  --border:        oklch(0.88 0.015 80);
  --cream:         oklch(0.972 0.012 85);
  --charcoal:      oklch(0.21 0.005 60);

  /* Dégradés */
  --gradient-hero: linear-gradient(135deg, oklch(0.41 0.07 160) 0%, oklch(0.32 0.06 165) 60%, oklch(0.21 0.005 60) 100%);
  --gradient-gold: linear-gradient(135deg, oklch(0.78 0.13 78) 0%, oklch(0.65 0.15 65) 100%);

  /* Élévations */
  --shadow-card:    0 1px 3px oklch(0.21 0.005 60 / 0.08), 0 4px 12px oklch(0.21 0.005 60 / 0.04);
  --shadow-elegant: 0 10px 40px -10px oklch(0.41 0.07 160 / 0.18);

  /* Polices */
  --font-display: "Fraunces", ui-serif, Georgia, serif;
  --font-body:    "Inter", ui-sans-serif, system-ui, sans-serif;
}

/* Mode sombre - ajouter class "dark" sur <html> ou <body> */
.dark {
  --background:    oklch(0.16 0.005 60);
  --foreground:    oklch(0.95 0.01 85);
  --card:          oklch(0.21 0.006 60);
  --primary:       oklch(0.55 0.09 160);
  --accent:        oklch(0.78 0.14 75);
  --gold:          oklch(0.78 0.14 75);
  --gold-ink:      oklch(0.78 0.14 75);
  --terracotta:    oklch(0.62 0.17 32);
  --bull:          oklch(0.65 0.14 155);
  --bear:          oklch(0.62 0.18 28);
  --muted:         oklch(0.26 0.008 60);
  --muted-fg:      oklch(0.7 0.015 70);
  --border:        oklch(0.95 0.01 85 / 10%);
}

/* Base */
* { box-sizing: border-box; border-color: var(--border); }
html, body { margin: 0; }
body {
  background: var(--background);
  color: var(--foreground);
  font-family: var(--font-body);
  font-feature-settings: "ss01", "cv11";
  -webkit-font-smoothing: antialiased;
}

h1, h2, h3, .font-display {
  font-family: var(--font-display);
  font-feature-settings: "ss01";
  letter-spacing: -0.01em;
  font-weight: 600;
}

.tabular, .num {
  font-variant-numeric: tabular-nums;
  font-feature-settings: "tnum";
}

/* Watermark bogolan - trame géométrique discrète */
.bogolan-bg {
  background-image:
    radial-gradient(circle at 20% 30%, oklch(0.72 0.14 75 / 0.04) 0, transparent 40%),
    radial-gradient(circle at 80% 70%, oklch(0.41 0.07 160 / 0.05) 0, transparent 40%),
    repeating-linear-gradient(45deg,  oklch(0.21 0.005 60 / 0.012) 0 1px, transparent 1px 14px),
    repeating-linear-gradient(-45deg, oklch(0.21 0.005 60 / 0.012) 0 1px, transparent 1px 14px);
}

.gradient-hero      { background: var(--gradient-hero); color: var(--cream); }
.gradient-gold      { background: var(--gradient-gold); color: var(--charcoal); }
.text-gradient-gold {
  background: var(--gradient-gold);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

/* Utilitaires sémantiques */
.text-bull { color: var(--bull); }
.text-bear { color: var(--bear); }
.text-gold-ink { color: var(--gold-ink); }
```

---

## 3. Tailwind CSS v4

C'est le setup utilisé en production. Fichier unique `src/styles.css` :

```css
@import "tailwindcss" source(none);
@source "../src";
@import "tw-animate-css";

@custom-variant dark (&:is(.dark *));

@import url("https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700;9..144,800&family=Inter:wght@300;400;500;600;700&display=swap");

@theme inline {
  --color-background: var(--background);
  --color-foreground: var(--foreground);
  --color-card: var(--card);
  --color-primary: var(--primary);
  --color-primary-foreground: var(--primary-foreground);
  --color-accent: var(--accent);
  --color-muted: var(--muted);
  --color-muted-foreground: var(--muted-foreground);
  --color-border: var(--border);
  --color-bull: var(--bull);
  --color-bear: var(--bear);
  --color-gold: var(--gold);
  --color-gold-ink: var(--gold-ink);
  --color-terracotta: var(--terracotta);
  --color-cream: var(--cream);
  --color-charcoal: var(--charcoal);
  --font-display: var(--font-display);
  --font-body: var(--font-body);
  --radius-sm: calc(var(--radius) - 4px);
  --radius-md: calc(var(--radius) - 2px);
  --radius-lg: var(--radius);
  --radius-xl: calc(var(--radius) + 4px);
}

:root {
  --radius: 0.5rem;
  --background: oklch(0.972 0.012 85);
  --foreground: oklch(0.21 0.005 60);
  --card: oklch(0.985 0.008 85);
  --primary: oklch(0.41 0.07 160);
  --primary-foreground: oklch(0.98 0.01 85);
  --accent: oklch(0.72 0.14 75);
  --muted: oklch(0.94 0.012 80);
  --muted-foreground: oklch(0.45 0.015 70);
  --border: oklch(0.88 0.015 80);
  --bull: oklch(0.55 0.13 155);
  --bear: oklch(0.52 0.18 28);
  --gold: oklch(0.72 0.14 75);
  --gold-ink: oklch(0.52 0.13 70);
  --terracotta: oklch(0.52 0.16 38);
  --cream: oklch(0.972 0.012 85);
  --charcoal: oklch(0.21 0.005 60);
  --gradient-hero: linear-gradient(135deg, oklch(0.41 0.07 160) 0%, oklch(0.32 0.06 165) 60%, oklch(0.21 0.005 60) 100%);
  --gradient-gold: linear-gradient(135deg, oklch(0.78 0.13 78) 0%, oklch(0.65 0.15 65) 100%);
  --shadow-elegant: 0 10px 40px -10px oklch(0.41 0.07 160 / 0.18);
  --shadow-card: 0 1px 3px oklch(0.21 0.005 60 / 0.08), 0 4px 12px oklch(0.21 0.005 60 / 0.04);
  --font-display: "Fraunces", ui-serif, Georgia, serif;
  --font-body: "Inter", ui-sans-serif, system-ui, sans-serif;
}

.dark {
  --background: oklch(0.16 0.005 60);
  --foreground: oklch(0.95 0.01 85);
  --card: oklch(0.21 0.006 60);
  --primary: oklch(0.55 0.09 160);
  --accent: oklch(0.78 0.14 75);
  --muted: oklch(0.26 0.008 60);
  --muted-foreground: oklch(0.7 0.015 70);
  --border: oklch(0.95 0.01 85 / 10%);
  --bull: oklch(0.65 0.14 155);
  --bear: oklch(0.62 0.18 28);
  --gold: oklch(0.78 0.14 75);
  --gold-ink: oklch(0.78 0.14 75);
  --terracotta: oklch(0.62 0.17 32);
}

@layer base {
  * { border-color: var(--color-border); }
  body {
    background-color: var(--color-background);
    color: var(--color-foreground);
    font-family: var(--font-body);
    font-feature-settings: "ss01", "cv11";
  }
  h1, h2, h3, .font-display {
    font-family: var(--font-display);
    letter-spacing: -0.01em;
  }
  .tabular, .num {
    font-variant-numeric: tabular-nums;
    font-feature-settings: "tnum";
  }
  .bogolan-bg {
    background-image:
      radial-gradient(circle at 20% 30%, oklch(0.72 0.14 75 / 0.04) 0, transparent 40%),
      radial-gradient(circle at 80% 70%, oklch(0.41 0.07 160 / 0.05) 0, transparent 40%),
      repeating-linear-gradient(45deg,  oklch(0.21 0.005 60 / 0.012) 0 1px, transparent 1px 14px),
      repeating-linear-gradient(-45deg, oklch(0.21 0.005 60 / 0.012) 0 1px, transparent 1px 14px);
  }
  .gradient-hero { background: var(--gradient-hero); }
  .gradient-gold { background: var(--gradient-gold); }
  .text-gradient-gold {
    background: var(--gradient-gold);
    -webkit-background-clip: text; background-clip: text; color: transparent;
  }
}
```

---

## 4. Tailwind v3 (legacy)

```js
// tailwind.config.js
module.exports = {
  darkMode: ["class"],
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        card: "var(--card)",
        primary:   { DEFAULT: "var(--primary)", foreground: "var(--primary-foreground)" },
        accent:    "var(--accent)",
        muted:     { DEFAULT: "var(--muted)", foreground: "var(--muted-foreground)" },
        border:    "var(--border)",
        bull:      "var(--bull)",
        bear:      "var(--bear)",
        gold:      "var(--gold)",
        "gold-ink":"var(--gold-ink)",
        terracotta:"var(--terracotta)",
        cream:     "var(--cream)",
        charcoal:  "var(--charcoal)",
      },
      fontFamily: {
        display: ["Fraunces", "Georgia", "serif"],
        body:    ["Inter", "system-ui", "sans-serif"],
      },
      borderRadius: { lg: "var(--radius)", md: "calc(var(--radius) - 2px)", sm: "calc(var(--radius) - 4px)" },
      boxShadow: {
        card:    "var(--shadow-card)",
        elegant: "var(--shadow-elegant)",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};
```

Et le même bloc `:root { ... }` du § 3 dans `src/index.css`.

---

## 5. Polices Google Fonts

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700;9..144,800&family=Inter:wght@300;400;500;600;700&display=swap">
```

> **Fraunces** - sérif moderne avec axe `opsz` (taille optique) qui s'épaissit aux grandes tailles. Parfait pour les titres éditoriaux. Open-source SIL OFL.
> **Inter** - sans-serif neutre conçu pour les écrans, ligatures et tabular-nums excellents.

---

## 6. Composants de référence

### Bouton primaire (Lancer l'agent)
```html
<a class="inline-flex h-10 items-center gap-2 rounded-md px-5 text-sm font-medium gradient-hero" style="color: var(--cream);">
  Lancer l'agent →
</a>
```

### Badge verdict
```html
<span class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold uppercase tracking-wider"
      style="background: color-mix(in oklab, var(--bull) 15%, transparent);
             color: var(--bull);
             border-color: color-mix(in oklab, var(--bull) 40%, transparent);">
  ↑ ACHETER
</span>
```

### Carte entreprise
```html
<a class="block rounded-xl border bg-card p-5 shadow-sm hover:shadow-md transition" href="#">
  <div class="flex items-start justify-between">
    <div class="flex items-center gap-3">
      <div class="flex h-10 w-10 items-center justify-center rounded-md font-display font-semibold text-white" style="background:#1F4D3F;">SN</div>
      <div>
        <div class="font-display font-semibold">SONATEL</div>
        <div class="text-xs" style="color:var(--muted-foreground)">Télécommunications · Sénégal</div>
      </div>
    </div>
    <!-- Score gauge SVG -->
  </div>
  <div class="mt-4 flex items-center justify-between border-t pt-3">
    <span class="..."> ↑ ACHETER </span>
    <div class="text-right">
      <div class="font-display tabular text-base font-semibold">19 800 <span class="text-xs" style="color:var(--muted-foreground)">FCFA</span></div>
      <div class="text-xs tabular" style="color:var(--bull)">+1.24%</div>
    </div>
  </div>
</a>
```

### Score Gauge (SVG)
```html
<svg width="100" height="100" style="transform: rotate(-90deg);">
  <circle cx="50" cy="50" r="42" stroke="var(--border)" stroke-width="8" fill="none"/>
  <circle cx="50" cy="50" r="42" stroke="var(--bull)" stroke-width="8" fill="none"
          stroke-dasharray="263.9" stroke-dashoffset="42.2" stroke-linecap="round"/>
</svg>
```

### Section hero
```html
<section style="background: var(--gradient-hero);" class="relative overflow-hidden">
  <div class="mx-auto max-w-7xl px-6 py-24" style="color: var(--cream);">
    <h1 class="font-display text-5xl md:text-6xl font-semibold leading-tight">
      Discutez avec <span class="text-gradient-gold">l'expert BRVM</span>
    </h1>
    <p class="mt-6 max-w-xl opacity-80">10 ans d'historique de chaque entreprise, dans une conversation.</p>
  </div>
</section>
```

---

## 7. Script bash - Installation

Crée un projet TanStack Start prêt avec le design system, en une commande :

```bash
#!/usr/bin/env bash
set -euo pipefail

PROJECT_NAME="${1:-brvm-insight}"

echo "→ Création du projet $PROJECT_NAME"
bun create vite "$PROJECT_NAME" --template react-ts
cd "$PROJECT_NAME"

echo "→ Installation des dépendances"
bun add @tanstack/react-router @tanstack/router-plugin @tanstack/react-query \
        recharts lucide-react clsx tailwind-merge class-variance-authority \
        @radix-ui/react-slot @radix-ui/react-tabs
bun add -D tailwindcss@latest @tailwindcss/vite tw-animate-css

echo "→ Création des dossiers"
mkdir -p src/routes src/components/{brvm,ui} src/data src/lib

echo "→ Écriture de src/styles.css (design system)"
cat > src/styles.css <<'CSS'
# ... copier le bloc Tailwind v4 du § 3 ...
CSS

echo "→ Configuration Vite"
cat > vite.config.ts <<'VITE'
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [react(), tailwind()],
  resolve: { alias: { "@": "/src" } },
});
VITE

echo "→ Initialisation des composants shadcn/ui"
bunx shadcn@latest init -d
bunx shadcn@latest add button card tabs input label sheet

echo "→ Lancement"
bun dev

echo "✓ Projet prêt sur http://localhost:5173"
echo "  Tokens disponibles : bg-primary, text-foreground, text-bull, text-gold-ink, gradient-hero, bogolan-bg, …"
```

---

## ✅ Checklist d'application correcte du design

Avant de livrer une page, vérifier :

- [ ] **Aucune couleur littérale** (`text-white`, `#fff`, `rgb(...)`) dans les composants - uniquement des tokens.
- [ ] **Tabular-nums** sur tous les chiffres financiers (cours, ratios, années).
- [ ] **Texte ocre sur fond clair** → `text-[color:var(--gold-ink)]`, jamais `--gold` (ratio AA insuffisant).
- [ ] **Texte cream/X** uniquement sur fond foncé (hero, dark mode, mockup phone).
- [ ] **Tous les boutons** ont un état focus visible (`ring-ring`).
- [ ] **Mobile** : la page tient en 360 px sans scroll horizontal.
- [ ] **Mode sombre** vérifié visuellement (toggle `<html class="dark">`).
- [ ] **Polices Fraunces et Inter** chargées depuis Google Fonts.
- [ ] **Watermark bogolan** appliqué sur les fonds principaux (pas sur les cards).

---

*Script v1 - BRVM Insight · « Bloomberg Africain » · Avril 2026*
