# Tạo tài khoản quản trị đầu tiên từ biến môi trường, không hỏi tương tác.
# Dùng khi dựng máy dev trên Windows (ví dụ CI, script).
#
#   $env:CDS_ADMIN_USERNAME = "quantri"
#   $env:CDS_ADMIN_PASSWORD = "mat-khau-dau-tien"
#   .\scripts\init-first-user.ps1 [database-url]
#
# Database URL lấy từ tham số đầu, else CDS_DATABASE_URL, else mặc định localhost:5432.

$ErrorActionPreference = "Stop"

if (-not $env:CDS_ADMIN_USERNAME) { throw "Thiếu CDS_ADMIN_USERNAME." }
if (-not $env:CDS_ADMIN_PASSWORD) { throw "Thiếu CDS_ADMIN_PASSWORD." }

$root = $PSScriptRoot.TrimEnd('\')
$databaseUrl = if ($args.Count -gt 0) { $args[0] }
               elseif ($env:CDS_DATABASE_URL) { $env:CDS_DATABASE_URL }
               else { "postgresql://cds:cds@localhost:5432/cds" }

$env:CDS_DATABASE_URL = $databaseUrl
uv run --no-sync cds create-user $env:CDS_ADMIN_USERNAME --admin --password-env CDS_ADMIN_PASSWORD
