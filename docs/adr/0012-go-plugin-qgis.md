# ADR-0012: Gỡ plugin QGIS khỏi repo

- **Trạng thái:** Đã thực hiện
- **Ngày:** 2026-11-09 (Cập nhật hoàn tất: 2026-11-15)

## Bối cảnh

Repo trước đây chứa plugin `ndvi_change` (bản cuối `v0.1.2`). Toàn bộ việc phát triển và bàn giao đã chuyển hoàn toàn sang Hệ thống biến động độc lập.

## Quyết định

Đã xóa bỏ hoàn toàn mã nguồn plugin `ndvi_change/`, bộ cài `installer/`, kịch bản đóng gói `scripts/package.py`, `docker/run_release_test.sh` và các bài kiểm thử cũ `tests/` khỏi nhánh chính.

Các thuật toán viễn thám và xử lý ảnh đã được chuyển hóa trọn vẹn vào các mô-đun Python hiện đại trong gói `cds` (`cds/algorithm/`, `cds/flycam/`, `cds/sentinel2/`).

## Hệ quả

- Repo gọn gàng, sạch sẽ, không còn mã nguồn thừa không sử dụng.
- Toàn bộ bài kiểm thử tự động (216 bài test) tập trung tại `tests_cds/`.
- Người dùng khi cần mã plugin cũ có thể tra cứu lại qua các thẻ tag lịch sử Git.

## Phương án đã loại

- **Chuyển vào `legacy/`:** để lại code không còn phát triển trong cây chính.
- **Tách repo cho hệ thống mới:** người dùng chọn tiếp tục dùng repo này.
