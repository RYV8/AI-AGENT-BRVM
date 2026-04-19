# TODO-01 - Infrastructure et fondations

## Mission

Poser un socle d'execution propre pour tout le projet : structure du depot, configuration, base de donnees, outils de developpement et couche de routage IA multi-fournisseurs.

## Ownership

Ce lot possede les fichiers racine du projet et les modules suivants :

- `backend/app/core/*`
- `backend/app/db/*`
- `backend/app/llm/*`
- `backend/app/common/*`
- `docker-compose*.yml`
- `.env.example`
- `Makefile`
- `pyproject.toml` ou `requirements*.txt`

## Structure cible minimale

```text
brvm_project/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── llm/
│   │   ├── ingestion/
│   │   ├── analytics/
│   │   ├── knowledge/
│   │   ├── orchestrator/
│   │   ├── realtime/
│   │   └── main.py
│   ├── tests/
│   └── alembic/
├── frontend/
├── scripts/
├── storage/
└── docs canoniques deja presents
```

## Travaux a realiser

1. Creer la structure du backend et du frontend avec des points d'entree minimalement executables.
2. Centraliser la configuration applicative : environnement, base, redis, stockage brut, calendrier de marche, fournisseurs LLM.
3. Fournir un `docker-compose.yml` de developpement avec : `postgres`, `redis`, `backend`, `frontend`, `scheduler`.
4. Initialiser la base PostgreSQL avec support `TimescaleDB` et `pgvector`.
5. Mettre en place Alembic et la toute premiere migration de schema commun.
6. Implementer un client OpenAI-compatible pour la ressource actuelle de `Configuration.txt`.
7. Implementer un registre de modeles et un `LLMRouter` base sur des profils, pas sur des noms graves en dur dans les services metier.
8. Prevoir les interfaces de fournisseurs additionnels sans les rendre obligatoires au MVP : Anthropic et Google.
9. Ajouter logging structure, gestion d'erreurs, healthcheck et tests de fumee.
10. Externaliser les horaires BRVM dans un fichier ou une table de configuration, timezone `Africa/Abidjan`, sans dupliquer cette logique ailleurs.

## Exigences de conception

- Ne code pas la logique metier BRVM dans les adapters LLM.
- Le `LLMRouter` doit exposer au minimum les profils : `coding_default`, `report_standard`, `report_premium`, `extract_fast`, `route_short`, `long_context`, `research_web`, `vision_rescue`.
- Le client du fournisseur actuel doit integrer la contrainte minimale observee de `16` tokens de sortie sur `chat/completions`.
- Les cles de fournisseurs externes doivent etre seulement prevues en variables d'environnement, pas exigees pour demarrer le projet localement.
- Toute desactivation SSL doit etre configurable par source plus tard, jamais globale au process.

## Variables d'environnement attendues

- `APP_ENV`
- `DATABASE_URL`
- `REDIS_URL`
- `RAW_STORAGE_PATH`
- `OPENAI_COMPAT_BASE_URL`
- `OPENAI_COMPAT_API_KEY`
- `ANTHROPIC_API_KEY`
- `GOOGLE_API_KEY`
- `DEFAULT_MARKET_TIMEZONE`
- `BRVM_SESSION_OPEN`
- `BRVM_SESSION_CLOSE`

## Livrables minimaux

- application FastAPI qui repond sur `/health`
- base et redis qui demarrent via compose
- schema de configuration unique
- routeur LLM avec registre de modeles et tests unitaires de selection
- migration initiale de base
- guide de demarrage court dans le README technique du depot si necessaire

## Criteres d'acceptation

- `docker compose up` lance tous les services necessaires au developpement.
- Le backend demarre sans exiger de fournisseurs externes non configures.
- Le client LLM actuel sait appeler `gpt-5.4`, `gpt-5.4-mini`, `gpt-5.4-nano`, `gpt-5.4-pro`, `gpt-5.3-codex`, `kimi-k2.5`, `glm-5.1`.
- Le routeur sait choisir un modele par profil et gerer une chaine de fallback.
- La configuration du calendrier de marche n'est pas dupliquee ailleurs.

## Hors perimetre

- collecte de donnees
- calcul financier
- interface utilisateur finale

## Rapport de fin attendu

En fin de lot, fournir :

- la structure creee
- les variables d'environnement introduites
- les profils LLM disponibles
- les commandes de demarrage et de test executees
- les points restant volontairement en placeholder
