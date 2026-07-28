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

Regle Supabase DB essentielle: en staging/prod, **ne pas renseigner `DATABASE_URL` ni `ALEMBIC_DATABASE_URL` avec un DSN Docker local** — `Settings` les hydrate automatiquement depuis `SUPABASE_DATABASE_URL` et `SUPABASE_DIRECT_URL`. `SUPABASE_DATABASE_URL` pointe vers le pooler pgBouncer sur le port **:6543** (mode transaction); `SUPABASE_DIRECT_URL` pointe vers le host direct `:5432` et sert principalement a Alembic. Voir `ops/environments/README.md` pour le detail.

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

### Gate operationnel complet

Script: `scripts/run_ops_readiness_check.py`

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --embedding-backend native
```

Le gate execute cinq checks dans l'ordre:

| Check | Ce qu'il verifie | Necessite DB active |
| --- | --- | --- |
| `database_connectivity` | DNS, TCP et `SELECT 1` vers `DATABASE_URL` (pooler Supabase :6543) | oui |
| `coverage` | >= 21 societes, blockers d'ingestion absents, couverture aliases/documents/prix/financiers/dividendes a 100 % | oui |
| `qa_regression` | >= 5 cas QA, 0 echec | oui |
| `qa_dataset` | >= 50 lignes dataset QA, 0 ligne `needs_review`, taux de validation = 1.0 | non (fichier local) |
| `incremental_dry_run` | pipeline incremental dry-run sur un symbole test | oui |

> **Note** : la validation de la DB active (check `database_connectivity`) necessite un projet Supabase operationnel et des variables `SUPABASE_DATABASE_URL` / `SUPABASE_DIRECT_URL` valides. Cette etape n'est **pas attendue en developpement local hors-DB**; dans ce cas utiliser `--skip-db-preflight` pour n'executer que les checks offline (`qa_dataset`). La validation DB complete est une etape a part entiere a realiser avant chaque release staging/prod.

Pour un controle rapide sans embeddings natifs ni run incremental:

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --embedding-backend hash --skip-incremental
```

Pour un check purement offline (dataset QA uniquement, sans DB):

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --skip-db-preflight --skip-qa --skip-incremental
```

En cas d'erreur `supabase_project_or_pooler_tenant_not_found`, corriger `SUPABASE_URL`, `SUPABASE_DATABASE_URL` (host pooler, port **:6543**) et `SUPABASE_DIRECT_URL` depuis les settings du projet Supabase actif (voir `ops/environments/README.md`).

### Banque d'evaluation metier

Script: `scripts/build_eval_question_bank.py`

```bash
.venv/bin/python scripts/build_eval_question_bank.py --limit 80
```

Ce script est **100 % offline**: il lit les traces QA locales, ne touche pas la DB et peut tourner sans Supabase.

Artefacts produits sous `storage/analytics/evals/`:

- `brvm_eval_bank.jsonl` — une ligne par question d'evaluation, champs: `eval_id`, `company_symbol`, `category`, `fiscal_year`, `question`, `expected_answer`, `expected_citations`, `human_validation_status`
- `brvm_eval_manifest.json` — resume: `rows_total`, `symbols_total`, liste `symbols`, repartition `categories`, `human_validation_required: true`

Le champ `human_validation_status` vaut toujours `pending_human_review` a la generation: **une revue humaine est obligatoire avant tout usage comme reference de fine-tuning ou de regression automatisee.**

## Incidents

Playbooks courts:

- `ops/runbooks/provider_outage.md`
- `ops/runbooks/brvm_source_outage.md`
- `ops/runbooks/missing_documents.md`
- `ops/runbooks/cost_spike.md`
