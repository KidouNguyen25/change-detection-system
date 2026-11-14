# ADR-0006: Triển khai độc lập trong container hoặc máy chủ riêng

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09 (Cập nhật chuẩn hóa: 2026-11-15)

## Bối cảnh

Hệ thống cần có khả năng triển khai linh hoạt trên máy chủ riêng, máy trạm hoặc trong môi trường đám mây độc lập. Cần đảm bảo hệ thống tự chứa, dễ triển khai bằng container và đứng sau Reverse Proxy HTTPS tiêu chuẩn.

## Quyết định

- Đóng gói toàn bộ ứng dụng bằng Docker Compose (`docker-compose.yml`) hoặc chạy trực tiếp bằng công cụ `uv`.
- Mọi thông số cấu hình (cổng kết nối, CSDL, khóa bí mật) được nạp đồng nhất qua biến môi trường (`.env`).
- Đặt sau Reverse Proxy (Nginx, Caddy hoặc Traefik) để cung cấp chứng chỉ HTTPS và quản lý tên miền.

## Hệ quả

- Triển khai độc lập, tái lập nhanh chóng chỉ với một lệnh (`docker compose up -d`).
- Tách biệt hoàn toàn chính sách bảo mật cookie và CSP với các hệ thống khác.
- Dễ dàng nâng cấp hoặc chuyển đổi hạ tầng máy chủ mà không ảnh hưởng mã nguồn.

## Phương án đã loại

- **Chạy chung trên đường dẫn con của máy chủ khác:** Gây xung đột CSP, xung đột tài nguyên và khó cô lập khi có sự cố.
