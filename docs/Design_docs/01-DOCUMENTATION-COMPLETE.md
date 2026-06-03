# 📈 BRVM Insight - Documentation complète

> Plateforme conversationnelle d'analyse boursière dédiée à la **Bourse Régionale des Valeurs Mobilières (BRVM)** d'Afrique de l'Ouest. Un agent IA discute avec l'investisseur, analyse 10 ans d'historique financier, et l'aide à décider via texte, audio et vidéo.

---

## Table des matières

1. [Vision & positionnement](#1-vision--positionnement)
2. [Architecture technique](#2-architecture-technique)
3. [Architecture des routes](#3-architecture-des-routes)
4. [Modules fonctionnels](#4-modules-fonctionnels)
5. [Direction artistique « Bloomberg Africain »](#5-direction-artistique--bloomberg-africain-)
6. [Système de design (tokens)](#6-système-de-design-tokens)
7. [Composants métier](#7-composants-métier)
8. [Modèle de données](#8-modèle-de-données)
9. [Backend & sécurité](#9-backend--sécurité)
10. [UX, accessibilité & i18n](#10-ux-accessibilité--i18n)
11. [Roadmap post-v1](#11-roadmap-post-v1)

---

## 1. Vision & positionnement

**Problème** - l'investisseur particulier ouest-africain n'a pas accès à des analyses
fondamentales claires sur les entreprises cotées à la BRVM. Les rapports annuels
sont longs, en PDF, et pleins de jargon.

**Solution** - un agent conversationnel qui a « lu » les 10 dernières années de
chaque entreprise BRVM, et qui répond en français à des questions naturelles :
> *« Salam, parle-moi de SONATEL sur les 10 dernières années. »*

**Différenciateurs**
- Conversation = interface principale (pas un dashboard d'analyste pro).
- Réponses multi-formats : texte enrichi, audio (3 min), vidéo (90 s).
- Multi-canal : web + WhatsApp (canal du quotidien).
- Méthodologie hybride Graham / Buffett / Lynch, calibrée pour la BRVM.
- Académie intégrée : du débutant à l'expert.

**Cibles**
- Investisseurs particuliers UEMOA (Sénégal, Côte d'Ivoire, Mali, Burkina, Bénin, Togo, Niger, Guinée-Bissau).
- Diaspora africaine.
- SGI, conseillers, family offices (plan Pro).

---

## 2. Architecture technique

| Couche | Technologie |
|---|---|
| Framework | **TanStack Start** v1 (SSR + edge) |
| Build | **Vite 7** |
| UI | **React 19**, **Tailwind CSS v4** (oklch), **shadcn/ui** |
| Routing | TanStack Router (file-based, type-safe) |
| State / data | TanStack Query |
| Charts | Recharts |
| Backend (cible) | **Lovable Cloud** (Supabase managé) - Postgres + Auth + Storage + Edge functions |
| LLM | Lovable AI Gateway (Gemini) |
| TTS | Lovable AI Gateway (audio) |
| Vidéo | Pré-générée v1 (Remotion en v2) |
| Hébergement | Cloudflare Workers (edge) |

**Arborescence**
```
src/
├── routes/                    # File-based routing
│   ├── __root.tsx             # Shell HTML, providers, 404
│   ├── index.tsx              # Landing /
│   ├── agent.tsx              # /agent - démo conversation
│   ├── methodologie.tsx
│   ├── academie.tsx
│   ├── whatsapp.tsx
│   ├── tarifs.tsx
│   ├── connexion.tsx
│   ├── inscription.tsx
│   ├── app.index.tsx          # /app - console agent
│   ├── app.entreprises.tsx
│   ├── app.entreprise.$ticker.tsx
│   ├── app.comparer.tsx
│   ├── app.academie.tsx
│   └── app.parametres.tsx
├── components/
│   ├── brvm/                  # Composants métier
│   │   ├── PublicLayout.tsx
│   │   ├── AppLayout.tsx
│   │   ├── SiteHeader.tsx / SiteFooter.tsx
│   │   ├── ScoreGauge.tsx
│   │   ├── VerdictBadge.tsx
│   │   ├── CompanyAvatar.tsx
│   │   ├── PriceChart.tsx
│   │   └── FinancialsChart.tsx
│   └── ui/                    # shadcn/ui (button, card, tabs, …)
├── data/
│   └── companies.ts           # Mock dataset Top 10 BRVM (10 ans)
├── lib/utils.ts
├── styles.css                 # Design tokens (oklch)
└── router.tsx
```

---

## 3. Architecture des routes

### Public (SEO, SSR)
- `/` - Hero + démo + top 4 entreprises + multi-formats + philosophie + CTA
- `/agent` - Présentation détaillée de la console
- `/methodologie` - Cadre Graham / Buffett / Lynch + adaptations BRVM
- `/academie` - Catalogue des 3 parcours
- `/whatsapp` - Démo de l'agent sur WhatsApp + activation
- `/tarifs` - Découverte / Investisseur / Pro
- `/connexion`, `/inscription`

Chaque route a son propre `head()` avec `title`, `description`, `og:title`, `og:description`.

### App authentifiée
- `/app` - **Console agent** (chat plein écran)
- `/app/entreprises` - Grille des 10 cartes
- `/app/entreprise/$ticker` - Fiche complète, 8 onglets
- `/app/comparer` - Comparateur jusqu'à 4 actions
- `/app/academie` - Lecteur de cours
- `/app/parametres` - Profil + WhatsApp + risque

---

## 4. Modules fonctionnels

### Module 1 - Console agent (cœur)
Layout 3 zones : sidebar conversations · zone chat · panneau contextuel.
- Saisie texte + dictée vocale FR.
- Sélecteur d'entreprise active.
- Réponses en markdown enrichi (titres, tableaux, listes).
- **Cartes intégrées** : mini-graphique 10 ans, jauge score, badge verdict, comparatif.
- **Boutons d'action** : 🔊 Écouter · 🎬 Vidéo récap · 📄 Fiche · 💾 Sauvegarder.
- 3 modes : Analyste senior · Vulgarisation · Décision rapide.

### Module 2 - Résumés multi-formats
- **Texte** : généré par l'IA en direct (PDF téléchargeable).
- **Audio** : TTS Lovable AI ou pré-généré pour les 10 entreprises.
- **Vidéo** : 90 s slides animées, pré-générée v1.

### Module 3 - Fiche entreprise (Top 10 simulées)
SONATEL · BOA CI · ETI · SOLIBRA · SGBCI · BICI CI · ONATEL · CFAO · PALMCI · NSIA Banque
Onglets : Vue d'ensemble · Fondamentaux 10 ans · Graham · Moat Buffett · Lynch · Technique · Sentiment · Risques BRVM. Bouton omniprésent **« Discuter avec l'agent »**.

### Module 4 - Comparateur
Jusqu'à 4 actions côte-à-côte. Recommandation IA « Si vous deviez n'en choisir qu'une… ».

### Module 5 - Académie BRVM
3 parcours : **Débutant** (10 leçons), **Intermédiaire** (12), **Expert** (15). Quiz + certificat.

### Module 6 - Page WhatsApp
Présentation : envoyer un ticker → recevoir analyse texte + audio + lien vidéo.

---

## 5. Direction artistique « Bloomberg Africain »

> La rigueur d'un terminal financier institutionnel + la chaleur des matériaux ouest-africains.

### Inspirations
- **Bloomberg Terminal** / Financial Times pour la rigueur des données.
- **Banques panafricaines** (Ecobank, BOA) pour la sobriété institutionnelle.
- **Bogolan, kente, faso dan fani** pour les motifs discrets en watermark.
- **Photographie sépia** Afrique de l'Ouest (Abidjan, Dakar) pour les visuels.

### Principes
1. **Rigueur typographique** - sérif éditorial pour les titres, sans-serif pour les données. Tabular-nums obligatoires sur tous les chiffres financiers.
2. **Économie chromatique** - palette restreinte : un primaire vert, un accent ocre, deux signaux (bull/bear), plus le neutre. Aucune couleur arbitraire dans les composants.
3. **Espace blanc dense mais respiré** - sections de 80 px verticaux, max-width 7xl (1280 px).
4. **Trame bogolan en watermark** - opacité 4-12 %, jamais en avant-plan.
5. **Or = mise en valeur** - l'ocre doré est réservé aux KPI clés et accents éditoriaux. Pas un bouton commun.

### Palette (HEX référence)
| Token | Light | Dark | Usage |
|---|---|---|---|
| `--background` | `#FAF7F2` crème ivoire | `#1A1A1A` charbon | Fond global |
| `--foreground` | `#1A1A1A` charbon | `#F2EEE5` crème | Texte principal |
| `--primary` (savane) | `#1F4D3F` vert profond | `#2E6E5A` | Actions, liens, jauges hautes |
| `--accent` / `--gold` | `#C8932B` ocre | `#D8A53A` | Titres KPI, badges spéciaux |
| `--gold-ink` | `#8A6A1F` ocre profond | `#D8A53A` | **Texte ocre sur fond clair (AA)** |
| `--terracotta` | `#A24E1F` | `#B65A26` | Signaux secondaires |
| `--bull` (vert marché) | `#2F7D5C` | `#3E9B70` | Variations positives, ACHETER |
| `--bear` (rouge sobre) | `#B0322A` | `#C24A40` | Variations négatives, VENDRE |
| `--neutral` | `#A8A07E` | `#B4AC8C` | Stagnation, CONSERVER |
| `--border` | `#E6DFD2` | `rgba(255,255,255,.10)` | Bordures discrètes |

> **Règle de contraste** : le `--gold` (luminance 0.72) est trop clair en texte sur crème.
> Pour tout texte ocre sur fond clair, utiliser **`--gold-ink`** (0.52). Ratio AA garanti.

### Typographie
- **Display** : Fraunces (sérif moderne, opsz dynamique) - titres H1-H3, KPI, citations.
- **Body** : Inter (sans-serif neutre) - paragraphes, UI, données.
- **Tabular numbers** : `font-variant-numeric: tabular-nums` activé sur `.num`, `.tabular`, et tous les chiffres financiers (cours, ratios, années).
- **Échelle** : 10/12/14/16/18/24/30/36/48/64 px.
- **Letter-spacing** : titres `-0.01em` (Fraunces serré), libellés UPPERCASE `0.18em`.

### Motifs & textures
- `.bogolan-bg` - superposition de 4 dégradés radiaux + 2 trames diagonales, opacité totale ~5 %.
- Dégradé hero : `linear-gradient(135deg, savane 0%, savane-dark 60%, charbon 100%)`.
- Dégradé doré : `linear-gradient(135deg, gold-light 0%, gold-deep 100%)` pour les accents éditoriaux.

### Élévations
- `--shadow-card` - ombre subtile pour les cartes données.
- `--shadow-elegant` - ombre teintée savane pour les CTA et plans premium.

### Iconographie
- **Lucide React** uniquement. Trait fin, taille 16-20 px en UI, 28-40 px en feature.
- Jamais de gradient sur les icônes - seulement la couleur sémantique (`text-primary`, `text-bull`).

---

## 6. Système de design (tokens)

Tout est défini dans `src/styles.css` avec **oklch** (perceptuellement uniforme, meilleur dégradé HDR).

```css
:root {
  --radius: 0.5rem;
  --background: oklch(0.972 0.012 85);          /* crème ivoire */
  --foreground: oklch(0.21 0.005 60);            /* charbon */
  --primary: oklch(0.41 0.07 160);               /* vert savane */
  --primary-foreground: oklch(0.98 0.01 85);
  --accent: oklch(0.72 0.14 75);                 /* ocre */
  --gold: oklch(0.72 0.14 75);
  --gold-ink: oklch(0.52 0.13 70);               /* ocre AA pour texte */
  --bull: oklch(0.55 0.13 155);
  --bear: oklch(0.52 0.18 28);
  --neutral: oklch(0.65 0.04 80);
  --border: oklch(0.88 0.015 80);
  --gradient-hero: linear-gradient(135deg, oklch(0.41 0.07 160) 0%, oklch(0.32 0.06 165) 60%, oklch(0.21 0.005 60) 100%);
  --shadow-elegant: 0 10px 40px -10px oklch(0.41 0.07 160 / 0.18);
}

.dark { /* version sombre - charbon profond, accents plus saturés */ }
```

**Mapping Tailwind** via `@theme inline { --color-primary: var(--primary); … }` - chaque token est exposé en classe utilitaire (`bg-primary`, `text-foreground`, `border-border`, etc.).

### Règles d'or
- **Jamais** de couleur littérale dans un composant (`text-white`, `bg-#fff`).
- Toujours un token sémantique (`text-foreground`, `bg-card`, `border-border`).
- Pour les hiérarchies de couleur sur fond, utiliser `text-foreground/80`, `bg-primary/10`, etc.
- Pour ocre sur fond clair → `text-[color:var(--gold-ink)]`. Pour ocre sur fond sombre → `text-[color:var(--gold)]`.

---

## 7. Composants métier

### `<ScoreGauge score size label />`
Jauge SVG circulaire 0-100. Couleur dérivée du score :
- `>= 75` → bull (vert)
- `>= 55` → gold (ocre)
- `>= 40` → neutral
- `<  40` → bear (rouge)

### `<VerdictBadge verdict size />`
Pill avec icône directionnelle.
- `ACHETER` → bull, ↑
- `CONSERVER` → gold-ink (texte) sur gold/20 (fond), →
- `VENDRE` → bear, ↓

### `<CompanyAvatar ticker color size />`
Carré coloré avec les 2 premières lettres du ticker. Couleur passée par les données.

### `<PriceChart data />` / `<FinancialsChart data />`
Recharts AreaChart / BarChart, axes en tabular-nums, tooltips sobres, couleurs de la palette.

### `<PublicLayout>` / `<AppLayout>`
Wrappers fournissant header + footer (public) ou sidebar verticale (app).

---

## 8. Modèle de données

```ts
// src/data/companies.ts
type Verdict = "ACHETER" | "CONSERVER" | "VENDRE";

interface YearlyFinancials {
  year: number;
  revenue: number;        // M FCFA
  netIncome: number;
  margin: number;         // %
  roe: number;            // %
  dividend: number;       // FCFA / action
}

interface Company {
  ticker: string;          // SNTS, BOAC, ETIT…
  name: string;
  fullName: string;
  sector: string;
  country: string;
  logoColor: string;
  marketCap: number;       // Mds FCFA
  currentPrice: number;
  priceChange: number;     // %
  pe: number; pb: number; peg: number;
  dividendYield: number;
  rsi: number; macd: "bullish" | "bearish" | "neutral";
  beta: number;
  score: number;           // 0-100 composite
  verdict: Verdict;
  scoreBreakdown: { fundamentals; technical; sentiment; governance; valuation };
  lynchCategory: "slow-grower" | "stalwart" | "fast-grower" | "cyclical";
  moatStrength: "faible" | "moyen" | "fort";
  moatDescription: string;
  grahamCriteria: { label; passes; detail }[];
  financials: YearlyFinancials[]; // 10 ans
  prices: PricePoint[];           // mensuel 10 ans
  news: { title; date; source; sentiment }[];
  risks: string[]; catalysts: string[];
  summary: string;
  longTermAnalysis: string;
}
```

**Top 10 BRVM simulé** : SONATEL (SNTS), BOA Côte d'Ivoire (BOAC), Ecobank Transnational (ETIT), Solibra (SLBC), SGB Côte d'Ivoire (SGBC), BICI CI (BICC), ONATEL (ONTBF), CFAO Motors CI (CFAC), Palm CI (PALC), NSIA Banque (NSBC).

---

## 9. Backend & sécurité

### Tables (Lovable Cloud / Supabase)
- `profiles` - id, full_name, country, risk_profile, locale
- `user_roles` - user_id, role enum(`admin`,`pro`,`standard`) - **table séparée, jamais dans `profiles`**
- `companies`, `financials_yearly`, `prices_daily`, `composite_scores`, `news`
- `conversations`, `chat_messages`, `saved_analyses`
- `watchlists`, `lesson_progress`

### Edge functions
- `agent-chat` - streaming via Lovable AI Gateway (Gemini). Reçoit `ticker_active` + `mode`, charge les 10 ans depuis la DB, injecte dans le system prompt, retourne le markdown + actions.
- `generate-audio-summary` - TTS de la réponse.

### RLS
- Toutes les tables utilisateur ont RLS `enable`.
- Policy standard : `auth.uid() = user_id`.
- Vérification de rôle via `public.has_role(auth.uid(), 'admin')` (SECURITY DEFINER).

### Auth
- Email + password.
- Google OAuth.
- Pas de stockage de rôle en `localStorage` (escalade de privilèges).

---

## 10. UX, accessibilité & i18n

- **FR par défaut**, EN prêt (i18n key-based).
- **Devises** : FCFA + EUR togglable (≈ 1 EUR = 656 FCFA).
- **Mode sombre** : terminal financier nocturne, contrastes vérifiés.
- **Tabular-nums** sur tous les chiffres financiers.
- **Skeletons** systématiques pendant le chargement.
- **Mobile-first** : chat pleine largeur, fiche en accordéon vertical.
- **Tooltips pédagogiques** sur PER, ROE, PEG, etc.
- **WCAG AA** : contraste vérifié sur tous les textes (notamment ocre → utiliser `--gold-ink` sur fond clair).
- **Clavier** : tous les boutons audio/vidéo accessibles, focus visible (ring savane).

---

## 11. Roadmap post-v1

- Connexion réelle BRVM / Sika Finance / Africabourse (extraction PDF rapports annuels en Python).
- WhatsApp Business API + Twilio (canal réel avec OTP).
- Génération vidéo dynamique (Remotion + voix ElevenLabs).
- Backtest de stratégies, portfolio tracker.
- Notifications push résultats trimestriels.
- Mobile native (Expo) avec mêmes composants.

---

*Document v1 - BRVM Insight · Avril 2026*
