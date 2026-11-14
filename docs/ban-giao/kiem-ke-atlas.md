# Báo cáo Kiểm kê Hiện trạng Mã nguồn & Đề xuất Cấu trúc Repo Bàn giao

**Người thực hiện:** Atlas (Backend & DB Lead)  
**Thời gian:** 2026-11-14  
**Phạm vi:** Mã nguồn, tệp thừa/cũ, cấu trúc kiểm thử, phụ thuộc và cấu trúc đích của repository `D:\01-projects\change-detection-system`.  
**Mục tiêu:** Chuẩn bị bàn giao sản phẩm Hệ thống phát hiện biến động rừng ngập mặn và tán cây (phiên bản `v1.0.0`).  

---

## 1. Tổng quan Hiện trạng Cây Thư mục Mã nguồn

Tại thời điểm kiểm kê (sau khi hoàn tất tính năng Sentinel-2 và nghiệm thu VPS), repository có dung lượng đĩa và tệp phân bổ như sau:

| Thư mục / Thành phần | Số tệp | Dung lượng | Tình trạng | Đánh giá & Hướng xử lý |
|---|---|---|---|---|
| **`cds/`** | 18 tệp | ~223 KB | **Đang hoạt động (Core)** | Lõi backend Python của sản phẩm 1.0 (API, Worker, DB, Thuật toán UAV, Flycam, Sentinel-2). Giữ nguyên, rất sạch. |
| **`web/`** | 14 tệp | ~1.8 MB | **Đang hoạt động (Core)** | Toàn bộ giao diện Web SPA phục vụ người dùng. Giữ nguyên. |
| **`tests_cds/`** | 21 tệp | ~148 KB | **Đang hoạt động (Core)** | Bộ kiểm thử tự động toàn diện cho gói `cds` (160 tests). Giữ nguyên và mở rộng. |
| **`client/`** | 2 tệp code | ~32 KB | **Đang hoạt động (Core)** | Máy khách CLI độc lập (`cds_client.py` và test `test_cds_client.py`, 40 tests). Giữ lại, chuyển test vào bộ test chung. |
| **`ndvi_change/`** | 13 tệp | ~40.1 KB | **Thừa / Cũ** | Plugin QGIS cũ (đã ngừng phát triển từ tag `v0.1.2` theo ADR-0012). **Xóa bỏ hoàn toàn**. |
| **`tests/`** | 7 tệp | ~19.2 KB | **Thừa / Cũ** | Toàn bộ 7 tệp đều là test cho plugin QGIS `ndvi_change`. **Xóa bỏ hoàn toàn**. |
| **`installer/`** | 2 tệp | ~8.9 KB | **Thừa / Cũ** | Script `install.bat`, `install.ps1` cài plugin QGIS vào OSGeo4W. **Xóa bỏ hoàn toàn**. |
| **`docker/`** | 1 tệp | ~1.2 KB | **Thừa / Cũ** | Script `run_release_test.sh` kiểm thử plugin QGIS trong container QGIS. **Xóa bỏ hoàn toàn**. |
| **`scripts/package.py`** | 1 tệp | ~2.1 KB | **Thừa / Cũ** | Script đóng gói zip cho plugin QGIS. **Xóa bỏ**. (Giữ lại `scripts/deploy-vps.ps1`). |
| **`sentinel2/` (ở root)** | 163 tệp | ~103.4 MB | **Thừa / Cũ** | Chứa `mau_S2/` (dữ liệu thô trung gian, mẫu kiểm tra 50MB, nhãn 42MB, QGIS project) và `sentinel2_dates.js`. **Xóa bỏ khỏi repo bàn giao**. |
| **`tmp/`** | 603 tệp | ~2.5 GB | **Tệp tạm / Rác** | Rác thử nghiệm, tệp GeoTIFF 89MB, ảnh chụp màn hình e2e, zip xuất chat, backup cũ. (Nằm trong `.gitignore`). **Dọn dẹp sạch**. |
| **`PLAN.md`** | 1 tệp | ~8.5 KB | **Cũ** | Kế hoạch R&D sơ khai ban đầu của nhóm tác giả. **Xóa bỏ**. |
| **`data/`** | 174 tệp | ~0.1 MB | Phụ trợ | Chứa các mẫu kiểm thử nhỏ của module flycam/uav. Rà soát chuẩn hóa. |

---

## 2. Chi tiết Các Thư mục & Tệp Thừa Cần Gỡ Bỏ (Kèm Bằng chứng)

### 2.1 Plugin QGIS cũ: `ndvi_change/` (13 tệp — 40,1 KB)
- **Danh mục tệp:** `alg_ndvi_change.py`, `classes.py`, `errors.py`, `gee_core.py`, `grid.py`, `metadata.txt`, `ndvi_change.py`, `periods.py`, `postprocess.py`, `provider.py`, `raster_io.py`, `stats.py`, `__init__.py`.
- **Bằng chứng:** Đây là toàn bộ cấu trúc plugin cho phần mềm QGIS Desktop. Kể từ quyết định kiến trúc [ADR-0012](file:///D:/01-projects/change-detection-system/docs/adr/0012-go-plugin-qgis.md), sản phẩm đã chuyển đổi 100% sang kiến trúc Web / REST API độc lập (`cds`). Boss đã phê duyệt dọn dẹp tại bước trao đổi mục tiêu. Bản phát hành cũ của plugin đã được đóng băng an toàn tại Git tag `v0.1.2`.
- **Hành động đề xuất (Giai đoạn 2):** Xóa toàn bộ thư mục `ndvi_change/`.

### 2.2 Bộ kiểm thử QGIS cũ: `tests/` (7 tệp — 19,2 KB)
- **Danh mục tệp:** `qgis_test_plugin_load.py`, `qgis_test_postprocess.py`, `test_classes.py`, `test_errors.py`, `test_gee_auth.py`, `test_grid_stats.py`, `test_periods.py`.
- **Bằng chứng kiểm tra mã:** Cả 7 tệp đều bắt đầu bằng lệnh import vào gói `ndvi_change` (ví dụ: `from ndvi_change.classes import ...`, `from ndvi_change.periods import ...`). Không có bất kỳ dòng lệnh nào kiểm thử cho mã nguồn `cds/`. Cấu hình pytest trong `pyproject.toml` cũng đã chỉ định `testpaths = ["tests_cds"]`, hoàn toàn bỏ qua thư mục `tests/`.
- **Hành động đề xuất (Giai đoạn 2):** Xóa toàn bộ thư mục `tests/`.

### 2.3 Bộ cài đặt QGIS Windows: `installer/` (2 tệp — 8,9 KB)
- **Danh mục tệp:** `install.bat`, `install.ps1`.
- **Bằng chứng:** Nội dung `install.ps1` tìm kiếm thư mục cài đặt OSGeo4W/QGIS trên máy Windows, cấu hình biến môi trường Python của QGIS và giải nén tệp zip vào `%APPDATA%\QGIS\QGIS3\profiles`. Không có bất kỳ chức năng nào liên quan đến cài đặt Docker hay dịch vụ web CDS.
- **Hành động đề xuất (Giai đoạn 2):** Xóa toàn bộ thư mục `installer/`.

### 2.4 Thư mục kiểm thử Docker cho QGIS: `docker/` (1 tệp — 1,2 KB)
- **Danh mục tệp:** `docker/run_release_test.sh`.
- **Bằng chứng:** Tệp bash script này kiểm tra việc nạp plugin `ndvi_change-*.zip` vào container chạy phần mềm QGIS Desktop. Trong khi đó, việc đóng gói và triển khai Docker của hệ thống CDS hiện tại sử dụng `Dockerfile` và `docker-compose.yml` đặt trực tiếp tại thư mục gốc của repository.
- **Hành động đề xuất (Giai đoạn 2):** Xóa thư mục `docker/`.

### 2.5 Script đóng gói plugin QGIS: `scripts/package.py` (2,1 KB)
- **Bằng chứng:** Docstring ghi rõ: *"Build release archives into dist/. dist/ndvi_change-<version>.zip plugin, for QGIS 'Install from ZIP'"*.
- **Hành động đề xuất (Giai đoạn 2):** Xóa `scripts/package.py`. Thư mục `scripts/` chỉ giữ lại `scripts/deploy-vps.ps1` (hoặc chuyển vào tài liệu vận hành).

### 2.6 Thư mục dữ liệu nghiên cứu thô Sentinel-2 ở root: `sentinel2/` (163 tệp — 103,4 MB)
- **Danh mục tệp:** `sentinel2_dates.js`, thư mục con `mau_S2/` (chứa các tệp lớn: `kiem_tra/` 50.9 MB, `nhan_uav/` 42.5 MB, `gee_rf_s2/` 8.8 MB, `du_an_mau_S2.qgz`, các tệp `.gpkg` mẫu kiểm định).
- **Bằng chứng kiểm tra độc lập:** Toàn bộ mã nguồn đang chạy của hệ thống trong `cds/sentinel2/` (bao gồm `pipeline.py`, `chon_canh.py`, `vector.py`, `aoi_file.py`) **hoàn toàn không import hoặc đọc bất kỳ tệp nào** từ thư mục `sentinel2/` ở root. Tệp mẫu duy nhất mà hệ thống cần để huấn luyện mô hình Random Forest tại chỗ là `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` (162 KB) đã nằm sẵn bên trong gói `cds`.
- **Quy tắc bàn giao:** Theo quy tắc đã thống nhất: *"không đưa cả bản sao mau_S2 hay tệp lớn vào repo bàn giao"*. Thư mục này là tài liệu thô trong quá trình R&D của thầy và nhóm, không thuộc về gói phần mềm bàn giao.
- **Hành động đề xuất (Giai đoạn 2):** Loại bỏ thư mục `sentinel2/` khỏi cây mã nguồn bàn giao (lưu trữ nội bộ riêng).

### 2.7 Thư mục tệp tạm: `tmp/` (603 tệp — 2,5 GB)
- **Hiện trạng:** Đã nằm trong `.gitignore` nên Git không theo dõi. Tuy nhiên, trên máy phát triển và bản đóng gói zip bàn giao, thư mục này đang chứa tới 2,5 GB các tệp ảnh vệ tinh GeoTIFF thử nghiệm (`ThaiBinh-2-5_A-TB.tif` 89MB), ảnh chụp màn hình kiểm thử UI, tệp backup database cũ và script thử nghiệm VPS.
- **Hành động đề xuất (Giai đoạn 2):** Xóa sạch nội dung trong `tmp/` khi tạo gói bàn giao sạch, chỉ giữ lại tệp `.gitkeep` (nếu cần).

---

## 3. Rà soát Tham chiếu tới QGIS trong Mã nguồn & Tài liệu

Qua quét toàn bộ cây thư mục hệ thống (loại trừ các thư mục sắp xóa kể trên), các vị trí còn xuất hiện từ khóa liên quan đến QGIS gồm có:

1. **Trong mã nguồn sản phẩm (`cds/`):**
   - Duy nhất tại `cds/algorithm/__init__.py` dòng 1: *"Thuật toán phát hiện biến động tán cây từ cặp ảnh UAV RGB (không dùng QGIS/GDAL Python)"*.
   - **Đánh giá:** Đây là câu ghi chú khẳng định tính độc lập của thuật toán, không có bất kỳ import hay phụ thuộc mã nào vào QGIS. Mã nguồn hoàn toàn sạch.
2. **Trong tài liệu (`docs/`):**
   - `docs/huong-dan-dang-nhap-gee.md`: Viết hoàn toàn cho việc mở OSGeo4W Shell và đăng nhập Earth Engine cho plugin QGIS. Tài liệu này đã **lỗi thời 100%**, vì phiên bản CDS 1.0 thực hiện cấu hình Earth Engine trực tiếp qua giao diện Web Profile bằng tệp JSON Service Account có mã hóa bảo mật. Cần thay thế bằng tài liệu cấu hình EE cho Web.
   - `docs/adr/0008-go-qgis.md` và `docs/adr/0012-go-plugin-qgis.md`: Các quyết định kiến trúc lịch sử ghi nhận việc gỡ bỏ QGIS. Cần giữ lại trong mục ADR để thể hiện lịch sử kiến trúc.
   - `docs/srs.md`, `docs/sad.md`, `docs/test-cases.md`: Một số câu nhắc đến *"chạy độc lập không cần QGIS"* hoặc *"kết quả SHP có thể mở kiểm tra bằng QGIS"*. Đây là ngữ cảnh đúng (người dùng dùng phần mềm GIS bên ngoài để xem kết quả xuất ra), chỉ cần biên tập lại câu chữ cho chuyên nghiệp.
3. **Trong `README.md`:**
   - Dòng 7 vẫn ghi cảnh báo: *"> Repo vẫn còn plugin QGIS ndvi_change cho đến khi được gỡ theo ADR-0012..."*. Cần viết lại README hoàn chỉnh cho phiên bản bàn giao `v1.0.0`.

---

## 4. Rà soát Mã chết (Dead Code) trong `cds/`

Đã phân tích cú pháp trừu tượng (AST Analysis) toàn bộ 18 tệp Python trong gói `cds` đối chiếu với 21 tệp kiểm thử trong `tests_cds`:

- **Tổng số hàm / phương thức được định nghĩa:** 200 hàm.
- **Số hàm nghiệp vụ và thuật toán:** 178 hàm — 100% đều được gọi trực tiếp trong quy trình xử lý hoặc được bao phủ bởi các bài test.
- **Số hàm endpoint API (FastAPI routes):** 22 hàm (ví dụ: `create_job`, `submit_job`, `read_keys`, `upsert_ee_secret`, `read_sentinel2_scenes`, `change_password`, v.v.). Các hàm này không có lệnh gọi trực tiếp dạng `func()` trong mã nội bộ vì được framework FastAPI điều phối tự động qua HTTP routing decorator; tất cả đều được kiểm thử toàn diện qua `test_api.py`, `test_keys.py`, `test_secrets.py`, `test_rate_limit.py`, `test_sentinel2_pair_api.py`.
- **Pydantic Model Validators:** Phương thức `dates_are_ordered` được gọi tự động khi khởi tạo model tham số.
- **Kết luận:** **Trong thư mục `cds/` KHÔNG có mã chết.** Mã nguồn được tổ chức chặt chẽ, mô-đun hóa rõ ràng và không chứa hàm thừa.

---

## 5. Rà soát Cấu trúc Kiểm thử (`tests_cds/` và `client/`)

- **Bộ kiểm thử chính `tests_cds/`:**
  - Gồm 21 tệp Python (`test_algorithm.py`, `test_api.py`, `test_keys.py`, `test_secrets.py`, `test_sentinel2_*.py`, v.v.).
  - Tổng số test case thu thập tự động: **160 tests**.
  - Tỷ lệ vượt qua: **100% (160/160 tests pass)**.
  - Bao phủ đầy đủ: xác thực người dùng, bảo mật khóa API, phân quyền, mã hóa bí mật Fernet/HKDF, thuật toán UAV/Flycam, thuật toán Sentinel-2 (chọn cảnh, tính triều, Cloud Score+, Random Forest, lọc diện tích mảng vector).
- **Bộ kiểm thử máy khách `client/test_cds_client.py`:**
  - Gồm 40 test case kiểm thử toàn diện máy khách CLI `cds_client.py` (tải ảnh, polling trạng thái, tải kết quả zip, xử lý mã lỗi HTTP, tham số dòng lệnh).
  - **Vấn đề phát hiện:** Hiện tại tệp `test_cds_client.py` đang đặt trong thư mục `client/`. Cấu hình pytest trong `pyproject.toml` (`testpaths = ["tests_cds"]`) không quét thư mục `client/`, nên người mới khi chạy lệnh `pytest` mặc định sẽ chỉ chạy 160 test mà bỏ sót 40 test của client.
  - **Đề xuất cải tiến:** Chuyển `client/test_cds_client.py` vào `tests_cds/test_cds_client.py` (hoặc cấu hình `testpaths = ["tests_cds", "client"]`), đưa tổng số test case tự động chạy khi bàn giao lên tròn **200 tests**.

---

## 6. Rà soát Phụ thuộc trong `pyproject.toml`

### 6.1 Tệp cấu hình hiện tại:
```toml
[project]
name = "cds"
version = "0.2.0" # <-- CẦN NÂNG LÊN 1.0.0
description = "He thong bien dong tan cay" # <-- CẦN VIẾT TIẾNG VIỆT ĐẦY ĐỦ CÓ DẤU
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115",
  "uvicorn>=0.30",
  "psycopg[binary]>=3.2",
  "argon2-cffi>=23.1",
  "python-multipart>=0.0.9",
  "numpy>=2.0",
  "scipy>=1.13",
  "rasterio>=1.4",
  "pillow>=10.4",
  "pyshp>=2.3",
  "shapely>=2.0",
  "opencv-python-headless>=4.10",
  "scikit-image>=0.24",
  "matplotlib>=3.9",
  "cryptography>=43",
]

[project.optional-dependencies]
model = ["onnxruntime>=1.18"]
earth-engine = ["earthengine-api>=1.4"]

[dependency-groups]
dev = ["pytest>=8", "httpx>=0.27"]
```

### 6.2 Đánh giá việc sử dụng các thư viện:
- **Tất cả 15 gói trong `dependencies` đều được import và sử dụng trực tiếp:**
  - `fastapi`, `uvicorn`, `python-multipart`: Lõi REST API web server.
  - `psycopg[binary]`: Kết nối PostgreSQL hiệu năng cao không cần cài compiler C trên host.
  - `argon2-cffi`: Băm mật khẩu người dùng chuẩn bảo mật quốc tế.
  - `cryptography`: Mã hóa khóa dịch vụ Earth Engine per-user (Fernet + HKDF SHA-256).
  - `rasterio`, `pillow`, `pyshp`, `shapely`: Đọc/ghi GeoTIFF, ảnh PNG, vector Shapefile/GeoJSON.
  - `numpy`, `scipy`, `opencv-python-headless`, `scikit-image`, `matplotlib`: Xử lý ma trận ảnh viễn thám, lọc hình thái học, biến đổi Fourier, tạo palette màu biến động.
- **Các điểm cần sửa đổi khi bàn giao:**
  1. Cập nhật số hiệu phiên bản: `version = "1.0.0"`.
  2. Cập nhật mô tả: `description = "Hệ thống phát hiện biến động rừng ngập mặn và tán cây từ ảnh viễn thám Sentinel-2, UAV và Flycam"`.
  3. Cân nhắc tích hợp `earthengine-api` và `onnxruntime` vào danh sách cài đặt mặc định hoặc nhóm cấu hình bàn giao đầy đủ (vì tính năng Sentinel-2 và Flycam hiện là tính năng chính của hệ thống).

---

## 7. Đề xuất Cấu trúc Repo Đích Chuẩn Bàn giao (Target Structure)

Dưới đây là cấu trúc repository sau khi hoàn tất dọn dẹp và tổ chức lại, đảm bảo người nhận khi clone về sẽ thấy một cấu trúc chuyên nghiệp, rõ ràng, sạch sẽ và dễ tiếp cận:

```text
change-detection-system/
├── .github/                      # Quy trình CI tự động kiểm tra code & chạy 200 tests
│   └── workflows/
│       └── ci.yml
├── cds/                          # Gói mã nguồn chính của ứng dụng Python
│   ├── algorithm/                # Thuật toán UAV RGB (thuat_toan.py, xuat_ket_qua.py)
│   ├── flycam/                   # Thuật toán phát hiện tán cây Flycam (phan_tich.py, phat_hien.py)
│   ├── sentinel2/                # Thuật toán giám sát rừng ngập mặn Sentinel-2 MSI
│   │   ├── data/                 # Mẫu huấn luyện chuẩn tối thiểu (mau_huanluyen_nguong70_v2.geojson)
│   │   ├── aoi_file.py           # Đọc vector vùng nghiên cứu (SHP, KML, GeoJSON)
│   │   ├── chon_canh.py          # Tự động chọn cặp ảnh & đồng bộ thủy triều
│   │   ├── pipeline.py           # Xử lý phân loại Earth Engine & trích xuất chỉ số
│   │   ├── vector.py             # Lọc mảng biến động & xuất SHP/KML/KMZ/CSV
│   │   └── errors.py
│   ├── data/                     # Dữ liệu hành chính chuẩn (provinces.json - 63 tỉnh thành)
│   ├── app.py                    # REST API Backend (FastAPI)
│   ├── cli.py                    # Giao diện dòng lệnh điều khiển (`cds serve`, `cds worker`)
│   ├── db.py                     # Quản lý CSDL PostgreSQL & schema migrations
│   ├── secrets.py                # Mã hóa bí mật an toàn cho chứng thực người dùng
│   ├── worker.py                 # Tiến trình xử lý hàng đợi công việc nền
│   └── __init__.py
├── web/                          # Giao diện Web SPA hoàn chỉnh cho người dùng cuối
│   ├── css/                      # Định dạng giao diện (giao diện hiện tại giữ nguyên)
│   ├── js/                       # Logic giao diện người dùng
│   ├── vendor/                   # Thư viện frontend tĩnh (Leaflet, icons)
│   └── index.html
├── client/                       # Máy khách dòng lệnh Python độc lập cho người dùng nâng cao
│   ├── cds_client.py             # CLI client độc lập không phụ thuộc thư viện ngoài
│   └── README.md                 # Hướng dẫn sử dụng CLI client
├── tests_cds/                    # Bộ kiểm thử tự động toàn diện (200 test cases)
│   ├── test_cds_client.py        # Đưa test máy khách về cùng bộ test chung
│   └── ... (21 tệp test hiện có)
├── docs/                         # Bộ tài liệu bàn giao sản phẩm tiếng Việt hoàn chỉnh
│   ├── ban-giao/                 # Biên bản bàn giao và báo cáo kiểm kê
│   ├── cai-dat.md                # Hướng dẫn cài đặt nhanh qua Docker (3 lệnh) và local
│   ├── nguoi-dung.md             # Hướng dẫn sử dụng chi tiết cho cán bộ vận hành
│   ├── quan-tri.md               # Sổ tay quản trị hệ thống, tài khoản và khóa API
│   ├── phat-trien.md             # Hướng dẫn dành cho kỹ sư phát triển & bảo trì
│   ├── van-hanh.md               # Quy trình vận hành máy chủ, sao lưu & khôi phục
│   ├── thuat-toan.md             # Thuyết minh kỹ thuật các thuật toán (UAV, Flycam, S2)
│   ├── bao-mat.md                # Tài liệu bảo mật hệ thống & kiểm soát truy cập
│   └── du-lieu-va-ban-quyen.md   # Danh mục xuất xứ dữ liệu & phân định bản quyền tác giả
├── Dockerfile                    # Kịch bản đóng gói Docker chuẩn cho sản phẩm
├── docker-compose.yml            # Khởi chạy toàn bộ hệ thống (App + PostGIS Database)
├── docker-compose.local.yml      # Cấu hình phụ trợ cho môi trường phát triển local
├── .env.example                  # Mẫu biến môi trường đầy đủ (chú thích chi tiết tiếng Việt)
├── .dockerignore                 # Danh sách loại trừ khi build Docker image
├── .gitignore                    # Bỏ qua tệp tạm, dữ liệu nhạy cảm, cache
├── pyproject.toml                # Khai báo cấu hình gói Python chuẩn (phiên bản v1.0.0)
├── uv.lock                       # Khóa phiên bản gói tin cậy cố định
├── NOTICE                        # Tuyên bố bản quyền chính thức của nhóm tác giả
└── README.md                     # Tài liệu giới thiệu sản phẩm & hướng dẫn khởi động nhanh
```

---

## 8. Đọc Tĩnh & Kiểm Kê Dựng (Docker, Scripts, Tools) & CI

Thực hiện rà soát tĩnh mã nguồn kịch bản dựng, cấu hình container, tự động hóa CI và các công cụ phụ trợ (kết hợp với kết quả chạy thử nghiệm thực tế của @Evita tại [kiem-ke-dung-thu.md](file:///D:/01-projects/change-detection-system/docs/ban-giao/kiem-ke-dung-thu.md)):

### 8.1 Danh mục Tệp Giữ và Tệp Xóa

| Tệp / Thư mục | Hiện trạng & Chức năng | Đánh giá & Hướng xử lý |
|---|---|---|
| **`Dockerfile`** (11 dòng) | Dùng `python:3.12-slim`, cài đặt `uv 0.5`, các thư viện C runtime `libexpat1 libgl1 libglib2.0-0` (phục vụ OpenCV/GDAL/rasterio), đồng bộ gói `uv sync --extra earth-engine`. | **GIỮ**. Cần bổ sung `.dockerignore` để tránh nạp các thư mục nặng (`tmp/`, `sentinel2/`) vào build context. |
| **`docker-compose.yml`** (35 dòng) | Điều phối 2 service: `db` (`postgis/postgis:16-3.4` kèm healthcheck `pg_isready`) và `app` (build từ `Dockerfile`, mount volume `cds-data`). | **GIỮ**. Cần bổ sung biến môi trường cấu hình cổng `${CDS_PORT:-8765}` và khóa bí mật `CDS_SECRETS_KEY`. |
| **`docker-compose.local.yml`** (5 dòng) | Cấu hình mở rộng cục bộ, yêu cầu biến `CDS_SECRETS_KEY` và bật `CDS_ALLOW_INSECURE_SECRETS: "1"`. | **GIỮ** (hoặc tích hợp các biến mặc định an toàn vào file compose chính kèm `.env.example`). |
| **`.github/workflows/ci.yml`** (141 dòng) | Kịch bản GitHub Actions tự động hóa kiểm thử và kiểm tra chất lượng mã nguồn. | **GIỮ**. Cần cập nhật danh mục endpoint trong bước `api-contract` và bổ sung bước build khói cho Docker. |
| **`scripts/deploy-vps.ps1`** (4.6 KB) | Kịch bản PowerShell tự động hóa triển khai bản build mới lên máy chủ VPS Windows qua tệp ZIP và sao lưu `C:\cds_backup`. | **GIỮ**. Chuyển giao làm công cụ hỗ trợ vận hành và bảo trì máy chủ. |
| **`scripts/package.py`** (2.1 KB) | Kịch bản đóng gói tệp cài đặt ZIP cho plugin QGIS cũ (`dist/ndvi_change-*.zip`). | **XÓA**. Không còn mục đích sử dụng trong sản phẩm Web/API độc lập. |
| **`docker/run_release_test.sh`** (1.2 KB) | Kịch bản Bash cài đặt plugin QGIS vào container Docker OSGeo/QGIS để kiểm thử GUI. | **XÓA**. Tàn dư kiểm thử QGIS cũ. |
| **`installer/install.bat`, `install.ps1`** (9.1 KB) | Kịch bản cài đặt plugin QGIS vào thư mục profile của OSGeo4W trên Windows. | **XÓA**. Tàn dư cài đặt QGIS cũ. |
| **`tools/danh_gia_uav.py`** (29.3 KB) | Khung đo lường chất lượng thuật toán biến động UAV (`cds.algorithm.compute`), hỗ trợ cấy biến động thực nghiệm và tính ma trận nhầm lẫn. | **GIỮ**. Công cụ R&D lõi rất giá trị cho kỹ sư thuật toán. |
| **`tools/gan_nhan/index.html`** (16.8 KB) | Ứng dụng web tĩnh chạy trên trình duyệt hỗ trợ gán nhãn đa giác tán cây cho dữ liệu Flycam/YOLO. | **GIỮ**. Phục vụ quy trình chuẩn bị dữ liệu huấn luyện (tài liệu tại `docs/flycam-huan-luyen.md`). |
| **`tools/kaggle/huan_luyen.py`** (6.3 KB) | Kịch bản huấn luyện mô hình YOLO phát hiện tán cây trên Kaggle GPU và xuất tệp ONNX tối ưu cho VPS. | **GIỮ**. Cần xóa thư mục rác `tools/kaggle/__pycache__/` khỏi repo. |

---

### 8.2 Các Bước CI Hiện Tại Đang Chạy Trên GitHub Actions

Tệp `.github/workflows/ci.yml` định nghĩa quy trình tích hợp liên tục (CI) kích hoạt khi có sự kiện `push` hoặc `pull_request` vào nhánh `main`, bao gồm 6 jobs:

1. **`lint` (Ubuntu):**
   - Cài đặt `uv 0.5`.
   - Kiểm tra định dạng và quy chuẩn mã nguồn: `uvx ruff check cds client tests_cds` và `uvx ruff format --check cds client tests_cds`.
2. **`unit` (Matrix: Ubuntu-latest & Windows-latest, Python 3.12):**
   - Chạy kiểm thử đơn vị đa nền tảng: `uv run pytest tests_cds client -q`.
3. **`integration` (Ubuntu):**
   - Khởi chạy dịch vụ container `postgis/postgis:16-3.4` với cơ chế kiểm tra sức khỏe `pg_isready`.
   - Khởi tạo lược đồ cơ sở dữ liệu: `uv run cds init-db`.
   - Thực thi toàn bộ kiểm thử tích hợp trên cơ sở dữ liệu PostgreSQL/PostGIS thực tế: `CDS_DATABASE_URL=postgresql://cds:cds@localhost:5432/cds uv run pytest tests_cds client -q`.
4. **`security` (Ubuntu):**
   - Chặn tuyệt đối các tệp cấu hình cá nhân bị commit: quét `\.env$` và `\.(claude|codex|gemini)/`.
   - Quét rò rỉ bí mật với `gitleaks/gitleaks-action@v3`.
   - Kiểm tra lỗ hổng bảo mật của các gói phụ thuộc Python: `uvx pip-audit --strict`.
5. **`api-contract` (Ubuntu):**
   - Tự động sinh lược đồ OpenAPI từ ứng dụng FastAPI: `create_app().openapi()`.
   - Kiểm tra đối soát sự tồn tại của 12 đường dẫn API cốt lõi (`/api/health`, `/api/auth/*`, `/api/keys*`, `/api/jobs*`).
6. **`build` (Ubuntu - phụ thuộc vào cả 5 jobs trên):**
   - Đóng gói sản phẩm thành định dạng wheel và sdist chuẩn: `uv build`.

---

### 8.3 Những Điểm Thiếu Hụt Để `docker compose up` Tự Dựng Hoàn Chỉnh

Từ việc đọc tĩnh cấu hình kết hợp các trở ngại thực tế người mới gặp phải, hệ thống tự dựng qua Docker hiện còn thiếu 5 yếu tố cốt lõi:

1. **Thiếu tệp mẫu biến môi trường `.env.example`:**
   - Người mới clone về không có tệp mẫu để thiết lập các tham số môi trường cơ bản trước khi chạy lệnh.
2. **Khóa mã hóa `CDS_SECRETS_KEY` chưa có cơ chế cố định trong Compose:**
   - Trong `docker-compose.yml`, biến `CDS_SECRETS_KEY` không được khai báo. 
   - Mã nguồn `cds/config.py` khi không nhận được biến này sẽ tự sinh một khóa tạm ngẫu nhiên trong bộ nhớ RAM mỗi lần khởi động.
   - **Hậu quả:** Mỗi khi container khởi động lại hoặc build lại, toàn bộ khóa Earth Engine (JSON) đã lưu trong CSDL của người dùng sẽ không thể giải mã được nữa (gây lỗi HTTP 409 conflict / unreadable).
3. **Cổng dịch vụ bị đặt cứng (hardcoded):**
   - Cổng máy chủ web `8765:8765` và cổng CSDL `5432:5432` trong `docker-compose.yml` không có biến môi trường dự phòng (chỉ có DB có `${CDS_DB_PORT:-5432}` nhưng app chưa có `${CDS_PORT:-8765}`). Khi máy chủ của người dùng đã có sẵn dịch vụ chạy trên cổng 8765 hoặc 5432, lệnh `docker compose up` sẽ báo lỗi xung đột cổng và dừng lại.
4. **Thiếu cơ chế khởi tạo tài khoản quản trị đầu tiên không tương tác:**
   - Lệnh CLI `cds create-user` hiện dùng hàm `getpass.getpass()`, yêu cầu người dùng nhập mật khẩu tương tác từ bàn phím.
   - Do đó, không thể viết lệnh tự động khởi tạo tài khoản mẫu trong Docker compose hoặc tập lệnh cài đặt ban đầu (script provisioning) nếu không có tùy chọn nhận mật khẩu qua tham số dòng lệnh hoặc biến môi trường.
5. **Thiếu tệp `.dockerignore`:**
   - Trong repo chưa có tệp `.dockerignore`. Khi người dùng chạy lệnh `docker compose build` hoặc `docker build .`, toàn bộ ngữ cảnh thư mục (bao gồm cả thư mục tạm `tmp/` dung lượng 2.5 GB và `sentinel2/` dung lượng 103 MB) sẽ bị gửi thẳng vào Docker daemon, gây kéo dài thời gian build không cần thiết và tốn dung lượng đĩa.

---

## 9. Kế hoạch Hành động cho Giai đoạn 2 (Sau khi Evita Duyệt)

1. **Thực hiện xóa các thư mục và tệp thừa đã xác định:**
   - Xóa `ndvi_change/`, `tests/`, `installer/`, `docker/`, `sentinel2/` (root), `PLAN.md`, `scripts/package.py`.
   - Làm sạch thư mục `tmp/`.
2. **Chuẩn hóa bộ kiểm thử:**
   - Chuyển `client/test_cds_client.py` sang `tests_cds/test_cds_client.py`.
   - Chạy kiểm tra đảm bảo toàn bộ **200 tests** đều xanh (PASS).
3. **Cập nhật cấu hình dự án `pyproject.toml`:**
   - Nâng phiên bản lên `1.0.0`.
   - Cập nhật mô tả tiếng Việt và cấu hình pytest `testpaths`.
4. **Phối hợp cập nhật bộ tài liệu bàn giao:**
   - Cung cấp các thông số kỹ thuật, cấu trúc API và thuật toán cho Athur và nhóm viết tài liệu trong `docs/`.
