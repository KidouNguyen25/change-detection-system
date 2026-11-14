#!/usr/bin/env bash
# Entrypoint cho container CDS: sinh khóa master ổn định, tạo bảng, tạo tài khoản đầu.
set -euo pipefail

SECRET_DIR=/app/secrets
SECRET_FILE="$SECRET_DIR/CDS_SECRETS_KEY"

mkdir -p "$SECRET_DIR"

# 1. Khóa master: dùng env nếu có, else đọc volume, else sinh mới và lưu volume.
if [ -n "${CDS_SECRETS_KEY:-}" ]; then
  if [ ! -f "$SECRET_FILE" ]; then
    printf '%s' "$CDS_SECRETS_KEY" > "$SECRET_FILE"
    chmod 600 "$SECRET_FILE"
    echo "[entrypoint] lưu CDS_SECRETS_KEY từ env vào volume"
  fi
elif [ -f "$SECRET_FILE" ]; then
  CDS_SECRETS_KEY="$(cat "$SECRET_FILE")"
  export CDS_SECRETS_KEY
  echo "[entrypoint] đọc CDS_SECRETS_KEY từ volume"
else
  CDS_SECRETS_KEY="$(uv run --no-sync python -c 'import secrets;print(secrets.token_urlsafe(32))')"
  export CDS_SECRETS_KEY
  printf '%s' "$CDS_SECRETS_KEY" > "$SECRET_FILE"
  chmod 600 "$SECRET_FILE"
  echo "[entrypoint] sinh CDS_SECRETS_KEY mới và lưu vào volume"
fi

# 2. Tạo bảng (idempotent), retry vì db có thể chưa sẵn sàng.
ok=0
for i in $(seq 1 30); do
  if uv run --no-sync cds init-db; then ok=1; break; fi
  sleep 2
done
if [ "$ok" != "1" ]; then
  echo "[entrypoint] init-db thất bại sau 30 lần thử" >&2
  exit 1
fi

# 3. Tài khoản quản trị đầu tiên (nếu có env). Dùng --password-env của cds create-user.
if [ -n "${CDS_ADMIN_USERNAME:-}" ] && [ -n "${CDS_ADMIN_PASSWORD:-}" ]; then
  export CDS_ADMIN_PASSWORD
  if uv run --no-sync cds create-user "$CDS_ADMIN_USERNAME" --admin --password-env CDS_ADMIN_PASSWORD; then
    echo "[entrypoint] tạo tài khoản đầu: $CDS_ADMIN_USERNAME"
  else
    echo "[entrypoint] tạo tài khoản thất bại (đã tồn tại hoặc lỗi DB)" >&2
  fi
fi

exec "$@"
