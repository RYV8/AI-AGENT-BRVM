#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_DSN:-}" ]]; then
  echo "DATABASE_DSN is required (example: postgresql://user:pass@host:5432/dbname)" >&2
  exit 1
fi

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_file.dump>" >&2
  exit 1
fi

BACKUP_FILE="$1"
if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "Backup file not found: ${BACKUP_FILE}" >&2
  exit 1
fi

echo "Restoring PostgreSQL backup from ${BACKUP_FILE}"
pg_restore --clean --if-exists --no-owner --no-privileges --dbname="${DATABASE_DSN}" "${BACKUP_FILE}"

echo "Restore completed"
