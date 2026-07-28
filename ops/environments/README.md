# Separation des environnements

Templates disponibles:

- `ops/environments/.env.dev.example`
- `ops/environments/.env.staging.example`
- `ops/environments/.env.prod.example`

## Regles

- `dev`: valeurs locales, debug actif, couts limites.
- `staging`: proche prod, secrets distincts, tests de deploiement.
- `prod`: secrets strictement hors repo, logs `INFO`, budget monitoring actif.

## Regles Supabase DB

- Si la base active est Supabase, **ne pas renseigner `DATABASE_URL` ni `ALEMBIC_DATABASE_URL` avec le DSN Docker local** (`@postgres:5432`): `Settings` les hydratera automatiquement depuis `SUPABASE_DATABASE_URL` et `SUPABASE_DIRECT_URL`. Un `DATABASE_URL` Docker present prendra le dessus et fera echouer la connexion en staging/prod.
- `SUPABASE_DATABASE_URL` doit pointer vers le **pooler pgBouncer** de Supabase, port **`:6543`** (mode transaction). Format: `postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require`. Le port `:6543` est specifique au pooler pgBouncer; le port `:5432` direct ne passe pas par le pooler.
- `SUPABASE_DIRECT_URL` doit pointer vers le **host direct** Supabase, port **`:5432`**. Format: `postgresql://postgres:<password>@db.<project-ref>.supabase.co:5432/postgres?sslmode=require`. Utilise principalement par Alembic pour les migrations (les prepared statements y sont supportes, contrairement au pooler en transaction mode).
- `SUPABASE_URL` (URL REST/Auth, format `https://project-ref.supabase.co`) doit resoudre en DNS. Si `scripts/run_ops_readiness_check.py` remonte `supabase_project_or_pooler_tenant_not_found`, la reference projet dans l'URL pooler, la region pooler (`aws-0-<region>`) ou les credentials ne correspondent pas au projet Supabase actif.

Recapitulatif des ports:

| Port | Endpoint | Usage |
| --- | --- | --- |
| `:6543` | pooler pgBouncer (`aws-0-<region>.pooler.supabase.com`) | `SUPABASE_DATABASE_URL` — application runtime |
| `:5432` | host direct (`db.<project-ref>.supabase.co`) | `SUPABASE_DIRECT_URL` — Alembic migrations |

## Parametres a isoler absolument

- DSN base/redis
- cles API fournisseurs
- `SERVICE_API_SECRET`
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `AUTH_PASSWORD_RESET_REDIRECT_URL`
- `APP_PUBLIC_BASE_URL`
- `AUTH_TRUSTED_ORIGINS`
- budgets LLM `LLM_BUDGET_*`

## Verification rapide

1. `APP_ENV` coherent avec l'environnement cible.
2. `provider_state()` indique uniquement les fournisseurs attendus.
3. endpoints `/live` et `/ready` passent.
4. un run d'auth de smoke passe avec les cookies attendus.
5. `scripts/run_ops_readiness_check.py --embedding-backend native` passe avant tout backfill ou release.
