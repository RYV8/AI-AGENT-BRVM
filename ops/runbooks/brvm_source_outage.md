# Incident - Source BRVM indisponible

## Detection

- erreurs ingestion sur `brvm.org`
- augmentation `ingestion_gaps`

## Actions immediates

1. Confirmer indisponibilite source primaire.
2. Basculer collecte vers sources tier 2 pour continuite documentaire (sans surclasser leur confiance).
3. Marquer explicitement les donnees manquantes / estimees dans les sorties API.
4. Forcer des recommandations prudentes si couverture descend sous cap.

## Verification

- reprise des runs ingestion
- baisse des nouveaux gaps ouverts

## Post-mortem minimum

- fenetre d'indisponibilite
- symboles impactes
- ecart de couverture avant/apres
