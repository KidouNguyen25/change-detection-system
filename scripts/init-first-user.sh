# Tạo tài khoản quản trị đầu tiên từ biến môi trường, không hỏi tương tác.
# Dùng khi dựng máy dev / Docker không có TTY (ví dụ CI, entrypoint container).
#
#   export CDS_ADMIN_USERNAME=quantri
#   export CDS_ADMIN_PASSWORD=mat-khau-dau-tien
#   ./scripts/init-first-user.sh [database-url]
#
# Database URL lấy từ tham số đầu, else CDS_DATABASE_URL, else mặc định localhost:5432.

set -euo pipefail

if [ -z "${CDS_ADMIN_USERNAME:-}" ]; then
  echo "Thiếu CDS_ADMIN_USERNAME." >&2
  exit 1
fi
if [ -z "${CDS_ADMIN_PASSWORD:-}" ]; then
  echo "Thiếu CDS_ADMIN_PASSWORD." >&2
  exit 1
fi

export CDS_DATABASE_URL="${1:-${CDS_DATABASE_URL:-postgresql://cds:cds@localhost:5432/cds}}"

cd "$(dirname "$0")/.."
uv run --no-sync cds create-user "$CDS_ADMIN_USERNAME" --admin --password-env CDS_ADMIN_PASSWORD
