#!/usr/bin/env bash
set -Eeuo pipefail

: "${MYSQL_HOST:=127.0.0.1}"
: "${MYSQL_PORT:=3306}"
: "${MYSQL_DATABASE:?Set MYSQL_DATABASE}"
: "${MYSQL_USER:?Set MYSQL_USER}"
: "${MYSQL_PASSWORD:?Set MYSQL_PASSWORD}"
: "${BACKUP_GPG_RECIPIENT:?Set BACKUP_GPG_RECIPIENT to a pre-provisioned GPG recipient}"
: "${BACKUP_DIR:=./backups}"

command -v gpg >/dev/null || { echo "gpg is required to encrypt production backups." >&2; exit 1; }
umask 077
mkdir -p "$BACKUP_DIR"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
base="${MYSQL_DATABASE}_${stamp}.sql.gz.gpg"
plain_tmp="$(mktemp "$BACKUP_DIR/.${MYSQL_DATABASE}.XXXXXX.sql.gz")"
enc_tmp="${BACKUP_DIR}/.${base}.tmp"
trap 'rm -f "$plain_tmp" "$enc_tmp"' EXIT

MYSQL_PWD="$MYSQL_PASSWORD" mysqldump \
  --host="$MYSQL_HOST" --port="$MYSQL_PORT" --user="$MYSQL_USER" \
  --single-transaction --quick --routines --triggers --hex-blob \
  --default-character-set=utf8mb4 "$MYSQL_DATABASE" | gzip -9 > "$plain_tmp"

test -s "$plain_tmp"
gpg --batch --yes --trust-model always --encrypt \
  --recipient "$BACKUP_GPG_RECIPIENT" --output "$enc_tmp" "$plain_tmp"
test -s "$enc_tmp"
final_path="$BACKUP_DIR/$base"
mv "$enc_tmp" "$final_path"
(
  cd "$BACKUP_DIR"
  sha256sum "$base" > "${base}.sha256"
)
chmod 600 "$final_path" "${final_path}.sha256"
printf 'Encrypted backup created: %s\n' "$final_path"
printf 'Store the GPG private key separately and test restore into an isolated database.\n'
