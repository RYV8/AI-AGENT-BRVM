# TODO-09 - Operations, evaluation et deploiement

## Mission

Rendre le systeme observable, securise, evaluable et deployable sans perdre le controle des couts LLM ni de la qualite des analyses.

## Ownership

Ce lot possede :

- CI/CD
- configurations de production
- observabilite
- evaluation des modeles et prompts
- sauvegardes et procedures d'incident

## Travaux a realiser

1. Mettre en place une pipeline CI pour lint, tests unitaires, tests API et migrations.
2. Separer environnements `dev`, `staging`, `prod` avec variables d'environnement propres.
3. Construire un tableau de bord minimal des appels LLM : fournisseur, modele, tokens, cout, latence, taux de fallback.
4. Versionner les prompts applicatifs et tracer quelle version a genere quel rapport.
5. Mettre en place des jeux d'evaluation :
   - extraction documentaire
   - factualite des rapports
   - validite des citations
   - couverture des caps metier
6. Definir des budgets et garde-fous de cout par profil LLM.
7. Implementer sauvegarde et restauration pour base et documents bruts.
8. Ajouter secret scanning, politique de rotation des cles et regles de non-commit.
9. Documenter les playbooks : panne fournisseur LLM, source BRVM indisponible, documents manquants, hausse anormale des couts.

## Regles d'exploitation

- aucun fournisseur externe n'entre dans le chemin critique sans tests et budget associes
- toute hausse du taux de fallback doit etre visible
- les prompts doivent etre auditables
- les secrets ne doivent pas apparaitre dans les logs ni dans le depot

## Livrables minimaux

- pipeline CI/CD
- dashboards d'observabilite
- suites d'evaluation de base
- procedure de backup / restore
- guide incident court

## Criteres d'acceptation

- Un deploiement de staging est reproductible.
- Les appels LLM sont tracables par modele et par profil.
- Les evals detectent au moins : absence de citation, schema non conforme, hallucination evidente, oubli de limitation.
- Les sauvegardes et la restauration sont documentees et testees.

## Hors perimetre

- kubernetes si le besoin n'est pas prouve
- multi-region actif-actif
- governance enterprise lourde

## Rapport de fin attendu

Fournir :

- les pipelines crees
- les dashboards et metriques disponibles
- les jeux d'evaluation ajoutes
- les garde-fous cout mis en place
