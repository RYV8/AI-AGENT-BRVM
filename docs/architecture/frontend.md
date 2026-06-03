# Frontend

## Role

Le frontend est une application Next.js App Router qui presente:
- le site public,
- la console agent protegee,
- les pages entreprise,
- l'academy,
- les pages de comparaison, chat, realtime, billing et WhatsApp.

## Structure generale

```mermaid
flowchart LR
    PUBLIC[Public pages] --> SHELL1[Root layout + SiteHeader + SiteFooter]
    APP[Protected app pages] --> SHELL2[/app layout + AppLayout/]
    SHELL1 --> LIB1[frontend/src/lib/api.ts]
    SHELL2 --> LIB1
    LIB1 --> API[Backend FastAPI]

    PUBLIC --> HOME[/ /]
    PUBLIC --> AGENT[/agent/]
    PUBLIC --> METHODO[/methodologie/]
    PUBLIC --> ACAD[/academie/]
    PUBLIC --> WA[/whatsapp/]
    PUBLIC --> PRICING[/tarifs/]

    APP --> CONSOLE[/app/]
    APP --> COMPANIES[/app/entreprises/]
    APP --> COMPANY[/app/entreprise/[ticker]/]
    APP --> CONTENT[/app/contenu/[ticker]/]
    APP --> COMPARE[/app/comparer/]
    APP --> APPACAD[/app/academie/]
    APP --> ADMINACA[/app/admin/academie/]
    APP --> SETTINGS[/app/parametres/]
```

## Shell public

- `[frontend/src/app/layout.tsx](../../frontend/src/app/layout.tsx)` charge les polices, le `OnboardingDialog` et le markup racine.
- `[frontend/src/components/brvm/PublicLayout.tsx](../../frontend/src/components/brvm/PublicLayout.tsx)` assemble `SiteHeader` + contenu + `SiteFooter`.
- `[frontend/src/components/brvm/SiteHeader.tsx](../../frontend/src/components/brvm/SiteHeader.tsx)` expose la navigation publique.
- `[frontend/src/components/brvm/SiteFooter.tsx](../../frontend/src/components/brvm/SiteFooter.tsx)` donne les liens produits et le cadre legal.

## Shell protege

- `[frontend/src/app/app/layout.tsx](../../frontend/src/app/app/layout.tsx)` verifie la session cote serveur avant d'afficher la zone protegee.
- `[frontend/src/components/brvm/AppLayout.tsx](../../frontend/src/components/brvm/AppLayout.tsx)` fournit la sidebar, le menu mobile et la deconnexion.
- La navigation protegee est controlee par `access-control.ts` et par les verifications serveur.

## Routes principales

| Route | Role | Source de donnees |
| --- | --- | --- |
| `/` | Landing page marketing | `loadCompanyCards` |
| `/agent` | Demo conversationnelle | `loadCompanyCards`, `loadCompanyProfile` |
| `/methodologie` | Explication du moteur | contenu statique + API |
| `/academie` | Accueil de l'academy publique | API academy |
| `/whatsapp` | Acquisition / support | API WhatsApp |
| `/tarifs` | Offres et abonnement | API billing |
| `/connexion`, `/inscription` | Authentification | `auth.ts` |
| `/app` | Console agent | `loadCompanyCards`, `loadCompanyProfile`, `/api/v1/chat` |
| `/app/entreprises` | Liste des entreprises | `/api/v1/app/companies/top` et endpoints compagnies |
| `/app/entreprise/[ticker]` | Fiche detaillee | `/api/v1/app/companies/{ticker}/profile` |
| `/app/contenu/[ticker]` | Contenu / documents | endpoints documents + citations |
| `/app/comparer` | Comparaison de valeurs | `/api/v1/app/companies/compare` |
| `/app/academie/*` | Lecture et progression | API academy |
| `/app/admin/academie` | Administration du contenu | API academy admin |
| `/app/parametres` | Parametres utilisateur | auth + preferences |

## Couche de donnees frontend

- `[frontend/src/lib/api.ts](../../frontend/src/lib/api.ts)` est le client typé principal.
- `[frontend/src/lib/brvm-data.ts](../../frontend/src/lib/brvm-data.ts)` transforme les reponses backend en modeles d'affichage.
- `[frontend/src/lib/http.ts](../../frontend/src/lib/http.ts)` gere les requetes et les erreurs.
- `[frontend/src/lib/auth.ts](../../frontend/src/lib/auth.ts)` et `[frontend/src/lib/server-auth.ts](../../frontend/src/lib/server-auth.ts)` gèrent la session.
- `[frontend/src/lib/billing.ts](../../frontend/src/lib/billing.ts)` couvre la facturation.

## Composants UI importants

| Dossier | Role |
| --- | --- |
| `components/brvm` | Composants metier BRVM : console, cartes, graphiques, onboarding, layouts |
| `components/ui` | Briques UI de base reutilisables |

## Flux de rendu

1. La page demande les donnees via `frontend/src/lib/api.ts` ou `brvm-data.ts`.
2. Les composants pages transforment ces donnees en cartes, chartes et verdicts.
3. Les pages protegees passent par `requireCurrentServerSession` ou `requireCurrentServerPageAccess`.
4. Le backend renvoie des modeles deja structures pour le front.

## Fichiers a lire en premier

- `[frontend/src/app/page.tsx](../../frontend/src/app/page.tsx)`
- `[frontend/src/components/brvm/ConsoleWorkspace.tsx](../../frontend/src/components/brvm/ConsoleWorkspace.tsx)`
- `[frontend/src/lib/api.ts](../../frontend/src/lib/api.ts)`
- `[frontend/src/lib/brvm-data.ts](../../frontend/src/lib/brvm-data.ts)`
- `[frontend/src/components/brvm/AppLayout.tsx](../../frontend/src/components/brvm/AppLayout.tsx)`
