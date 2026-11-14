# Change Detection System (CDS)

Hệ thống phát hiện biến động bề mặt đất (Change Detection System - CDS) phiên bản **1.0.0**.

Dịch vụ độc lập cung cấp các thuật toán tính toán và phân tích biến động bề mặt đất, thảm thực vật và rừng ngập mặn từ đa nguồn dữ liệu ảnh: ảnh UAV độ phân giải cao có tọa độ, chùm ảnh chụp từ thiết bị bay Flycam không tọa độ và ảnh viễn thám vệ tinh Sentinel-2 tích hợp Google Earth Engine.

Kết quả phân tích được số hóa tự động thành các lớp bản đồ chuyên đề GeoTIFF, định dạng vector chuẩn OGC GeoPackage/Shapefile, báo cáo tóm tắt PDF và gói dữ liệu tổng hợp ZIP.

---

## 1. Năng lực xử lý chính

| Nguồn ảnh | Dữ liệu đầu vào | Phương pháp xử lý | Định dạng kết quả xuất |
|---|---|---|---|
| **UAV (Trắc địa)** | Cặp ảnh GeoTIFF RGB có tọa độ GIS (hệ mét hoặc WGS84) | Chuẩn hóa bức xạ 2 vòng, đăng ký hình học, sửa sáng cục bộ và phân loại 4 lớp biến động | Shapefile (`.shp`), GeoTIFF (`.tif`), Bản đồ PDF, Bản đồ PNG, CSV, HTML, ZIP |
| **Flycam** | Một hoặc nhiều ảnh chụp (JPEG/PNG/TIFF) không gắn tọa độ | Trích xuất đặc trưng điểm, căn khớp ảnh cục bộ, tính tỷ lệ phủ xanh và phân tích theo pixel | Shapefile khung bao (`.shp`), ảnh ghép PNG, báo cáo JSON/CSV/TXT |
| **Sentinel-2** | Tọa độ vùng quan tâm (AOI) và cặp mốc thời gian | Lọc mây quang học Cloud Score+ ($\ge 0.60$), lọc chu kỳ triều rút ($\le 30\%$) trong $\pm 60$ ngày từ mô hình hải văn, phân loại Random Forest | GeoPackage (`.gpkg`), Shapefile, GeoJSON, KML, KMZ, PNG xem trước, CSV |

### 4 lớp biến động bề mặt đất (UAV):
- **Lớp 1:** Tăng thực vật (từ đất trống/nước sang có tán cây xanh).
- **Lớp 2:** Mất thực vật (từ có tán xanh sang mất tán và mất kết cấu).
- **Lớp 3:** Biến động trên tán cũ / thực vật khác (sinh trưởng hoặc suy giảm độ xanh nhưng còn kết cấu thảm).
- **Lớp 0:** Không thay đổi.

---

## 2. Bắt đầu nhanh trong 3 bước với Docker (Khuyến nghị)

Chỉ cần cài đặt sẵn **Git** và **Docker** (kèm Docker Compose v2):

### Bước 1: Sao chép kho mã nguồn
```bash
git clone https://github.com/KidouNguyen25/change-detection-system.git
cd change-detection-system
```

### Bước 2: Thiết lập tệp cấu hình môi trường
Sao chép `.env.example` thành `.env` (có thể điều chỉnh cổng `CDS_APP_PORT`, `CDS_DB_PORT` và tài khoản quản trị nếu cần):
```bash
# Trên Linux / macOS:
cp .env.example .env

# Trên Windows (PowerShell):
Copy-Item .env.example .env
```

### Bước 3: Khởi chạy hệ thống
```bash
docker compose up -d --build
```

Mở trình duyệt truy cập giao diện ứng dụng tại:
```text
http://localhost:8765/
```
Đăng nhập bằng tài khoản quản trị viên được thiết lập trong `.env` (`admin` / mật khẩu cấu hình).

Kiểm tra trạng thái sức khỏe dịch vụ qua API:
```bash
curl http://localhost:8765/api/health
```

---

## 3. Khởi chạy môi trường phát triển (Python + uv)

Nếu muốn phát triển hoặc chạy trực tiếp trên máy chủ không qua Docker:

```bash
# 1. Cài đặt các gói phụ thuộc (kèm hỗ trợ Google Earth Engine)
uv sync --extra earth-engine

# 2. Khởi động dịch vụ PostGIS nền
docker compose up -d db

# 3. Khởi tạo cơ sở dữ liệu
uv run cds init-db

# 4. Tạo tài khoản quản trị viên ban đầu
uv run cds create-user admin --admin

# 5. Khởi chạy máy chủ API và Worker
uv run cds serve --role all
```

Chạy toàn bộ 216 bài kiểm thử tự động để xác nhận môi trường:
```bash
uv run pytest tests_cds -q
```

---

## 4. Cấu trúc thư mục dự án

```text
cds/                 Mã nguồn lõi backend (FastAPI app, worker, database, cli)
  algorithm/         Thuật toán phân tích biến động UAV và xuất kết quả
  flycam/            Thuật toán khớp ảnh và xử lý ảnh Flycam không tọa độ
  sentinel2/         Thuật toán tích hợp Google Earth Engine và mô hình triều
web/                 Giao diện người dùng Web SPA (HTML5, Vanilla JavaScript, CSS)
client/              Thư viện dòng lệnh client Python độc lập (cds_client.py)
tests_cds/           Bộ 216 bài kiểm thử tự động (Unit, Integration, Security)
du-lieu-mau/         Bộ dữ liệu mẫu chạy thử nghiệm (UAV, Flycam, Sentinel-2 offline)
docs/                Hệ thống tài liệu kỹ thuật và hướng dẫn vận hành chi tiết
Dockerfile           Đóng gói ứng dụng container hóa đa nền tảng
docker-compose.yml   Cấu hình dịch vụ ứng dụng và cơ sở dữ liệu PostGIS
```

---

## 5. Mục lục tài liệu kỹ thuật

Toàn bộ tài liệu được biên soạn chi tiết bằng tiếng Việt trong thư mục `docs/`:

| Tài liệu | Nội dung chi tiết |
|---|---|
| **[Hướng dẫn cài đặt](docs/huong-dan-cai-dat.md)** | Hướng dẫn triển khai Docker, cài đặt trực tiếp, cấu hình cổng và môi trường. |
| **[Hướng dẫn vận hành](docs/van-hanh.md)** | Giám sát container, sao lưu/phục hồi CSDL, quản trị đĩa và Retention Policy. |
| **[Sổ tay vận hành (Runbook)](docs/runbook.md)** | Hướng dẫn tác vụ hằng ngày, quản trị CLI, xử lý sự cố và quy trình nghiệm thu. |
| **[Hướng dẫn phát triển](docs/huong-dan-phat-trien.md)** | Cấu trúc mã, luồng chạy test, quy ước Conventional Commits, thêm tính năng mới. |
| **[Đặc tả API](docs/api-specification.md)** | Chi tiết 20 endpoints RESTful, request/response, mã lỗi và OpenAPI 3.1. |
| **[Đặc tả kiến trúc (SAD)](docs/sad.md)** | Kiến trúc phần mềm Modular Monolith, phân tầng, mô hình hàng đợi Worker. |
| **[Đặc tả yêu cầu (SRS)](docs/srs.md)** | Yêu cầu chức năng và phi chức năng chi tiết của hệ thống. |
| **[Mô hình CSDL (ERD)](docs/erd.md)** | Sơ đồ Mermaid ERD 6 bảng, kiểu dữ liệu, quan hệ khóa ngoại và chỉ mục không gian. |
| **[Đặc tả an toàn & bảo mật](docs/security.md)** | Mô hình STRIDE, Argon2id, mã hóa khóa GEE per-user qua Fernet/HKDF, Whitelist tải tệp. |
| **[Thuật toán UAV & Flycam](docs/dac-ta-uav-flycam.md)** | Chi tiết toán học các bước xử lý ảnh UAV 4 lớp và thuật toán Flycam. |
| **[Thuật toán Sentinel-2](docs/thuat-toan-sentinel2.md)** | Tích hợp Earth Engine, lọc mây Cloud Score+, mô hình triều Open-Meteo Marine. |
| **[Đặc tả CI/CD](docs/ci.md)** | Pipeline GitHub Actions 6 jobs tự động hóa kiểm thử và kiểm tra chất lượng. |
| **[Kế hoạch kiểm thử](docs/test-plan.md)** | Mục tiêu, phạm vi và chiến lược kiểm thử phần mềm. |
| **[Danh mục ca kiểm thử](docs/test-cases.md)** | Chi tiết ma trận 216 ca kiểm thử tự động. |
| **[Rủi ro và hạn chế](docs/ban-giao/rui-ro-va-han-che.md)** | Báo cáo các giới hạn kỹ thuật đã biết và khuyến cáo an toàn khi bàn giao. |
| **[Trạng thái dự án](docs/trang-thai-du-an.md)** | Báo cáo trạng thái hiện thực thực tế của phiên bản 1.0.0. |
| **[Ghi chú phát hành 1.0.0](docs/release-notes/1.0.0.md)** | Tổng kết tính năng và thông tin phiên bản phát hành 1.0.0. |
| **[Quyết định kiến trúc (ADR)](docs/adr/README.md)** | Tổng hợp các biên bản ghi nhận quyết định kiến trúc từ 0001 đến 0013. |

---

## 6. Bản quyền

Bản quyền thuộc về Nhóm tác giả. Mọi quyền được bảo lưu theo thông tin trong tệp `NOTICE`.
