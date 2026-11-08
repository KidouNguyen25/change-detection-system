# Runbook - Hệ thống biến động

Phiên bản 0.1, bản nháp, ngày 2026-11-09.

> Hệ thống chưa có code. Các lệnh dưới đây là thiết kế và có hiệu lực khi bản 1.0.0 hoàn thành.

## 1. Yêu cầu

| Thành phần | Yêu cầu |
|---|---|
| Hệ điều hành | Windows hoặc Linux |
| Python | 3.12, quản lý bằng `uv` |
| Docker | Docker Compose, để chạy PostGIS |
| Phần cứng | Chưa xác định (TBD-9). Vùng 100 ha ở lưới 25 cm dùng tới 16 triệu ô |

## 2. Cấu hình

Sao chép `.env.example` thành `.env`. Không commit `.env`.

| Biến | Bắt buộc | Mặc định | Ý nghĩa |
|---|---|---|---|
| `CDS_DATABASE_URL` | Có | | Chuỗi kết nối PostgreSQL |
| `CDS_DATA_DIR` | Không | `./data` | Thư mục dữ liệu |
| `CDS_LIBRARY_DIRS` | Không | | Các thư mục ảnh có sẵn, phân cách bằng dấu `;` |
| `CDS_HOST`, `CDS_PORT` | Không | `127.0.0.1`, `8765` | Địa chỉ nghe |
| `CDS_ALLOWED_ORIGIN` | Khi có proxy | | Origin hợp lệ của web |
| `CDS_COOKIE_SECURE` | Khi có HTTPS | `false` | Thêm `Secure` cho cookie |
| `CDS_SESSION_TTL_HOURS` | Không | `24` | Thời hạn phiên |
| `CDS_WORKER_CONCURRENCY` | Không | `1` | Số job chạy cùng lúc |
| `CDS_JOB_TIMEOUT_MIN` | Không | `120` | Giới hạn thời gian mỗi job |
| `CDS_MAX_UPLOAD_MB` | Không | `4096` | Giới hạn mỗi ảnh |
| `CDS_SCAN_INTERVAL_S` | Không | `5` | Chu kỳ quét thư mục |
| `CDS_SCAN_STABLE_S` | Không | `10` | Thời gian chờ tệp ổn định |
| `CDS_MAX_CELLS` | Không | `16000000` | Số ô phân tích tối đa |
| `CDS_CLASS3_ENABLED` | Không | `true` | Bật lớp thay đổi trên tán cũ |
| `CDS_TBU_BASE_URL` | Khi dùng TBU | | Base URL của API TBU |
| `CDS_TBU_TIMEOUT_S` | Không | `5` | Timeout gọi TBU |
| `CDS_EE_KEY_FILE` | Khi dùng Sentinel-2 | | Đường dẫn khóa Service Account |
| `CDS_EE_PROJECT` | Khi dùng Sentinel-2 | | Google Cloud project |

Tăng mốc 100 ha bằng `CDS_MAX_CELLS`, đồng thời kiểm tra RAM.

## 3. Cài đặt và khởi động

```bash
uv sync
```

```bash
docker compose up -d db
```

```bash
uv run cds db upgrade
```

```bash
uv run cds sync regions
```

```bash
uv run cds serve --role all
```

Web mở tại `http://127.0.0.1:8765/`.

Kiểm tra:

```bash
curl http://127.0.0.1:8765/api/health
```

Kết quả đúng có `"status": "ok"` và `"database": "ok"`.

## 4. Tác vụ thường gặp

### Tạo tài khoản

Lệnh hỏi mật khẩu ở dấu nhắc. Không truyền mật khẩu qua tham số dòng lệnh.

```bash
uv run cds user create --username nguyenvana
```

```bash
uv run cds user create --username quantri --admin
```

Khóa tài khoản và đặt lại mật khẩu:

```bash
uv run cds user disable --username nguyenvana
```

```bash
uv run cds user reset-password --username nguyenvana
```

### Nhập ranh giới hành chính

```bash
uv run cds boundaries import duong-dan-tep.gpkg --level province --source "Tên nguồn, năm"
```

### Thêm ảnh bằng thư mục quét

Chép 2 ảnh có `truoc`, `sau` trong tên vào một thư mục con của `data/inbox/`. Bộ quét tạo job sau khi tệp ổn định.

### Thư mục dữ liệu

```text
data/
  inbox/      ảnh chờ quét
  uploads/    ảnh tải lên, xóa sau khi tính
  results/    kết quả từng job
  logs/       nhật ký máy chủ
```

## 5. Sao lưu và phục hồi

Cần sao lưu cả DB và `data/results/`.

```bash
docker compose exec -T db pg_dump -U cds -Fc cds > cds.dump
```

Phục hồi. **Lệnh này ghi đè dữ liệu hiện tại.** Dừng hệ thống trước khi chạy.

```bash
docker compose exec -T db pg_restore -U cds -d cds --clean --if-exists < cds.dump
```

## 6. Nâng cấp và quay lại

Nâng cấp:

1. Sao lưu DB và `data/results/`.
2. Dừng `cds serve`.
3. `git pull`, rồi `uv sync`.
4. `uv run cds db upgrade`.
5. Khởi động lại, kiểm tra `/api/health`.

Quay lại phiên bản trước:

1. Dừng hệ thống.
2. Phục hồi bản sao lưu.
3. Chuyển code về tag cũ, chạy `uv sync`.
4. Khởi động lại.

Job chạy dở khi dừng sẽ quay về `submitted` và được tính lại.

## 7. Xử lý sự cố

| Triệu chứng | Kiểm tra | Xử lý |
|---|---|---|
| `/api/health` trả `503` | `docker compose ps` | Khởi động DB, kiểm tra `CDS_DATABASE_URL` |
| Job đứng ở `queued` | `queue.running`, tiến trình worker | Khởi động worker, kiểm tra `CDS_WORKER_CONCURRENCY` |
| Job đứng ở `running` quá lâu | `nhat_ky.txt` của job | Worker tự dừng khi quá `CDS_JOB_TIMEOUT_MIN` |
| Job `failed`, báo thiếu RAM | Dung lượng RAM, diện tích vùng | Giảm `CDS_MAX_CELLS` hoặc thêm RAM |
| Ảnh trong inbox không được nhận | Log bộ quét, tên tệp | Cần đúng 2 ảnh, hoặc tên có `truoc`, `sau` |
| Liên kết TBU trả `503` | Truy cập `CDS_TBU_BASE_URL` | Chờ TBU phục hồi; tài khoản riêng vẫn dùng được |
| Sau khi TBU đổi API, liên kết lỗi | Log `tich_hop` | Sửa `tich_hop/tbu.py` |
| Đồng bộ địa giới lỗi | Log đồng bộ | Hệ thống dùng dữ liệu cũ; chạy lại `cds sync regions` |
| Sentinel-2 báo lỗi xác thực | `CDS_EE_KEY_FILE`, `CDS_EE_PROJECT`, quyền Earth Engine | Sửa cấu hình, khởi động lại worker |
| Sentinel-2 báo hết hạn mức | Google Cloud Console | Chờ, hoặc thu nhỏ vùng |
| Flycam báo khớp kém | Hai ảnh có cùng khu không | Dùng cặp ảnh có phần chồng lấp lớn hơn |
| Đầy đĩa | `data/results/` | Người dùng hoặc quản trị xóa job cũ; hệ thống không tự xóa |
| Người dùng quên mật khẩu | | Chạy `cds user reset-password` |

Nhật ký máy chủ nằm ở `data/logs/`. Mỗi job có `nhat_ky.txt` trong thư mục kết quả.

## 8. Bàn giao cho TBU

1. Pull code từ repo, dùng tag phát hành.
2. Tạo subdomain riêng, cấu hình proxy HTTPS trỏ tới `CDS_PORT`.
3. Đặt `CDS_COOKIE_SECURE=true` và `CDS_ALLOWED_ORIGIN=https://<subdomain>`.
4. Cấu hình proxy cho phép thân yêu cầu tới 4 GB và tắt buffer khi tải lên.
5. Dùng PostGIS của Docker Compose, hoặc một server có sẵn có đủ extension trong [ERD](erd.md).
6. Tạo tài khoản quản trị bằng CLI.
7. Dùng Google Cloud project của TBU cho Earth Engine.
8. Kiểm tra `/api/health`, chạy một job UAV mẫu.

## 9. Kiểm tra bảo mật định kỳ

- Không có `.env` hoặc khóa Service Account trong repo.
- Cổng API không mở ra ngoài khi chưa có HTTPS.
- Đã xóa tài khoản của người không còn dùng.
- Log không chứa mật khẩu, token, giá trị cookie.
