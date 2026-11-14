# ADR-0003: Dùng PostgreSQL có PostGIS

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Bản mẫu lưu trạng thái trong các tệp JSON, mỗi lần liệt kê phải đọc lại tất cả. Người hướng dẫn yêu cầu đưa dữ liệu vào PostgreSQL. Hệ thống cần lưu tài khoản, job, thông tin mô tả và polygon.

## Quyết định

Dùng PostgreSQL có PostGIS, chạy bằng Docker Compose. Migration quản lý bằng Alembic. Polygon lưu ở EPSG:4326; diện tích tính ở CRS mét.

## Hệ quả

- Truy vấn không gian và lọc danh sách job thực hiện được bằng SQL.
- Máy chạy cần Docker, hoặc một PostgreSQL có PostGIS sẵn.
- Phải có quy trình sao lưu; xem [Runbook](../runbook.md).

## Phương án đã loại

- **SQLite:** không cần cài thêm, nhưng người dùng đã chọn PostGIS để lưu polygon và tối ưu khi triển khai sản xuất thực tế.
- **Giữ tệp JSON:** không đáp ứng được truy vấn và phân quyền.
