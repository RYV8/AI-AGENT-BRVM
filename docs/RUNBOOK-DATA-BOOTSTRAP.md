# Runbook Data Bootstrap

## 1. Objet

Ce runbook decrit l'ordre d'execution minimal pour amorcer la couche data du projet jusqu'a une base exploitable par les modules analytiques.

## 2. Prerequis

- variables d'environnement configurees
- PostgreSQL et Redis demarrables via `docker compose`
- migration Alembic a jour
- repertoire `storage/raw/` accessible en ecriture

## 3. Ordre d'execution

### Etape 1 - Demarrer l'infra

Commande :

```bash
docker compose up -d postgres redis
```

Validation :

- PostgreSQL sain
- Redis sain

### Etape 2 - Appliquer les migrations

Commande :

```bash
make alembic-upgrade
```

Validation :

- la revision courante atteint `0006_foundational_data_schema`

### Etape 3 - Synchroniser les sources et le calendrier

Commande :

```bash
make bootstrap-foundations
```

Validation :

- `source_registry` alimentee
- `market_calendar` alimentee sur l'horizon 10 ans + 2 ans

### Etape 4 - Charger l'univers societes

Commande :

```bash
make backfill-universe
```

Validation :

- `listed_companies` contient l'univers MVP
- les erreurs de source apparaissent dans `ingestion_gaps`

### Etape 5 - Backfill prix 10 ans

Commande :

```bash
make backfill-prices
```

Validation :

- `market_prices_daily` contient des historiques par ticker
- `raw_http_payloads` et `ingestion_runs` sont relies aux chargements
- les trous de couverture sont visibles

### Etape 6 - Backfill documents

Commande :

```bash
make backfill-documents
```

Validation :

- `source_documents` est alimentee
- `documents.jsonl` est genere
- les couples societe/annee sans document alimentent `ingestion_gaps`

## 4. Gates avant suite

On ne passe pas a l'extraction financiere tant que :

- le schema cible n'est pas en place ;
- l'univers n'est pas stable ;
- les prix 10 ans ne sont pas charges ;
- la couverture documentaire n'est pas mesuree par societe et par annee.

## 5. Etapes suivantes hors bootstrap

- construire les seeds d'alias societes
- construire le pipeline `financial_periods` + `financial_statement_lines`
- ajouter le pipeline `dividends` et `corporate_actions`
- indexer `document_chunks` et `document_embeddings`
- produire `daily_factors` puis `company_snapshots`

## 6. Regles de controle

- ne jamais remplacer une donnee officielle manquante par une heuristique UI
- conserver tout payload brut avant normalisation
- journaliser toute divergence inter-sources
- marquer toute ligne extraite avec un niveau de confiance
