# ADR-0002: Dùng FastAPI thay `http.server`

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Bản mẫu ban đầu dùng `ThreadingHTTPServer` và định tuyến thủ công bằng regex. Hệ thống cần xác thực an toàn cho mọi route, kiểm tra chặt chẽ đầu vào và cung cấp tài liệu API chuẩn hóa cho người dùng và các hệ thống tích hợp.

## Quyết định

Dùng FastAPI và uvicorn. Phụ thuộc phiên đặt ở một chỗ. Lỗi kiểm tra đầu vào được đổi về dạng `{"error": "..."}`, mã 400.

## Hệ quả

- FastAPI tự sinh OpenAPI tại `/openapi.json`, dùng để đối chiếu với [API Specification](../api-specification.md).
- Tải ảnh tới 4 GB phải đọc luồng trực tiếp, không nạp vào bộ nhớ.
- Thêm phụ thuộc Python.

## Phương án đã loại

- **Giữ `http.server`:** phải tự làm xác thực, kiểm tra đầu vào và tài liệu.
- **Flask, Django:** không có sẵn kiểm tra kiểu và OpenAPI, hoặc nặng hơn mức cần.
