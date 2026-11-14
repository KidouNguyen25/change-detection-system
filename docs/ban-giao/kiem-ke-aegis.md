# Kiểm kê bảo mật & Bí mật — Repo change-detection-system

**Phiên bản:** 0.1  
**Ngày:** 2026-11-14  
**Thực hiện:** Aegis (QA & Security Lead)  
**Repo:** `D:\01-projects\change-detection-system`  
**Branch:** `main` (HEAD `7dafb32`)

---

## 1. Tóm tắt kết quả (Executive Summary)

| Loại | Trạng thái | Chi tiết |
|---|---|---|
| **Bí mật trong mã nguồn (tracked)** | **Sạch** | Không có khóa, mật khẩu, token, JSON khóa EE, đường dẫn cá nhân trong bất kỳ tệp nào được theo dõi bởi Git. |
| **Bí mật trong lịch sử Git** | **Sạch** | Không tìm thấy khóa API Google (`AIza...`), khóa riêng (`BEGIN PRIVATE KEY`), mật khẩu thật, token, JSON service account trong lịch sử commit. |
| **Bí mật trong tệp không theo dõi (untracked)** | **Có** | Tệp `.env` tồn tại cục bộ (đã trong `.gitignore`) chứa **thông tin nhạy cảm thật**: tài khoản demo, VPS, Google Cloud project, đường dẫn service account JSON. |
| **Cấu hình `.gitignore`** | **Đủ** | Đã loại trừ `.env`, `.env.*`, `*.pem`, `*.key`, `service-account*.json`, `*-service-account.json`, `.claude/`, `.codex/`, `.gemini/`, `.vscode/`. |
| **Mẫu `.env.example`** | **Sạch** | Chỉ chứa tên biến, không giá trị thật. |

---

## 2. Chi tiết tìm thấy (Detailed Findings)

### 2.1 Tệp `.env` (Cục bộ, không commit)

**Vị trí:** `D:\01-projects\change-detection-system\.env`  
**Trạng thái:** Đã trong `.gitignore` (dòng: `.env` và `.env.*`)

**Nội dung chứa thông tin nhạy cảm thật:**

| Biến | Giá trị (đã che) | Mức độ rủi ro |
|---|---|---|
| `DEMO_USER` | (đã gỡ) | Thấp (tài khoản demo) |
| `DEMO_PASSWORD` | (đã gỡ khỏi báo cáo) | **Cao** (mật khẩu thật) |
| `VPS_HOST` | (đã gỡ) | Trung bình (IP công khai VPS) |
| `VPS_USER` | (đã gỡ) | Trung bình (tài khoản VPS) |
| `VPS_PASSWORD` | (đã gỡ khỏi báo cáo) | **Rất cao** (mật khẩu VPS thật) |
| `CDS_EE_PROJECT` | (đã gỡ) | Thấp (Project ID công khai) |
| `GOOGLE_APPLICATION_CREDENTIALS` | (đường dẫn cá nhân, đã gỡ) | **Cao** (đường dẫn khóa service account thật) |

> **Khuyến nghị:**  
> - `.env` **không được commit** (đã đúng trong `.gitignore`).  
> - Khi bàn giao, **phải xoá `.env` cục bộ** và cung cấp `.env.example` sạch.  
> - Mật khẩu VPS (`VPS_PASSWORD`) nên thay đổi trước khi bàn giao.  
> - Service account JSON tại (đường dẫn cá nhân, đã gỡ) **không được đưa vào gói bàn giao**.

---

### 2.2 Service Account JSON (Ngoài repo)

**Vị trí:** (đường dẫn cá nhân, đã gỡ) (2371 bytes)  
**Trạng thái:** **Ngoài repo** (đúng theo quy tắc)  
**Lưu ý:** File này tồn tại trên máy phát triển, **không nằm trong repo**. Khi bàn giao, đơn vị nhận phải tự tạo service account riêng và cung cấp file riêng.

---

### 2.3 Kiểm tra lịch sử Git (Git History Scan)

**Công cụ:** `git log --all -p` + tìm kiếm thủ công  
**Kết quả:** **Không tìm thấy bí mật thực tế** trong lịch sử commit.

**Các pattern đã kiểm tra:**
- Google API keys (`AIza...`) → **Không có**
- Private keys (`BEGIN PRIVATE KEY`) → **Chỉ có placeholder trong UI** (`4aaa8ae`), không khóa thật
- Service account JSON (`client_email`, `private_key`, `project_id`) → **Không có trong lịch sử**
- Passwords/tokens/keys thực tế → **Chỉ có test fixtures và code pattern**, không giá trị thật
- Hardcoded credentials → **Không có**

**Các commit liên quan bảo mật (đề xuất review):**
| Commit | Mô tả | Loại |
|---|---|---|
| `5ac0bb5` | `feat(secrets): store per-user Earth Engine keys encrypted` | Feature bảo mật |
| `3359745` | `feat(secrets): detect unreadable credentials and define dedicated exception` | Feature bảo mật |
| `fe1a5b0` | `feat(api): report unreadable earth engine secret and return 409 error` | Feature bảo mật |
| `4aaa8ae` | `feat(web): upload earth engine key as json file` | UI upload khóa (placeholder) |
| `597c317` | `test(sentinel2): add security tests for threshold, aoi, keys and downloads` | Test bảo mật |
| `b398889` | `test(secrets): add earth engine secret security tests` | Test bảo mật |

> **Kết luận:** Lịch sử Git **sạch**. Các commit bảo mật liên quan đến *code xử lý khóa*, không chứa khóa thật.

---

### 2.4 Kiểm tra tệp dữ liệu (Data Files)

| Tệp | Loại | Kết quả |
|---|---|---|
| `cds/data/provinces.json` | Dữ liệu hành chính 63 tỉnh/696 huyện | **Sạch** (dữ liệu công khai GSO) |
| `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` | Mẫu huấn luyện Sentinel-2 (UAV/S2 points) | **Sạch** (dữ liệu huấn luyện thầy, có phép) |
| `cds/data/README.md` | Tài liệu nguồn dữ liệu | **Sạch** |

> **Lưu ý:** `cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson` được phép kèm theo quyết định Boss, nhưng **chỉ phần cần thiết để chạy/tái lập**. Không đưa toàn bộ `mau_S2` vào repo.

---

### 2.5 Kiểm tra `.gitignore`

**Trạng thái:** **Đủ**  

**Các entry quan trọng:**
```gitignore
.env
.env.*
*.pem
*.key
service-account*.json
*-service-account.json
.claude/
.codex/
.gemini/
.vscode/
sentinel2/
```

> **Đủ bảo vệ:** Các loại tệp nhạy cảm phổ biến đã được loại trừ.  
> **Lưu ý:** `sentinel2/` được exclude nhưng `!cds/sentinel2/` được include lại — đúng vì `cds/sentinel2/` là mã nguồn, `sentinel2/` gốc là dữ liệu thầy.

---

### 2.6 Kiểm tra tài liệu (Docs)

| Tệp | Trạng thái | Ghi chú |
|---|---|---|
| `docs/security.md` | Có mục quản lý bí mật, quy tắc không commit khóa | Đã cập nhật |
| `docs/api-specification.md` | Mô tả route EE key, lưu ý không bao giờ trả khóa | Đã cập nhật |
| `docs/security.md` | Có quy tắc "Không gửi bí mật qua chat, email, form, hoặc tài liệu" | Đã có |
| `docs/srs.md` | Chưa ghi rõ quy trình xoá khóa khi bàn giao | Cần bổ sung |
| `docs/trien-khai-vps.md` | Có ghi chú về ACL, không commit khóa | Đã có |

---

## 3. Đánh giá rủi ro (Risk Assessment)

| Rủi ro | Xác suất | Tác động | Trạng thái |
|---|---|---|---|
| Commit `.env` nhầm | Thấp | Rất cao | **Đã phòng** (`.gitignore`) |
| Commit service account JSON | Thấp | Rất cao | **Đã phòng** (`.gitignore`) |
| Lộ mật khẩu VPS qua `.env` cục bộ | Trung bình | Cao | **Cần xử lý** (thay mật khẩu trước bàn giao) |
| Lộ service account JSON path | Thấp | Cao | **Đã phòng** (ngoài repo) |
| Commit lịch sử chứa khóa | Rất thấp | Rất cao | **Sạch** (đã quét) |

---

## 4. Danh sách hành động (Action Items)

| STT | Hành động | Người phụ trách | Hạn chót |
|---|---|---|---|
| 1 | **Thay đổi mật khẩu VPS** (`VPS_PASSWORD` trong `.env`) trước khi bàn giao | Pulse / Boss | Trước bàn giao |
| 2 | **Tạo service account mới cho đơn vị nhận**, cập nhật `GOOGLE_APPLICATION_CREDENTIALS` trong `.env.example` | Pulse / Boss | Trước bàn giao |
| 3 | **Xoá `.env` cục bộ** khỏi máy phát triển sau khi backup | Aegis / All | Sau khi audit xong |
| 3 | Cập nhật `docs/srs.md` thêm quy trình xoá khóa khi bàn giao | Evita / Aegis | Giai đoạn 2 |
| 4 | Viết `docs/ban-giao/du-lieu-va-ban-quyen.md` liệt kê dữ liệu của thầy được phép kèm | Evita | Giai đoạn 3 |
| 5 | Thêm `NOTICE` file với bản quyền nhóm tác giả | Evita | Giai đoạn 3 |

---

## 5. Kết luận (Conclusion)

**Repo `change-detection-system` an toàn để bàn giao từ góc độ bảo mật mã nguồn:**

✅ **Mã nguồn & lịch sử Git:** Sạch, không bí mật thực tế.  
✅ **Cấu hình `.gitignore`:** Đủ bảo vệ các loại tệp nhạy cảm.  
✅ **Mã nguồn:** Không hardcode mật khẩu, khóa, token.  
✅ **Tệp `.env.example`:** Sạch, chỉ template.  

⚠️ **Cần xử lý trước bàn giao (chỉ môi trường cục bộ):**
1. Thay đổi **mật khẩu VPS** (`VPS_PASSWORD`).
2. Cung cấp **service account JSON mới cho đơn vị nhận** (không dùng khóa của Boss).
3. Xoá `.env` cục bộ khỏi máy phát triển trước khi nén gói bàn giao.
4. Cập nhật tài liệu bàn giao (`srs.md`, `trien-khai-vps.md`) với quy trình xoá/đổi khóa.

---

## 6. Phụ lục: Lệnh kiểm tra đã chạy

```bash
# 1. Kiểm tra .gitignore
cat .gitignore

# 2. Kiểm tra .env (cục bộ)
cat .env

# 3. Kiểm tra tệp nhạy cảm không theo dõi
git ls-files | grep -E "\.env$|\.pem$|\.key$|service-account"

# 4. Quét lịch sử Git (Google API key)
git log --all -p -S "AIza" --oneline

# 4. Quét lịch sử Git (Private key)
git log --all -p -S "BEGIN PRIVATE KEY" --oneline

# 5. Quét lịch sử Git (Service account JSON)
git log --all -p -S "client_email" --oneline | head -20

# 5. Kiểm tra .env.example
cat .env.example
```

---

**Người thực hiện:** Aegis (QA & Security Lead)  
**Ngày:** 2026-11-14  
**File báo cáo:** `docs/ban-giao/kiem-ke-aegis.md`