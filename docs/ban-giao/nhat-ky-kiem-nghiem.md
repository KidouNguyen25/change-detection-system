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


## Dựng nguội lại từ gói zip v1.0.0 (2026-11-15)

Dùng đúng tệp zip phát hành `change-detection-system-1.0.0.zip`, giải nén vào thư mục mới, không clone git.

| Cách dựng | Kết quả | Thời gian |
|---|---|---|
| Docker, `docker compose build --no-cache` rồi `up -d` | Thành công; `/api/health` ok; việc mẫu UAV và Flycam đều `done` | Dựng nguội 151,5 giây |
| Container Linux sạch (`python:3.12-slim`) và PostGIS, cài không Docker bằng `uv` | Thành công; `uv sync` 33 giây; việc mẫu UAV và Flycam `done`; 217 test qua | `uv sync` 33 giây |
| Windows, `uv sync` rồi `init-db`, `create-user`, `serve` với PostGIS riêng | `uv sync` 159 giây; `init-db`, `create-user` và `/api/health` ok; chưa có xác nhận bằng nhật ký cho việc mẫu | `uv sync` 159 giây |

### Chỗ vướng thêm và cách xử lý

1. Linux tối giản thiếu `curl`, `uv` chưa nằm trong `PATH` và thiếu thư viện `libexpat1` (lỗi `libexpat.so.1` khi nạp `rasterio`): đã thêm mục "Chuẩn bị cho Linux tối giản" vào `docs/huong-dan-cai-dat.md`.
2. Mục cài không Docker chưa nêu `CDS_DATABASE_URL` khi đổi cổng cơ sở dữ liệu và chưa có `--password-env` cho `create-user`: đã bổ sung.
3. Trên Windows, `uv sync` cảnh báo không hardlink được khi bộ nhớ đệm và thư mục đích khác ổ đĩa. Chỉ là cảnh báo, không lỗi.
4. Cổng cơ sở dữ liệu mặc định có thể đã bị dịch vụ khác chiếm: dùng `CDS_DB_PORT` và `CDS_APP_PORT` (đã có trong tài liệu).

Các sửa trên phát hành trong v1.0.1 (chỉ đổi tài liệu và số phiên bản).
