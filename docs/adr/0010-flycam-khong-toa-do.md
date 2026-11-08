# ADR-0010: Flycam: tự khớp ảnh, kết quả theo pixel

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Ảnh flycam không có lat/lon và không biết kích thước pixel. Pipeline UAV yêu cầu tọa độ, và luật 50 m² không áp dụng được.

## Quyết định

- So 2 ảnh, báo tăng cây và mất cây theo pixel.
- Căn ảnh tự động bằng điểm đặc trưng và RANSAC. Khớp kém thì báo lỗi, không trả kết quả.
- Ngưỡng bỏ vùng nhỏ tính theo pixel, đặt trong cấu hình.
- Đầu ra là PNG và JSON, không có SHP.

## Hệ quả

- Pipeline riêng, dùng chung hàng đợi và cách báo tiến độ.
- Chưa thử trên ảnh thật. Tán cây có họa tiết lặp lại nên khớp ảnh có thể khó.
- Giá trị ngưỡng khớp và ngưỡng pixel phải đặt sau khi có ảnh mẫu.

## Phương án đã loại

- **Coi hai ảnh trùng khung:** sai ngay khi flycam lệch vị trí.
- **Người dùng chấm điểm khớp:** chính xác hơn nhưng tốn thời gian xây dựng và thao tác.
- **Người dùng nhập kích thước pixel:** không có số liệu đáng tin ở giai đoạn này.
