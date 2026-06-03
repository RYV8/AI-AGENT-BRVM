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

## Signaux de gate

La release staging doit etre bloquee si:

- une sortie rapport ne respecte plus le contrat minimal
- les citations ne sont plus valides
- les garde-fous de prudence/caps sont contournes
- les garde-fous de prompt injection regressent
