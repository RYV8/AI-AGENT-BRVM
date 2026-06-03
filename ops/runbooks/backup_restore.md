# Runbook - Backup et restauration

## Prerequis

- `pg_dump`, `pg_restore`, `tar`
- acces a `DATABASE_DSN`
- espace disque suffisant

## Backup base PostgreSQL

```bash
export DATABASE_DSN='postgresql://brvm:***@localhost:5432/brvm'
./scripts/backup_postgres.sh
```

Sortie attendue: fichier `.dump` dans `storage/backups/`.

## Backup stockage brut

```bash
export RAW_STORAGE_PATH=./storage/raw
./scripts/backup_storage.sh
```

Sortie attendue: archive `.tar.gz` dans `storage/backups/`.

## Restauration base PostgreSQL

```bash
export DATABASE_DSN='postgresql://brvm:***@localhost:5432/brvm'
./scripts/restore_postgres.sh ./storage/backups/brvm_db_YYYYMMDD_HHMMSS.dump
```

## Restauration stockage brut

```bash
export RAW_STORAGE_PATH=./storage/raw
./scripts/restore_storage.sh ./storage/backups/brvm_storage_YYYYMMDD_HHMMSS.tar.gz
```

## Verification post-restore

1. `./.venv/bin/python -m pytest -q backend/tests/test_health.py`
2. `curl -fsS http://localhost:8000/health`
3. requetes API critiques:
   - `GET /api/v1/companies`
   - `GET /api/v1/analyses/latest/{ticker}`
