# TODO-07 - API backend FastAPI

## Mission

Exposer de maniere stable les donnees de marche, analyses, rapports, recherche documentaire et flux temps reel au frontend et aux outils d'administration.

## Ownership

Ce lot possede :

- `backend/app/api/*`
- `backend/app/main.py`
- schemas d'API, pagination, streaming, rate limiting

## Position produit

MVP : pas de systeme d'authentification complexe obligatoire. Routes publiques en lecture, routes d'administration et de jobs protegees par secret d'environnement ou equivalent simple. JWT complet eventuellement plus tard en V1.

## Endpoints minimaux a fournir

- `GET /health`
- `GET /api/v1/companies`
- `GET /api/v1/companies/{ticker}`
- `GET /api/v1/companies/{ticker}/prices`
- `GET /api/v1/companies/{ticker}/documents`
- `GET /api/v1/analyses/latest/{ticker}`
- `POST /api/v1/analyses/run`
- `GET /api/v1/analyses/{analysis_id}`
- `POST /api/v1/chat`
- `GET /api/v1/realtime/market`
- `GET /api/v1/realtime/events`
- `WS /ws/market`
- `POST /api/v1/admin/jobs/backfill`
- `POST /api/v1/admin/jobs/reindex`

## Travaux a realiser

1. Creer les schemas Pydantic ou equivalent pour companies, prices, analysis, citations, realtime events, admin jobs.
2. Implementer pagination, filtres, tri et recherche sur les societes.
3. Ajouter des endpoints de lancement et de consultation d'analyse.
4. Implementer un endpoint de chat / Q&A grounded sur un ticker et son corpus.
5. Exposer SSE ou streaming pour suivre les analyses longues si necessaire.
6. Exposer WebSocket ou SSE pour les evenements temps reel.
7. Ajouter rate limiting, gestion d'erreurs standardisee et logs de requetes.
8. Documenter les routes d'administration separement des routes publiques.

## Regles d'implementation

- Les schemas de reponse doivent distinguer donnees manquantes, donnees estimees et donnees confirmees.
- Les routes d'analyse retournent les metadonnees du modele utilise et la date de generation.
- Les citations doivent etre visibles via l'API, pas seulement dans le Markdown.
- Les routes admin ne doivent pas etre exposees sans protection minimale.

## Livrables minimaux

- application FastAPI complete pour le produit
- schemas de reponse propres
- streaming des analyses
- transport temps reel
- documentation API auto-geree en dev

## Criteres d'acceptation

- Le frontend peut lister les titres, lancer une analyse, lire un rapport, suivre des evenements temps reel.
- Les erreurs d'analyse et d'ingestion sont retournees proprement.
- Les routes admin sont separees des routes publiques.
- Les schemas restent coherents avec l'orchestrateur et la base.

## Hors perimetre

- auth utilisateur finale complexe
- execution d'ordres
- billing

## Rapport de fin attendu

Fournir :

- la liste des routes creees
- les protections appliquees
- les schemas majeurs exposes
- les tests API executes
