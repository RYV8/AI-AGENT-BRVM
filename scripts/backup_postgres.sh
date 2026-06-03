#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_DSN:-}" ]]; then
  echo "DATABASE_DSN is required (example: postgresql://user:pass@host:5432/dbname)" >&2
  exit 1
fi

BACKUP_DIR="${BACKUP_DIR:-./storage/backups}"
mkdir -p "${BACKUP_DIR}"

STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/brvm_db_${STAMP}.dump"

echo "Creating PostgreSQL backup at ${OUT_FILE}"
pg_dump --format=custom --no-owner --no-privileges --dbname="${DATABASE_DSN}" --file="${OUT_FILE}"

echo "Backup completed: ${OUT_FILE}"
