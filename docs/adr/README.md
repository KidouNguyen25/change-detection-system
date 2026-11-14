# Architecture Decision Records

Mỗi tệp ghi một quyết định kiến trúc. Quyết định bị thay thế thì giữ tệp cũ, đổi trạng thái và trỏ tới ADR mới.

Trạng thái: **Đã chấp nhận**, **Đề xuất**, **Đã thay thế**.

| ADR | Quyết định | Trạng thái |
|---|---|---|
| [0001](0001-modular-monolith.md) | Modular monolith, chạy theo vai trò | Đã chấp nhận |
| [0002](0002-fastapi.md) | Dùng FastAPI thay `http.server` | Đã chấp nhận |
| [0003](0003-postgis.md) | Dùng PostgreSQL có PostGIS | Đã chấp nhận |
| [0004](0004-hang-doi-trong-postgresql.md) | Hàng đợi nằm trong PostgreSQL | Đã chấp nhận |
| [0005](0005-quan-ly-tai-khoan-noi-bo.md) | Quản lý tài khoản nội bộ độc lập | Đã chấp nhận |
| [0006](0006-trien-khai-subdomain.md) | Triển khai độc lập trong container hoặc máy riêng | Đã chấp nhận |
| [0007](0007-ngon-ngu-api.md) | API tiếng Anh, tên nội bộ tiếng Việt | Đã chấp nhận |
| [0008](0008-go-qgis.md) | Gỡ QGIS, dùng wheel Python | Đã chấp nhận |
| [0009](0009-phan-lop-bien-dong.md) | Bốn lớp biến động, không tính sinh trưởng | Đã chấp nhận |
| [0010](0010-flycam-khong-toa-do.md) | Flycam: tự khớp ảnh, kết quả theo pixel | Đã chấp nhận |
| [0011](0011-sentinel2-earth-engine.md) | Sentinel-2 qua Earth Engine | Đã chấp nhận |
| [0012](0012-go-plugin-qgis.md) | Gỡ plugin QGIS khỏi repo | Đã thực hiện |
| [0013](0013-tich-hop-pull-api.md) | Tích hợp ngoại vi: Pull model qua REST API | Đã chấp nhận |
