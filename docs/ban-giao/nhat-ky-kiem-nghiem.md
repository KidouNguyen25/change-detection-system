# Nhật ký kiểm nghiệm trên bản clone sạch

Ngày chạy: 2026-11-15. Máy Windows 11, Docker Desktop. Clone từ nhánh `main` của kho từ xa vào thư mục mới, commit `844bdd8`.

## Các bước và kết quả

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1 | `git clone` kho vào thư mục mới | Thành công |
| 2 | `cp .env.example .env`, đặt `CDS_APP_PORT`, `CDS_DB_PORT`, `CDS_ADMIN_USERNAME`, `CDS_ADMIN_PASSWORD` | Thành công |
| 3 | `docker compose up -d --build` | Thành công, 40 giây (lớp Docker một phần đã có sẵn trong bộ nhớ đệm) |
| 4 | `GET /api/health` | `status: ok`, `version: 1.0.0`, `database: ok` |
| 5 | Tài khoản đầu tạo tự động từ `CDS_ADMIN_*`; đăng nhập web | Đăng nhập thành công |
| 6 | `python du-lieu-mau/run_sample_jobs.py` (biến `CDS_URL`, `CDS_USERNAME`, `CDS_PASSWORD`) | Việc UAV và Flycam đều `done`, mã thoát 0, có đủ tệp kết quả |
| 7 | Khởi động lại container | Khóa mã hóa giữ nguyên (đọc lại từ volume) |

## Kiểm tra tự động

- `pytest tests_cds`: 216 test qua với cơ sở dữ liệu PostGIS thật (clone sạch, commit `f4ab103`).
- `ruff check` và `ruff format --check`: sạch.
- CI trên GitHub: 6 job (Lint, Test PostGIS, Security, Docker build, API contract, Build) đều xanh trên các commit gần nhất.
- Quét `gitleaks` toàn bộ lịch sử: 5 cảnh báo, đều là chuỗi mẫu trong tài liệu và test, không có bí mật thật.

## Lỗi đã gặp và đã sửa trong lúc kiểm nghiệm

1. Thiếu `.env.example` và khóa mã hóa đổi mỗi lần dựng lại: đã thêm `.env.example`, khóa tự sinh và lưu trong volume.
2. `.gitignore` bỏ sót thư mục `du-lieu-mau/sentinel2/` do mẫu `sentinel2/`: đã đổi thành `/sentinel2/`.
3. Script việc mẫu dùng thư viện `requests` không có trong dự án: đã viết lại chỉ dùng thư viện chuẩn.
4. Ảnh UAV mẫu gắn nhãn EPSG:32648 nhưng tọa độ là độ, việc UAV báo "phần chồng lấp quá nhỏ": đã sinh lại ảnh với tọa độ UTM (`du-lieu-mau/tao_anh_uav_mau.py`).
5. Trang chi tiết việc lỗi `Cannot access 'expiresAt' before initialization`: đã sửa thứ tự khai báo.
6. `cds init-db` lỗi khi in tiếng Việt trên console Windows (cp1252): đã ép đầu ra UTF-8 và thêm test.
7. Nhiều tài liệu ghi tên tệp kết quả không có trong mã: đã đối chiếu và sửa theo danh sách tệp cho phép trong `cds/app.py`.

## Chưa kiểm chứng

- Dựng từ đầu trên Linux (CI chạy trên Ubuntu nhưng chưa có người dựng Docker từ đầu trên Linux).
- Dựng lần đầu khi không có bộ nhớ đệm Docker (thời gian có thể dài hơn).
