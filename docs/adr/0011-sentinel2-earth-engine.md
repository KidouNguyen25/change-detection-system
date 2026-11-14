# ADR-0011: Sentinel-2 qua Earth Engine

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Bản đầu cần tra ngày có ảnh, tính biến động NDVI và hiện bản đồ. Plugin `ndvi_change` đã có phương pháp ảnh tổng hợp NDVI, mask mây và tải theo tile.

## Quyết định

- Dùng Earth Engine với Service Account, khóa đọc từ biến môi trường.
- Dùng lại phương pháp của plugin: `COPERNICUS/S2_SR_HARMONIZED`, mask Cloud Score+, median NDVI.
- Người dùng chọn 2 khoảng thời gian.
- Dùng ngưỡng 0.2, 0.4, 0.6, 0.75 để xác định có cây, hiển thị theo lớp như UAV.
- Chọn vùng bằng tệp SHP/GeoJSON, hình vẽ, hoặc tỉnh/huyện.

## Hệ quả

- Phụ thuộc hạn mức của Google Cloud project.
- Ranh giới hành chính lấy từ nguồn công khai bản cũ, có thể không khớp 34 tỉnh, nên phải hiện cảnh báo.
- Nội dung người hướng dẫn muốn "điều chỉnh" chưa rõ, nên phần này có thể phải sửa.

## Phương án đã loại

- **Tự tải và xử lý ảnh Sentinel-2:** tốn dung lượng và thời gian.
- **Tài khoản Google cá nhân:** token dễ hết hạn, không phù hợp máy chủ.
