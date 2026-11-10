# CI Specification - Hệ thống biến động

Phiên bản 0.2, ngày 2026-11-11. Đặc tả khớp tệp `.github/workflows/ci.yml` hiện có. Workflow chưa chạy trên GitHub vì mã chưa được đẩy lên `main`; đã kiểm tra cú pháp YAML và các lệnh chính ở máy cục bộ.

## 1. Nền tảng

GitHub Actions, trên repo `KidouNguyen25/change-detection-system`. Workflow đặt trong `.github/workflows/`.

| Workflow | Kích hoạt |
|---|---|
| `ci.yml` | Pull request vào `main`, push lên `main` |

Chưa có `accuracy.yml` (đo sai số hồi quy tự động) và `release.yml` (phát hành khi push tag). Cả hai ngoài phạm vi bản này; xem mục 4 và 5.

## 2. Pipeline `ci.yml`

```mermaid
flowchart LR
    lint["lint"]
    security["security"]
    unit["unit<br/>Ubuntu, Windows"]
    integration["integration<br/>PostGIS"]
    contract["api-contract"]
    build["build"]

    lint --> build
    unit --> build
    integration --> build
    security --> build
    contract --> build
```

| Job | Môi trường | Nội dung | Đạt khi |
|---|---|---|---|
| `lint` | Ubuntu | `ruff check`, `ruff format --check` trên `cds client tests_cds` (cấu hình trong `pyproject.toml`). Chưa kiểm tra liên kết trong `docs/` | Không có lỗi |
| `security` | Ubuntu | Quét bí mật bằng `gitleaks`, quét phụ thuộc bằng `pip-audit`, chặn tệp cấu hình cá nhân và `.env` | Không có phát hiện mức cao |
| `unit` | Ubuntu, Windows; Python 3.12 | `pytest tests_cds client -q` (không có test đánh dấu `integration`; test cần cơ sở dữ liệu tự bỏ qua khi không có `CDS_DATABASE_URL`) | Mọi test đạt |
| `integration` | Ubuntu, service `postgis/postgis:16-3.4` | `cds init-db`, rồi `pytest tests_cds client -q` với `CDS_DATABASE_URL` | Mọi test đạt, không bị bỏ qua |
| `api-contract` | Ubuntu | Sinh OpenAPI từ `create_app()`, kiểm đủ 12 đường dẫn có trong [API Specification](api-specification.md). Chưa so tên trường | Không thiếu đường dẫn |
| `build` | Ubuntu, chạy sau `lint`, `unit`, `integration`, `security`, `api-contract` | `uv build` | Tạo được gói |

Cài đặt phụ thuộc bằng `uv sync --frozen`, dùng cache của `uv`. Lần chạy mới trên cùng nhánh hủy lần chạy cũ.

## 3. Bí mật

| Bí mật | Dùng ở | Ghi chú |
|---|---|---|
| `GITLEAKS_LICENSE` | Job `security` | Tùy chọn, chỉ cần với kho thuộc tổ chức |

Không có bí mật nào được truyền vào workflow chạy từ pull request.

Mật khẩu PostgreSQL trong CI là giá trị tạm, chỉ tồn tại trong service container.

## 4. Pipeline `accuracy.yml` (chưa có, ngoài phạm vi bản này)

Dự kiến chạy đo sai số hồi quy trên dữ liệu giả lập. Kết quả đăng thành artifact, gồm bảng tỉ lệ nhầm, bỏ sót và sai số diện tích theo lớp.

Dữ liệu lớn không đặt trong repo. Cách cung cấp dữ liệu mẫu cho CI còn phải chốt khi code.

## 5. Pipeline `release.yml` (chưa có, ngoài phạm vi bản này)

Dự kiến:

1. Chạy lại toàn bộ `ci.yml` trên tag.
2. Kiểm tra phiên bản trong `pyproject.toml` khớp tag.
3. Kiểm tra có tệp `docs/release-notes/<version>.md`.
4. Tạo GitHub Release, nội dung lấy từ release note, đính kèm gói từ `uv build`.

## 6. Quy tắc nhánh

- `main` được bảo vệ, cần `ci.yml` đạt trước khi merge.
- Commit theo Conventional Commits: một dòng, tiếng Anh, dạng `type(scope): description`.
- Tag dạng `vMAJOR.MINOR.PATCH`. Hệ thống bắt đầu từ `v1.0.0`; các tag `v0.1.x` thuộc plugin QGIS.

## 7. Thời gian mục tiêu

| Pipeline | Mục tiêu |
|---|---|
| `ci.yml` | Dưới 15 phút |
| `accuracy.yml` | Chưa có |
