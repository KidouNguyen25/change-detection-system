# CI Specification - Hệ thống biến động

Phiên bản 0.1, bản nháp, ngày 2026-11-09.

> Đây là đặc tả. Tệp workflow chưa được tạo.

## 1. Nền tảng

GitHub Actions, trên repo `KidouNguyen25/change-detection-system`. Workflow đặt trong `.github/workflows/`.

| Workflow | Kích hoạt |
|---|---|
| `ci.yml` | Pull request vào `main`, push lên `main` |
| `accuracy.yml` | Chạy tay, và khi thay đổi `bien_dong/tinh_toan/` |
| `release.yml` | Push tag `v*.*.*` |

## 2. Pipeline `ci.yml`

```mermaid
flowchart LR
    lint["lint"]
    security["security"]
    unit["unit<br/>Ubuntu, Windows"]
    integration["integration<br/>PostGIS"]
    contract["api-contract"]
    build["build"]

    lint --> unit
    security --> unit
    unit --> integration
    integration --> contract
    contract --> build
```

| Job | Môi trường | Nội dung | Đạt khi |
|---|---|---|---|
| `lint` | Ubuntu | `ruff check`, `ruff format --check`, kiểm tra liên kết trong `docs/` | Không có lỗi |
| `security` | Ubuntu | Quét bí mật bằng `gitleaks`, quét phụ thuộc bằng `pip-audit`, chặn tệp cấu hình cá nhân và `.env` | Không có phát hiện mức cao |
| `unit` | Ubuntu, Windows; Python 3.12 | `pytest -m "not integration"` | Mọi test đạt |
| `integration` | Ubuntu, service `postgis/postgis:16-3.4` | `cds db upgrade`, rồi `pytest -m integration` | Mọi test đạt |
| `api-contract` | Ubuntu | Sinh OpenAPI, so đường dẫn và tên trường với [API Specification](api-specification.md) | Không lệch |
| `build` | Ubuntu | `uv build` | Tạo được gói |

Cài đặt phụ thuộc bằng `uv sync --frozen`, dùng cache của `uv`. Lần chạy mới trên cùng nhánh hủy lần chạy cũ.

## 3. Bí mật

| Bí mật | Dùng ở | Ghi chú |
|---|---|---|
| `GITHUB_TOKEN` | `release.yml` | Có sẵn |
| Khóa Earth Engine | Không dùng trong CI | Earth Engine được giả lập |
| Tài khoản TBU | Không dùng trong CI | TBU được giả lập |

Không có bí mật nào được truyền vào workflow chạy từ pull request.

Mật khẩu PostgreSQL trong CI là giá trị tạm, chỉ tồn tại trong service container.

## 4. Pipeline `accuracy.yml`

Chạy đo sai số hồi quy trên dữ liệu giả lập. Kết quả đăng thành artifact, gồm bảng tỉ lệ nhầm, bỏ sót và sai số diện tích theo lớp.

Dữ liệu lớn không đặt trong repo. Cách cung cấp dữ liệu mẫu cho CI còn phải chốt khi code.

## 5. Pipeline `release.yml`

1. Chạy lại toàn bộ `ci.yml` trên tag.
2. Kiểm tra phiên bản trong `pyproject.toml` khớp tag.
3. Kiểm tra có tệp `docs/release-notes/<version>.md`.
4. Tạo GitHub Release, nội dung lấy từ release note, đính kèm gói từ `uv build`.

## 6. Quy tắc nhánh

- `main` được bảo vệ, cần `ci.yml` đạt trước khi merge.
- Commit theo Conventional Commits, như lịch sử hiện có.
- Tag dạng `vMAJOR.MINOR.PATCH`. Hệ thống bắt đầu từ `v1.0.0`; các tag `v0.1.x` thuộc plugin QGIS.

## 7. Thời gian mục tiêu

| Pipeline | Mục tiêu |
|---|---|
| `ci.yml` | Dưới 15 phút |
| `accuracy.yml` | Chưa xác định, phụ thuộc kích thước dữ liệu |
