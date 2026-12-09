#!/usr/bin/env bash
set -Eeuo pipefail

: "${MYSQL_HOST:=127.0.0.1}"
: "${MYSQL_PORT:=3306}"
: "${MYSQL_DATABASE:?Set MYSQL_DATABASE}"
: "${MYSQL_USER:?Set MYSQL_USER}"
: "${MYSQL_PASSWORD:?Set MYSQL_PASSWORD}"
: "${BACKUP_FILE:?Set BACKUP_FILE to a verified .sql.gz.gpg backup}"

command -v gpg >/dev/null || { echo "gpg is required to decrypt the production backup." >&2; exit 1; }
[[ -f "$BACKUP_FILE" ]] || { echo "Backup file not found: $BACKUP_FILE" >&2; exit 1; }
if [[ -f "${BACKUP_FILE}.sha256" ]]; then
  (cd "$(dirname "$BACKUP_FILE")" && sha256sum --check "$(basename "$BACKUP_FILE").sha256")
fi
read -r -p "This overwrites data in ${MYSQL_DATABASE}. Type RESTORE to continue: " confirmation
[[ "$confirmation" == "RESTORE" ]] || { echo "Restore cancelled."; exit 1; }

gpg --batch --decrypt "$BACKUP_FILE" | gzip -dc | MYSQL_PWD="$MYSQL_PASSWORD" mysql \
  --host="$MYSQL_HOST" --port="$MYSQL_PORT" --user="$MYSQL_USER" \
  --default-character-set=utf8mb4 "$MYSQL_DATABASE"
echo "Restore completed. Run application-level integrity checks before reopening traffic."
