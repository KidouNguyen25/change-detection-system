# ADR-0012: Gỡ plugin QGIS khỏi repo

- **Trạng thái:** Đã chấp nhận, chưa thực hiện
- **Ngày:** 2026-11-09

## Bối cảnh

Repo này đang chứa plugin `ndvi_change`, bản mới nhất là `v0.1.2`. Việc phát triển chuyển sang Hệ thống biến động.

## Quyết định

Giữ tag bản plugin cuối, rồi xóa `ndvi_change/`, `installer/` và test của plugin khỏi nhánh chính.

Trước khi xóa, chép phần phương pháp Sentinel-2 cần dùng lại sang `bien_dong/tinh_toan/`.

Các tệp sau chỉ phục vụ plugin. Cần xác nhận khi thực hiện:

- `scripts/package.py`
- `docker/run_release_test.sh`
- `docs/huong-dan-dang-nhap-gee.md` và `docs/images/o-nhap-gee.jpg`

## Hệ quả

- Lấy lại plugin được từ tag trong git.
- `README.md` chuyển sang mô tả hệ thống mới.

## Phương án đã loại

- **Chuyển vào `legacy/`:** để lại code không còn phát triển trong cây chính.
- **Tách repo cho hệ thống mới:** người dùng chọn tiếp tục dùng repo này.
