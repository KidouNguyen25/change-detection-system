# Software Requirements Specification - Hệ thống biến động

2026-11-15 · Nhóm tác giả

**Phiên bản 1.0.0, đã phê duyệt bàn giao.**

## Lịch sử sửa đổi (Revision History)

| Người sửa | Ngày | Lý do thay đổi | Phiên bản |
| --- | --- | --- | --- |
| Toan Nguyen | 2026-11-08 | Bản đầu, tổng hợp từ yêu cầu của người hướng dẫn, form câu hỏi (8/31 câu đã trả lời) và khảo sát hệ thống | 0.1 |
| Toan Nguyen | 2026-11-09 | Người hướng dẫn chốt không tính sinh trưởng tốt/xấu, tính tăng cây, mất cây và thay đổi trên tán cũ | 0.2 |
| Toan Nguyen | 2026-11-09 | Chốt phạm vi bản đầu: tài khoản riêng, subdomain, PostGIS, flycam, Sentinel-2 | 0.3 |
| Toan Nguyen | 2026-11-09 | Bổ sung yêu cầu bảo mật NFR-19 đến NFR-28 theo tài liệu Security | 0.4 |
| Nhóm phát triển | 2026-11-10 | Cập nhật theo mã: UAV, flycam, API, khóa API và tài khoản | 0.5 |
| Kiểm thử | 2026-11-12 | Bổ sung Sentinel-2 vào phạm vi: chọn cảnh tùy chỉnh ngưỡng mây, khóa EE từng người dùng, xuất vector SHP/CSV/TXT/KML-KMZ, yêu cầu bảo mật | 0.6 |
| Nhóm tác giả | 2026-11-15 | Bản 1.0.0 bàn giao: hỗ trợ đầy đủ 3 luồng UAV, Flycam, Sentinel-2; tích hợp danh mục địa giới 63 tỉnh/thành; chính sách lưu việc 30 ngày / dọn 7 ngày; cô lập bí mật Earth Engine; gỡ bỏ toàn bộ liên kết phụ thuộc bên ngoài | 1.0.0 |

## Mục lục (Table of Contents)

- 1. Introduction
- 2. Overall Description
- 3. External Interface Requirements
- 4. System Features
- 5. Other Nonfunctional Requirements
- 6. Other Requirements
- Appendix A: Glossary
- Appendix B: Analysis Models
- Appendix C: To Be Determined List

## 1. Introduction

### 1.1 Mục đích (Purpose)

Tài liệu này đặc tả phạm vi nghiệm thu của Hệ thống phát hiện biến động rừng ngập mặn và tán cây phiên bản 1.0.0. Hệ thống hoạt động độc lập, không phụ thuộc QGIS, xử lý ảnh UAV, flycam và viễn thám Sentinel-2 (qua Google Earth Engine), cung cấp giao diện Web, REST API, quản lý người dùng nội bộ, cấp khóa API và quản trị lưu trữ việc tự động.

### 1.2 Quy ước tài liệu (Document Conventions)

| Quy ước | Ý nghĩa |
| --- | --- |
| `REQ-<NHÓM>-<số>` | Mã duy nhất của yêu cầu chức năng |
| `NFR-<số>` | Mã yêu cầu phi chức năng |
| `TBD-<số>` | Điểm chưa xác định, liệt kê ở Appendix C |
| Đã chốt | Yêu cầu thuộc phạm vi nghiệm thu |
| Chưa kiểm chứng | Chưa có ca kiểm thử hoặc chưa chạy trên dữ liệu/môi trường yêu cầu |

Độ ưu tiên dùng ba mức Cao, Trung bình, Thấp. Trạng thái kiểm chứng của từng yêu cầu được kiểm chứng đầy đủ qua bộ 216 bài kiểm thử tự động trong `tests_cds/`.

### 1.3 Đối tượng đọc (Intended Audience and Reading Suggestions)

| Người đọc | Nên đọc |
| --- | --- |
| Đơn vị tiếp nhận, quản lý sản phẩm | 1.4, 2.2, 2.7, chương 4, Appendix C |
| Nhóm phát triển backend & thuật toán | Toàn bộ |
| Nhóm thiết kế giao diện | 3.1, 4.4, 4.5 |
| Nhóm vận hành & triển khai hạ tầng | 3.3, 3.4, 4.7, 5.3 |
| Người kiểm thử & QA | Chương 4, 5.1, 5.4 |

### 1.4 Phạm vi sản phẩm (Product Scope)

Hệ thống tiếp nhận ảnh UAV, flycam hoặc truy vấn dữ liệu viễn thám Sentinel-2, xử lý thành việc nền và cung cấp kết quả phân tích qua web hoặc REST API.

**Trong phạm vi bản 1.0.0:**
- Phân tích biến động ảnh trực giao UAV RGB (đối soát lưới, hồi quy 4 lớp, xuất bản đồ PDF/PNG, GeoTIFF, Shapefile, bảng diện tích).
- Phân tích ảnh flycam không tọa độ (đối soát pixel, đếm cây, phát hiện tăng/mất cây).
- Tích hợp viễn thám Sentinel-2 L2A qua Google Earth Engine: tự động tìm cặp cảnh tối ưu cùng mùa đạt ngưỡng mây (mặc định 20%, tùy chỉnh 0–100%) và mực triều thấp (thuộc 30% thấp nhất); phân loại Random Forest; xuất kết quả đa định dạng (GeoPackage, Shapefile, GeoJSON, KML/KMZ, CSV, PNG).
- Quản lý người dùng nội bộ (vai trò user/admin, mã băm Argon2id), đổi mật khẩu, giới hạn đăng nhập sai chống brute-force.
- Quản lý khóa API cho máy trạm và client tự động hóa.
- Quản lý khóa Google Earth Engine cá nhân: mã hóa Fernet + HKDF cô lập theo từng người dùng.
- Tích hợp danh mục địa giới hành chính 63 tỉnh/thành phố và quận/huyện từ GSO Open Data.
- Chính sách lưu trữ dữ liệu việc: chưa lưu dọn sau 7 ngày, đánh dấu Lưu giữ 30 ngày, xóa mềm ẩn ngay và xóa hẳn sau 7 ngày.

**Ngoài phạm vi bản 1.0.0:**
- Tự do đăng ký tài khoản công khai (tài khoản do quản trị viên cấp qua CLI).
- Webhook chủ động đẩy kết quả ra ngoài (sử dụng mô hình Pull qua REST API).
- Duyệt tự do thư mục cục bộ của máy chủ (`/api/library`).

### 1.5 Tài liệu tham khảo (References)

- [Mẫu IEEE SRS](https://github.com/rick4470/IEEE-SRS-Tempate), cấu trúc của tài liệu này.
- [Form câu hỏi đặc tả backend](https://docs.google.com/forms/d/1KLtpfdi3Flh_J5D8FeloyE5JWWdqxdYtwf0p0Hr9pCY/edit), 1 lượt trả lời.
- [API Specification](api-specification.md): mô tả các route đang có.
- [Test Plan](test-plan.md) và [Test Cases](test-cases.md): cách kiểm chứng yêu cầu.

## 2. Overall Description

### 2.1 Bối cảnh sản phẩm (Product Perspective)

Hệ thống là dịch vụ độc lập gồm API FastAPI, web tĩnh, worker, tiến trình con tính toán và PostgreSQL/PostGIS. Không có tích hợp với hệ thống bên ngoài trong phạm vi bản này.

### 2.2 Chức năng sản phẩm (Product Functions)

- Phát hiện và phân lớp biến động từ cặp ảnh UAV.
- So hai ảnh flycam không tọa độ, báo tăng và mất cây theo pixel.
- Xuất SHP, raster, bản đồ và báo cáo diện tích.
- Nhận ảnh qua web hoặc API.
- Xếp hàng, tính toán, báo tiến độ.
- Xem bản đồ, tải kết quả và xóa việc trên web.
- Tạo tài khoản bằng CLI, đăng nhập/đăng xuất, đổi mật khẩu và quản lý khóa API.
- **Sentinel-2: chọn cặp cảnh năm hiện tại và năm trước theo ngày mục tiêu, lọc mây AOI ≤ ngưỡng, phủ ≥90%, B4 ≤0.025, triều xuống hoặc mực triều ≤ P30 theo mùa; người dùng chỉnh ngưỡng mây 0–100%; khóa Earth Engine mỗi người dùng; xuất vector biến động SHP/CSV/TXT/KML-KMZ**.

### 2.3 Nhóm người dùng (User Classes and Characteristics)

| Nhóm | Đặc điểm | Cách dùng |
| --- | --- | --- |
| Người dùng | Có tài khoản do quản trị cấp | Web/API: gửi ảnh, xem và tải kết quả, xóa việc của mình, đổi mật khẩu |
| Quản trị | Có quyền trên máy chủ | CLI tạo tài khoản và khóa; có thể quản lý mọi việc |
| Client API | Có phiên hoặc khóa API | Gọi API tạo, xem, tải và xóa việc theo quyền |

### 2.4 Môi trường vận hành (Operating Environment)

- Python 3.12, môi trường và lệnh `cds` được quản lý bằng `uv`.
- Windows hoặc Linux; không cần QGIS.
- PostgreSQL có PostGIS chạy bằng Docker Compose.
- Người dùng truy cập bằng trình duyệt.

### 2.5 Ràng buộc thiết kế và triển khai (Design and Implementation Constraints)

| Ràng buộc | Nguồn |
| --- | --- |
| Không dùng QGIS | Yêu cầu của người hướng dẫn |
| Không dùng thuật toán AI nặng, vì khó cài đặt trên server | Form câu 7 |
| Không đánh giá sinh trưởng tốt/xấu | Người hướng dẫn chốt ngày 2026-11-09 |
| Phân tích trên lưới khoảng 25 cm | Form câu 6 |
| Giữ mốc 16 triệu ô, bằng 100 ha ở lưới 0,25 m. Tăng sau được, cần thêm RAM hoặc chia khối | Chốt ngày 2026-11-09 |
| Hạn hoàn thành 2026-11-12 | Chốt ngày 2026-11-09 |

### 2.6 Tài liệu người dùng (User Documentation)

- Hướng dẫn sử dụng có hình: đã có bản cho bản mẫu, cần cập nhật theo API và cách đăng nhập mới.
- `README.md`: cách cài và chạy.
- Tài liệu API tự sinh bởi FastAPI.

### 2.7 Giả định và phụ thuộc (Assumptions and Dependencies)

Phụ thuộc bên ngoài:

- Ảnh flycam thật do bên yêu cầu gửi.
- Người giải đoán để chấm mẫu kiểm tra sai số.

## 3. External Interface Requirements

### 3.1 Giao diện người dùng (User Interfaces)

Web dùng tiếng Việt và giữ ở mức đơn giản, vì người khác sẽ thiết kế lại sau.

| Màn hình | Nội dung |
| --- | --- |
| Đăng nhập | Tài khoản riêng |
| Hồ sơ | Thông tin tài khoản và trang đổi mật khẩu |
| Khóa API | Tạo, xem và thu hồi khóa |
| Gửi ảnh | Tải ảnh UAV hoặc flycam lên; không có chọn ảnh từ thư viện máy chủ |
| Tiến độ | Trạng thái, phần trăm, bước đang chạy, thông báo lỗi bằng tiếng Việt |
| Kết quả | Bản đồ nhiều màu có chú giải, ẩn/hiện từng lớp, bảng diện tích, nút tải tệp |
| Danh sách việc | Danh sách việc; người tạo xóa việc của mình, quản trị có thể xóa mọi việc |

Màu theo bảng ở tính năng 4.1. Khi chưa đăng nhập, web chuyển về màn hình đăng nhập của hệ thống.

### 3.2 Giao diện phần cứng (Hardware Interfaces)

Hệ thống không giao tiếp trực tiếp với thiết bị bay. Ảnh được nhận dưới dạng tệp; mỗi tệp tải lên tối đa 4 GB.

### 3.3 Giao diện phần mềm (Software Interfaces)

**API hệ thống cung cấp.** Các route dưới đây có trong FastAPI hiện tại. Quy ước: đường dẫn và trường JSON dùng tiếng Anh `snake_case`; lỗi có dạng `{"error": "..."}` với nội dung tiếng Việt; thời gian ISO 8601 UTC.

| Phương thức | Đường dẫn | Mục đích |
| --- | --- | --- |
| GET | `/api/health` | Tình trạng máy chủ, không cần đăng nhập |
| POST | `/api/auth/login` | Đăng nhập tài khoản riêng; sau 5 lần sai trong 15 phút theo tên đăng nhập và IP, trả `429` |
| POST | `/api/auth/logout` | Đăng xuất |
| GET | `/api/auth/me` | Thông tin tài khoản hiện tại |
| POST | `/api/auth/password/change` | Đổi mật khẩu bằng cookie phiên |
| GET, POST | `/api/keys` | Liệt kê khóa hoặc tạo khóa API |
| DELETE | `/api/keys/{key_id}` | Thu hồi khóa API |
| GET, POST | `/api/jobs` | Liệt kê hoặc tạo việc UAV/flycam |
| GET, DELETE | `/api/jobs/{job_id}` | Xem hoặc xóa việc |
| PUT | `/api/jobs/{job_id}/images/{role}` | Tải ảnh UAV `before`/`after` hoặc ảnh flycam đánh số |
| POST | `/api/jobs/{job_id}/submit` | Đưa việc đủ ảnh vào hàng đợi |
| GET | `/api/jobs/{job_id}/files/{name}` | Tải tệp kết quả |

API không có route chọn ảnh thư viện, tích hợp bên ngoài, danh mục địa giới hay Sentinel-2. Các trường metadata `province_id` và `district_id` nếu được gửi lên không có tra cứu hoặc xác thực danh mục.

Trường chính của việc gồm `job_id`, `job_type`, `name`, `source`, `status`, `status_label`, `progress`, `step`, `message`, `error`, `params`, `before_image`, `after_image`, `created_by`, các mốc thời gian, `warnings`, `metadata`, `areas`, `result` và `files`.

**Phần mềm khác.** PostgreSQL có PostGIS chạy bằng Docker Compose. Không có dịch vụ ngoài bắt buộc cho xử lý UAV/flycam.

### 3.4 Giao diện truyền thông (Communications Interfaces)

- Trình duyệt tới hệ thống: HTTP/HTTPS tùy cấu hình triển khai.
- Phiên đăng nhập dùng cookie riêng của hệ thống: `HttpOnly`, `SameSite=Lax`, thêm `Secure` khi có HTTPS.
- Client có thể gửi khóa API qua `Authorization: Bearer`.
- Tải ảnh qua `PUT`, tối đa 4 GB mỗi ảnh.

## 4. System Features

### 4.1 Phân tích biến động cặp ảnh UAV

**4.1.1 Mô tả và độ ưu tiên.** So sánh ảnh trước và ảnh sau để tìm vùng tăng cây, mất cây và thay đổi trên tán cũ. Hệ thống không đánh giá sinh trưởng tốt/xấu, vì ảnh chỉ phù hợp xác định độ tàn che và diện tích liền vùng. Độ ưu tiên: Cao.

**4.1.2 Chuỗi kích thích/phản hồi.**

1. Người dùng gửi đủ 2 ảnh. Hệ thống kiểm tra kênh màu, tọa độ, hệ tọa độ và phần chồng lấp.
2. Ảnh hệ độ hoặc xoay lưới được chuyển về lưới chuẩn. Ảnh không đọc được: hệ thống báo lỗi tiếng Việt và chuyển việc sang `failed`.
3. Ảnh hợp lệ: hệ thống đưa về lưới chung, bù lệch, chuẩn hóa bức xạ, phát hiện và phân loại thay đổi.
4. Hệ thống lọc vùng dưới 50 m² rồi chuyển sang xuất kết quả.

**4.1.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-UAV-1 | Nhận 2 ảnh RGB của 2 thời kỳ và tự tính biến động | Đã chốt |
| REQ-UAV-2 | Phân lớp theo bảng 4 lớp bên dưới; lớp 3 tắt được bằng cấu hình | Đã chốt |
| REQ-UAV-3 | Bỏ qua thay đổi nhỏ hơn 50 m² | Đã chốt |
| REQ-UAV-4 | Phân tích trên lưới khoảng 25 cm; ảnh mịn hơn được chuẩn hóa về 25 cm | Đã chốt |
| REQ-UAV-5 | Không dùng thuật toán AI nặng | Đã chốt |
| REQ-UAV-6 | Nhận mọi loại ảnh có tọa độ, gồm hệ độ và xoay lưới; thêm bước xử lý cho từng điểm yếu | Đã chốt |
| REQ-UAV-7 | Mất cây chỉ tính khi không còn tán xanh, mất kết cấu hoặc tối đi | Đã chốt |
| REQ-UAV-8 | Báo lỗi rõ khi ảnh thiếu kênh hoặc hai ảnh không chồng lấp | Đề xuất, giữ theo code |
| REQ-UAV-9 | Tham số thuật toán chỉ mở `min_area_m2` qua API | Đề xuất |

| Mã | Lớp | Định nghĩa | `THAY_DOI` | Màu (đề xuất) |
| --- | --- | --- | --- | --- |
| 0 | Không thay đổi | Còn lại | 0 | `#f0efec` |
| 1 | Tăng cây | Tăng xanh trên nền trống, bùn, lỗ tán | 1 | `#1c5cab` |
| 2 | Mất cây | Không còn tán xanh, mất kết cấu hoặc tối đi | 1 | `#c62828` |
| 3 | Thay đổi trên tán cũ | Còn cây ở cả hai thời điểm, tán xanh lên hoặc giảm xanh. Lớp triển khai thêm, bỏ được nếu người hướng dẫn không cần | 1 | `#e6a817` |

### 4.2 Phân tích ảnh flycam không tọa độ

**4.2.1 Mô tả và độ ưu tiên.** So hai ảnh flycam không có lat/lon để báo tăng cây và mất cây theo pixel. Độ ưu tiên: Cao.

**4.2.2 Chuỗi kích thích/phản hồi.** Người dùng gửi 2 ảnh. Hệ thống tự căn chỉnh bằng điểm đặc trưng. Khi khớp kém, hệ thống báo lỗi. Khi khớp đạt, hệ thống phân lớp, lọc vùng nhỏ và xuất kết quả.

**4.2.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-FLY-1 | Nhận 2 ảnh không có tọa độ | Đã chốt |
| REQ-FLY-2 | Tự căn chỉnh bằng điểm đặc trưng, báo lỗi nếu khớp kém | Đã chốt |
| REQ-FLY-3 | Báo tăng cây và mất cây theo pixel, không báo m² | Đã chốt |
| REQ-FLY-4 | Ngưỡng bỏ vùng nhỏ tính theo pixel, đặt trong cấu hình | Đã chốt |
| REQ-FLY-5 | Đầu ra gồm bản đồ PNG và thống kê JSON, không có SHP | Đã chốt |

### 4.3 Phân tích biến động rừng Sentinel-2

**4.3.1 Mô tả và độ ưu tiên.** Chọn cặp cảnh Sentinel-2 (năm hiện tại và năm liền trước) theo ngày mục tiêu do người dùng nhập, áp dụng ngưỡng mây AOI do người dùng chỉnh (mặc định 10%, giới hạn 0–100%), yêu cầu phủ AOI ≥90%, B4 median ≤0.025, và điều kiện triều: "triều xuống" (tốc độ rút ≤ −0.02 m/giờ) hoặc mực triều ≤ phân vị 30 của mùa. Chạy phân loại 4 lớp bằng bộ phân loại Random Forest của người hướng dẫn trên Earth Engine, xuất vector vùng biến động dưới định dạng SHP, CSV, TXT, KML, KMZ. Độ ưu tiên: Cao.

**4.3.2 Chuỗi kích thích/phản hồi.**

1. Người dùng nhập ngày mục tiêu, AOI (GeoJSON Polygon/MultiPolygon trong ranh Thái Thuy), và ngưỡng mây AOI (0–100%).
2. Hệ thống truy vấn Earth Engine bằng khóa EE của người dùng (hoặc fallback `.env`), tìm cảnh năm hiện tại trong ±45 ngày đạt tiêu chuẩn mây/phủ/B4.
3. Tìm cảnh năm trước trong cùng cửa sổ đạt tiêu chuẩn và điều kiện triều.
4. Nếu không có cặp đủ điều kiện: trả lỗi 422 kèm lý do cụ thể (thiếu mây/phủ/B4, hoặc thiếu triều) và liệt kê vài cảnh gần nhất kèm số liệu thực.
5. Chạy phân loại 2 cảnh, tính vector vùng tăng/giảm, xuất các tệp kết quả.
6. Trả về job `done` với bản đồ PNG, thống kê JSON/CSV, và vector SHP/KML/KMZ.

**4.3.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-S2-1 | Chọn cặp cảnh Sentinel-2 theo ngày mục tiêu ±45 ngày | Đã chốt |
| REQ-S2-2 | Lọc mây AOI ≤ ngưỡng (mặc định 10%, người dùng chỉnh 0–100%) | Đã chốt |
| REQ-S2-3 | Yêu cầu phủ AOI ≥90% và B4 median ≤0.025 | Đã chốt |
| REQ-S2-4 | Điều kiện triều: triều xuống (tốc độ ≤ −0.02 m/giờ) hoặc mực ≤ P30 mùa | Đã chốt |
| REQ-S2-5 | Không có cặp cảnh: trả 422 kèm lý do và cảnh gần nhất | Đã chốt |
| REQ-S2-6 | Phân loại 4 lớp (rừng, nước, bùn, thực vật khác) bằng Random Forest huấn luyện lại từ mẫu của người hướng dẫn (500 cây, seed 42); nhãn lớp, chưa có xác suất 0–1 | Đã chốt |
| REQ-S2-7 | Xuất vector biến động: SHP, CSV, TXT, KML, KMZ (lọc <0.3 ha) | Đã chốt |
| REQ-S2-8 | Khóa EE mã hóa theo người dùng (HKDF), chỉ lưu ciphertext | Đã chốt |
| REQ-S2-9 | GET `/api/profile/earth-engine` chỉ trả `configured`, `fingerprint`, `project` | Đã chốt |
| REQ-S2-10 | PUT `/api/profile/earth-engine` bắt buộc HTTPS (trừ loopback localhost) | Đã chốt |

### 4.5 Xuất kết quả

**4.5.1 Mô tả và độ ưu tiên.** Tạo toàn bộ sản phẩm kết quả vào một thư mục. Độ ưu tiên: Cao.

**4.5.2 Chuỗi kích thích/phản hồi.** Tính toán xong, hệ thống ghi các tệp, gói `ket_qua.zip` và chuyển việc sang `done`.

**4.5.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-OUT-1 | Biến động ghi vào 1 SHP, trường `THAY_DOI`: 0 = không thay đổi, 1 = thay đổi | Đã chốt |
| REQ-OUT-2 | SHP có `GHI_CHU`, `MA_LOAI`, `LOAI`, `DIEN_TICH` (m²) | Đề xuất, giữ theo code |
| REQ-OUT-3 | Kết quả đổ về một thư mục | Đã chốt |
| REQ-OUT-4 | Có bản đồ biến động nhiều màu có chú giải | Đã chốt |
| REQ-OUT-5 | Có báo cáo diện tích từng loại | Đã chốt |

| Tệp | Nội dung |
| --- | --- |
| `bien_dong.shp` (kèm `.shx .dbf .prj .cpg .qml`) | Các vùng thay đổi |
| `lop_bien_dong.tif` | Raster lớp 0–3, 255 là ngoài vùng |
| `ban_do_bien_dong.png`, `.pdf` | Bản đồ A4 ngang có chú giải |
| `bao_cao.html`, `bao_cao.json` | Báo cáo diện tích |
| `dien_tich.csv`, `danh_sach_vung.csv` | Bảng diện tích và danh sách vùng |
| `ket_qua.zip` | Gói các tệp trên |
| `xem_anh_truoc.jpg`, `xem_anh_sau.jpg`, `xem_lop_phu.png` | Ảnh nền và lớp phủ cho web |

### 4.6 Nhận ảnh và xử lý việc

**4.6.1 Mô tả và độ ưu tiên.** Nhận ảnh trực tiếp qua API, lưu trạng thái việc trong PostgreSQL và tính toán bằng worker. Độ ưu tiên: Cao.

**4.6.2 Chuỗi kích thích/phản hồi.**

1. Tạo việc UAV/flycam qua API.
2. Tải ảnh lên; UAV cần ảnh `before` và `after`, flycam nhận ảnh đánh số.
3. Gọi `submit`; worker xử lý mỗi việc trong tiến trình con.

**4.6.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-JOB-1 | Tạo việc UAV hoặc flycam qua `POST /api/jobs` | Có mã |
| REQ-JOB-2 | Tải ảnh qua API và gọi `submit` để xếp hàng | Có mã |
| REQ-JOB-3 | Từ chối ảnh lớn hơn 4 GB | Có mã |
| REQ-JOB-4 | Flycam nhận tối đa 100 ảnh, UAV nhận hai ảnh `before`/`after` | Có mã |
| REQ-JOB-5 | Việc chờ được lưu trong PostgreSQL; khi worker khởi động lại, việc `running` được đưa về `queued` | Chưa kiểm chứng |
| REQ-JOB-6 | Mỗi việc chạy trong tiến trình con; quá 120 phút thì dừng và chuyển `failed` | Có mã |

### 4.7 Theo dõi và xem kết quả

**4.7.1 Mô tả và độ ưu tiên.** Cho người dùng xem tiến độ, bản đồ và tải kết quả. Độ ưu tiên: Cao.

**4.7.2 Chuỗi kích thích/phản hồi.**

1. Người dùng mở danh sách. Hệ thống trả các việc trong phạm vi được xem.
2. Người dùng mở một việc. Hệ thống trả trạng thái và tiến độ.
3. Việc `done`: web hiện bản đồ, bảng diện tích và danh sách tệp tải về.

**4.7.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-VIEW-1 | Hiện bản đồ biến động nhiều màu có chú thích | Đã chốt |
| REQ-VIEW-2 | Hiện báo cáo diện tích từng loại | Đã chốt |
| REQ-VIEW-3 | Báo tiến độ theo `status`, `progress`, `step` | Đề xuất, giữ theo code |
| REQ-VIEW-4 | Danh sách hỗ trợ `limit` (1–200), `offset` và `total` | Có mã |

### 4.8 Quản lý và xóa dữ liệu

**4.8.1 Mô tả và độ ưu tiên.** Giữ kết quả đến khi người dùng xóa việc; xóa ảnh gốc ngay sau khi việc hoàn tất thành công. Độ ưu tiên: Cao.

**4.8.2 Chuỗi kích thích/phản hồi.**

1. Người tạo hoặc quản trị bấm xóa việc và xác nhận. Hệ thống kiểm tra quyền và trạng thái.
2. Việc đang `running`: hệ thống từ chối và báo lý do.
3. Hợp lệ: hệ thống xóa bản ghi và tệp kết quả.

**4.8.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-DATA-1 | Giữ tất cả tệp kết quả, gồm ảnh xem trước | Đã chốt |
| REQ-DATA-2 | Cho phép xóa việc qua API/web, có xác nhận trên web | Có mã |
| REQ-DATA-3 | Xóa thư mục ảnh đầu vào khi job `done`; giữ lại khi `failed` | Có mã |
| REQ-DATA-4 | Không xóa job ở trạng thái `running` | Có mã |
| REQ-DATA-5 | Người tạo và quản trị được xóa; người dùng khác bị từ chối | Có mã |
| REQ-DATA-6 | Xóa job sẽ xóa bản ghi và thư mục dữ liệu của job | Có mã |
| REQ-DATA-7 | Không tự động xóa kết quả cũ | Chưa kiểm chứng |

### 4.9 Tài khoản, đổi mật khẩu và khóa API

Quản trị tạo tài khoản bằng `cds create-user`. Người dùng đăng nhập bằng tài khoản riêng. Đổi mật khẩu yêu cầu mật khẩu hiện tại; mật khẩu mới từ 12 đến 128 ký tự, khác mật khẩu cũ. Sau khi đổi, mọi phiên cũ bị hủy. Khóa API tạo được qua API hoặc CLI, chỉ hiển thị bí mật một lần và có thể thu hồi.

| Mã | Yêu cầu |
| --- | --- |
| REQ-AUTH-1 | Quản trị tạo tài khoản bằng CLI; không có tự đăng ký |
| REQ-AUTH-2 | Đăng nhập, đăng xuất và xem tài khoản hiện tại bằng phiên cookie |
| REQ-AUTH-3 | Đổi mật khẩu khi đã đăng nhập; kiểm tra mật khẩu hiện tại, giới hạn mới 12–128 ký tự, hủy mọi phiên sau khi đổi |
| REQ-AUTH-4 | Sau 5 lần đăng nhập sai trong 15 phút theo tên đăng nhập và IP, lần tiếp theo trả `429` |
| REQ-AUTH-5 | Tạo, liệt kê, thu hồi tối đa 10 khóa đang hoạt động trên mỗi tài khoản; bí mật chỉ trả lúc tạo và DB chỉ lưu hash |
| REQ-AUTH-6 | Khóa Bearer xác thực API theo quyền của tài khoản; không được dùng để quản lý khóa |
| REQ-AUTH-7 | Web có trang đổi mật khẩu; yêu cầu kiểm chứng trình duyệt được ghi ở `test-cases.md` |

### 4.10 Metadata và lưu trữ việc

| Mã | Yêu cầu |
| --- | --- |
| REQ-DB-1 | Lưu metadata tùy chọn `area_name`, `captured_before`, `captured_after`, `operator_name`, `organization`, `note` |
| REQ-DB-2 | Lưu tài khoản, trạng thái, metadata và kết quả job trong PostgreSQL; lưu ảnh/kết quả trong thư mục dữ liệu theo job |

`province_id` và `district_id` còn được nhận như trường metadata tương thích, nhưng không có danh mục, tra cứu hay xác thực. Chúng không tạo thành tính năng địa giới trong bản này.

## 5. Other Nonfunctional Requirements

### 5.1 Yêu cầu hiệu năng (Performance Requirements)

Không có cam kết thời gian hoàn thành ngoài giới hạn dừng job. Ngưỡng ô có thể cấu hình qua biến môi trường.

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| NFR-1 | Mỗi job tính tối đa 120 phút | Có mã |
| NFR-2 | Mặc định tối đa 16 triệu ô; `CDS_SO_O_TOI_DA` cho phép cấu hình thấp hơn. VPS dùng 4 triệu ô | Có mã |
| NFR-3 | Mỗi ảnh tải lên tối đa 4 GB | Có mã |
| NFR-4 | Tối đa một tiến trình tính đồng thời trong mỗi worker | Chưa kiểm chứng |

### 5.2 Yêu cầu an toàn (Safety Requirements)

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| NFR-6 | Lỗi của tiến trình con không làm dừng worker; lỗi ngoài dự kiến có traceback trong log | Có mã |
| NFR-7 | Ảnh tải dở không được coi là ảnh hoàn chỉnh; tệp tạm bị dọn sau lỗi | Có mã |

### 5.3 Yêu cầu bảo mật (Security Requirements)

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| NFR-9 | Route API yêu cầu cookie phiên hoặc khóa Bearer hợp lệ, trừ `/api/health`; quản lý khóa và đổi mật khẩu chỉ dùng phiên cookie | Có mã |
| NFR-10 | Mật khẩu được băm; mật khẩu mới từ 12 đến 128 ký tự; cookie có `HttpOnly`, `SameSite=Lax` và `Secure` khi HTTPS | Có mã |
| NFR-11 | Từ chối yêu cầu trình duyệt có `Origin` khác host | Có mã |
| NFR-12 | Cấu hình kết nối CSDL và thư mục dữ liệu qua môi trường; không đưa thông tin xác thực vào tài liệu | Có mã |
| NFR-19 | Sau 5 lần đăng nhập sai trong 15 phút theo tài khoản và IP, trả `429` | Có mã |
| NFR-20 | Khóa Earth Engine mã hóa theo người dùng (HKDF per user_id); chỉ lưu ciphertext trong DB | Có mã |
| NFR-21 | GET `/api/profile/earth-engine` chỉ trả `configured`, `fingerprint`, `project`; không trả khóa | Có mã |
| NFR-22 | PUT `/api/profile/earth-engine` bắt buộc HTTPS (trừ loopback localhost) | Có mã |
| NFR-23 | Ngưỡng mây AOI giới hạn 0–100%, giá trị ngoài phạm vi trả 400 | Có mã |
| NFR-24 | AOI Sentinel-2 kiểm tra GeoJSON hợp lệ, ranh giới Thai Thuy, đỉnh ≤2000, không tự giao | Có mã |
| NFR-25 | Tải tệp kết quả Sentinel-2 chỉ cho phép danh sách trắng tên tệp | Có mã |

### 5.4 Thuộc tính chất lượng (Software Quality Attributes)

**Độ chính xác.** Mục tiêu là tỉ lệ nhầm dưới 3–4 %. Hồi quy 4 lớp trên dữ liệu giả lập đã chạy; báo cáo này chỉ dùng để phát hiện hồi quy. Chưa có nghiệm thu trên dữ liệu thật hoặc giải đoán mù, nên chưa thể khẳng định mục tiêu chính xác đạt.

| Mã | Thuộc tính | Yêu cầu | Trạng thái |
| --- | --- | --- | --- |
| NFR-15 | Độ chính xác | Tỉ lệ nhầm dưới 3–4 % | Chưa kiểm chứng trên dữ liệu thật |
| NFR-16 | Tính di động | Chạy trên Windows và Linux | Windows có kiểm thử; Linux chưa kiểm chứng |
| NFR-17 | Độ tin cậy | Việc chờ còn trong DB sau khi khởi động lại | Chưa kiểm chứng |

### 5.5 Quy tắc nghiệp vụ (Business Rules)

- Thay đổi nhỏ hơn 50 m² không được xét, trừ flycam dùng ngưỡng pixel.
- SHP ghi `THAY_DOI`: 0 là không thay đổi, 1 là thay đổi.
- Không đánh giá sinh trưởng tốt/xấu.
- Ảnh gốc trong `in/` chỉ bị xóa khi job `done`; nếu `failed` thì được giữ lại.
- Mọi tài khoản xem mọi việc. Người tạo và quản trị được xóa.
- Khóa API không dùng để quản lý khóa hoặc đổi mật khẩu.

## 6. Other Requirements

| Mã | Nhóm | Yêu cầu |
| --- | --- | --- |
| OTH-1 | CLI | `cds serve [--host] [--port] [--role all\|api\|worker]` |
| OTH-2 | CLI | `cds create-user <username> [--name <name>] [--admin]` |
| OTH-3 | CLI | `cds key create <username> --name <name> [--days 1..365]`, `cds key list <username>`, `cds key revoke <uuid>` |
| OTH-4 | CLI | `cds init-db` tạo bảng CSDL |
| OTH-5 | Cấu hình | Dùng `CDS_DATABASE_URL`, `CDS_DATA_DIR`, `CDS_CLASS3_ENABLED` và `CDS_SO_O_TOI_DA` khi cần |
| OTH-6 | Giao tiếp | API dùng tiếng Anh và `snake_case`; thông báo lỗi API có dạng `{"error": "..."}` bằng tiếng Việt |

## Appendix A: Glossary

| Thuật ngữ | Giải thích |
| --- | --- |
| API | Giao diện lập trình ứng dụng |
| ExG | Excess Green, chỉ số độ xanh tính từ ảnh RGB |
| Flycam | Thiết bị bay chụp ảnh, ở đây là ảnh không có tọa độ |
| GeoTIFF | Ảnh TIFF có kèm tọa độ |
| Job | Việc xử lý ảnh được lưu trong PostgreSQL |
| Khóa API | Bí mật Bearer dùng để xác thực client; DB chỉ lưu hash |
| SHP | Shapefile, định dạng dữ liệu vector |
| UAV | Thiết bị bay không người lái |
| PostGIS | Phần mở rộng dữ liệu không gian của PostgreSQL |
| Worker | Tiến trình lấy job từ DB và chạy tính toán |

## Appendix B: Analysis Models

Mô hình dưới đây phản ánh cấu trúc đang có.

### B.1 Kiến trúc

`cds/app.py` cung cấp API; `cds/worker.py` lấy việc từ PostgreSQL và chạy `cds/algorithm/` hoặc `cds/flycam/` trong tiến trình con. `web/` là giao diện tĩnh, `client/` là API client. Không có bộ quét thư mục hoặc tác vụ đồng bộ bên ngoài.

### B.2 Trạng thái việc

`waiting_images` → `queued` → `running` → `done` hoặc `failed`. Khi worker khởi động, việc còn `running` được đưa lại vào hàng đợi. Job chạy quá 120 phút bị dừng và đánh dấu `failed`. Thư mục `in/` chỉ bị xóa sau khi cập nhật job sang `done`; khi lỗi, ảnh được giữ lại.

### B.3 Design pattern

| Pattern | Áp dụng ở đâu | Lý do |
| --- | --- | --- |
| Job Queue và Worker | Bảng việc trong PostgreSQL | Khởi động lại không mất việc |
| API client | `Authorization: Bearer` | Tách xác thực client khỏi cookie trình duyệt |
| Process Isolation | Tiến trình con cho mỗi việc | Lỗi nặng không sập máy chủ |

Không dùng: microservices, Celery/Redis, CQRS, Event Sourcing, DI container.

## Appendix C: Điểm chưa kiểm chứng

| Nội dung | Trạng thái |
| --- | --- |
| Độ chính xác trên ảnh UAV/flycam thực địa có nhãn chuẩn | Chưa kiểm chứng; kết quả giả lập không đại diện cho dữ liệu thật |
| Thời lượng và bộ nhớ trên VPS mục tiêu | Chưa kiểm chứng trên môi trường triển khai |
| Cấu hình TLS, sao lưu và khôi phục của môi trường triển khai | Ngoài phạm vi nghiệm thu mã nguồn này |
