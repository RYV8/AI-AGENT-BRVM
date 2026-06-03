#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="${RAW_STORAGE_PATH:-./storage/raw}"
BACKUP_DIR="${BACKUP_DIR:-./storage/backups}"

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "Source directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/brvm_storage_${STAMP}.tar.gz"

echo "Creating storage backup ${OUT_FILE}"
tar -czf "${OUT_FILE}" -C "${SOURCE_DIR}" .

echo "Backup completed: ${OUT_FILE}"
