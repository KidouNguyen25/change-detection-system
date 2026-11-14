# Kiểm kê Tài liệu — Repo change-detection-system (v1.0.0)

**Người thực hiện:** Yue (Fullstack Specialist)  
**Ngày:** 2026-11-14  
**Repo:** `D:\01-projects\change-detection-system`  
**Branch:** `main` (HEAD `20e3898`)  
**Phạm vi:** Toàn bộ tài liệu trong `docs/`, `README.md`, `PLAN.md` — đối chiếu với mã nguồn `cds/`, `web/`, `tests_cds/` theo bản 1.0.0.

---

## 1. Tổng quan Tài liệu

| Tệp | Trạng thái v1.0.0 | Vấn đề / Chỗ sai / Thiếu | Đề xuất |
|---|---|---|---|
| `README.md` | **Cần viết lại hoàn toàn** | - Vẫn nhắc plugin QGIS `ndvi_change` (dòng 7, 83) — đã xóa theo ADR-0012. <br>- Trạng thái "bản 0.2.0", dự kiến 1.0.0 ngày 2026-11-12 — hiện tại là bản 1.0.0 (HEAD `20e3898`). <br>- SRS/SAD/test cases "đã cập nhật theo mã hiện tại" — cần kiểm tra lại. <br>- Chưa có quy trình Docker trọn gói (`docker compose up`). <br>- Chưa có `.env.example`. <br>- Cảnh báo Docker Desktop thiếu. | **Viết lại hoàn toàn** cho bản bàn giao 1.0.0: mô tả sản phẩm, khởi động nhanh (Docker + local), cấu trúc repo đích, tài liệu tham chiếu. |
| `PLAN.md` | **Cũ / Lịch sử** | - Trạng thái "chỉ có kế hoạch, chưa làm gì" (dòng 3) — thực tế đã hoàn thành UAV, Flycam, Sentinel-2, tài khoản, khóa API, web, Docker. <br>- Chứa nhiều quyết định cũ, câu hỏi chưa trả lời, kế hoạch cũ. <br>- Ghi "Sentinel-2 chưa có" (dòng 15) — thực tế Sentinel-2 đã có chọn cặp cảnh, tide fallback, khóa EE riêng, xuất vector. | **Xóa** (hoặc lưu trữ riêng làm lịch sử). Không thuộc tài liệu bàn giao. |
| `docs/srs.md` | **Cần cập nhật** | - Phiên bản 0.6 (dòng 16) — cần nâng lên 1.0.0 cho bản bàn giao. <br>- Phạm vi Sentinel-2 ghi "khóa Earth Engine mã hóa theo người dùng" (dòng 64) — đúng, nhưng chưa ghi rõ HTTP 409 khi khóa không đọc được. <br>- Ghi "TBU, Sentinel-2 và danh mục tỉnh/huyện không thuộc phạm vi" (dòng 66) — thực tế Sentinel-2 đã có trong mã. <br>- Cần bổ sung quy trình xoá khóa EE khi bàn giao (theo yêu cầu Aegis). | **Cập nhật** lên phiên bản 1.0.0: sửa phạm vi, bổ sung quy trình xoá khóa, đồng bộ với mã hiện tại. |
| `docs/sad.md` | **Cần cập nhật** | - Phiên bản 0.2 (dòng 5) — cần 1.0.0. <br>- Ghi "TBU, Sentinel-2/Earth Engine và danh mục địa giới ngoài phạm vi" (dòng 12) — thực tế Sentinel-2 đã có trong mã (`cds/sentinel2/`). <br>- Ghi "Không có mô-đun... xử lý Sentinel-2" (dòng 55) — sai, `cds/sentinel2/` có `pipeline.py`, `chon_canh.py`, `vector.py`, `aoi_file.py`. <br>- Worker ghi "tự xóa: Không" (dòng 396 PLAN) — thực tế job `done` xóa thư mục `in/`. | **Cập nhật** lên 1.0.0: sửa mô tả kiến trúc, thêm thành phần Sentinel-2, worker, district API. |
| `docs/trang-thai-du-an.md` | **Cần cập nhật** | - Ngày cập nhật 2026-11-11 (dòng 3) — cũ. <br>- Ghi "Sentinel-2/Earth Engine... không thuộc phạm vi nghiệm thu" (dòng 18) — Sentinel-2 đã có trong mã và nghiệm thu. <br>- Ghi "SRS, SAD, test cases... đã được cập nhật theo mã hiện tại" (dòng 20) — SRS/SAD chưa cập nhật v1.0.0. <br>- Mức kiểm chứng: ghi "Sentinel-2... không thuộc phạm vi" (dòng 47) — sai. <br>- Việc còn mở: ghi "Sentinel-2 để thầy tự phát triển" (dòng 56) — sai. | **Cập nhật** ngày, sửa trạng thái Sentinel-2, danh mục tỉnh/huyện, xóa việc không còn mở. |
| `docs/api-specification.md` | **Đã đúng cơ bản** | - Phiên bản API 1.0.0 (dòng 5) — đúng. <br>- Chưa ghi rõ các trường mới của Sentinel-2: `tide_rule_met`, `fallback`, `warnings`, `tide_percentile`, `tide_level_m` trong response `GET /api/sentinel2/pair` và `scene_pair` trong job. <br>- Chưa ghi HTTP 409 cho khóa EE không đọc được (`UnreadableSecretError`). | **Bổ sung**: thêm trường tide fallback, HTTP 409 EE key unreadable. |
| `docs/runbook.md` | **Cần cập nhật** | - Phiên bản 0.2 (dòng 3) — cần 1.0.0. <br>- Ghi "TBU, Sentinel-2/Earth Engine... không thuộc API của bản này" (dòng 9) — Sentinel-2 đã có. <br>- Biến môi trường: ghi `CDS_SECRETS_KEY` là "dự kiến" (dòng 38) — thực tế đã có trong mã. <br>- Thiếu `.env.example`. <br>- `cds create-user` hỏi mật khẩu tương tác — chưa có cách truyền không tương tác. <br>- Chưa có dữ liệu mẫu để chạy thử. | **Cập nhật** lên 1.0.0: thêm `.env.example`, cập nhật biến môi trường, thêm CLI non-interactive, thêm dữ liệu mẫu. |
| `docs/trien-khai-vps.md` | **Lỗi thời / Chuyển hóa thành `van-hanh.md`** | - Đúng/sai: **Sai** nhiều chỗ so với hiện trạng bản 1.0.0. <br>- Ngày cập nhật cũ (dòng 3: 2026-11-11). <br>- Mục 1 (dòng 12, 14): ghi v0.2.0, HTTP trần cổng 8765, chưa có HTTPS — sai thực tế: VPS đã chạy bản 1.0.0 có HTTPS (Caddy) qua reverse proxy sslip.io. <br>- Mục 8 (dòng 140-141): ghi "chưa có tự xóa kết quả cũ", "chưa có HTTPS" — mâu thuẫn với mục 11 và mã nguồn (đã có cơ chế lưu 30 ngày / hết hạn 7 ngày tại `cds/db.py`). <br>- Mục 9 (dòng 146): ghi "Sentinel-2 chưa chạy trên VPS" — mâu thuẫn với mục 11 (dòng 258: đã deploy Sentinel-2). <br>- Mục 11 bị lặp 2 lần tiêu đề (dòng 203 là kế hoạch cũ "chưa triển khai", dòng 256 là thực tế triển khai) — cần bỏ kế hoạch cũ. <br>- Chứa địa chỉ IP và tên miền thật cần thay bằng tham số cấu hình mẫu. | **Chuyển hóa và viết lại thành `docs/van-hanh.md`**: tài liệu vận hành máy chủ, dịch vụ `CDSWeb`, Caddy HTTPS, sao lưu `pg_dump`, phục hồi và xử lý sự cố. |
| `docs/security.md` | **Đã tốt** | - Phiên bản 0.1, bản nháp (dòng 5) — cần 1.0.0. <br>- Có STRIDE, biện pháp SEC, rủi ro T-23..T-26 cho Sentinel-2 (khóa EE, AOI, tải file). <br>- Cần nâng phiên bản lên 1.0.0. | **Nâng phiên bản** lên 1.0.0. |
| `docs/test-cases.md` | **Đã tốt** | - Phiên bản 0.3 (dòng 3) — cần 1.0.0. <br>- Có test case cho Sentinel-2 (TC-S2-01..14), bao gồm tide fallback, EE key, tải file whitelist. <br>- Cần nâng phiên bản lên 1.0.0. | **Nâng phiên bản** lên 1.0.0. |
| `docs/test-plan.md` | **Cần cập nhật lên v1.0.0** | - Đúng/sai: **Sai** về phiên bản và phạm vi so với bản 1.0.0. <br>- Phiên bản cũ 0.2, ngày 2026-11-10 (dòng 5, 6). <br>- Mục 2 (dòng 19): ghi "Ngoài phạm vi bản này: TBU, Sentinel-2/Earth Engine, danh mục và ranh giới tỉnh/huyện" — sai, Sentinel-2 và danh mục tỉnh/huyện đã có trong mã nguồn và được kiểm thử tự động. <br>- Mục 4 (dòng 42): baseline ghi "92 passed" — lỗi thời, hiện tại toàn repo có 202 tests (162 tests trong `tests_cds/` + 40 tests trong `client/`). <br>- Thiếu kiểm thử cho chính sách lưu 30 ngày / hết hạn 7 ngày (`saved_at`). | **Cập nhật lên 1.0.0**: đưa Sentinel-2, danh mục tỉnh/huyện và chính sách lưu trữ vào phạm vi; cập nhật baseline 202 tests; gỡ bỏ tên đơn vị nhận. |
| `docs/ci.md` | **Cần cập nhật lên v1.0.0** | - Đúng/sai: **Đúng cơ bản về luồng, nhưng cũ về phiên bản và thiếu route mới**. <br>- Phiên bản 0.2, ngày 2026-11-11 (dòng 3). <br>- Dòng 3: ghi "Workflow chưa chạy trên GitHub" — cần cập nhật trạng thái hoạt động thực tế. <br>- Mục 2 (dòng 39): bước `api-contract` ghi kiểm tra 12 đường dẫn API — hiện API đã bổ sung các endpoint Sentinel-2 (`/api/sentinel2/aoi`, `/api/sentinel2/pair`, `/api/sentinel2/scene-image`) và endpoint lưu việc (`/api/jobs/{id}/save`). <br>- Quy trình CI có 6 jobs (`lint`, `unit` Ubuntu/Windows, `integration` PostGIS, `security` gitleaks/pip-audit, `api-contract`, `build`). Thiếu bước kiểm thử build Docker image (`docker compose build`). | **Cập nhật lên 1.0.0**: bổ sung danh sách endpoint mới trong `api-contract` và thêm khuyến nghị test Docker trong CI. |
| `docs/adr/*.md` | **Đã tốt** | 13 ADR (0001..0013) ghi lại quyết định kiến trúc. ADR-0012 ghi gỡ QGIS. Cần giữ. | **Giữ nguyên**. |
| `docs/huong-dan-dang-nhap-gee.md` | **Lỗi thời / Cần thay** | Hướng dẫn dùng OSGeo4W/QGIS để đăng nhập EE — sản phẩm 1.0 dùng upload JSON qua web Profile. | **Thay bằng tài liệu cấu hình EE cho Web** (upload JSON, mã hóa, HTTP 409). |
| `docs/flycam-nhan-dien.md`, `flycam-huan-luyen.md` | **Giữ lại & Đồng bộ** | - Đúng/sai: **Đúng** với hiện trạng mã nguồn bản 1.0.0. <br>- `flycam-nhan-dien.md`: Khảo sát ngày 2026-11-10 (dòng 3). Mục 1 (dòng 7) nêu rõ sự chênh lệch với ADR-0010 (nhận diện/đếm tán trên từng ảnh độc lập thay vì so hai ảnh theo pixel). Mô tả chính xác thuật toán cổ điển ExG + Otsu + đỉnh xanh + watershed trong `cds/flycam/phan_tich.py`. Dòng 64: số liệu benchmark chưa so với đếm tay thực tế (do chưa có nhãn). <br>- `flycam-huan-luyen.md`: Khớp hoàn toàn với công cụ gán nhãn `tools/gan_nhan/index.html` và script `tools/kaggle/huan_luyen.py`, cùng các biến môi trường cấu hình ONNX Runtime (`CDS_FLYCAM_MODEL`, `CDS_FLYCAM_CONF`) trong `cds/flycam/phat_hien.py`. Dòng 5 lưu ý quan trọng về giấy phép AGPL-3.0 của Ultralytics YOLO11 cần cân nhắc khi bàn giao công khai. | **Giữ cả hai tài liệu**: nâng phiên bản lên 1.0.0, đồng bộ thuật ngữ vào `docs/thuat-toan.md`, nhấn mạnh điều kiện pháp lý về giấy phép AGPL của mô hình YOLO. |
| `docs/dac-ta-uav-flycam.md` | **Rất tốt / Cần bổ sung Sentinel-2 & Lưu trữ** | - Đúng/sai: **Đúng kỹ thuật cho UAV/Flycam, nhưng thiếu Sentinel-2 và chính sách lưu mới**. <br>- Tài liệu đặc tả 299 dòng rất kỹ thuật và chuẩn xác cho thuật toán UAV (`cds/algorithm/`) và Flycam (`cds/flycam/`), gồm các bước chuẩn hóa, tạo lưới, đăng ký hình học, bù lệch, khử bóng và bảng tham số mặc định (dòng 79-153). <br>- Dòng 37: mới chỉ ghi "Việc đã lưu trữ được giữ bảy ngày (ARCHIVE_DAYS)" — thiếu quy định lưu 30 ngày (`saved_at`) và tự xóa sau 7 ngày kể từ khi hoàn thành. <br>- Thiếu hoàn toàn đặc tả giải thuật Sentinel-2 (lọc mây AOI, chọn cặp cảnh cùng thời điểm/cùng pha triều, triều dự phòng, phân loại biến động và xuất vector GeoJSON/GPKG/SHP). | **Giữ lại làm tài liệu nòng cốt**: bổ sung phần thuật toán Sentinel-2 và cập nhật chính sách lưu trữ 30/7 ngày để hợp nhất thành `docs/thuat-toan.md` trong bộ tài liệu bàn giao. |
| `docs/public-release-plan.md` | **Lỗi thời / Đề xuất xóa** | - Đúng/sai: **Sai và lỗi thời hoàn toàn so với bản 1.0.0**. <br>- Kế hoạch lập ngày 2026-11-10 (dòng 5) với trạng thái "chưa thực hiện bước nào" (dòng 6). <br>- Mục 1 (dòng 15, 89): ghi "Để trống cho thầy phát triển: Sentinel-2" — sai, Sentinel-2 đã được phát triển hoàn thiện trong repo. <br>- Mục 1 (dòng 17): ghi "Chưa làm trong bản demo: flycam, ảnh hệ độ, đổi mật khẩu, danh mục tỉnh huyện" — sai, toàn bộ các tính năng này đã có và chạy tốt. <br>- Mục 3 (dòng 33-48): 12 khúc mắc kỹ thuật (web VPS, đổi mật khẩu, rate limit, CI postgres, HTTPS Caddy, tỉnh huyện) hầu hết đã được giải quyết xong. <br>- Chứa nhiều tham chiếu trực tiếp đến tên đơn vị nhận (TBU) tại các mục 1, 2, 5, 6 (hơn 100 lần nhắc). | **Xóa bỏ khỏi repo bàn giao** (hoặc lưu trữ riêng làm lịch sử nội bộ), vì đây là kế hoạch chuyển đổi trung gian đã hoàn thành. |
| `docs/release-notes/1.0.0.md` | **Đã đọc / Cần cập nhật** | Bản dự thảo, trạng thái "Dự thảo, chưa phát hành" (dòng 5). Mã gói 0.2.0 (dòng 6) — cần 1.0.0. Ghi "Sentinel-2/Earth Engine" ngoài phạm vi (dòng 39) — sai, Sentinel-2 đã có. "Flycam chưa được kiểm chứng" (dòng 58) — đúng. Cần cập nhật phiên bản, sửa phạm vi Sentinel-2. | **Cập nhật lên 1.0.0**, sửa phạm vi Sentinel-2, cập nhật số liệu benchmark. |
| `docs/chuc-nang-web.md` | **Đã đọc / Cần cập nhật** | Ngày 11/11/2026. Sentinel-2: tự chọn cảnh/ngưỡng mây "Chưa có" (dòng 30-31) — thực tế có ngưỡng mây, tide fallback (commit Atlas). Sentinel-2 tải SHP/KML/KMZ "Chưa có" (dòng 55) — thực tế Atlas commit xuất GPKG/SHP/KML. Hồ sơ EE: "Đang làm" (dòng 66) — backend xong (commit Raz/Atlas). Cần cập nhật trạng thái thực tế. | **Cập nhật** trạng thái Sentinel-2, EE key, xuất file. |
| `docs/sentinel2-web-feature-review.md` | **Đã đọc / Cần cập nhật** | Ngày 11/11/2026. Thiếu: tự chọn cặp cảnh theo ngày mục tiêu (dòng 26), lọc mây AOI (dòng 27), chọn năm trước tự động (dòng 28), lọc triều (dòng 28), mô hình 0-1 (dòng 31), Google Maps (dòng 33), tải SHP/KML (dòng 34), thông tin triều (dòng 35). Đề xuất 7 mục (dòng 47-53) cần thầy chốt. Cần cập nhật trạng thái thực tế (tide fallback, ngưỡng mây 20%). | **Cập nhật** trạng thái thực tế, ghi rõ các quyết định chờ thầy. |

---

## 2. Đối chiếu Mã nguồn — Tài liệu (Các mảng then chốt)

| Mảng | Mã nguồn | Tài liệu hiện tại | Ghi chú |
|---|---|---|---|
| **Sentinel-2 chọn cặp cảnh** | `cds/sentinel2/chon_canh.py` (tide fallback, tide_percentile trên ±60 ngày, cap end_date hôm nay+13) | `srs.md` dòng 64, `api-specification.md` thiếu trường fallback | Cần bổ sung trường `tide_rule_met`, `fallback`, `warnings`, `tide_percentile`, `tide_level_m` trong API spec. |
| **Tide fallback** | `chon_canh.py` hàm `_tide_qualified_candidates` trả `tide_rule_met`, `fallback`, `warnings` | `api-specification.md` thiếu | Bổ sung vào API spec. |
| **Khóa EE per-user** | `cds/secrets.py` (mã hóa Fernet+HKDF, `UnreadableSecretError`), `cds/app.py` (HTTP 409, `unreadable: true`) | `srs.md` dòng 64, `api-specification.md` thiếu HTTP 409 | Cập nhật SRS, API spec: thêm HTTP 409, cờ `unreadable: true` trên `GET /api/profile/earth-engine`. |
| **Lưu trữ 7 ngày / Archive** | `cds/worker.py` (worker dọn `in/` khi done, `archived_at` flag), `cds/app.py` (xóa sau 7 ngày) | `trang-thai-du-an.md` dòng 59: "xóa hàng loạt... chưa có" — cần cập nhật | Cập nhật mô tả archive: ẩn, worker bỏ qua, xóa sau 7 ngày. |
| **Chạy nền / Worker** | `cds/worker.py` (spawn, SKIP LOCKED, 120 phút timeout, traceback) | `sad.md` dòng 70-76 — đúng cơ bản | Cần ghi rõ timeout 120 phút, restart job khi worker chết. |
| **Tỉnh/Huyện API** | `cds/app.py` endpoints `/api/regions/provinces`, `/districts`, `cds/data/provinces.json` (63 tỉnh, 696 huyện) | `trang-thai-du-an.md` dòng 18: "không thuộc phạm vi" — sai | Cập nhật: API đã có, dữ liệu GSO 63 tỉnh/696 huyện. |
| **Xuất CSV/SHP/GPKG** | `cds/sentinel2/vector.py` (GPKG, SHP, CSV, TXT, KML, KMZ), `cds/flycam/phan_tich.py` (CSV, SHP, ZIP) | `srs.md` dòng 64, `api-specification.md` thiếu GPKG | Bổ sung GPKG vào API spec. |
| **QGIS plugin mentions** | Đã xóa `ndvi_change/`, `tests/`, `installer/`, `docker/`, `scripts/package.py`, `sentinel2/` root, `PLAN.md` | `README.md` dòng 7, 83 vẫn nhắc QGIS; `sad.md` dòng 55 "không có mô-đun QGIS" đúng; `docs/huong-dan-dang-nhap-gee.md` lỗi thời | Xóa nhắc QGIS khỏi README, thay `huong-dan-dang-nhap-gee.md` bằng tài liệu EE Web. |

---

## 3. Các tệp thừa / cũ cần xóa (Đã xác nhận bởi Atlas)

| Tệp / Thư mục | Lý do | Hành động |
|---|---|---|
| `ndvi_change/` | Plugin QGIS cũ, tag `v0.1.2` | **Còn, sẽ xóa ở giai đoạn 2** |
| `tests/` | Test QGIS cũ | **Còn, sẽ xóa ở giai đoạn 2** |
| `installer/` | Script cài QGIS Windows | **Còn, sẽ xóa ở giai đoạn 2** |
| `docker/` | Script test QGIS Docker | **Còn, sẽ xóa ở giai đoạn 2** |
| `scripts/package.py` | Đóng gói plugin QGIS | **Còn, sẽ xóa ở giai đoạn 2** (giữ `scripts/deploy-vps.ps1`) |
| `sentinel2/` (root) | Dữ liệu thô `mau_S2/` 103 MB | **Trong `.gitignore`, không thuộc repo** (lưu nội bộ) |
| `tmp/` | 603 tệp, 2.5 GB rác | Dọn sạch khi đóng gói |
| `PLAN.md` | Kế hoạch cũ, lỗi thời | Xóa (lưu lịch sử riêng) |
| `docs/huong-dan-dang-nhap-gee.md` | Hướng dẫn QGIS/OSGeo4W | Thay bằng tài liệu EE Web |

---

## 3. Đề xuất Cấu trúc Repo Đích (Tóm tắt từ Atlas)

```
change-detection-system/
├── .github/workflows/ci.yml
├── cds/                    # Gói Python chính
│   ├── algorithm/          # UAV
│   ├── flycam/             # Flycam
│   ├── sentinel2/          # Sentinel-2 (data/, aoi_file.py, chon_canh.py, pipeline.py, vector.py, errors.py)
│   ├── data/               # provinces.json (63 tỉnh)
│   ├── app.py, cli.py, db.py, worker.py, secrets.py, algorithm.py, __init__.py
├── web/                    # SPA (css/, js/, vendor/, index.html)
├── client/                 # CLI client (cds_client.py, README.md)
├── tests_cds/              # 200 tests (bao gồm test_cds_client.py)
├── docs/                   # Tài liệu bàn giao hoàn chỉnh
│   ├── ban-giao/
│   ├── cai-dat.md, nguoi-dung.md, quan-tri.md, phat-trien.md, van-hanh.md, thuat-toan.md, bao-mat.md, du-lieu-va-ban-quyen.md
├── Dockerfile, docker-compose.yml, docker-compose.local.yml
├── .env.example, .dockerignore, .gitignore
├── pyproject.toml (version 1.0.0, mô tả tiếng Việt)
├── uv.lock
├── NOTICE
└── README.md               # Viết lại cho v1.0.0
```

---

## 4. Kết luận & Đề xuất

1. **Tài liệu cần viết lại hoàn toàn:** `README.md` (cho v1.0.0), `docs/huong-dan-dang-nhap-gee.md` → tài liệu EE Web.
2. **Tài liệu cần cập nhật phiên bản & nội dung:** `docs/srs.md`, `docs/sad.md`, `docs/trang-thai-du-an.md`, `docs/api-specification.md`, `docs/runbook.md`, `docs/trien-khai-vps.md`, `docs/security.md`, `docs/test-cases.md`, `docs/test-plan.md`, `docs/ci.md`, `docs/flycam-*.md`, `docs/release-notes/1.0.0.md`, `docs/chuc-nang-web.md`, `docs/sentinel2-web-feature-review.md`.
3. **Cần xóa:** `PLAN.md`, `docs/huong-dan-dang-nhap-gee.md` (thay bằng EE Web), các thư mục thừa đã liệt kê.
4. **Cần bổ sung tài liệu mới:** `docs/cai-dat.md`, `docs/nguoi-dung.md`, `docs/quan-tri.md`, `docs/phat-trien.md`, `docs/van-hanh.md`, `docs/thuat-toan.md`, `docs/bao-mat.md`, `docs/du-lieu-va-ban-quyen.md`, `NOTICE`, `.env.example`, `docker-compose.local.yml`.
5. **Cập nhật `pyproject.toml`:** version `1.0.0`, mô tả tiếng Việt, `testpaths = ["tests_cds", "client"]`, cân nhắc đưa `earthengine-api`, `onnxruntime` vào deps chính.

---

**File báo cáo:** `docs/ban-giao/kiem-ke-yue.md`  
**Người thực hiện:** Yue (Fullstack Specialist)  
**Ngày:** 2026-11-14

---

## 5. Các tham chiếu "TBU" cần gỡ ở Giai đoạn 3

Dựa trên `public-release-plan.md` (mục 6) và rà soát tài liệu:

| Tệp | Số lần nhắc TBU | Việc cần làm ở Giai đoạn 3 |
|---|---|---|
| `PLAN.md` | 25 | Không đưa sang. Phần khảo sát TBU (§10) chứa địa chỉ và cấu trúc API nội bộ. Viết lại kế hoạch ngắn cho dự án mới. |
| `docs/adr/0005-tai-khoan-rieng-lien-ket-tbu.md` | 12 | Viết lại thành "Tài khoản riêng cấp bằng CLI", bỏ phần liên kết TBU. |
| `docs/adr/0006-trien-khai-subdomain.md` | 7 | Thay bằng ADR triển khai Docker, HTTPS. |
| `docs/adr/0013-tbu-doc-api.md` | 4 | Xóa hoàn toàn. |
| `docs/srs.md` | 39 | Bỏ yêu cầu liên quan TBU. Đánh số lại. |
| `docs/sad.md` | 28 | Bỏ khối tích hợp TBU khỏi sơ đồ. |
| `docs/security.md` | 28 | Bỏ rủi ro, kiểm thử TBU. Giữ phần mật khẩu, tệp, tài khoản. |
| `docs/api-specification.md` | 18 | Bỏ `auth/tbu/*` và `tbu_link`. |
| `docs/test-cases.md`, `erd.md`, `runbook.md`, `release-notes`, `test-plan.md`, `ci.md`, các ADR khác | 1 đến 11 | Rà từng dòng, gỡ tham chiếu TBU. |
| Sentinel-2 | 40 chỗ | SAI HƯỚNG, Evita đính chính: Sentinel-2 đã được triển khai đầy đủ trong bản 1.0.0. Phải viết lại các chỗ này thành mô tả tính năng có thật, không "để trống". |

**Quy tắc:** Tài liệu mô tả cái **có**, không mô tả kế hoạch cũ. Phần nào đã bỏ thì xóa hẳn, không để lại chú thích "đã bỏ TBU".

---

## 6. Thông tin cá nhân / riêng tư trong tài liệu cần xóa trước bàn giao

Rà soát toàn bộ `docs/` và `README.md`:

| Loại thông tin | Ví dụ tìm thấy | Xử lý |
|---|---|---|
| Tên người dùng / tài khoản | `Administrator`, `quantri`, `nguyenvana`, `tb8cc72121c`, `t15e2caf9e9`, `t02bc6491c9` | Thay bằng placeholder: `<username>`, `<admin_user>`, v.v. |
| Email cá nhân | (địa chỉ email tác giả ảnh nền) | Chỉ ghi tên tác giả, giấy phép và nguồn, **không ghi email**. |
| Địa chỉ IP / máy chủ | (địa chỉ IP máy chủ riêng), `localhost:5432`, `127.0.0.1:8765` | Thay bằng `<VPS_IP>`, `<DB_HOST>`, `<APP_HOST>` hoặc ghi "cấu hình theo môi trường". |
| Mật khẩu / khóa | `VPS_PASSWORD`, `CDS_SECRETS_KEY`, `GOOGLE_APPLICATION_CREDENTIALS` path | Đảm bảo chỉ trong `.env.example` (template), **không** trong tài liệu. |
| Tên máy / đường dẫn cá nhân | `C:\cds\`, `D:\01-projects\`, `E:\chloris-lab\` | Thay bằng đường dẫn tương đối hoặc biến môi trường: `<REPO_ROOT>`, `<DATA_DIR>`. |
| Tên tài khoản VPS | `Administrator`, `cdsapp` | Ghi "tài khoản quản trị", "tài khoản dịch vụ hạn chế". |
| Tên người trong chat / ghi chú | "Boss", "thầy", "Evita", "Flowborn", "Atlas", v.v. | Thay bằng vai trò: "người duyệt", "kiến trúc sư", "backend lead", v.v. |

**Yêu cầu:** Trước khi đóng gói bàn giao, chạy grep trên toàn bộ `docs/` và `README.md` với các pattern trên để đảm bảo không còn thông tin nhạy cảm.

---

**File báo cáo:** `docs/ban-giao/kiem-ke-yue.md`  
**Người thực hiện:** Yue (Fullstack Specialist)  
**Ngày:** 2026-11-14