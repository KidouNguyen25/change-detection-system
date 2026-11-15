# Mục lục tài liệu kỹ thuật - Change Detection System (CDS)

Hệ thống tài liệu kỹ thuật, kiến trúc, thuật toán, hướng dẫn sử dụng và vận hành cho phiên bản **1.0.0**.

---

## 1. Cài đặt và Triển khai (Installation & Deployment)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[huong-dan-cai-dat.md](huong-dan-cai-dat.md)** | Quản trị viên, DevOps | Hướng dẫn cài đặt trọn gói hệ thống bằng Docker Compose (3 bước) hoặc cài đặt trực tiếp trên máy chủ với Python 3.12, `uv` và PostGIS. |
| **[huong-dan-quan-tri.md](huong-dan-quan-tri.md)** | Quản trị viên | Tài khoản, khóa API, khóa Earth Engine từng người, `CDS_SECRETS_KEY`, lưu việc 7/30 ngày, dung lượng, sự cố thường gặp. |
| **[trien-khai-vps.md](trien-khai-vps.md)** | DevOps, Quản trị hệ thống | Hướng dẫn triển khai chuẩn hóa trên Windows Server: Scheduled Task `CDSWeb`, tài khoản dịch vụ hạn chế `cdsapp`, Reverse Proxy HTTPS với Caddy và thiết lập tường lửa. |
| **[ci.md](ci.md)** | DevOps, Lập trình viên | Đặc tả quy trình CI/CD trên GitHub Actions với đầy đủ 6 jobs tự động: `lint`, `test` (216 tests), `security`, `api-contract`, `docker` và `build`. |

---

## 2. Vận hành và Quản trị hệ thống (Operations & Maintenance)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[van-hanh.md](van-hanh.md)** | Quản trị viên hệ thống | Giám sát container, endpoint `/api/health`, sao lưu và khôi phục nhị phân (`pg_dump` / `pg_restore`), quản trị đĩa và chính sách lưu trữ (Retention Policy). |
| **[runbook.md](runbook.md)** | Đội ngũ vận hành | Sổ tay xử lý sự cố thường gặp, hướng dẫn các lệnh CLI quản trị tài khoản, cấp phát khóa API và quy trình nghiệm thu bàn giao. |

---

## 3. Hướng dẫn người dùng và Giao diện Web (User Guides & UI)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[huong-dan-nguoi-dung.md](huong-dan-nguoi-dung.md)** | Người dùng cuối, Cán bộ phân tích | Hướng dẫn đăng nhập, nạp khóa Google Earth Engine, tạo và theo dõi các việc phân tích UAV, Flycam, Sentinel-2, xem và tải kết quả. |
| **[chuc-nang-web.md](chuc-nang-web.md)** | Người dùng, QA | Đặc tả chi tiết các màn hình giao diện Web SPA: Việc, Phân tích, Hồ sơ, bộ chọn ảnh xem trước và các thông báo trạng thái. |
| **[huong-dan-dang-nhap-gee.md](huong-dan-dang-nhap-gee.md)** | Người dùng Sentinel-2 | Hướng dẫn cách tạo khóa Service Account trên Google Cloud Console và nạp khóa bảo mật trực tiếp trên giao diện Web. |

---

## 4. Kiến trúc và Phát triển phần mềm (Architecture & Development)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[sad.md](sad.md)** | Kiến trúc sư, Lập trình viên | Tài liệu kiến trúc phần mềm (Software Architecture Document): mô hình Modular Monolith, phân tầng dịch vụ, hàng đợi Worker trên PostgreSQL. |
| **[srs.md](srs.md)** | Quản lý dự án, Phát triển | Đặc tả yêu cầu phần mềm (Software Requirements Specification) chi tiết về chức năng, phi chức năng và giao diện hệ thống. |
| **[erd.md](erd.md)** | Lập trình viên Backend, DBA | Mô hình thực thể liên kết (ERD) 6 bảng CSDL chuẩn, sơ đồ Mermaid, kiểu dữ liệu, quan hệ khóa ngoại và chỉ mục không gian PostGIS. |
| **[api-specification.md](api-specification.md)** | Phát triển Backend, Frontend, Tích hợp | Đặc tả chi tiết 20 endpoints RESTful theo chuẩn OpenAPI 3.1, cấu trúc request/response, mã lỗi HTTP và curl mẫu. |
| **[huong-dan-phat-trien.md](huong-dan-phat-trien.md)** | Lập trình viên | Hướng dẫn cấu trúc mã nguồn, thiết lập môi trường phát triển, chạy bộ test tự động, quy ước commit và hướng dẫn mở rộng tính năng mới. |

---

## 5. Thuật toán và Xử lý chuyên sâu (Algorithms & Core Processing)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[dac-ta-uav-flycam.md](dac-ta-uav-flycam.md)** | Chuyên gia thuật toán, GIS | Chi tiết giải thuật phân tích UAV 4 lớp biến động, chuẩn hóa bức xạ, đăng ký hình học, bảng tham số mặc định và thuật toán Flycam không tọa độ. |
| **[thuat-toan-sentinel2.md](thuat-toan-sentinel2.md)** | Chuyên gia viễn thám, GIS | Chi tiết thuật toán phân tích Sentinel-2 qua Google Earth Engine: lọc mây Cloud Score+ ($\ge 0.60$), lọc triều phân vị ($\le 30$) và phân loại Random Forest. |
| **[flycam-nhan-dien.md](flycam-nhan-dien.md)** | R&D, AI Engineers | Đặc tả mô hình nhận diện tán cây và mật độ xanh từ ảnh Flycam, phương pháp Watershed cổ điển và mô hình ONNX. |
| **[flycam-huan-luyen.md](flycam-huan-luyen.md)** | AI Engineers | Quy trình chuẩn bị dữ liệu, gán nhãn tán cây và huấn luyện mô hình YOLO11 phát hiện tán cây trên nền tảng Kaggle. |

---

## 6. Kiểm thử và An toàn thông tin (QA & Security)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[security.md](security.md)** | Chuyên viên bảo mật, DevOps | Mô hình mối đe dọa STRIDE, băm mật khẩu Argon2id, mã hóa khóa GEE per-user qua Fernet/HKDF, danh mục tệp cho phép tải về (whitelist). |
| **[test-plan.md](test-plan.md)** | QA Lead, Tester | Kế hoạch kiểm thử phần mềm tổng thể: mục tiêu, phạm vi, môi trường, dữ liệu mẫu và tiêu chí hoàn thành nghiệm thu bàn giao. |
| **[test-cases.md](test-cases.md)** | QA Engineers | Chi tiết ma trận 216 ca kiểm thử tự động đạt tỷ lệ 100% Pass trong bộ test suite `tests_cds/`. |

---

## 7. Bàn giao và Quản lý phiên bản (Handover & Releases)

| Tài liệu | Đối tượng | Mô tả nội dung |
|---|---|---|
| **[release-notes/1.0.0.md](release-notes/1.0.0.md)** | Mọi đối tượng | Ghi chú phát hành phiên bản 1.0.0: danh mục tính năng hoàn thiện, bộ công cụ CLI và hướng dẫn nâng cấp. |
| **[trang-thai-du-an.md](trang-thai-du-an.md)** | Ban chỉ đạo, Quản lý | Báo cáo hiện trạng các tính năng cốt lõi và kết quả kiểm chứng kỹ thuật thực tế của phiên bản 1.0.0. |
| **[ban-giao/rui-ro-va-han-che.md](ban-giao/rui-ro-va-han-che.md)** | Đơn vị tiếp nhận, Vận hành | Báo cáo các rủi ro kỹ thuật, hạn chế giải thuật đã biết và khuyến cáo an toàn khi triển khai bàn giao. |
| **[ban-giao/danh-muc-san-pham.md](ban-giao/danh-muc-san-pham.md)** | Đơn vị tiếp nhận | Danh mục chức năng, thành phần trong gói và chất lượng đã kiểm. |
| **[ban-giao/huong-dan-chuyen-giao.md](ban-giao/huong-dan-chuyen-giao.md)** | Đơn vị tiếp nhận | Chuyển tài khoản, khóa mã hóa, khóa Earth Engine, sao lưu, máy chủ. |
| **[ban-giao/viec-can-lam-tiep.md](ban-giao/viec-can-lam-tiep.md)** | Quản lý, Phát triển | Hướng phát triển và việc kiểm chứng còn lại. |
| **[ban-giao/nhat-ky-kiem-nghiem.md](ban-giao/nhat-ky-kiem-nghiem.md)** | Mọi đối tượng | Nhật ký dựng và kiểm tra trên bản clone sạch. |
| **[ban-giao/doi-chieu-nghiem-thu.md](ban-giao/doi-chieu-nghiem-thu.md)** | Quản lý | Đối chiếu từng tiêu chí nghiệm thu với bằng chứng. |
| **[du-lieu-va-ban-quyen.md](du-lieu-va-ban-quyen.md)** | Pháp chế, Quản lý | Danh mục dữ liệu mẫu đi kèm và tuyên bố bản quyền tác giả theo tệp `NOTICE`. |

---

## 8. Biên bản ghi nhận quyết định kiến trúc (ADR)

Tổng hợp toàn bộ các quyết định kiến trúc quan trọng từ giai đoạn thiết kế đến hoàn thiện:

- **[adr/README.md](adr/README.md)**: Danh mục và trạng thái các quyết định kiến trúc.
  - [ADR-0001](adr/0001-modular-monolith.md): Modular Monolith, chạy theo vai trò.
  - [ADR-0002](adr/0002-fastapi.md): Dùng FastAPI thay thế `http.server`.
  - [ADR-0003](adr/0003-postgis.md): Dùng PostgreSQL có extension PostGIS.
  - [ADR-0004](adr/0004-hang-doi-trong-postgresql.md): Hàng đợi công việc đặt trong PostgreSQL.
  - [ADR-0005](adr/0005-quan-ly-tai-khoan-noi-bo.md): Quản lý tài khoản nội bộ độc lập, bảo mật cao.
  - [ADR-0006](adr/0006-trien-khai-subdomain.md): Triển khai độc lập trong container hoặc máy chủ riêng.
  - [ADR-0007](adr/0007-ngon-ngu-api.md): API tiếng Anh, tên mã nội bộ tiếng Việt.
  - [ADR-0008](adr/0008-go-qgis.md): Gỡ bỏ QGIS, sử dụng các thư viện Python chuyên biệt (rasterio, shapely).
  - [ADR-0009](adr/0009-phan-lop-bien-dong.md): Phân loại 4 lớp biến động bề mặt đất.
  - [ADR-0010](adr/0010-flycam-khong-toa-do.md): Xử lý ảnh Flycam không tọa độ theo pixel.
  - [ADR-0011](adr/0011-sentinel2-earth-engine.md): Tích hợp ảnh vệ tinh Sentinel-2 qua Google Earth Engine.
  - [ADR-0012](adr/0012-go-plugin-qgis.md): Gỡ bỏ plugin QGIS cũ khỏi kho mã nguồn.
  - [ADR-0013](adr/0013-tich-hop-pull-api.md): Mô hình tích hợp ngoại vi chủ động đọc qua REST API (Pull model).
