# ADR-0004: Hàng đợi nằm trong PostgreSQL

- **Trạng thái:** Đề xuất
- **Ngày:** 2026-11-09

## Bối cảnh

Bản mẫu dùng `queue.Queue` trong RAM. Khởi động lại phải quét tệp để khôi phục. Số job ít, mỗi job chạy lâu.

## Quyết định

Bảng `jobs` đồng thời là hàng đợi. Worker lấy job bằng `SELECT ... FOR UPDATE SKIP LOCKED`. Mỗi job chạy trong một tiến trình con, có giới hạn thời gian. Khi khởi động, job `queued` hoặc `running` mồ côi quay về `submitted`.

## Hệ quả

- Không cần thêm broker.
- Tăng số worker bằng cách chạy thêm tiến trình `cds serve --role worker`.
- Worker phải thăm dò DB theo chu kỳ, độ trễ vài giây là chấp nhận được.

## Phương án đã loại

- **Celery và Redis:** thêm hai thành phần phải vận hành mà không đem lại lợi ích ở tải này.
- **Hàng đợi trong RAM:** mất việc khi khởi động lại.
