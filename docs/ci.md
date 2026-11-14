# Đặc tả CI/CD (Continuous Integration Specification) - CDS

Phiên bản **1.0.0**, cập nhật ngày 2026-11-14. Đặc tả mô tả chi tiết quy trình kiểm thử tự động, kiểm tra chất lượng mã nguồn và bảo mật theo tệp cấu hình `.github/workflows/ci.yml`.

---

## 1. Nền tảng và kích hoạt

- **Nền tảng:** GitHub Actions.
- **Sự kiện kích hoạt:**
  - Pull request vào nhánh `main`.
  - Push trực tiếp lên nhánh `main`.
- **Cơ chế kiểm soát:** Tự động hủy lần chạy cũ khi có commit mới trên cùng nhánh (`cancel-in-progress: true`).

---

## 2. Pipeline `ci.yml` (6 Jobs)

Pipeline gồm 6 công việc (jobs) độc lập và tuần tự, đảm bảo mã nguồn vượt qua toàn bộ các tiêu chuẩn kiểm thử, chất lượng, bảo mật và khả năng đóng gói.

```mermaid
flowchart TD
    lint["1. lint<br/>Ruff check & format"]
    test["2. test<br/>PostGIS Container & Pytest 216 tests"]
    security["3. security<br/>Gitleaks, pip-audit, Block config"]
    contract["4. api-contract<br/>OpenAPI 20 routes validation"]
    docker["5. docker<br/>Compose config & Docker build"]
    build["6. build<br/>uv build (Wheel & sdist)"]

    lint --> build
    test --> build
    security --> build
    contract --> build
    docker --> build
```

### Bảng chi tiết các công việc trong CI

| Thứ tự | Job | Môi trường | Nội dung thực thi | Tiêu chí đạt |
|---|---|---|---|---|
| 1 | **`lint`** | Ubuntu Latest | - `uv sync --frozen`<br/>- `uvx ruff check cds client tests_cds`<br/>- `uvx ruff format --check cds client tests_cds` | Không có lỗi cú pháp, style hoặc import thừa. |
| 2 | **`test`** | Ubuntu Latest<br/>*(Service: `postgis/postgis:16-3.4`)* | - Khởi tạo CSDL: `uv run cds init-db`<br/>- Chạy trọn vẹn bộ kiểm thử tự động: `uv run pytest tests_cds -q` | Toàn bộ 216 bài kiểm thử đơn vị, tích hợp và thuật toán đạt 100%. |
| 3 | **`security`** | Ubuntu Latest | - Chặn tệp cấu hình cá nhân hoặc nhạy cảm: không cho phép `.env`, `.claude/`, `.codex/`, `.gemini/`<br/>- Quét rò rỉ bí mật qua `gitleaks-action`<br/>- Quét lỗ hổng phụ thuộc qua `uvx pip-audit --strict` | Không có lỗ hổng phụ thuộc đã biết và không phát hiện bí mật. |
| 4 | **`api-contract`** | Ubuntu Latest | - Sinh schema OpenAPI từ `create_app().openapi()`<br/>- Đối chiếu và xác thực sự hiện diện của **20 endpoint chuẩn** của hệ thống | Đủ 20 routes, không thiếu bất kỳ endpoint nào so với hợp đồng. |
| 5 | **`docker`** | Ubuntu Latest | - Xác thực tính toàn vẹn của tệp cấu hình: `docker compose config --quiet`<br/>- Thử nghiệm build Docker image: `docker build -t cds:ci .` | Build Docker image thành công không lỗi. |
| 6 | **`build`** | Ubuntu Latest<br/>*(Chạy sau 5 jobs trên)* | - Đóng gói thư viện mã nguồn và wheel: `uv build` | Tạo thành công gói phân phối `.whl` và `.tar.gz` trong thư mục `dist/`. |

---

## 3. Quản lý bí mật và biến môi trường trong CI

| Tên biến / Bí mật | Phạm vi sử dụng | Ghi chú |
|---|---|---|
| `GITLEAKS_LICENSE` | Job `security` | Tùy chọn, sử dụng khi chạy trong tổ chức có bản quyền doanh nghiệp. |
| `POSTGRES_*` | Job `test` | Cấu hình dịch vụ tạm thời nội bộ container (`cds:cds`), chỉ tồn tại trong phiên CI và bị hủy ngay sau khi kết thúc. |

---

## 4. Danh sách các endpoint được kiểm tra trong Job `api-contract`

Job `api-contract` tự động đối chiếu schema sinh từ mã nguồn với danh mục 20 route cốt lõi:
1. `/api/health`
2. `/api/auth/login`
3. `/api/auth/logout`
4. `/api/auth/me`
5. `/api/auth/password/change`
6. `/api/keys`
7. `/api/keys/{key_id}`
8. `/api/jobs`
9. `/api/jobs/{job_id}`
10. `/api/jobs/{job_id}/images/{role}`
11. `/api/jobs/{job_id}/save`
12. `/api/jobs/{job_id}/submit`
13. `/api/jobs/{job_id}/files/{name}`
14. `/api/sentinel2/aoi`
15. `/api/sentinel2/pair`
16. `/api/sentinel2/scene-image`
17. `/api/sentinel2/scenes`
18. `/api/profile/earth-engine`
19. `/api/regions/provinces`
20. `/api/regions/districts`

---

## 5. Quy tắc phát triển và nhánh (Branching Policy)

- Nhánh `main` được bảo vệ: mọi thay đổi phải đi qua Pull Request và vượt qua 6/6 jobs của pipeline CI.
- Định dạng commit tuân thủ chuẩn **Conventional Commits**: một dòng tiếng Anh, dạng `type(scope): description`.
- Quản lý phiên bản bằng thẻ Git (Git tags) dạng `vMAJOR.MINOR.PATCH`, bắt đầu từ bản bàn giao `v1.0.0`.
