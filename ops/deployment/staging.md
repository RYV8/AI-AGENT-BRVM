# Deploiement staging (reproductible)

## Prerequis

- Docker + Docker Compose
- Fichier d'environnement staging base sur `ops/environments/.env.staging.example`

## Procedure

1. Charger variables staging.
2. Lancer stack:

```bash
docker compose --env-file ops/environments/.env.staging.example -f docker-compose.yml up -d --build
```

3. Appliquer migrations:

```bash
cd backend && alembic upgrade head
```

4. Verifier services:

```bash
curl -fsS http://localhost:8000/health
```

5. Smoke tests:

- `GET /api/v1/companies`
- `POST /api/v1/analyses/run`
- `GET /api/v1/analyses/latest/{ticker}`

## Critere de succes

- stack active sans crash loops
- migration `head` appliquee
- endpoint sante et routes principales OK
