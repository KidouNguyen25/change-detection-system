# Hướng dẫn phát triển - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 1.0.0 |
| Ngày | 2026-11-15 |
| Yêu cầu môi trường | Python >= 3.12, PostgreSQL 16 + PostGIS, uv >= 0.5 |
| Khung ứng dụng | FastAPI, Uvicorn, psycopg 3, argon2-cffi, cryptography |

Tài liệu này hướng dẫn các nhà phát triển thiết lập môi trường, cấu trúc mã nguồn, quy trình kiểm thử, quy ước commit và cách thêm tính năng mới vào hệ thống.

---

## 1. Cấu trúc mã nguồn

Mã nguồn được tổ chức theo mô hình Modular Monolith, đóng gói thành package chuẩn `cds`:

```text
change-detection-system/
├── cds/                           # Gói mã nguồn chính của ứng dụng
│   ├── algorithm/                 # Thuật toán phát hiện biến động tán cây UAV RGB
│   │   ├── thuat_toan.py          # Lõi tính toán phân lớp biến động 4 lớp
│   │   └── xuat_ket_qua.py        # Xuất GeoTIFF, Shapefile, CSV, JSON, PNG, PDF
│   ├── flycam/                    # Phân tích cặp ảnh flycam không tọa độ
│   │   └── phan_tich.py           # So sánh pixel, đếm cây, tăng/mất tán
│   ├── sentinel2/                 # Tích hợp vệ tinh Sentinel-2 và Google Earth Engine
│   │   ├── chon_canh.py           # Thuật toán tìm cặp cảnh tối ưu (mây, triều thấp)
│   │   ├── pipeline.py            # Quy trình tải, phân loại Random Forest, xuất kết quả
│   │   ├── vector.py              # Xuất dữ liệu vector: GeoJSON, GPKG, SHP, KML/KMZ, CSV
│   │   ├── trieu.py               # Tích hợp dữ liệu thủy triều trạm Hải Phòng / Open-Meteo
│   │   └── data/                  # Mẫu huấn luyện chuẩn (mau_huanluyen_nguong70_v2.geojson)
│   ├── data/                      # Dữ liệu tra cứu tĩnh (provinces.json - 63 tỉnh/thành)
│   ├── app.py                     # API FastAPI, định tuyến, xác thực, OpenAPI
│   ├── cli.py                     # Giao diện dòng lệnh `cds` (serve, create-user, key, init-db)
│   ├── db.py                      # Kết nối PostgreSQL, schema, dọn dẹp theo chính sách lưu trữ
│   ├── schema.sql                 # Định nghĩa bảng CSDL (PostGIS)
│   ├── secrets.py                 # Mã hóa khóa Earth Engine (Fernet + HKDF)
│   └── worker.py                  # Vòng lặp hàng đợi xử lý việc nền (background worker)
├── client/                        # Thư viện client Python độc lập (`cds_client.py`)
├── du-lieu-mau/                   # Dữ liệu thử nghiệm mẫu (UAV, Flycam, Sentinel-2)
│   ├── uav/                       # Cặp ảnh GeoTIFF trước/sau mẫu
│   ├── flycam/                    # 3 ảnh JPEG flycam mẫu
│   ├── sentinel2/                 # Tham số mẫu ngày mục tiêu, cặp chỉ định, AOI GeoJSON
│   └── run_sample_jobs.py         # Kịch bản chạy việc thử tự động bằng thư viện chuẩn
├── tests_cds/                     # Bộ kiểm thử tự động toàn diện (216 bài test)
├── docker/                        # Cấu hình container Docker
├── docs/                          # Toàn bộ tài liệu kỹ thuật, kiến trúc và vận hành
├── pyproject.toml                 # Cấu hình gói dự án, phụ thuộc, pytest và ruff
└── docker-compose.yml             # Cấu hình khởi chạy dịch vụ Docker
```

---

## 2. Thiết lập môi trường phát triển cục bộ

### 2.1 Yêu cầu tiên quyết
- **Hệ điều hành**: Windows 10/11, macOS hoặc Linux (Ubuntu 22.04+ khuyến nghị).
- **Python**: Phiên bản `>= 3.12`.
- **Trình quản lý gói**: `uv` (cài đặt qua `curl -LsSf https://astral.sh/uv/install.sh` hoặc `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`).
- **Cơ sở dữ liệu**: PostgreSQL 16 đã cài đặt tiện ích mở rộng PostGIS.

### 2.2 Cài đặt phụ thuộc
Tại thư mục gốc của dự án, chạy lệnh đồng bộ môi trường:

```bash
uv sync --frozen
```

Lệnh trên sẽ tự động tạo môi trường ảo `.venv` và cài đặt chính xác các phiên bản phụ thuộc đã khóa trong `uv.lock`.

### 2.3 Cấu hình biến môi trường
Sao chép tệp mẫu `.env.example` thành `.env`:

```bash
cp .env.example .env
```

Các biến môi trường cơ bản cần cấu hình khi phát triển:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `CDS_DATABASE_URL` | `postgresql://cds:cds@localhost:5432/cds` | Chuỗi kết nối PostgreSQL |
| `CDS_SECRETS_KEY` | *(32 bytes base64url)* | Khóa gốc mã hóa khóa Earth Engine |
| `CDS_DATA_DIR` | `data` | Thư mục lưu trữ tệp việc và kết quả |
| `CDS_SO_O_TOI_DA` | `16000000` | Giới hạn số ô lưới xử lý UAV |
| `CDS_ALLOW_INSECURE_SECRETS` | `0` | Đặt `1` chỉ khi cần nạp khóa qua HTTP cục bộ |

---

## 3. Khởi tạo và chạy dịch vụ

### 3.1 Khởi tạo cấu trúc cơ sở dữ liệu
Chạy lệnh khởi tạo schema CSDL từ `cds/schema.sql`:

```bash
uv run cds init-db
```

Kết quả in ra thông tin đích kết nối đang dùng, ví dụ:
```text
Đã khởi tạo CSDL: localhost:5432/cds
```

### 3.2 Tạo tài khoản quản trị ban đầu
Tạo tài khoản quản trị (`admin`) bằng chế độ tương tác:

```bash
uv run cds create-user admin --admin
```

Hoặc tạo không tương tác qua biến môi trường (phù hợp cho script tự động hóa):

```bash
# Linux / macOS
export ADMIN_PASS="MatKhauBaoMat123!"
uv run cds create-user admin --admin --password-env ADMIN_PASS

# Windows PowerShell
$env:ADMIN_PASS="MatKhauBaoMat123!"
uv run cds create-user admin --admin --password-env ADMIN_PASS
```

### 3.3 Khởi chạy máy chủ phát triển
Khởi chạy dịch vụ ở chế độ kết hợp cả API và Worker (`--role all`):

```bash
uv run cds serve --host 127.0.0.1 --port 8765 --role all
```

Truy cập giao diện web tại `http://127.0.0.1:8765`, hoặc tài liệu OpenAPI tại `http://127.0.0.1:8765/docs` và `http://127.0.0.1:8765/openapi.json`.

---

## 4. Kiểm thử và đảm bảo chất lượng

Dự án áp dụng quy chuẩn kiểm thử nghiêm ngặt. Mọi thay đổi trước khi commit đều phải vượt qua bộ kiểm tra tự động.

### 4.1 Chạy toàn bộ bài kiểm thử tự động
Toàn bộ kiểm thử nằm trong thư mục `tests_cds/` (216 bài kiểm thử):

```bash
uv run pytest tests_cds -q
```

Yêu cầu PostgreSQL đang chạy và `CDS_DATABASE_URL` hợp lệ để các bài kiểm tra tích hợp CSDL, khóa bảo mật, API và worker thực hiện thành công.

Chạy riêng từng nhóm bài kiểm thử cụ thể:
```bash
# Kiểm thử thuật toán UAV
uv run pytest tests_cds/test_algorithm.py -v

# Kiểm thử API HTTP
uv run pytest tests_cds/test_api.py -v

# Kiểm thử client độc lập
uv run pytest tests_cds/test_cds_client.py -v

# Kiểm thử CLI
uv run pytest tests_cds/test_cli.py -v

# Kiểm thử dữ liệu mẫu
uv run pytest tests_cds/test_du_lieu_mau.py -v
```

### 4.2 Kiểm tra chuẩn mã nguồn (Linting)
Kiểm tra cú pháp và các lỗi tiềm ẩn bằng Ruff:

```bash
uvx ruff check cds client tests_cds
```

### 4.3 Kiểm tra định dạng mã nguồn (Formatting)
Kiểm tra định dạng (độ dài dòng tối đa 120 ký tự, dấu ngoặc kép chuẩn):

```bash
uvx ruff format --check cds client tests_cds
```

Để tự động định dạng lại mã nguồn:

```bash
uvx ruff format cds client tests_cds
```

---

## 5. Quy ước Git và Commit

Dự án tuân thủ nghiêm ngặt chuẩn Conventional Commits một dòng bằng tiếng Anh:

### 5.1 Cú pháp Commit Message
```text
type(scope): description
```

- **type**: 
  - `feat`: Tính năng mới cho người dùng.
  - `fix`: Sửa lỗi.
  - `refactor`: Tái cấu trúc mã nguồn không làm thay đổi hành vi bên ngoài.
  - `test`: Thêm hoặc cập nhật bài kiểm thử.
  - `docs`: Thêm hoặc chỉnh sửa tài liệu.
  - `chore`: Thay đổi cấu hình, gói phụ thuộc, công cụ dựng.
  - `ci`: Thay đổi cấu hình CI/CD (`.github/workflows/`).
- **scope**: Tên mô-đun hoặc khu vực thay đổi (ví dụ: `api`, `cli`, `db`, `sentinel2`, `uav`, `flycam`, `docker`).
- **description**: Mô tả ngắn gọn, súc tích, viết thường, không dấu chấm cuối câu, hoàn toàn bằng tiếng Anh.
- **Quy tắc bắt buộc**: Không viết phần body, không viết trailer, tuyệt đối không nhắc đến bất kỳ công cụ trợ lý AI nào.

### 5.2 Quy tắc Stage và Commit
- Chỉ thêm từng tệp cụ thể bằng `git add <file>`, **tuyệt đối không dùng** `git add .` hoặc `git add -A`.
- Luôn chạy `git status` trước khi commit để kiểm tra danh sách tệp được staged.
- **Tuyệt đối không commit**:
  - Tệp cấu hình hoặc bí mật: `.env`, tệp chứa mật khẩu, khóa bí mật, tệp JSON Earth Engine Service Account.
  - Tệp của các công cụ IDE/AI: `.vscode/`, `.claude/`, `.codex/`, `.gemini/`.
  - Tệp tạm, cache: `__pycache__/`, `.pytest_cache/`, `data/`, `dist/`.

---

## 6. Hướng dẫn thêm tính năng mới

Khi phát triển tính năng mới, hãy tuân theo các bước chuẩn dưới đây:

### 6.1 Bổ sung Endpoint API mới
1. Mở `cds/app.py`.
2. Định nghĩa Pydantic model cho yêu cầu (Request body) và phản hồi (Response schema).
3. Đăng ký route vào `api = APIRouter(prefix="/api")`.
4. Áp dụng xác thực quyền phù hợp:
   - Dùng `user: dict = Depends(current_user)` cho route cần đăng nhập.
   - Kiểm tra `user["role"] == "admin"` nếu route yêu cầu quyền quản trị viên.
5. Xử lý lỗi trả về định dạng chuẩn: `raise HTTPException(status_code=..., detail="Thông báo lỗi tiếng Việt")`.

### 6.2 Thay đổi cấu trúc Cơ sở dữ liệu
1. Cập nhật câu lệnh DDL trong `cds/schema.sql` (sử dụng cú pháp an toàn: `CREATE TABLE IF NOT EXISTS`, `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`).
2. Cập nhật hàm truy vấn hoặc cập nhật tương ứng trong `cds/db.py`.
3. Đảm bảo logic dọn dẹp dữ liệu `purge()` trong `cds/db.py` tuân thủ chính sách lưu trữ:
   - Việc chưa lưu: tự động xóa sau 7 ngày kể từ khi kết thúc (`finished_at`).
   - Việc đã lưu (`saved_at`): giữ lại 30 ngày.
   - Việc xóa mềm (`archived_at`): ẩn ngay trên giao diện và xóa vĩnh viễn sau 7 ngày.
4. Cập nhật sơ đồ CSDL trong tài liệu `docs/erd.md`.

### 6.3 Viết bài kiểm thử tương ứng
1. Tạo bài test mới trong thư mục `tests_cds/` (hoặc mở rộng bài test hiện có).
2. Kiểm tra cả hai kịch bản: thành công (Happy path) và thất bại (Validation error, Unauthorized, Not found).
3. Chạy `uv run pytest tests_cds/<test_file>.py` để xác nhận bài test vượt qua.

### 6.4 Đồng bộ tài liệu kỹ thuật
Sau khi hoàn thiện mã nguồn và kiểm thử, cập nhật các tài liệu liên quan trong thư mục `docs/`:
- `docs/api-specification.md`: nếu có thêm hoặc đổi tham số API.
- `docs/erd.md`: nếu có thay đổi bảng, cột CSDL.
- `docs/sad.md`: nếu có thay đổi về kiến trúc hệ thống.
