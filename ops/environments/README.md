# Separation des environnements

Templates disponibles:

- `ops/environments/.env.dev.example`
- `ops/environments/.env.staging.example`
- `ops/environments/.env.prod.example`

## Regles

- `dev`: valeurs locales, debug actif, couts limites.
- `staging`: proche prod, secrets distincts, tests de deploiement.
- `prod`: secrets strictement hors repo, logs `INFO`, budget monitoring actif.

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
