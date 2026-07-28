# Evals de base

Objectif: detecter regressions critiques sur sorties orchestrateur.

## Couverture actuelle

- `backend/tests/test_orchestrator_output_contract.py`
  - schema minimal du rapport
  - section limitations obligatoire
  - citations obligatoires
- `backend/tests/test_orchestrator_validation.py`
  - citation inconnue rejetee
  - recommandation moins prudente rejetee
- `backend/tests/test_orchestrator_prompt_injection_guards.py`
  - rappel explicite: documents externes traites comme donnees
- `backend/tests/test_orchestrator_mode_profile_mapping.py`
  - mode -> profil LLM attendu
- `backend/tests/test_orchestrator_costing.py`
  - estimation cout + budget profil

## Execution

Depuis la racine du repo:

```bash
.venv/bin/python -m pytest -q backend/tests/test_orchestrator_*.py
```

## Banque QA metier

Script: `scripts/build_eval_question_bank.py`

Ce script est **100 % offline** — il lit les traces QA locales et ne necessite pas de connexion DB active.

```bash
.venv/bin/python scripts/build_eval_question_bank.py --limit 80
```

Options utiles:

| Option | Defaut | Description |
| --- | --- | --- |
| `--limit N` | 80 | Nombre cible de questions (conseille: 50–100) |
| `--min-per-symbol N` | 2 | Nombre minimum de questions par symbole (repartition equilibree) |
| `--input PATH` | `storage/analytics/training/qa_traces/qa_traces_all.jsonl` | Fichier source de traces |
| `--output-dir DIR` | `storage/analytics/evals/` | Repertoire de sortie |

Logique de selection: seules les traces avec `validation_status == "validated"` sont retenues. Les questions sont reparties equitablement entre symboles (min `--min-per-symbol` par societe, puis equilibrage round-robin jusqu'a `--limit`).

### Artefacts produits

Sous `storage/analytics/evals/`:

**`brvm_eval_bank.jsonl`** — une ligne JSON par question d'evaluation:

| Champ | Description |
| --- | --- |
| `eval_id` | Identifiant sequentiel `brvm-eval-NNNN` |
| `company_symbol` | Symbole BRVM (ex: `SNTS`, `SGBC`) |
| `category` | Type de question (`dividends`, `financial_periods`, `financial_statement_lines`) |
| `fiscal_year` | Annee fiscale concernee |
| `question` | Question d'evaluation |
| `expected_answer` | Reponse de reference |
| `expected_citations` | Liste de citations documentaires attendues |
| `automated_validation_status` | Statut de validation automatique de la trace source |
| `human_validation_status` | Toujours `pending_human_review` a la generation |
| `ready_for_regression` | `true` (eligible regression automatisee une fois valide humainement) |

**`brvm_eval_manifest.json`** — resume de la banque:

- `rows_total`, `symbols_total`, liste `symbols`, repartition `categories`
- `automated_validated_rows` — lignes dont la trace source est `validated`
- `human_approved_rows` — lignes effectivement approuvees par un humain (0 a la generation)
- `human_validation_required: true` — indicateur permanent

> **Obligation de revue**: le champ `human_validation_status` reste `pending_human_review` jusqu'a une validation manuelle explicite. **Ne pas utiliser la banque comme reference de fine-tuning ou de regression avant approbation humaine.**

## Gate operationnel complet

Script: `scripts/run_ops_readiness_check.py`

Le gate prod agrege couverture DB, QA RAG, dataset QA et dry-run incremental:

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --embedding-backend native
```

Le premier check est `database_connectivity`. Il verifie DNS, TCP et `SELECT 1` avant les checks DB lourds, puis classe les erreurs courantes Supabase. Une erreur `supabase_project_or_pooler_tenant_not_found` signifie que la reference projet, la region pooler (port **:6543**) ou les credentials ne correspondent pas au projet actif.

> **Perimetre de cette vague** : la validation DB active (`database_connectivity`, `coverage`, `qa_regression`, `incremental_dry_run`) **necessite un projet Supabase operationnel** et est consideree comme une **etape separee** a realiser avant release staging/prod. En developpement local sans DB distante, utiliser `--skip-db-preflight` pour n'executer que les checks offline.

Pour un controle rapide sans recalculer les embeddings natifs:

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --embedding-backend hash --skip-incremental
```

Pour un check purement offline (dataset QA uniquement, sans DB):

```bash
.venv/bin/python scripts/run_ops_readiness_check.py --skip-db-preflight --skip-qa --skip-incremental
```

## Signaux de gate

La release staging doit etre bloquee si:

- une sortie rapport ne respecte plus le contrat minimal
- les citations ne sont plus valides
- les garde-fous de prudence/caps sont contournes
- les garde-fous de prompt injection regressent
- la couverture societe descend sous `21/21`
- un gap d'ingestion ouvert reapparait
- la regression QA remonte au moins un echec
- `rows_needs_review` devient superieur a `0` sur le dataset QA
