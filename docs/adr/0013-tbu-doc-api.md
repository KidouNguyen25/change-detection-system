# ADR-0013: TBU tự đọc API, không đẩy kết quả

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Hệ thống lớn chưa có API nhận kết quả biến động.

## Quyết định

Hệ thống không đẩy kết quả. Hệ thống lớn đọc qua `GET /api/jobs` và `GET /api/jobs/{id}`. Bản đầu không có webhook.

## Hệ quả

- Không phụ thuộc lịch làm việc của TBU.
- Cách TBU xác thực khi đọc API còn mở (TBD-18). Tạm dùng một tài khoản do CLI cấp.
- Hệ thống lớn phải tự thăm dò để biết job mới.

## Phương án đã loại

- **Đẩy kết quả qua API của TBU:** chưa có endpoint và contract.
- **Webhook:** chưa có nhu cầu cụ thể.
