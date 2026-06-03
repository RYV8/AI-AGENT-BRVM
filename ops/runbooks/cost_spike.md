# Incident - Hausse anormale des couts LLM

## Detection

- `llm_estimated_cost_usd` en hausse rapide
- depassements budgets profils (`metadata_json.budget_exceeded=true`)

## Actions immediates

1. Identifier les profils/modeles responsables via `ops/observability/sql/llm_metrics.sql`.
2. Reduire temporairement le trafic premium.
3. Verifier `fallback_count` (cascade vers modeles plus couteux).
4. Ajuster le routage vers modeles plus economes si regression prouvee.

## Verification

- retour sous budget journalier cible
- baisse du taux de depassement budget par profil

## Post-mortem minimum

- cause racine (volume, retries, fallback, mauvais routage)
- cout impacte et periode
- action preventive retenue
