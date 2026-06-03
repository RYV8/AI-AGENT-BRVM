# Base de donnees

## Role

La base est un PostgreSQL compatible Supabase. Elle sert de source unique pour:
- le referentiel de marche,
- les donnees de prix,
- les documents et chunks RAG,
- les facteurs analytics,
- les analyses LLM,
- le temps reel,
- l'auth, la facturation, WhatsApp et l'academie.

## Cle de lecture

- `listed_companies.symbol` est la cle metier la plus reutilisee.
- `source_registry.id` est la racine du referentiel de sources.
- `source_documents` relie les sources aux documents materialises.
- `document_chunks` et `document_embeddings` portent le moteur RAG.
- `analysis_runs` -> `analysis_reports` -> `analysis_citations` porte les sorties de l'agent.
- `daily_factors` et `company_snapshots` portent la couche analytics.
- `price_intraday`, `realtime_events`, `alert_dispatches` portent le temps reel.

## Groupes de tables

| Groupe | Tables | Usage |
| --- | --- | --- |
| Referentiel | `source_registry`, `market_calendar`, `listed_companies`, `company_aliases`, `market_indices` | Univers, calendrier et classification des emetteurs |
| Ingestion | `ingestion_runs`, `raw_http_payloads`, `source_documents`, `ingestion_gaps` | Traçabilite des fetchs, des PDFs et des manquants |
| Marché | `market_prices_daily`, `price_intraday` | Cours journaliers et intraday |
| Fondamentaux | `financial_periods`, `financial_statement_lines`, `dividends`, `corporate_actions` | Bilan, compte de resultat, dividendes et actions societaires |
| RAG | `document_chunks`, `document_embeddings`, `citation_records` | Recherche, citations et pieces de preuve |
| Analytics | `daily_factors`, `company_snapshots`, `risk_flags`, `valuation_bands`, `sentiment_snapshots`, `news_articles` | Scores, alertes et syntheses |
| Agent | `analysis_runs`, `analysis_reports`, `analysis_citations` | Execution et historique des analyses |
| Produit | `user_profiles`, `user_roles`, `plan_subscriptions`, `billing_*`, `app_sessions`, `user_preferences`, `whatsapp_*` | Auth, paiement et messagerie |
| Academie | `training_tracks`, `training_courses`, `training_lessons`, `training_resources`, `user_training_*` | Parcours pedagogiques et progression |

## Schema relationnel principal

```mermaid
erDiagram
    SOURCE_REGISTRY ||--o{ SOURCE_DOCUMENTS : provides
    SOURCE_REGISTRY ||--o{ MARKET_PRICE_DAILY : sources
    SOURCE_REGISTRY ||--o{ FINANCIAL_PERIODS : sources
    SOURCE_REGISTRY ||--o{ FINANCIAL_STATEMENT_LINES : sources
    SOURCE_REGISTRY ||--o{ DIVIDENDS : sources
    SOURCE_REGISTRY ||--o{ PRICE_INTRADAY : sources
    SOURCE_REGISTRY ||--o{ REALTIME_EVENTS : sources

    LISTED_COMPANIES ||--o{ COMPANY_ALIASES : has
    LISTED_COMPANIES ||--o{ MARKET_PRICE_DAILY : has
    LISTED_COMPANIES ||--o{ FINANCIAL_PERIODS : has
    LISTED_COMPANIES ||--o{ FINANCIAL_STATEMENT_LINES : has
    LISTED_COMPANIES ||--o{ DIVIDENDS : has
    LISTED_COMPANIES ||--o{ CORPORATE_ACTIONS : has
    LISTED_COMPANIES ||--o{ DAILY_FACTORS : has
    LISTED_COMPANIES ||--o{ COMPANY_SNAPSHOTS : has
    LISTED_COMPANIES ||--o{ DOCUMENT_CHUNKS : has
    LISTED_COMPANIES ||--o{ NEWS_ARTICLES : has
    LISTED_COMPANIES ||--o{ SENTIMENT_SNAPSHOTS : has
    LISTED_COMPANIES ||--o{ PRICE_INTRADAY : has
    LISTED_COMPANIES ||--o{ REALTIME_EVENTS : has
    LISTED_COMPANIES ||--o{ ANALYSIS_RUNS : analyzed_in

    SOURCE_DOCUMENTS ||--o{ DOCUMENT_CHUNKS : split_into
    SOURCE_DOCUMENTS ||--o{ FINANCIAL_PERIODS : supports
    SOURCE_DOCUMENTS ||--o{ FINANCIAL_STATEMENT_LINES : supports
    SOURCE_DOCUMENTS ||--o{ DIVIDENDS : supports
    SOURCE_DOCUMENTS ||--o{ CORPORATE_ACTIONS : supports
    SOURCE_DOCUMENTS ||--o{ ANALYSIS_CITATIONS : cited_by
    SOURCE_DOCUMENTS ||--o{ CITATION_RECORDS : cited_by

    DOCUMENT_CHUNKS ||--o{ DOCUMENT_EMBEDDINGS : embeds
    DOCUMENT_CHUNKS ||--o{ ANALYSIS_CITATIONS : evidence
    DOCUMENT_CHUNKS ||--o{ CITATION_RECORDS : evidence

    ANALYSIS_RUNS ||--|| ANALYSIS_REPORTS : produces
    ANALYSIS_RUNS ||--o{ ANALYSIS_CITATIONS : cites

    REALTIME_EVENTS ||--o{ ALERT_DISPATCHES : dispatches

    TRAINING_TRACKS ||--o{ TRAINING_COURSES : contains
    TRAINING_COURSES ||--o{ TRAINING_LESSONS : contains
    TRAINING_LESSONS ||--o{ TRAINING_RESOURCES : contains
```

## Contraintes utiles

- `company_symbol` est souvent une cle logique, meme quand elle n'est pas une FK physique.
- `source_document_id` relie la plupart des extractions fondamentales a la piece source.
- `document_embeddings` est versionne par `embedding_model`; un reindex complet est necessaire si on change de backend ou de modele.
- Les unicites principales evitent les doublons par `company_symbol + date + source`.

## Tables a surveiller en premier

1. `source_documents` pour verifier la couverture documentaire.
2. `document_chunks` et `document_embeddings` pour la RAG.
3. `financial_periods`, `financial_statement_lines`, `dividends` pour les fondamentaux.
4. `daily_factors` et `company_snapshots` pour l'analytics.
5. `analysis_runs` et `analysis_citations` pour la qualite de l'agent.

