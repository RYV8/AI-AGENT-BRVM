# TODO-03 - Modules d'analyse et moteur de score

## Mission

Transformer les donnees normalisees en facteurs d'investissement, snapshots analytiques et recommandation finale, de maniere deterministe et testable.

## Ownership

Ce lot possede :

- `backend/app/analytics/*`
- les tables analytiques (`daily_factors`, `company_snapshots`, `risk_flags`, `valuation_bands`)
- les tests de calcul et de calibration

## Sorties attendues

Le moteur doit produire pour chaque societe :

- un score sur 100
- une recommendation normalisee
- des sous-scores par dimension
- des red flags et limitations
- une couverture de donnees
- un snapshot analytique exploitable par l'orchestrateur

## Travaux a realiser

1. Construire la couche de normalisation des line items OHADA / SYSCOA vers un schema analytique stable.
2. Calculer les facteurs de qualite financiere : profitabilite, marge, endettement, couverture, generation de cash, stabilite multi-annees.
3. Calculer la valorisation : multiples, marge de securite, bandes sectorielles, methode prudente plutot qu'exotique.
4. Calculer le profil dividende : regularite, rendement, soutenabilite, croissance.
5. Calculer la liquidite BRVM : volume moyen, frequence de cotation, profondeur approximative, penalites de marketability.
6. Calculer un regime technique simple et robuste sur donnees quotidiennes : tendance, volatilite, position relative, pas de sur-ingenierie.
7. Integrer un faible poids de contexte recent via les snapshots de sentiment du lot 04.
8. Ecrire le `RecommendationEngine` qui applique poids et caps metier.
9. Construire `company_snapshots` et `analysis-ready payloads` pour l'orchestrateur.

## Ponderation canonique de depart

```text
30% qualite_financiere
25% valorisation
15% dividende
10% croissance_et_allocation_du_capital
10% liquidite_et_marketability
 5% regime_technique
 5% sentiment_et_contexte_recent
```

## Garde-fous metier obligatoires

- si `data_coverage < 0.60` alors `DONNEES_INSUFFISANTES`
- si liquidite critique alors la recommendation est plafonnee a `ACHAT_PRUDENT`
- si incoherence comptable majeure ou drapeau de gouvernance fort alors la recommendation est plafonnee a `ATTENDRE`
- les risques de liquidite doivent apparaitre explicitement, meme si le score financier est bon

## Regles de conception

- Aucun calcul final ne doit etre delegue a un LLM.
- Chaque facteur doit etre reproductible a partir des tables normalisees.
- Les seuils doivent etre centralises et testes.
- Les valeurs manquantes doivent degrader la confiance ou la couverture, pas etre inventees.
- Si plusieurs sources se contredisent, garder une trace et choisir selon la hierarchie de fiabilite.

## Livrables minimaux

- moteurs de facteurs modularises
- recommendation engine
- tables analytiques alimentees
- tests unitaires et cas limites
- documentation courte des seuils et caps metier

## Criteres d'acceptation

- A donnees identiques, le score est stable.
- Les caps `DONNEES_INSUFFISANTES`, liquidite et red flags sont testes.
- Les snapshots de societe contiennent assez d'information pour produire un rapport sans recalcul cote orchestrateur.
- Les sorties distinguent clairement ce qui est mesure, estime ou indisponible.

## Hors perimetre

- generation de texte naturel
- recherche vectorielle
- UI

## Rapport de fin attendu

Fournir :

- la liste des sous-modules analytiques crees
- les poids utilises
- les caps metier implementes
- les principaux tests et jeux de cas couverts
