# Dữ liệu và Bản quyền — Hệ thống phát hiện biến động

**Phiên bản:** 1.0.0  
**Ngày:** 2026-11-14  
**Repo:** `change-detection-system` (phiên bản bàn giao `v1.0.0`)

---

## 1. Nguyên tắc chung

- **Bản quyền:** Thuộc nhóm tác giả (Author Group). Không giấy phép mở. Xem tệp `NOTICE`.
- **Dữ liệu của thầy hướng dẫn:** Chỉ đưa vào repo phần **tối thiểu cần thiết để chạy và tái lập** hệ thống. Bản đầy đủ do đơn vị nhận tự nạp từ Earth Engine hoặc nhận chuyển giao riêng.
- **Không commit:** Khóa bí mật, mật khẩu, token, JSON khóa Earth Engine, đường dẫn cá nhân, email, tài khoản thử.

---

## 2. Danh mục tệp dữ liệu đi kèm trong repo

### 2.1 Mẫu huấn luyện Sentinel-2 (bắt buộc để chạy)

| Tệp | Đường dẫn | Kích thước | Định dạng | Nguồn | Vai trò |
|---|---|---|---|---|---|
| `mau_huanluyen_nguong70_v2.geojson` | `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` | 162 KB | GeoJSON FeatureCollection | Thầy hướng dẫn (UAV flights Thái Thụy, 2026-02-26) | Mẫu huấn luyện bộ phân loại Random Forest retrained (500 cây, seed 42) cho 4 lớp: rừng, nước, bùn, thực vật khác |

**Chi tiết kỹ thuật:**
- 10,000+ điểm mẫu từ các chuyến bay UAV `ThaiBinh-1-5` đến `ThaiBinh-4-6` (ngày 2026-02-26)
- 4 lớp: `0=rung_ngap_man`, `1=nuoc`, `2=bun_dat_trong`, `3=thuc_vat_khac`
- Thuộc tính: `class`, `class_name`, `rnm`, `thieu_mau`, `flight`, `flight_date`, `frac_rnm`, `frac_lop`, `do_phu`, `nguong`, `nguon`
- Được phép đưa vào repo theo quyết định Boss. **Không đưa toàn bộ `mau_S2` (103 MB) vào repo.**

### 2.2 Dữ liệu hành chính (bắt buộc để chạy)

| Tệp | Đường dẫn | Kích thước | Định dạng | Nguồn | Giấy phép |
|---|---|---|---|---|---|
| `provinces.json` | `cds/data/provinces.json` | 101 KB | JSON | Tổng cục Thống kê (GSO) qua `provinces.open-api.vn` | Open Data (GSO) |

**Nội dung:** 63 tỉnh thành, 696 quận huyện chuẩn GSO. Mỗi phần tử: `code`, `name`, `id`, `districts[]` (mỗi huyện: `code`, `name`, `province_code`, `id`). Xem chi tiết tại `cds/data/README.md`.

### 2.3 Ảnh nền giao diện (bắt buộc để chạy)

| Tệp | Đường dẫn | Kích thước | Định dạng | Nguồn | Giấy phép | Tác giả |
|---|---|---|---|---|---|---|
| `thai-binh-dong-chau.jpg` | `web/assets/thai-binh-dong-chau.jpg` | 318 KB | JPEG | Wikimedia Commons | CC BY-SA 3.0 | duymanh.do89 (Panoramio) |

**Nguồn gốc:** `File:Đồng Châu, Đông Minh, Tiền Hải, Thái Bình, Vietnam - panoramio.jpg`  
**URL tải:** `https://commons.wikimedia.org/wiki/Special:FilePath/%C4%90%E1%BB%93ng_Ch%C3%A2u%2C_%C4%90%C3%B4ng_Minh%2C_Ti%E1%BB%81n_H%E1%BA%A3i%2C_Th%C3%A1i_B%C3%ACnh%2C_Vietnam_-_panoramio.jpg?width=1920`  
**Ghi nhận trong ứng dụng:** `alt="Biển Đồng Châu, Tiền Hải, Thái Bình"`

### 2.4 Tệp tham khảo (không phân phối trong gói bàn giao)

| Tệp | Đường dẫn | Ghi chú |
|---|---|---|
| `mau_huanluyen_nguong70_v2.geojson` | `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` | Đã liệt kê ở 2.1 |
| `nen-toi.jpg` | `web/assets/nen-toi.jpg` | Ảnh nền cũ (242 KB), **có thể xóa** khi bàn giao vì đã thay bằng `thai-binh-dong-chau.jpg` |

---

## 3. Dữ liệu và mô hình trên Earth Engine (KHÔNG trong repo)

Các asset sau **không nằm trong repo**, phải cấu hình trên Earth Engine của đơn vị nhận:

| Asset | Đường dẫn Earth Engine | Vai trò | Quyền cần |
|---|---|---|---|
| Bộ phân loại teacher | `projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/rf_rnm_S2_20260114_trieuthap_v2` | Phân loại 4 lớp Sentinel-2 | `earthengine.assets.get` (Reader) |
| Ranh giới nghiên cứu | `projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/Ranh_RNM_TB` | Giao AOI với ranh giới | `earthengine.assets.get` (Reader) |
| Dữ liệu Cloud Score+ | `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` | Lọc mây | Public (Google) |
| Tập ảnh Sentinel-2 SR | `COPERNICUS/S2_SR_HARMONIZED` | Ảnh nguồn | Public (Copernicus) |

> **Lưu ý:** Service account của đơn vị nhận phải được cấp quyền `Reader` trên thư mục `RNM_TB_UAV2026` trong project `mimetic-gravity-459606-a5` (hoặc project riêng của đơn vị nhận với asset đã sao chép).

---

## 4. Hướng dẫn nạp dữ liệu đầy đủ khi triển khai

### 4.1 Service Account Earth Engine
1. Đơn vị nhận tạo Service Account trên Google Cloud project riêng.
2. Bật Earth Engine API.
2. Cấp quyền `Reader` trên assets cần thiết (xem mục 3).
3. Xuất khóa JSON (PKCS#8).
4. Trên giao diện Web: vào **Hồ sơ** → tải lên tệp JSON khóa (3 trường: Project ID, Client email, Private key).
5. Hệ thống sẽ mã hóa và lưu `user_secrets` (ciphertext, fingerprint, project).

### 4.2 Dữ liệu hành chính (tự động)
- Tệp `cds/data/provinces.json` đã có sẵn trong repo.
- Khởi động ứng dụng: dữ liệu nạp một lần khi khởi động (`_load_regions` trong `cds/app.py`).
- API: `GET /api/regions/provinces`, `GET /api/regions/provinces/{code}/districts`.

### 4.3 Ảnh nền
- Tệp `web/assets/thai-binh-dong-chau.jpg` đã có sẵn.
- Nếu muốn thay đổi: đặt tệp mới vào `web/assets/`, cập nhật `src` trong `web/app.js` (biến `bgImageSrc`).

### 4.4 Mẫu huấn luyện (đã có sẵn)
- Tệp `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` đã có sẵn.
- Pipeline Sentinel-2 (`pipeline.py`) tự động nạp khi retrained mode được bật (`CDS_S2_CLASSIFIER_MODE=retrained`).

---

## 5. Danh sách tệp nhạy cảm KHÔNG được đưa vào repo

| Loại | Ví dụ | Xử lý |
|---|---|---|
| Service Account JSON | `*.json` (chứa `private_key`, `client_email`, `project_id`) | **Không commit**, lưu ngoài repo, chỉ đường dẫn trong `.env` |
| Khóa bí mật | `*.pem`, `*.key`, `*.crt` | **Không commit** |
| Mật khẩu | `.env`, `.env.*` | **Không commit** (đã trong `.gitignore`) |
| Khóa API | `cds_...` | **Không commit**, chỉ hash trong DB |
| Đường dẫn cá nhân | `D:/Downloads/...`, `C:\Users\...` | **Không commit**, chỉ trong `.env` cục bộ |
| Email cá nhân | `duymanh.do89@gmail.com` | Chỉ ghi tên tác giả (`duymanh.do89`), không ghi email trong tài liệu bàn giao |
| Tài khoản thử | `test_thay1`, `guess-1`, `demo` | Xoá trước khi bàn giao |

---

## 6. Checklist bàn giao dữ liệu

- [ ] `NOTICE` tệp bản quyền đã có
- [ ] `docs/du-lieu-va-ban-quyen.md` tệp này đã có
- [ ] `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` có trong repo (162 KB)
- [ ] `cds/data/provinces.json` có trong repo (101 KB)
- [ ] `web/assets/thai-binh-dong-chau.jpg` có trong repo (318 KB, CC BY-SA 3.0)
- [ ] `cds/data/README.md` ghi rõ nguồn dữ liệu hành chính
- [ ] `.gitignore` loại trừ `.env`, `*.pem`, `*.key`, `service-account*.json`
- [ ] `.env.example` sạch, chỉ template
- [ ] Không tệp `.env`, `*.pem`, `*.key`, `service-account*.json` trong lịch sử Git
- [ ] Service account JSON của Boss **không** trong repo (ngoài repo tại `D:/Downloads/...`)
- [ ] Tài liệu không chứa email cá nhân, IP máy chủ, mật khẩu, tên tài khoản thử
- [ ] Không tham chiếu "TBU" trong tài liệu bàn giao

---

## 7. Liên hệ

Nhóm tác giả (Author Group)  
Ngày cập nhật: 2026-11-14  
Phiên bản: 1.0.0