# Kiểm kê: dựng thử từ bản clone sạch

Ngày chạy: 2026-11-14. Máy Windows 11, Docker Desktop 29.9.3. Clone từ `origin/main` vào thư mục mới, chạy bằng project Docker riêng và cổng DB 5439.

## Lệnh đã chạy và kết quả

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1 | `git clone` repo | 3,6 giây |
| 2 | `CDS_DB_PORT=5439 docker compose -p cdsclean up -d --build` | Thành công, 30 giây (lớp Docker đã có trong bộ nhớ đệm; lần đầu chưa đo) |
| 3 | `GET /api/health` | 200, `status: ok`, `version: 1.0.0`, `database: ok`, `storage.free_gb` có giá trị |
| 4 | `docker exec ... uv run cds init-db` | Chạy được (lược đồ cũng tự khởi tạo khi app lên) |
| 5 | `uv sync` trên bản clone sạch | Thành công, 54 gói, 31 giây (lần đầu tải 29 gói mất 1 phút 30 giây) |

## Chỗ người mới sẽ vướng

1. Không có `.env.example`. Mục tiêu "sao chép `.env.example` thành `.env`" chưa làm được.
2. `docker-compose.yml` không đặt `CDS_SECRETS_KEY`. Mỗi lần dựng lại container, khóa mã hóa đổi, khóa Earth Engine đã lưu thành không đọc được (lỗi 409 "unreadable"). Cần khóa cố định, tự sinh một lần và lưu vào tệp.
3. Mật khẩu và người dùng CSDL đặt cứng `cds/cds` trong compose, cổng 5432 và 8765 đặt cứng: trùng cổng với PostgreSQL cục bộ là dựng lỗi.
4. `cds create-user` hỏi mật khẩu tương tác, khó dùng trong tập lệnh. Cần cách truyền mật khẩu không tương tác.
5. README "Bắt đầu nhanh" hướng dẫn `uv sync` rồi `docker compose up -d db`, không nói đường chạy trọn gói trong Docker (`docker compose up`).
6. README không có dữ liệu mẫu để chạy thử mà không cần khóa Earth Engine.
7. Docker Desktop tắt thì mọi lệnh `docker` lỗi "failed to connect to the docker API": cần ghi vào hướng dẫn cài đặt.
8. Tên tài liệu trong README còn nhắc plugin QGIS và `ndvi_change`.

## Chưa kiểm chứng

Dựng trên Linux, chạy CI trên GitHub, dựng lần đầu không có bộ nhớ đệm.
