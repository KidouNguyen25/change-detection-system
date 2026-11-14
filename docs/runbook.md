# Sổ tay vận hành hệ thống Change Detection System (Runbook)

Phiên bản **1.0.0**, cập nhật ngày 2026-11-14.

Sổ tay này hướng dẫn chi tiết về cấu hình, khởi động, các thao tác quản trị hằng ngày, sao lưu phục hồi và xử lý sự cố cho hệ thống phát hiện biến động bề mặt đất (CDS).

---

## 1. Yêu cầu hệ thống

| Thành phần | Yêu cầu |
|---|---|
| **Hệ điều hành** | Linux (Ubuntu/Debian) hoặc Windows (Windows 10/11, Windows Server) |
| **Python** | 3.12, quản lý môi trường bằng công cụ `uv` |
| **Docker** | Docker Engine và Docker Compose v2 (khuyến nghị cho môi trường triển khai) |
| **Phần cứng** | Tối thiểu 4 GB RAM, khuyến nghị 8 - 16 GB RAM (phân tích ảnh UAV 100 ha ở lưới 25 cm chiếm đỉnh khoảng 1 GB RAM). Ổ cứng tối thiểu 10 GB trống (hệ thống tự động kích hoạt chế độ an toàn 507 khi trống dưới 3 GB) |

---

## 2. Cấu hình biến môi trường (.env)

Sao chép `.env.example` thành `.env`. **Tuyệt đối không commit tệp `.env` vào kho mã nguồn.**

### Các biến môi trường đang được hỗ trợ trong phiên bản 1.0.0:

| Biến | Giá trị mặc định | Giải thích chức năng |
|---|---|---|
| `CDS_DATABASE_URL` | `postgresql://cds:cds@localhost:5432/cds` | Chuỗi kết nối đến cơ sở dữ liệu PostgreSQL/PostGIS. |
| `CDS_DATA_DIR` | `data` | Đường dẫn thư mục lưu trữ dữ liệu (ảnh gốc và kết quả). Trong Docker là `/app/data`. |
| `CDS_ROLE` | `all` | Vai trò của tiến trình: `all` (cả API và Worker), `api` (chỉ nhận yêu cầu), hoặc `worker` (chỉ xử lý tính toán ngầm). |
| `CDS_CLASS3_ENABLED` | `1` | `1` để bật nhận diện lớp "Thay đổi trên tán cây/thực vật khác", `0` để tắt. |
| `CDS_SO_O_TOI_DA` | `16000000` | Giới hạn số ô phân tích tối đa để bảo vệ bộ nhớ RAM (16 triệu ô tương đương 100 ha ở lưới 25 cm). |
| `CDS_APP_PORT` | `8765` | Cổng ánh xạ dịch vụ Web/API trên máy chủ khi dùng Docker Compose. |
| `CDS_DB_PORT` | `5432` | Cổng ánh xạ PostgreSQL trên máy chủ khi dùng Docker Compose. |
| `CDS_SECRETS_KEY` | *(Tự sinh lần đầu)* | Khóa master Fernet dùng để mã hóa an toàn khóa Service Account Earth Engine do người dùng nạp vào. Tự sinh và lưu tại volume `cds-secrets` nếu để trống. |
| `CDS_ADMIN_USERNAME` | *(Trống)* | Tên đăng nhập của tài khoản quản trị đầu tiên (dành cho khởi tạo Docker tự động). |
| `CDS_ADMIN_PASSWORD` | *(Trống)* | Mật khẩu tài khoản quản trị đầu tiên. |
| `CDS_FLYCAM_MODEL` | *(Trống)* | Đường dẫn tệp mô hình ONNX cho Flycam. Nếu không đặt, hệ thống dùng thuật toán cổ điển dựa trên vi sai quang phổ. |
| `CDS_FLYCAM_CONF` | `0.25` | Ngưỡng tin cậy của mô hình Flycam. |
| `CDS_FLYCAM_SCALES` | `1` | Các tỷ lệ kích thước chạy mô hình (ví dụ: `1,1.5`). |
| `CDS_FLYCAM_FLIP` | *(Trống)* | Đặt `1` để bổ sung lượt chạy kiểm tra ảnh lật gương. |
| `CDS_FLYCAM_THREADS` | *(Tự chọn)* | Số luồng CPU phân bổ cho ONNX Runtime. |
| `CDS_EE_PROJECT` | *(Trống)* | Tên Google Cloud Project đã bật Earth Engine API (phục vụ phân tích Sentinel-2). |
| `CDS_S2_CLASSIFIER_MODE` | `retrained` | Chế độ phân loại ảnh Sentinel-2. |

Các cờ dòng lệnh của `cds serve`:
- `--host`: Địa chỉ lắng nghe (mặc định `127.0.0.1`).
- `--port`: Cổng lắng nghe (mặc định `8765`).
- `--role`: Vai trò tiến trình (`all`, `api`, `worker`).

---

## 3. Khởi động và kiểm tra nhanh

### 3.1. Khởi động nhanh với Docker Compose

```bash
docker compose up -d --build
```

### 3.2. Khởi động trực tiếp trên máy (Bare-metal)

```bash
# 1. Cài đặt thư viện
uv sync --extra earth-engine

# 2. Khởi động dịch vụ PostGIS (nếu dùng docker db)
docker compose up -d db

# 3. Khởi tạo cấu trúc bảng CSDL
uv run cds init-db

# 4. Tạo tài khoản quản trị ban đầu
uv run cds create-user admin --admin

# 5. Khởi chạy máy chủ
uv run cds serve --role all
```

### 3.3. Kiểm tra sức khỏe dịch vụ

```bash
curl http://localhost:8765/api/health
```

Kết quả hợp lệ có `"status": "ok"` và `"database": "ok"`.

---

## 4. Các tác vụ quản trị thường gặp

### 4.1. Quản lý tài khoản người dùng

Lệnh tương tác yêu cầu nhập mật khẩu bảo mật tại dấu nhắc:

```bash
# Tạo tài khoản thông thường
uv run cds create-user canbo01 --name "Cán bộ Phân tích 01"

# Tạo tài khoản quản trị
uv run cds create-user quantri --admin --name "Quản trị hệ thống"
```

### 4.2. Quản lý khóa API (API Keys)

Khóa API cho phép các kịch bản tự động, script Python hoặc máy trạm GIS kết nối trực tiếp đến hệ thống:

```bash
# Tạo khóa mới
uv run cds key create canbo01 --name "may-tram-01" --days 90

# Danh sách khóa
uv run cds key list canbo01

# Thu hồi khóa
uv run cds key revoke <key_id>
```

Sử dụng khóa API với client dòng lệnh Python:

```bash
export CDS_URL=http://localhost:8765
export CDS_API_KEY=cds_xxxxxxxxxxxxxxxxxxxx
python client/cds_client.py submit truoc.tif sau.tif --wait
python client/cds_client.py download <job_id>
```

### 4.3. Quản lý lưu trữ và vòng đời công việc (Retention Policy)

Cấu trúc thư mục công việc trong `data/jobs/`:
```text
data/jobs/<id>/
  in/     ảnh gốc tải lên (before.tif, after.tif hoặc danh sách ảnh Flycam)
  out/    kết quả: lop_bien_dong.tif, bien_dong.shp, change_polygons.gpkg,
          bao_cao.json, preview_matrix.png, ket_qua.zip,...
```

Chính sách dọn dẹp dữ liệu tự động (`cds/db.py`):
1. **Việc chưa lưu (`saved_at IS NULL`):** Tự động dọn dẹp và xóa tệp kết quả sau **7 ngày** kể từ thời điểm hoàn thành (`finished_at`).
2. **Việc đã lưu (`saved_at IS NOT NULL`):** Duy trì lưu trữ **30 ngày** kể từ ngày người dùng bấm lưu (`saved_at`).
3. **Xóa mềm (`archived_at IS NOT NULL`):** Ẩn ngay lập tức khỏi giao diện và xóa vĩnh viễn sau **7 ngày** kể từ `archived_at`.

---

## 5. Sao lưu và phục hồi (Backup & Restore)

### Sao lưu CSDL:

- **Linux / macOS:**
  ```bash
  docker compose exec -T db pg_dump -U cds -Fc cds > cds.dump
  ```
- **Windows (PowerShell):**
  ```powershell
  cmd /c "docker compose exec -T db pg_dump -U cds -Fc cds > cds.dump"
  ```

### Phục hồi CSDL:

> [!CAUTION]
> Lệnh này sẽ ghi đè và làm mới lại toàn bộ CSDL hiện tại. Dừng ứng dụng trước khi phục hồi.

- **Linux / macOS:**
  ```bash
  docker compose exec -T db pg_restore -U cds -d cds --clean --if-exists < cds.dump
  ```
- **Windows (PowerShell):**
  ```powershell
  cmd /c "docker compose exec -T db pg_restore -U cds -d cds --clean --if-exists < cds.dump"
  ```

---

## 6. Xử lý sự cố thường gặp

| Triệu chứng | Kiểm tra | Biện pháp xử lý |
|---|---|---|
| `/api/health` báo lỗi `database` | Kiểm tra container PostGIS hoặc dịch vụ PostgreSQL | Khởi động lại dịch vụ CSDL; kiểm tra thông tin `CDS_DATABASE_URL` trong `.env`. |
| Việc đứng yên ở trạng thái `queued` | Tiến trình Worker có đang chạy không | Đảm bảo `cds serve` chạy với cờ `--role all` hoặc chạy một tiến trình riêng với `--role worker`. Khởi động lại máy chủ để đưa việc dang dở về lại hàng đợi. |
| Việc báo lỗi `failed` khi chạy ảnh UAV | Dung lượng RAM và kích thước vùng ảnh | Ảnh quá lớn vượt quá ngưỡng bộ nhớ. Hạ tham số `CDS_SO_O_TOI_DA` trong `.env` (ví dụ giảm xuống 8000000) hoặc bổ sung RAM cho máy chủ. |
| Gửi ảnh bị từ chối với lỗi HTTP 507 | Dung lượng ổ đĩa máy chủ | Ổ đĩa còn dưới 3.0 GB trống. Cần xóa bớt việc cũ hoặc mở rộng dung lượng đĩa lưu trữ. |
| Log container báo: `[entrypoint] tạo tài khoản thất bại` | Khi container khởi động lại | Đây là thông báo bình thường của script khởi tạo do tài khoản admin đã tồn tại trong CSDL. Không ảnh hưởng đến hoạt động của hệ thống. |

---

## 7. Quy trình bàn giao và nghiệm thu sản phẩm

Khi bàn giao hệ thống cho đơn vị vận hành hoặc người dùng mới:

1. **Chuẩn bị hạ tầng:** Cài đặt Docker và Docker Compose theo [Hướng dẫn cài đặt](huong-dan-cai-dat.md).
2. **Cấu hình môi trường:** Sao chép `.env.example` sang `.env`, thiết lập cổng và mật khẩu quản trị mạnh.
3. **Khởi chạy nghiệm thu:** Chạy `docker compose up -d --build`.
4. **Kiểm tra sức khỏe:** Gọi `GET /api/health`, xác nhận các chỉ số `status: ok` và `database: ok`.
5. **Chạy thử nghiệm:** Đăng nhập giao diện Web, sử dụng dữ liệu mẫu trong `du-lieu-mau/` (UAV, Flycam hoặc Sentinel-2) để chạy thử một quy trình phân tích hoàn chỉnh.
6. **Kiểm tra xuất dữ liệu:** Tải về gói kết quả ZIP, mở tệp GeoPackage (`change_polygons.gpkg`) hoặc Shapefile trên QGIS để kiểm tra độ chính xác của các vùng biến động.
