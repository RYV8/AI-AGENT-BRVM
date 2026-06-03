# Operations et deploiement

Ce dossier couvre le minimum operable pour TODO-09:

- separation `dev` / `staging` / `prod`
- observabilite des appels LLM (latence, tokens, cout estime, fallback)
- jeux d'evaluation de base
- backup / restore
- playbooks incidents

## Environnements

Templates:

- `ops/environments/.env.dev.example`
- `ops/environments/.env.staging.example`
- `ops/environments/.env.prod.example`

Variables critiques:

- `DATABASE_URL`, `ALEMBIC_DATABASE_URL`, `REDIS_URL`
- `OPENAI_COMPAT_*`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`
- `ADMIN_API_SECRET`
- budgets `LLM_BUDGET_*`

## CI/CD

Workflows GitHub Actions:

- `.github/workflows/ci.yml`
  - backend compile + tests
  - migration check alembic sur PostgreSQL
  - build frontend Next.js
- `.github/workflows/secret-scan.yml`
  - scan secrets via gitleaks

## Observabilite LLM

Indicateurs minimum a suivre sur `analysis_runs`:

- `provider_used`, `model_used`, `profile`
- `llm_latency_ms`
- `llm_input_tokens`, `llm_output_tokens`
- `llm_estimated_cost_usd`
- `fallback_count`, `llm_attempts`
- `metadata_json.budget_exceeded`

Exemples de requetes SQL: voir `ops/observability/sql/llm_metrics.sql`.

## Observabilite Auth

Le backend expose `GET /api/v1/admin/observability/summary` sous service secret.
Le payload remonte:

- les evenements d'audit auth sur 24h
- les tentatives de connexion echouees sur 15 min
- les sessions actives, revoquees et expirantes
- les runs LLM, latences moyennes et usage par provider
- des alertes simples sur les echecs de connexion et les repliements LLM

Seuils pratiques:

- `auth.failed_login_spike` a partir de 10 echecs sur 15 min
- `llm.fallback_activity` a partir d'au moins 1 repliement sur 24h

## Backup / Restore

Scripts:

- `scripts/backup_postgres.sh`
- `scripts/restore_postgres.sh`
- `scripts/backup_storage.sh`
- `scripts/restore_storage.sh`

Procedure detaillee: `ops/runbooks/backup_restore.md`.

## Evals

Suite minimale backend:

- schema/contrat de sortie rapport
- citations valides
- garde-fous contre prompt injection
- mapping mode -> profil LLM
- garde-fous de cout

Voir `ops/evals/README.md`.

## Incidents

Playbooks courts:

- `ops/runbooks/provider_outage.md`
- `ops/runbooks/brvm_source_outage.md`
- `ops/runbooks/missing_documents.md`
- `ops/runbooks/cost_spike.md`
