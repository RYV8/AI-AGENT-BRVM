#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_file.tar.gz>" >&2
  exit 1
fi

BACKUP_FILE="$1"
TARGET_DIR="${RAW_STORAGE_PATH:-./storage/raw}"

if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "Backup file not found: ${BACKUP_FILE}" >&2
  exit 1
fi

mkdir -p "${TARGET_DIR}"

echo "Restoring storage backup ${BACKUP_FILE} into ${TARGET_DIR}"
tar -xzf "${BACKUP_FILE}" -C "${TARGET_DIR}"

echo "Restore completed"
