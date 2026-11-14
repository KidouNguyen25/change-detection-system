# ADR-0013: Mô hình tích hợp: Hệ thống bên ngoài chủ động đọc API (Pull model)

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09 (Cập nhật chuẩn hóa: 2026-11-15)

## Bối cảnh

Hệ thống cần cung cấp dữ liệu biến động cho các ứng dụng trắc địa, GIS và máy trạm phân tích bên ngoài mà không làm tăng độ phức tạp của việc duy trì kết nối hai chiều.

## Quyết định

- Áp dụng mô hình Kéo (Pull model): Hệ thống không chủ động đẩy dữ liệu sang các dịch vụ bên ngoài.
- Các máy trạm hoặc hệ thống bên ngoài sử dụng khóa Bearer API để chủ động tra cứu và tải dữ liệu qua các endpoint chuẩn: `GET /api/jobs`, `GET /api/jobs/{id}`, `GET /api/jobs/{id}/files/{name}`.
- Không triển khai webhook hoặc cơ chế push trong phiên bản này.

## Hệ quả

- Đơn giản hóa kiến trúc hệ thống, loại bỏ nguy cơ nghẽn mạng hoặc lỗi kết nối khi máy trạm nhận không phản hồi.
- Phù hợp với mọi loại client tích hợp (Python script, QGIS plugin, ứng dụng web của bên thứ ba).
- Client chủ động quản lý chu kỳ thăm dò trạng thái việc.

## Phương án đã loại

- **Đẩy kết quả tự động (Push model / Webhook):** Phức tạp hóa luồng worker, cần cơ chế retry khi máy trạm nhận lỗi mạng.
