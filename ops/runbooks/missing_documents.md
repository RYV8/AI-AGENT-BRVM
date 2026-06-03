# Incident - Documents manquants

## Detection

- citations faibles / absentes
- `knowledge` retrieval vide sur tickers actifs

## Actions immediates

1. Relancer backfill documentaire cible sur symboles impactes.
2. Verifier pipeline chunking/embedding.
3. Confirmer que les sorties rapports mentionnent explicitement les limitations.
4. Bloquer toute recommandation agressive si evidence insuffisante.

## Verification

- hausse du volume `document_chunks`
- citations valides dans les nouveaux rapports

## Post-mortem minimum

- cause racine (collecte, parsing, chunking, indexation)
- temps de resolution
- tests ajoutes pour non-regression
