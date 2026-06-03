# Incident - Panne fournisseur LLM

## Detection

- hausse du taux de fallback
- erreurs `ExternalAPIError` / timeouts sur `analysis_runs.error_message`

## Actions immediates

1. Verifier la disponibilite reseau vers le fournisseur.
2. Basculer vers le fallback configure par profil (aucun hotfix de code en urgence).
3. Si tous les fournisseurs du profil sont indisponibles, limiter temporairement les runs premium.
4. Communiquer etat degrade avec ETA.

## Verification

- `analysis_runs` montre reprise de `status=completed`
- `fallback_rate_pct` redescend vers baseline

## Post-mortem minimum

- duree indisponibilite
- profils impactes
- cout supplementaire lie aux fallbacks
- ajustements du chainage fallback
