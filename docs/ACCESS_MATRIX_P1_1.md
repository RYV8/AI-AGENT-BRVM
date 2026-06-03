# Matrice d'acces P1.1

Source canonique backend: `backend/app/auth/access_policy.py`

Source miroir frontend: `frontend/src/lib/access-control.ts`

## Regles de lecture

- `public`: accessible sans session, meme si certains endpoints exploitent un cookie quand il existe.
- `auth`: session utilisateur requise.
- `plan`: session requise + plan minimum.
- `role`: session requise + role `admin`.
- `service-secret`: reserve aux jobs internes, jamais aux cookies utilisateur.
- `admin` bypass les restrictions de plan sur les pages/endpoints utilisateur, mais jamais les routes `service-secret`.
- `standard` conserve 3 analyses gratuites a l'inscription; `POST /api/v1/analyses/run` reste `auth`, la quota est verifiee dans le service billing.

## Pages frontend

| Kind | Chemins | Notes |
| --- | --- | --- |
| `public` | `/`, `/compare`, `/realtime`, `/reports`, `/agent`, `/methodologie`, `/qa`, `/academie`, `/whatsapp`, `/tarifs`, `/connexion`, `/inscription`, `/ticker/[ticker]` | Les pages `realtime`, `reports`, `qa` et `ticker` sont des points d'entree publics ou legacy. |
| `auth` | `/app`, `/app/entreprises`, `/app/entreprise/[ticker]`, `/app/academie`, `/app/academie/[courseSlug]`, `/app/academie/[courseSlug]/[lessonSlug]`, `/app/parametres`, `/app/acces-refuse` | Session utilisateur requise. |
| `plan` | `/app/comparer`, `/app/contenu/[ticker]` | `investisseur` ou `pro`; `admin` accepte aussi. |
| `role` | `/app/admin/academie` | Role `admin` uniquement. |

## Endpoints backend

| Kind | Endpoints | Notes |
| --- | --- | --- |
| `public` | `GET /live`, `GET /ready`, `GET /health`, `POST /api/v1/auth/signup`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/password/reset`, `GET /api/v1/auth/session`, `GET /api/v1/app/companies`, `GET /api/v1/app/companies/top`, `GET /api/v1/app/companies/{ticker}`, `GET /api/v1/app/companies/{ticker}/prices`, `GET /api/v1/app/companies/{ticker}/documents`, `GET /api/v1/realtime/market`, `GET /api/v1/realtime/events`, `GET /realtime/events/stream`, `GET /realtime/events/ws` | Les endpoints de cotations brutes restent publics tant que le produit les expose ainsi. |
| `auth` | `GET /api/v1/auth/preferences`, `PUT /api/v1/auth/preferences`, `GET /api/v1/app/companies/{ticker}/profile`, `GET /api/v1/app/academy/tracks`, `GET /api/v1/app/academy/dashboard`, `GET /api/v1/app/academy/courses/{course_slug}`, `GET /api/v1/app/academy/courses/{course_slug}/lessons/{lesson_slug}`, `POST /api/v1/app/academy/progress/lessons/{lesson_id}`, `POST /api/v1/app/academy/progress/courses/{course_id}`, `GET /api/v1/analyses/latest/{ticker}`, `GET /api/v1/analyses`, `GET /api/v1/analyses/{analysis_id}`, `POST /api/v1/chat`, `POST /api/v1/research/web`, `POST /internal/knowledge/search`, `GET /api/v1/billing/me`, `POST /api/v1/billing/checkout`, `POST /api/v1/billing/subscription/cancel`, `POST /api/v1/billing/subscription/reactivate`, `GET /api/v1/whatsapp/me` | `POST /api/v1/billing/checkout` reste `auth`; le plan choisi peut toutefois etre `contact_only` pour `pro`. |
| `plan` | `GET /api/v1/app/companies/compare`, `POST /api/v1/analyses/run`, `POST /api/v1/whatsapp/verification/start`, `POST /api/v1/whatsapp/verification/confirm`, `DELETE /api/v1/whatsapp/link`, `POST /api/v1/whatsapp/send-pack` | `investisseur+`; `admin` bypass les restrictions de plan. `POST /api/v1/analyses/run` reste soumis a la quota des 3 analyses gratuites pour `standard`. |
| `role` | `GET /api/v1/admin/academy`, `POST /api/v1/admin/academy/seed`, `POST /api/v1/admin/academy/tracks`, `PATCH /api/v1/admin/academy/tracks/{track_id}`, `DELETE /api/v1/admin/academy/tracks/{track_id}`, `POST /api/v1/admin/academy/courses`, `PATCH /api/v1/admin/academy/courses/{course_id}`, `DELETE /api/v1/admin/academy/courses/{course_id}`, `POST /api/v1/admin/academy/lessons`, `PATCH /api/v1/admin/academy/lessons/{lesson_id}`, `DELETE /api/v1/admin/academy/lessons/{lesson_id}`, `POST /api/v1/admin/academy/resources`, `PATCH /api/v1/admin/academy/resources/{resource_id}`, `DELETE /api/v1/admin/academy/resources/{resource_id}` | Role `admin` obligatoire. |
| `service-secret` | `POST /api/v1/admin/jobs/backfill`, `POST /api/v1/admin/jobs/reindex`, `GET /api/v1/admin/observability/summary`, `POST /api/v1/billing/webhooks/feexpay`, `POST /api/v1/billing/webhooks/fedapay` | Auth navigateur interdite; secret service ou signature provider. |

## Point de controle

- `P1.1` est considere complete quand la doc, le backend, le frontend et les tests racontent la meme matrice sans zone grise.
- Les cas a surveiller en priorite sont les pages publiques legacy, `app.compare`, `app.admin_academy`, `analysis.run` et les webhooks paiement.
