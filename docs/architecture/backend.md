# Backend

## Role

Le backend est une application FastAPI qui porte:
- l'API publique et protegee,
- l'ingestion des donnees de marche et des documents,
- le moteur RAG et embeddings,
- les calculs analytics,
- l'orchestrateur d'analyse LLM,
- le temps reel et les notifications,
- l'authentification, la facturation, l'academie et WhatsApp.

## Point d'entree

- `[backend/app/main.py](../../backend/app/main.py)` lance l'application FastAPI, configure CORS, la protection d'origine navigateur et les handlers d'erreurs.
- `[backend/app/api/router.py](../../backend/app/api/router.py)` assemble tous les sous-routeurs.
- `[backend/app/core/config.py](../../backend/app/core/config.py)` charge l'environnement, y compris les URLs Postgres/Supabase et le backend d'embeddings local.

## Sous-systemes

| Module | Role | Dependances principales |
| --- | --- | --- |
| `app/ingestion` | Collecte, normalisation, backfill, stockage brut | `source_registry`, `source_documents`, `market_prices_daily`, `financial_*`, `dividends`, `ingestion_gaps`, `raw_http_payloads` |
| `app/knowledge` | Chunking, embeddings, recherche hybride, citations | `document_chunks`, `document_embeddings`, `citation_records` |
| `app/analytics` | Factors, snapshots, signaux, recommandations | `daily_factors`, `company_snapshots`, `risk_flags`, `valuation_bands` |
| `app/orchestrator` | Generation des analyses, evidences, markdown, validation | `analysis_runs`, `analysis_reports`, `analysis_citations` |
| `app/realtime` | Polling intraday, anomalies, alertes, explication LLM | `price_intraday`, `realtime_events`, `alert_dispatches` |
| `app/auth`, `app/billing`, `app/academy`, `app/whatsapp` | Produits applicatifs | `user_profiles`, `plan_subscriptions`, `training_*`, `whatsapp_*` |

## Flux principal

```mermaid
flowchart LR
    HTTP[HTTP request] --> APP[FastAPI app]
    APP --> ROUTER[API router]
    ROUTER --> V1[/api/v1/]
    ROUTER --> APPV1[/api/v1/app/]
    ROUTER --> AUTH[/api/v1/auth/]
    ROUTER --> RT[/api/v1/realtime/]
    ROUTER --> ACAD[/api/v1/academy/]
    ROUTER --> BILL[/api/v1/billing/]
    ROUTER --> WA[/api/v1/whatsapp/]

    V1 --> ORCH[Orchestrator]
    V1 --> KNOW[Knowledge service]
    V1 --> ING[Ingestion jobs]

    APPV1 --> ANA[Analytics service]
    APPV1 --> DB[(PostgreSQL)]

    KNOW --> DB
    ANA --> DB
    ORCH --> DB
    ORCH --> LLM[LLM router / providers]
    ING --> RAW[(storage/raw)]
    RT --> DB
    RT --> ANA
```

## Endpoints importants

- `/api/v1/companies`, `/api/v1/companies/{ticker}`, `/prices`, `/documents`
- `/api/v1/analyses/*`, `/api/v1/chat`, `/api/v1/research/web`
- `/api/v1/app/*` pour la console, les fiches entreprises et l'academy
- `/api/v1/auth/*`, `/api/v1/billing/*`, `/api/v1/whatsapp/*`
- `/api/v1/realtime/*` pour le marche intraday
- `/api/v1/admin/*` pour les backfills et l'admin academy

## Notes de conception

- Le backend supporte une base locale ou Supabase via `DATABASE_URL` / `ALEMBIC_DATABASE_URL` / `supabase_database_url` / `supabase_direct_url`.
- Les donnees RAG utilisent `document_chunks` + `document_embeddings`.
- Le backend garde un mode d'embeddings `hash` par defaut dans la composition Docker pour eviter de melanger deux modeles sur le meme corpus indexe.
- Le scheduler realtime tourne dans `[backend/app/tasks/scheduler.py](../../backend/app/tasks/scheduler.py)` et appelle `[backend/app/realtime/service.py](../../backend/app/realtime/service.py)`.

## Fichiers a relire en premier

- `[backend/app/api/routes/app_v1.py](../../backend/app/api/routes/app_v1.py)`
- `[backend/app/knowledge/service.py](../../backend/app/knowledge/service.py)`
- `[backend/app/orchestrator/service.py](../../backend/app/orchestrator/service.py)`
- `[backend/app/analytics/pipeline.py](../../backend/app/analytics/pipeline.py)`
- `[backend/app/realtime/service.py](../../backend/app/realtime/service.py)`
