# Hướng dẫn cài đặt hệ thống Change Detection System (CDS)

Tài liệu hướng dẫn cài đặt và thiết lập hệ thống phát hiện biến động bề mặt đất (Change Detection System - CDS) phiên bản **1.0.0**.

---

## 1. Yêu cầu hệ thống

Hệ thống hỗ trợ triển khai trên **Linux** (Ubuntu 22.04 LTS / Debian 12 khuyến nghị) hoặc **Windows** (Windows 10/11, Windows Server 2019/2022).

### Cấu hình phần cứng tối thiểu và khuyến nghị

| Thành phần | Cấu hình tối thiểu | Cấu hình khuyến nghị |
|---|---|---|
| **CPU** | 2 cores | 4 - 8 cores |
| **RAM** | 4 GB | 8 - 16 GB (xử lý ảnh UAV 100 ha ở độ phân giải 25 cm chiếm đỉnh khoảng 1 GB RAM) |
| **Ổ đĩa** | Tối thiểu 10 GB trống | 50 - 100 GB SSD (hệ thống tự động kích hoạt cảnh báo 507 khi dung lượng trống dưới 3 GB) |

### Yêu cầu phần mềm

- **Cách 1: Triển khai qua Docker (Khuyến nghị)**
  - Docker Engine phiên bản >= 24.0 (hoặc Docker Desktop).
  - Docker Compose phiên bản v2.
  - Git.
- **Cách 2: Triển khai trực tiếp (Bare-metal / Môi trường phát triển)**
  - Python 3.12.
  - Trình quản lý môi trường và gói `uv` (phiên bản >= 0.5).
  - PostgreSQL phiên bản >= 15 có cài đặt extension PostGIS (phiên bản 3.x).
  - Các thư viện hệ thống cho xử lý ảnh: `libexpat1`, `libgl1`, `libglib2.0-0` (trên Linux).

---

## 2. Hướng dẫn cài đặt nhanh bằng Docker Compose (Khuyến nghị)

Đây là phương thức chuẩn, đóng gói sẵn toàn bộ môi trường ứng dụng và cơ sở dữ liệu không gian PostGIS trong các container cô lập.

### Bước 1: Sao chép mã nguồn

```bash
git clone https://github.com/KidouNguyen25/change-detection-system.git
cd change-detection-system
```

### Bước 2: Thiết lập cấu hình môi trường (.env)

Sao chép tệp mẫu `.env.example` thành `.env`:

- Trên Linux / macOS:
  ```bash
  cp .env.example .env
  ```
- Trên Windows (PowerShell):
  ```powershell
  Copy-Item .env.example .env
  ```

Mở tệp `.env` và điều chỉnh các thông số phù hợp:

```dotenv
# Cổng dịch vụ Web/API trên máy chủ (mặc định 8765, đổi nếu bị trùng)
CDS_APP_PORT=8765

# Cổng PostgreSQL/PostGIS trên máy chủ (mặc định 5432, đổi nếu bị trùng)
CDS_DB_PORT=5432

# Thiết lập tài khoản quản trị đầu tiên khi khởi động container lần đầu
CDS_ADMIN_USERNAME=admin
CDS_ADMIN_PASSWORD=MatKhauQuanTri123!

# Bật phân tích biến động thảm thực vật khác (Lớp 3)
CDS_CLASS3_ENABLED=1

# Giới hạn số ô phân tích tối đa (mặc định 16 triệu ô, tương đương 100 ha ở lưới 25 cm)
CDS_SO_O_TOI_DA=16000000
```

> [!TIP]
> **Tránh xung đột cổng:** Nếu máy chủ đã có dịch vụ khác chiếm cổng `8765` hoặc `5432`, bạn chỉ cần đổi `CDS_APP_PORT=18765` và `CDS_DB_PORT=15432` trong tệp `.env`. Docker Compose sẽ tự động ánh xạ cổng ngoài vào đúng cổng dịch vụ bên trong container.

### Bước 3: Khởi chạy hệ thống

Chạy lệnh sau để build image và khởi động các container ở chế độ chạy nền:

```bash
docker compose up -d --build
```

Kiểm tra trạng thái các container:

```bash
docker compose ps
```

Kết quả mong đợi: dịch vụ `db` đạt trạng thái `healthy` và dịch vụ `app` ở trạng thái `Up`.

### Bước 4: Kiểm tra hoạt động

Gửi yêu cầu kiểm tra sức khỏe hệ thống qua API:

```bash
curl http://localhost:8765/api/health
```

Kết quả phản hồi JSON chuẩn:
```json
{
  "status": "ok",
  "version": "1.0.0",
  "database": "ok",
  "queue": {
    "queued": 0,
    "running": 0
  },
  "storage": {
    "free_gb": 911.4,
    "low": false
  }
}
```

Truy cập giao diện Web người dùng tại trình duyệt:
```text
http://localhost:8765/
```
Đăng nhập bằng tài khoản quản trị đã thiết lập (`CDS_ADMIN_USERNAME` / `CDS_ADMIN_PASSWORD`).

### Ghi chú về nhật ký khởi động lại (Known Behavior)
Khi container ứng dụng `app` khởi động lại sau lần chạy đầu tiên, nhật ký khởi tạo (`docker compose logs app`) có thể xuất hiện dòng:
```text
[entrypoint] tạo tài khoản thất bại (đã tồn tại hoặc lỗi DB)
```
**Đây là thông báo bình thường:** Script `entrypoint.sh` cố gắng tạo tài khoản quản trị nếu có khai báo biến môi trường; khi tài khoản đã tồn tại trong CSDL từ phiên trước, lệnh `cds create-user` sẽ dừng lại mà không ghi đè, và hệ thống tiếp tục chạy ổn định bình thường.

---

## 3. Hướng dẫn cài đặt trực tiếp (Bare-metal / Môi trường phát triển)

Áp dụng cho lập trình viên muốn chạy trực tiếp mã nguồn trên máy phát triển hoặc máy chủ không dùng Docker cho tầng ứng dụng.

### Chuẩn bị cho Linux tối giản

Nếu cài đặt trên các bản phân phối Linux tối giản (chẳng hạn Ubuntu minimal, Debian slim hoặc container), cần cài đặt trước tiện ích tải tệp và thư viện chia sẻ `libexpat1` (cần thiết cho module xử lý ảnh viễn thám `rasterio`):

```bash
sudo apt-get update && sudo apt-get install -y curl libexpat1
```

### Bước 1: Cài đặt công cụ quản lý uv

Cài đặt `uv` theo hướng dẫn chính thức:
- Trên Linux / macOS:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  source $HOME/.local/bin/env
  ```
- Trên Windows (PowerShell):
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

### Bước 2: Cài đặt phụ thuộc Python

Tại thư mục gốc của dự án, cài đặt toàn bộ gói phụ thuộc:

```bash
# Cài đặt gói chuẩn
uv sync

# Hoặc cài đặt kèm hỗ trợ tích hợp Google Earth Engine (Sentinel-2)
uv sync --extra earth-engine
```

### Bước 3: Thiết lập cơ sở dữ liệu PostGIS

Nếu chưa có sẵn PostgreSQL/PostGIS, bạn có thể khởi chạy nhanh dịch vụ CSDL bằng Docker Compose:

```bash
docker compose up -d db
```

Nếu cơ sở dữ liệu sử dụng cổng khác mặc định (hoặc chạy trên máy chủ khác), hãy thiết lập biến môi trường `CDS_DATABASE_URL` (dạng `postgresql://cds:cds@localhost:<cổng>/cds`):

- Trên Linux / macOS:
  ```bash
  export CDS_DATABASE_URL="postgresql://cds:cds@localhost:5432/cds"
  ```
- Trên Windows (PowerShell):
  ```powershell
  $env:CDS_DATABASE_URL="postgresql://cds:cds@localhost:5432/cds"
  ```

Sau khi CSDL sẵn sàng, khởi tạo cấu trúc bảng:

```bash
uv run cds init-db
```

Đầu ra xác nhận:
```text
Đã khởi tạo CSDL: localhost:5432/cds
```

### Bước 4: Tạo tài khoản quản trị

Tạo tài khoản quản trị viên thông qua giao diện dòng lệnh CLI:

- Nhập mật khẩu trực tiếp tại dấu nhắc bảo mật (chế độ tương tác):
  ```bash
  uv run cds create-user admin --admin
  ```

- Hoặc truyền mật khẩu qua biến môi trường (chế độ tự động hóa):
  - Trên Linux / macOS:
    ```bash
    export ADMIN_PW="MatKhauQuanTri123!"
    uv run cds create-user admin --admin --password-env ADMIN_PW
    ```
  - Trên Windows (PowerShell):
    ```powershell
    $env:ADMIN_PW="MatKhauQuanTri123!"
    uv run cds create-user admin --admin --password-env ADMIN_PW
    ```

### Bước 5: Khởi chạy máy chủ dịch vụ

Khởi chạy cả API server và tiến trình xử lý ngầm (Worker):

```bash
uv run cds serve --host 127.0.0.1 --port 8765 --role all
```

Hệ thống sẽ lắng nghe tại `http://127.0.0.1:8765`.

---

## 4. Chạy kiểm thử xác thực hệ thống

Để đảm bảo toàn bộ thuật toán và chức năng hoạt động chính xác trên môi trường của bạn:

```bash
# Chạy toàn bộ 216 bài kiểm thử tự động
uv run pytest tests_cds -q

# Kiểm tra định dạng và quy chuẩn mã nguồn
uvx ruff check cds client tests_cds
```

---

## 5. Dừng và gỡ bỏ hệ thống

- Dừng các container nhưng giữ nguyên dữ liệu:
  ```bash
  docker compose stop
  ```
- Dừng và xóa container, giữ lại volume dữ liệu CSDL và tệp ảnh:
  ```bash
  docker compose down
  ```
- Dừng và xóa toàn bộ dữ liệu (cân nhắc trước khi chạy):
  ```bash
  docker compose down -v
  ```
