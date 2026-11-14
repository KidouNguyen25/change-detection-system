# Triển khai và vận hành hệ thống CDS trên Windows Server

Phiên bản **1.0.0**, cập nhật ngày 2026-11-14.

Tài liệu này hướng dẫn chi tiết quy trình triển khai, cấu hình dịch vụ, thiết lập bảo mật và vận hành hệ thống phát hiện biến động bề mặt đất (CDS) trên môi trường máy chủ Windows (Windows Server 2019 / 2022 hoặc Windows 10/11 Pro).

---

## 1. Kiến trúc triển khai tổng thể

Trên máy chủ Windows Server, hệ thống được thiết lập theo mô hình phân tầng an toàn:

```mermaid
flowchart TD
    Client["Client / Trình duyệt người dùng"] -->|HTTPS: 443 / HTTP: 80| Proxy["Reverse Proxy (Caddy / Nginx)"]
    Proxy -->|HTTP nội bộ: 127.0.0.1:8765| App["CDS FastAPI Application<br/>(Dịch vụ chạy nền CDSWeb)"]
    App -->|Local TCP: 5432| DB[("PostgreSQL / PostGIS")]
    App -->|Đọc/Ghi cục bộ| Storage["Thư mục dữ liệu: C:\\cds\\data"]
```

- **Mạng công khai:** Chỉ mở cổng HTTPS (`443`) và HTTP (`80` để tự động chuyển hướng sang HTTPS). Cổng ứng dụng nội bộ (`8765`) và cổng cơ sở dữ liệu (`5432`) bị chặn hoàn toàn từ Internet.
- **Tài khoản thực thi:** Ứng dụng chạy dưới một tài khoản dịch vụ hạn chế (`cdsapp`), không chạy dưới quyền `Administrator` hoặc `SYSTEM`.

---

## 2. Bố cục thư mục trên máy chủ

Toàn bộ ứng dụng và dữ liệu được chuẩn hóa tại thư mục gốc `C:\cds\`:

```text
C:\cds\
  app\        Mã nguồn ứng dụng CDS (giải nén từ gói phát hành)
  data\       Thư mục dữ liệu: jobs\<id>\in, jobs\<id>\out, server.log
  bin\        Công cụ thực thi: uv.exe, caddy.exe
  python\     Môi trường Python 3.12 độc lập
  venv\       Môi trường ảo của ứng dụng (.venv)
  run.cmd     Kịch bản khởi động nạp biến môi trường và chạy cds serve
```

### Thiết lập quyền truy cập thư mục (ACL)

Để đảm bảo an toàn, chỉ các tài khoản được chỉ định mới có quyền truy cập:
- `Administrators` và `SYSTEM`: Toàn quyền quản trị (`Full Control`).
- `cdsapp` (Tài khoản dịch vụ):
  - Quyền **chỉ đọc** (`Read & Execute`) đối với `C:\cds\app` và `C:\cds\venv`.
  - Quyền **đọc/ghi** (`Modify`) đối với `C:\cds\data`.
  - Quyền **chỉ đọc** đối với `C:\cds\run.cmd` (do tệp chứa thông tin chuỗi kết nối CSDL và khóa mã hóa master).

---

## 3. Cấu hình kịch bản khởi động (run.cmd)

Tạo tệp `C:\cds\run.cmd` để định nghĩa toàn bộ biến môi trường và khởi chạy dịch vụ:

```bat
@echo off
setlocal

:: Chuỗi kết nối CSDL PostGIS nội bộ
set CDS_DATABASE_URL=postgresql://cds:<mat_khau_csdl>@localhost:5432/cds

:: Thư mục lưu trữ dữ liệu
set CDS_DATA_DIR=C:\cds\data

:: Bật phân tích biến động thảm thực vật khác (Lớp 3)
set CDS_CLASS3_ENABLED=1

:: Khóa master Fernet dùng mã hóa khóa EE của người dùng (sinh ngẫu nhiên 32 bytes)
set CDS_SECRETS_KEY=<khoa_master_fernet_32_bytes>

:: Cấu hình đường dẫn thư viện Python và uv
set UV_PROJECT_ENVIRONMENT=C:\cds\venv
set UV_PYTHON_INSTALL_DIR=C:\cds\python

:: Xử lý xung đột biến môi trường không gian (PROJ / GDAL)
:: Đảm bảo rasterio dùng đúng thư viện proj_data đi kèm wheel thay vì PostGIS hệ thống
set PROJ_LIB=C:\cds\venv\Lib\site-packages\rasterio\proj_data
set PROJ_DATA=C:\cds\venv\Lib\site-packages\rasterio\proj_data
set GDAL_DATA=C:\cds\venv\Lib\site-packages\rasterio\gdal_data

cd /d C:\cds\app

:: Khởi chạy ứng dụng lắng nghe tại loopback 127.0.0.1
"C:\cds\bin\uv.exe" run --no-sync cds serve --host 127.0.0.1 --port 8765 >> C:\cds\data\server.log 2>&1
```

---

## 4. Đăng ký dịch vụ tự khởi động (Scheduled Task)

Hệ thống được đăng ký chạy dưới dạng Windows Scheduled Task mang tên `CDSWeb`, tự động kích hoạt khi máy tính khởi động:

```powershell
# Tạo Scheduled Task chạy run.cmd dưới tài khoản cdsapp khi khởi động máy
$Action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c C:\cds\run.cmd"
$Trigger = New-ScheduledTaskTrigger -AtStartup
$Principal = New-ScheduledTaskPrincipal -UserId "cdsapp" -LogonType S4U -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName "CDSWeb" -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings
```

> [!NOTE]
> Tài khoản `cdsapp` cần được cấp quyền `Log on as a batch job` trong chính sách bảo mật cục bộ (*Local Security Policy -> User Rights Assignment*).

---

## 5. Thiết lập Reverse Proxy HTTPS với Caddy

Để đảm bảo an toàn khi truyền tải khóa Earth Engine và thông tin đăng nhập, bắt buộc sử dụng HTTPS. **Caddy** là lựa chọn tối ưu nhờ tính năng tự động đăng ký và gia hạn chứng chỉ Let's Encrypt.

### Cấu hình `Caddyfile` (`C:\cds\bin\Caddyfile`):

```caddyfile
<ten-mien-may-chu.example.com> {
    reverse_proxy 127.0.0.1:8765
}
```

Caddy tự động:
1. Chuyển hướng toàn bộ yêu cầu HTTP (cổng 80) sang HTTPS (cổng 443).
2. Tự động gửi các header chuẩn `X-Forwarded-Proto: https` và `X-Forwarded-For` đến tiến trình `cds serve`.

Khởi chạy Caddy dưới dạng dịch vụ Windows hoặc Scheduled Task tự khởi động.

---

## 6. Cấu hình tường lửa Windows Defender Firewall

Áp dụng quy tắc chỉ mở các cổng dịch vụ cần thiết:

```powershell
# Cho phép lưu lượng Web công khai qua Reverse Proxy
New-NetFirewallRule -DisplayName "CDS-HTTP-In" -Direction Inbound -LocalPort 80 -Protocol TCP -Action Allow
New-NetFirewallRule -DisplayName "CDS-HTTPS-In" -Direction Inbound -LocalPort 443 -Protocol TCP -Action Allow

# Đóng cổng 8765 từ ngoài (chỉ cho phép truy cập cục bộ loopback)
Remove-NetFirewallRule -DisplayName "CDS-Web-In" -ErrorAction SilentlyContinue
```

---

## 7. Các thao tác vận hành hằng ngày

Chạy trong cửa sổ PowerShell với quyền Administrator:

### Kiểm tra trạng thái dịch vụ:

```powershell
# Kiểm tra trạng thái tác vụ nền
(Get-ScheduledTask -TaskName "CDSWeb").State

# Kiểm tra cổng lắng nghe
Get-NetTCPConnection -LocalPort 8765 -State Listen

# Kiểm tra sức khỏe API
Invoke-RestMethod http://localhost:8765/api/health

# Theo dõi nhật ký máy chủ
Get-Content C:\cds\data\server.log -Tail 50 -Wait
```

### Khởi động lại ứng dụng:

```powershell
Stop-ScheduledTask -TaskName "CDSWeb"
Start-ScheduledTask -TaskName "CDSWeb"
```

---

## 8. Quy trình triển khai bản cập nhật (Update Workflow)

1. **Chuẩn bị gói phát hành:** Đóng gói mã nguồn sạch (không kèm thư mục cache, log, dữ liệu):
   ```bash
   git archive --format=zip HEAD -o cds_deploy_new.zip
   ```
2. **Sao lưu trước khi nâng cấp:**
   ```powershell
   cmd /c "pg_dump -U cds -Fc cds > C:\cds_backup\cds_$(Get-Date -Format 'yyyyMMdd_HHmmss').dump"
   Copy-Item -Path C:\cds\app -Destination "C:\cds_backup\app_backup" -Recurse
   ```
3. **Dừng dịch vụ:**
   ```powershell
   Stop-ScheduledTask -TaskName "CDSWeb"
   ```
4. **Cập nhật mã nguồn và phụ thuộc:**
   - Giải nén mã nguồn mới đè vào `C:\cds\app`.
   - Cập nhật thư viện:
     ```powershell
     cd C:\cds\app
     C:\cds\bin\uv.exe sync --no-dev --extra earth-engine --python 3.12
     ```
   - Cấp lại quyền đọc cho tài khoản `cdsapp` đối với `C:\cds\venv` (tránh lỗi kế thừa quyền Administrator):
     ```powershell
     icacls "C:\cds\venv" /grant "cdsapp:(OI)(CI)RX" /T
     ```
   - Chạy di trú CSDL:
     ```powershell
     C:\cds\bin\uv.exe run --no-sync cds init-db
     ```
5. **Khởi động lại và xác nhận:**
   ```powershell
   Start-ScheduledTask -TaskName "CDSWeb"
   Invoke-RestMethod http://localhost:8765/api/health
   ```
   Nếu gặp lỗi bất thường, thực hiện quay lui bằng cách khôi phục lại thư mục `app_backup` và nạp lại bản sao lưu CSDL.
