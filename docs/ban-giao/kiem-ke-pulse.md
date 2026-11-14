# Kiểm kê: Dựng và CI — Pulse

**Phạm vi:** Thử dựng từ bản clone sạch theo README hiện tại, ghi từng chỗ vướng, và rà `Dockerfile`, `docker-compose.yml`, `docker-compose.local.yml`, `.github/workflows/ci.yml`, `scripts/`, `tools/`, `installer/`, `docker/`. Viết đè lên bản kiểm kê cũ (bản cũ ghi thiếu vì Docker chưa bật lúc đó).

**Thời gian chạy:** 2026-11-14 22:00–22:40 (Asia/Krasnoyarsk / GMT+7).

**Bản clone dùng để thử:** `E:\chloris-lab\pulse\clean` (không nằm trong repo bàn giao), HEAD `77c8293`.

---

## 1. Kết quả thực nghiệm từ bản clone sạch

| Lệnh / bước | Kết quả |
|---|---|
| `git clone https://github.com/KidouNguyen25/change-detection-system.git` | OK, 130 tệp, branch `main` |
| `uv sync --frozen` (tài khoản dev, máy có cache) | **exit 0**, ~31 giây (54 gói + `cds` build), chỉ cảnh báo hardlink cache khác filesystem |
| `uv sync --no-install-project --no-dev --extra earth-engine` | **exit 0** |
| pytest `uv run pytest tests_cds client -q` | **200 passed** trong 138.53s (exit 0) |
| `docker compose up -d db` (port mặc định 5432) | **LỖI**: `Bind for 0.0.0.0:5432 failed: port is already allocated` (port 5432 đang do container `change-detection-system-db-1` của Flowborn chiếm). Set `CDS_DB_PORT=55432` → container `clean-db-1` lên và **healthy** |
| `uv run cds init-db` với `CDS_DATABASE_URL` trỏ vào DB test 55432 | **exit 0**, chạy im lặng, không in gì ra (không biết thành công hay không ngoài mã thoát) |
| `uv run cds init-db` **không** set `CDS_DATABASE_URL` | **exit 0**, nhưng kết nối vào `postgresql://cds:cds@localhost:5432/cds` mặc định — **im lặng ghi vào DB 5432 đang có sẵn** của Flowborn mà không hỏi. `schema.sql` là `CREATE TABLE IF NOT EXISTS` nên không mất dữ liệu, nhưng đây là bẫy của người mới |
| `uv run cds create-user quantri --admin` | **Treo**, dùng `getpass.getpass()` buộc qua TTY; piped password bị bỏ qua, backgrounded process treo tới timeout |
| `docker compose up -d --build` (full stack từ clone sạch) | **Không chạy lại được** vì port 8765 đang do `change-detection-system-app-1` (Flowborn dựng) giữ. Evita đã chạy full build thành công trước đó — xem `docs/ban-giao/kiem-ke-dung-thu.md`, commit `58f9852` (build 30s, `/api/health` OK). Không lặp lại để tránh đụng preview của Boss và Flowborn |

**Kết luận thực nghiệm:** Phần platform dựng được: `uv sync` OK, test OK, DB qua Docker OK (khi đổi port), README nhanh-start dùng được cho máy dev có Docker. Không dựng được nhánh "chạy ngay trên máy sạch chưa có gì" mà không vướng port.

---

## 2. Chỗ người mới sẽ vướng (thực tế, theo thứ tự)

1. **Port 5432 và 8765 đặt cứng.** `docker-compose.yml` dùng `${CDS_DB_PORT:-5432}` cho DB nhưng **không** có biến cho app — `"8765:8765"` cố định. Trên máy dev đang chạy stack cũ (như sau deploy preview), người mới clone thêm một bản là lỗi ngay hoặc nghẽn.
2. **`uv run cds init-db` im lặng khi thành công.** Không có thông báo "Database initialized." Người mới không phân biệt được thành công hay lỗi im.
3. **`cds create-user` dùng `getpass`**, không chạy được trong tập lệnh, CI hoặc Docker entrypoint không có TTY. Không có tùy chọn `--password-stdin` hoặc tương đương.
4. **README không nói phải set `CDS_DATABASE_URL` khi DB không ở 5432.** README: `docker compose up -d db` rồi `uv run cds init-db`. Nếu người mới đổi `CDS_DB_PORT` (như lỗi port 5432 ở trên) thì `init-db` vẫn gọi mặc định 5432 → im lặng vào nhầm instance.
5. **`.env.example` có nhưng README không nhắc nó.** README chưa có bước "cp .env.example .env"; chỉ ghi "Cấu hình và vận hành: Runbook". Người mới không biết cần env nào cho Sentinel-2/EE/Flycam.
6. **`.dockerignore` loại trừ `docs`, `tests_cds`, `client`, `tools`.** Image build từ Dockerfile không mang test/docs — tốt cho sản xuất nhưng nếu người mới `docker compose build` rồi kỳ vọng chạy test trong container sẽ không thấy gì.
7. **Dockerfile `EXPOSE 8765` nhưng thiếu `ENV CDS_ROLE`/`CDS_DATA_DIR` mặc định có ý nghĩa** (phụ thuộc compose). `CMD` không set `--role` nên compose phải set hoặc default `all`.
8. **CI `api-contract` job hardcode danh sách route cần có** (`/api/health`, `/api/auth/login`...), dễ lạc hậu khi thêm route — nhưng đó là intention. `security` job có `GITLEAKS_LICENSE` env không bắt buộc — không block.
9. **Khác biệt Windows / Linux:** `Activate.ps1` trên share-mode path không nhận dạng được as cmdlet (bài học cũ); pytest trên Windows mất ~138s (lần thử này), Linux GitHub runner thường nhanh hơn. `uv` hardlink warning trên Windows do cache và venv khác filesystem — tắt bằng `UV_LINK_MODE=copy`.

---

## 3. Rà tĩnh các tệp dựng / đóng gói

| Tệp | Vai trò | Giữ/Bỏ | Ghi chú |
|---|---|---|---|
| `Dockerfile` | Image Python 3.12, uv 0.5, libgl1 cho opencv, build 2 bước | **Giữ**, sẽ cần sửa README/compose ở giai đoạn 2 | `uv sync --no-install-project --no-dev --extra earth-engine` rồi `uv sync` lại — layer cache hợp lý |
| `docker-compose.yml` | DB postgis:16-3.4 + app từ Dockerfile | **Giữ**, sửa port app thành biến | `"8765:8765"` hardcode, cần `${CDS_APP_PORT:-8765}:8765`. `CDS_CLASS3_ENABLED="1"` nên từ env hoặc `.env` |
| `docker-compose.local.yml` | Override cho local: bắt buộc `CDS_SECRETS_KEY`, bật `CDS_ALLOW_INSECURE_SECRETS=1` | **Giữ** (chỉ local) | không sửa |
| `.github/workflows/ci.yml` | Lint/unit/integration/security/api-contract/build | **Giữ** | `uvx pip-audit --strict` có thể fail bất ngờ khi có CVE mới; integration job cần `5432` trên runner (OK, GitHub cho phép) ; `gitleaks-action@v3` phụ thuộc GITLEAKS_LICENSE (optional) |
| `scripts/deploy-vps.ps1` | Deploy VPS Windows: backup, swap, uv sync, init-db, rollback | **Giữ** | Chỉ dùng nội bộ VPS, không phải build system |
| `scripts/package.py` | Đóng gói plugin QGIS `ndvi_change` thành zip | **Bỏ / gỡ** | Plugin QGIS đã EOL theo ADR-0012, repo đang gỡ; công cụ này không còn mục tiêu |
| `installer/install.ps1` | Cài plugin QGIS vào machine | **Bỏ / gỡ** tương tự | install.bat gọi install.ps1 |
| `tools/danh_gia_uav.py` | Đo thuật toán UAV, dựng cảnh, chấm điểm | **Giữ** (dev tool), ghi rõ "không phải sản phẩm chạy" | Không trong image Docker |
| `tools/gan_nhan/index.html` | Trang gán nhãn tán cây (web tĩnh) | **Giữ** (dev tool) | — |
| `tools/kaggle/huan_luyen.py` | Huấn luyện YOLOv11 trên Kaggle, xuất ONNX | **Giữ** (dev tool) | — |
| `docker/run_release_test.sh` | Cài release zip vào QGIS sạch và chạy test | **Bỏ / gỡ** | Linux bash, dành cho plugin QGIS đã EOL |

**Tóm tắt giữ/bỏ:** Giữ Dockerfile, docker-compose.yml, docker-compose.local.yml, CI, `scripts/deploy-vps.ps1`, `tools/`, bỏ `scripts/package.py`, `installer/`, `docker/run_release_test.sh` (gắn với plugin QGIS đã đóng băng).

---

## 4. CI đang chạy những gì (từ `.github/workflows/ci.yml`)

- **lint**: `uv sync --frozen` → `uvx ruff check cds client tests_cds` + `ruff format --check` (Ubuntu).
- **unit**: matrix `ubuntu-latest`, `windows-latest`, Python 3.12 → `uv pytest tests_cds client -q`.
- **integration**: PostGIS service `postgis/postgis:16-3.4` trên port 5432 → `uv run cds init-db` → `pytest` với `CDS_DATABASE_URL=postgresql://cds:cds@localhost:5432/cds`.
- **security**: block `.env` / `.claude` / `.codex` / `.gemini` trong `git ls-files`; gitleaks; `uvx pip-audit --strict`.
- **api-contract**: sinh OpenAPI từ `create_app()`, kiểm tra có đủ route tối thiểu (`/api/health`, `/api/auth/*`, `/api/keys*`, `/api/jobs*`), fail nếu thiếu.
- **build**: cần lint+unit+integration+security+api-contract đạt → `uv build` (sdist/wheel, không publish).

**Thiếu so với "clone về chỉ có Git + Docker là dựng được":**
- Không có sample data / fixture để chạy job thử.
- `cds create-user` không non-interactive → không thể script Docker entrypoint.
- Không có `healthcheck` cho app service trong compose (chỉ db có).
- `docker-compose.yml` app không set `CDS_SECRETS_KEY` → EE features không hoạt động trong Docker thuần (đúng cho security, nhưng README chưa nói rõ).
- Không có `make setup` / `make dev` / script một dòng dựng môi trường dev.

---

## 5. Thời gian dựng lần đầu (đo trên máy này)

- `uv sync --frozen` lần đầu (cache máy này đã có sẵn matplotlib/scipy/rasterio wheel): ~31 giây.
- `pytest tests_cds client -q`: 138.53s.
- `docker compose build` (từ clean clone, không có cache): **không đo lại** (xem mục 2.8); Evita đo 30s (từ cache layer gần nhất).
- `docker compose up -d db`: 3–5 giây (image postgis đã có local).

---

## 6. Đề xuất cho giai đoạn 2 (chưa sửa, chỉ ghi nhận)

1. Biến `${CDS_APP_PORT:-8765}` cho compose app service.
2. `cds init-db` in một dòng xác nhận (`Database initialized` / `Tables already exist.`).
3. `create-user` nhận `--password-stdin` (hoặc đọc từ env `CDS_ADMIN_PASSWORD`) để script được.
4. README: thêm bước `cp .env.example .env`, ghi rõ biến cần thiết (`CDS_DATABASE_URL`, `CDS_DATA_DIR`, tuỳ chọn `CDS_SECRETS_KEY`, `GOOGLE_APPLICATION_CREDENTIALS`), và một lệnh dựng Docker trọn: `docker compose up -d --build` kèm test một job mẫu.
5. Gỡ `scripts/package.py`, `installer/`, `docker/` (plugin QGIS đã EOL).
6. Thêm `.env.example` mục `CDS_DB_PORT` hoặc ghi rõ port mặc định ở README.
