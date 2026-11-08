# Software Requirements Specification - Hệ thống biến động

2026-11-08 · Toan Nguyen

**Phiên bản 0.4, bản nháp, chưa phê duyệt.**

## Lịch sử sửa đổi (Revision History)

| Người sửa | Ngày | Lý do thay đổi | Phiên bản |
| --- | --- | --- | --- |
| Toan Nguyen | 2026-11-08 | Bản đầu, tổng hợp từ yêu cầu của thầy, form câu hỏi (8/31 câu đã trả lời) và khảo sát hệ thống lớn | 0.1 |
| Toan Nguyen | 2026-11-09 | Thầy chốt không tính sinh trưởng tốt/xấu, tính tăng cây, mất cây và thay đổi trên tán cũ | 0.2 |
| Toan Nguyen | 2026-11-09 | Chốt phạm vi bản đầu: tài khoản riêng, liên kết TBU, subdomain, PostGIS, flycam, Sentinel-2 | 0.3 |
| Toan Nguyen | 2026-11-09 | Bổ sung yêu cầu bảo mật NFR-19 đến NFR-28 theo tài liệu Security | 0.4 |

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

Tài liệu này đặc tả yêu cầu phần mềm của Hệ thống biến động, bản backend đầu tiên chạy độc lập với QGIS. Phạm vi gồm phân tích biến động từ ảnh UAV, API tính toán, web đơn giản và tích hợp với hệ thống quản lý tài nguyên TBU.

Phạm vi bản đầu đã chốt ngày 2026-11-09, hạn hoàn thành 2026-11-12. Các điểm còn mở nằm ở Appendix C.

### 1.2 Quy ước tài liệu (Document Conventions)

| Quy ước | Ý nghĩa |
| --- | --- |
| `REQ-<NHÓM>-<số>` | Mã duy nhất của yêu cầu chức năng |
| `NFR-<số>` | Mã yêu cầu phi chức năng |
| `TBD-<số>` | Điểm chưa xác định, liệt kê ở Appendix C |
| `ASM-<số>` | Giả định, liệt kê ở mục 2.7 |
| Đã chốt | Thầy đã yêu cầu trong tin nhắn hoặc đã trả lời trên form |
| Giả định | Tạm dùng để lập kế hoạch, chưa được xác nhận |
| Đề xuất | Quyết định kỹ thuật của nhóm phát triển |
| Chưa rõ | Chưa có thông tin, chưa làm được |

Độ ưu tiên dùng ba mức Cao, Trung bình, Thấp. "Hệ thống lớn" là hệ thống quản lý tài nguyên TBU; "hệ thống" không kèm từ nào khác là Hệ thống biến động.

### 1.3 Đối tượng đọc (Intended Audience and Reading Suggestions)

| Người đọc | Nên đọc |
| --- | --- |
| Thầy hướng dẫn, bên yêu cầu | 1.4, 2.2, 2.7, chương 4, Appendix C |
| Nhóm phát triển backend | Toàn bộ |
| Người thiết kế giao diện | 3.1, 4.4, 4.5 |
| Nhóm vận hành hệ thống lớn | 3.3, 3.4, 4.7, 5.3 |
| Người kiểm thử | Chương 4, 5.1, 5.4 |

### 1.4 Phạm vi sản phẩm (Product Scope)

Hệ thống nhận hai ảnh UAV của hai thời kỳ, tự tính vùng tăng cây, mất cây và thay đổi trên tán cũ, rồi trả bản đồ, SHP và báo cáo diện tích. Mục tiêu là thay việc xử lý thủ trên QGIS bằng một dịch vụ chạy qua mạng, liên kết được với tài khoản hệ thống lớn.

**Trong phạm vi:** phân tích biến động UAV và flycam, Sentinel-2, API tính toán, quét thư mục, web đơn giản, form thông tin việc, xóa dữ liệu, tài khoản riêng và liên kết tài khoản TBU, cài đặt trên Windows và Linux.

**Ngoài phạm vi:** mô hình AI nặng, phần "Ngầm", người dùng tự đăng ký tài khoản, đẩy kết quả về hệ thống lớn, thiết kế giao diện hoàn chỉnh (người khác làm sau).

### 1.5 Tài liệu tham khảo (References)

- [Mẫu IEEE SRS](https://github.com/rick4470/IEEE-SRS-Tempate), cấu trúc của tài liệu này.
- [Form câu hỏi đặc tả backend](https://docs.google.com/forms/d/1KLtpfdi3Flh_J5D8FeloyE5JWWdqxdYtwf0p0Hr9pCY/edit), 1 lượt trả lời.
- `PLAN.md`: kế hoạch triển khai, các bước và giai đoạn.
- `tmp/he_thong_bien_dong/`: mã nguồn hiện có.
- `tmp/he_thong_bien_dong/kiem_tra/KET_QUA_KIEM_TRA.md`: kết quả kiểm tra sai số.
- `sentinel2/sentinel2_dates.js`: script tra ngày ảnh Sentinel-2.

## 2. Overall Description

### 2.1 Bối cảnh sản phẩm (Product Perspective)

Hệ thống là phần mềm độc lập, có tài khoản riêng, liên kết được với tài khoản hệ thống lớn và dùng danh mục địa giới công khai của hệ thống lớn. Bản đầu chạy trên máy riêng; nếu ổn, TBU tự pull code về triển khai trên subdomain riêng. Nó kế thừa bản mẫu `tmp/he_thong_bien_dong/`, hiện còn phụ thuộc Python của QGIS. Sơ đồ kiến trúc nằm ở Appendix B.

### 2.2 Chức năng sản phẩm (Product Functions)

- Phát hiện và phân lớp biến động từ cặp ảnh UAV.
- So hai ảnh flycam không tọa độ, báo tăng và mất cây theo pixel.
- Tra ngày ảnh và tính biến động NDVI từ Sentinel-2.
- Xuất SHP, raster, bản đồ và báo cáo diện tích.
- Nhận ảnh qua web, API, thư viện máy chủ hoặc thư mục quét.
- Xếp hàng, tính toán, báo tiến độ.
- Xem bản đồ, tải kết quả và xóa việc trên web.
- Nhập thông tin mô tả cho từng việc.
- Tài khoản riêng và liên kết tài khoản TBU.

### 2.3 Nhóm người dùng (User Classes and Characteristics)

| Nhóm | Đặc điểm | Cách dùng |
| --- | --- | --- |
| Người dùng | Có tài khoản do quản trị cấp, có thể liên kết TBU | Web: gửi ảnh, nhập thông tin, xem mọi việc, tải kết quả, xóa việc của mình |
| Quản trị | Có quyền trên máy chủ | Lệnh CLI tạo tài khoản, xóa mọi việc |
| Người vận hành | Có quyền truy cập máy chủ | Chép ảnh vào thư mục quét, theo dõi sức khỏe hệ thống |
| Client API, hệ thống lớn | Đọc kết quả qua API (TBD-18) | Gọi `/api/jobs` |

### 2.4 Môi trường vận hành (Operating Environment)

- Bản đầu chạy trên máy riêng, không cài QGIS. Cấu hình: TBD-9.
- Sau đó TBU tự pull code về, chạy trên subdomain riêng.
- Windows hoặc Linux; Python quản lý bằng `uv`.
- PostgreSQL có PostGIS chạy bằng Docker Compose.
- Google Earth Engine dùng Service Account, khóa đọc từ biến môi trường.
- Người dùng truy cập bằng trình duyệt.

### 2.5 Ràng buộc thiết kế và triển khai (Design and Implementation Constraints)

| Ràng buộc | Nguồn |
| --- | --- |
| Không dùng QGIS | Yêu cầu của thầy |
| Không dùng thuật toán AI nặng, vì khó cài đặt trên server | Form câu 7 |
| Không đánh giá sinh trưởng tốt/xấu | Thầy chốt ngày 2026-11-09 |
| Phân tích trên lưới khoảng 25 cm | Form câu 6 |
| Giữ mốc 16 triệu ô, bằng 100 ha ở lưới 0,25 m. Tăng sau được, cần thêm RAM hoặc chia khối | Chốt ngày 2026-11-09 |
| Subdomain riêng không nhận được cookie `auth_token` của hệ thống lớn | Hệ thống lớn |
| TBU chưa có trang ủy quyền kiểu OAuth, chỉ có `POST auth/login` | Hệ thống lớn |
| API công khai của TBU không có ranh giới hình học | Hệ thống lớn |
| Hạn hoàn thành 2026-11-12 | Chốt ngày 2026-11-09 |

### 2.6 Tài liệu người dùng (User Documentation)

- Hướng dẫn sử dụng có hình: đã có bản cho bản mẫu, cần cập nhật theo API và cách đăng nhập mới.
- `README.md`: cách cài và chạy.
- Tài liệu API tự sinh bởi FastAPI.

### 2.7 Giả định và phụ thuộc (Assumptions and Dependencies)

| Mã | Giả định | Nếu sai |
| --- | --- | --- |
| ASM-1 | `POST auth/login` và các route công khai của TBU giữ ổn định | Sửa module tích hợp TBU |
| ASM-2 | TBU đồng ý triển khai trên subdomain riêng | Đổi cấu hình triển khai |
| ASM-3 | TBU tự đọc kết quả qua API, không cần đẩy | Thêm tính năng đẩy kết quả |
| ASM-4 | Ranh giới công khai bản cũ đủ dùng cho bản đầu | Bổ sung ranh giới 34 tỉnh (TBD-20) |

Phụ thuộc bên ngoài:

- Ảnh flycam thật do bên yêu cầu gửi.
- Google Cloud project và Service Account cho Earth Engine.
- Trao đổi với thầy về nội dung điều chỉnh Sentinel-2.
- Người giải đoán để chấm mẫu kiểm tra sai số.

## 3. External Interface Requirements

### 3.1 Giao diện người dùng (User Interfaces)

Web dùng tiếng Việt và giữ ở mức đơn giản, vì người khác sẽ thiết kế lại sau.

| Màn hình | Nội dung |
| --- | --- |
| Đăng nhập | Tài khoản riêng, nút "Đăng nhập bằng TBU" với tài khoản đã liên kết |
| Hồ sơ | Nút liên kết hoặc hủy liên kết tài khoản TBU |
| Gửi ảnh | Chọn 2 ảnh từ máy hoặc thư viện máy chủ, nhập khu vực, ngày chụp, người và đơn vị, ghi chú |
| Sentinel-2 | Chọn vùng (tải tệp, vẽ, tỉnh/huyện), tra ngày ảnh, chọn 2 khoảng thời gian |
| Tiến độ | Trạng thái, phần trăm, bước đang chạy, thông báo lỗi bằng tiếng Việt |
| Kết quả | Bản đồ nhiều màu có chú giải, ẩn/hiện từng lớp, bảng diện tích, nút tải tệp |
| Danh sách việc | Mọi việc; nút xóa có hỏi xác nhận với việc của mình |

Màu theo bảng ở tính năng 4.1. Khi chưa đăng nhập, web chuyển về màn hình đăng nhập của hệ thống.

### 3.2 Giao diện phần cứng (Hardware Interfaces)

Hệ thống không giao tiếp trực tiếp với thiết bị bay. Ảnh được nhận dưới dạng tệp. Yêu cầu máy chủ: TBD-9.

### 3.3 Giao diện phần mềm (Software Interfaces)

**Hệ thống lớn.** Base URL `https://quanlytainguyen.tbu.edu.vn/quanlytainguyen/api/express`. Số liệu khảo sát ngày 2026-11-08 bằng tài khoản `expert`.

| Endpoint | Kết quả khảo sát | Cách dùng trong bản đầu |
| --- | --- | --- |
| `POST auth/login` | Trả `token`, `role`; sai tài khoản trả `401` | Xác thực một lần khi liên kết hoặc đăng nhập bằng TBU |
| `GET auth/me` | Trả thông tin người dùng | Lấy `id` TBU ngay sau khi xác thực |
| `areas/public/provinces` | Không cần token, 34 tỉnh, có `central_meridian` | Danh mục tỉnh, kinh tuyến trục VN-2000 |
| `areas/public/districts` | Không cần token, 292 huyện | Danh mục huyện |
| `areas/public/all` | Không cần token, khu vực kèm tọa độ | Danh mục khu vực |
| `management/spatial-layers`, `management/forest-area-statistics`, `jobs` | Cần token | Chưa dùng |

Quy ước thực tế của hệ thống lớn: đường dẫn và lỗi tiếng Anh; lỗi dạng `{"error": "..."}`; route không tồn tại trả HTML; phân trang `limit`, `offset`; dạng response không thống nhất giữa các endpoint; body JSON trộn camelCase và snake\_case; tệp tải lên dùng multipart/form-data. Vai trò thấy trong bundle: admin, manager, expert.

**API hệ thống cung cấp.** Quy ước: đường dẫn tiếng Anh, trường JSON `snake_case`, lỗi `{"error": "..."}` với nội dung tiếng Việt, phân trang `limit`/`offset`/`total`, thời gian ISO 8601 UTC.

| Phương thức | Đường dẫn | Mục đích |
| --- | --- | --- |
| GET | `/api/health` | Tình trạng máy chủ, không cần đăng nhập |
| POST | `/api/auth/login` | Đăng nhập tài khoản riêng |
| POST | `/api/auth/logout` | Đăng xuất |
| GET | `/api/auth/me` | Thông tin tài khoản hiện tại |
| POST | `/api/auth/tbu/login` | Đăng nhập bằng tài khoản TBU đã liên kết |
| POST, DELETE | `/api/auth/tbu/link` | Liên kết hoặc hủy liên kết tài khoản TBU |
| GET | `/api/library` | Ảnh có sẵn trên máy chủ |
| GET | `/api/regions/provinces`, `/districts`, `/areas`, `/boundaries` | Danh mục địa giới và ranh giới |
| GET, POST | `/api/jobs` | Danh sách và tạo việc UAV, flycam |
| GET, DELETE | `/api/jobs/{id}` | Xem hoặc xóa việc |
| PUT | `/api/jobs/{id}/images/before`, `/after` | Tải ảnh, header `X-File-Name` |
| POST | `/api/jobs/{id}/submit` | Báo đã đủ 2 ảnh |
| GET | `/api/jobs/{id}/files/{name}` | Tải tệp kết quả, `?download=1` để lưu về |
| POST | `/api/sentinel2/aoi` | Đọc vùng tính từ tệp SHP/GeoJSON |
| POST | `/api/sentinel2/dates` | Tra ngày có ảnh, kèm % mây |
| POST | `/api/sentinel2/jobs` | Tạo việc biến động NDVI |

Trường chính của việc: `job_id`, `name`, `source`, `status`, `status_label`, `progress`, `step`, `message`, `params`, `before_image`, `after_image`, `created_at`, `queued_at`, `started_at`, `finished_at`, `warnings`, `result`, `files`, `areas`.

**Phần mềm khác.** PostgreSQL có PostGIS chạy bằng Docker Compose. Google Earth Engine dùng Service Account. Ranh giới tỉnh, huyện lấy từ nguồn công khai bản cũ, kèm cảnh báo có thể không khớp 34 tỉnh.

### 3.4 Giao diện truyền thông (Communications Interfaces)

- Trình duyệt tới hệ thống: HTTP trên máy riêng, HTTPS khi TBU triển khai trên subdomain.
- Backend tới hệ thống lớn: HTTPS từ server, timeout 5 giây. Không gọi từ trình duyệt, vì origin lạ bị từ chối.
- Phiên đăng nhập dùng cookie riêng của hệ thống: `HttpOnly`, `SameSite=Lax`, thêm `Secure` khi có HTTPS.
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
| 3 | Thay đổi trên tán cũ | Còn cây ở cả hai thời điểm, tán xanh lên hoặc giảm xanh. Lớp triển khai thêm, bỏ được nếu thầy không cần | 1 | `#e6a817` |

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

### 4.3 Xuất kết quả

**4.3.1 Mô tả và độ ưu tiên.** Tạo toàn bộ sản phẩm kết quả vào một thư mục. Độ ưu tiên: Cao.

**4.3.2 Chuỗi kích thích/phản hồi.** Tính toán xong, hệ thống ghi các tệp, gói `ket_qua.zip` và chuyển việc sang `done`.

**4.3.3 Yêu cầu chức năng.**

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

### 4.4 Nhận ảnh và xử lý việc

**4.4.1 Mô tả và độ ưu tiên.** Nhận ảnh từ nhiều nguồn, xếp hàng và tính toán. Độ ưu tiên: Cao.

**4.4.2 Chuỗi kích thích/phản hồi.**

1. Web hoặc API: tạo việc, tải 2 ảnh, gọi `submit`. Hệ thống ghi nhận và xếp hàng.
2. Thư viện: người dùng chọn 2 ảnh có sẵn. Hệ thống xếp hàng ngay.
3. Thư mục quét: người vận hành chép 2 ảnh vào. Hệ thống chờ tệp ổn định rồi tự tạo việc.

**4.4.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-JOB-1 | Người dùng gửi yêu cầu tính qua API | Đã chốt |
| REQ-JOB-2 | Quét thư mục, có dữ liệu mới thì tự tính. Thư mục nằm trên máy chủ | Đã chốt |
| REQ-JOB-3 | Web nhập 2 ảnh và tính ngay | Đã chốt |
| REQ-JOB-4 | Tên tệp không rõ trước/sau: xếp theo tên và cảnh báo | Đề xuất, giữ theo code |
| REQ-JOB-5 | Hàng đợi không mất việc khi máy chủ khởi động lại | Đề xuất |
| REQ-JOB-6 | Mỗi việc chạy trong tiến trình riêng, quá 120 phút thì dừng và báo lỗi | Đề xuất, giữ theo code |
| REQ-JOB-7 | Giới hạn 4 GB mỗi ảnh, đổi được trong cấu hình | Đề xuất |

### 4.5 Theo dõi và xem kết quả

**4.5.1 Mô tả và độ ưu tiên.** Cho người dùng xem tiến độ, bản đồ và tải kết quả. Độ ưu tiên: Cao.

**4.5.2 Chuỗi kích thích/phản hồi.**

1. Người dùng mở danh sách. Hệ thống trả các việc trong phạm vi được xem.
2. Người dùng mở một việc. Hệ thống trả trạng thái và tiến độ.
3. Việc `done`: web hiện bản đồ, bảng diện tích và danh sách tệp tải về.

**4.5.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-VIEW-1 | Hiện bản đồ biến động nhiều màu có chú thích | Đã chốt |
| REQ-VIEW-2 | Hiện báo cáo diện tích từng loại | Đã chốt |
| REQ-VIEW-3 | Báo tiến độ theo `status`, `progress`, `step` | Đề xuất, giữ theo code |
| REQ-VIEW-4 | Danh sách hỗ trợ `limit`, `offset`, `total` | Đề xuất |

### 4.6 Quản lý và xóa dữ liệu

**4.6.1 Mô tả và độ ưu tiên.** Tránh đầy ổ đĩa bằng cách chỉ giữ kết quả và cho phép xóa. Độ ưu tiên: Cao.

**4.6.2 Chuỗi kích thích/phản hồi.**

1. Người tạo hoặc quản trị bấm xóa việc và xác nhận. Hệ thống kiểm tra quyền và trạng thái.
2. Việc đang `running`: hệ thống từ chối và báo lý do.
3. Hợp lệ: hệ thống xóa bản ghi và tệp kết quả.

**4.6.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-DATA-1 | Giữ tất cả tệp kết quả, gồm ảnh xem trước | Đã chốt |
| REQ-DATA-2 | Form người dùng có chức năng xóa. Code chưa có | Đã chốt |
| REQ-DATA-3 | Xóa ảnh gốc người dùng tải lên sau khi xử lý. Code hiện giữ trong `da_xu_ly/` | Đã chốt |
| REQ-DATA-4 | Không xóa ảnh trong thư viện máy chủ | Đề xuất |
| REQ-DATA-5 | Không cho xóa việc đang tính | Đề xuất |
| REQ-DATA-6 | Người tạo và quản trị được xóa việc | Đã chốt |
| REQ-DATA-7 | Không tự động xóa kết quả cũ | Đã chốt |
| REQ-DATA-8 | Xóa hẳn tệp và bản ghi, có hỏi xác nhận | Đã chốt |

### 4.7 Tài khoản và liên kết TBU

**4.7.1 Mô tả và độ ưu tiên.** Hệ thống có tài khoản riêng, sau đó liên kết với tài khoản TBU theo kiểu "Login with Google". Độ ưu tiên: Cao.

**4.7.2 Chuỗi kích thích/phản hồi.**

1. Quản trị chạy lệnh CLI để cấp tài khoản.
2. Người dùng đăng nhập bằng tài khoản riêng.
3. Người dùng bấm liên kết và nhập tài khoản TBU.
4. Backend gọi `POST auth/login` và `GET auth/me` của TBU, lưu `id` TBU, rồi bỏ mật khẩu và token TBU.
5. Lần sau, người dùng có thể chọn "Đăng nhập bằng TBU". Hệ thống ghép theo `id` TBU đã lưu.
6. TBU trả `401`: báo sai tài khoản. Lỗi `5xx` hoặc timeout: báo TBU tạm không phản hồi, tài khoản riêng vẫn đăng nhập được.

**4.7.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-AUTH-1 | Tài khoản riêng do quản trị cấp bằng lệnh CLI | Đã chốt |
| REQ-AUTH-2 | Người dùng tự bấm liên kết khi đã đăng nhập, lưu `id` TBU | Đã chốt |
| REQ-AUTH-3 | Trước mắt xác thực qua form và `POST auth/login`; chuyển sang OAuth khi TBU có trang ủy quyền | Đã chốt |
| REQ-AUTH-4 | Không lưu mật khẩu và token TBU | Đã chốt |
| REQ-AUTH-5 | Mọi `/api/*` trừ `/api/health` và các route đăng nhập yêu cầu phiên hợp lệ | Đề xuất |
| REQ-AUTH-6 | Mọi tài khoản được xem mọi việc | Đã chốt |

### 4.8 Đồng bộ dữ liệu từ hệ thống lớn

**4.8.1 Mô tả và độ ưu tiên.** Lấy danh mục tỉnh, huyện, khu vực từ route công khai của hệ thống lớn. Độ ưu tiên: Trung bình.

**4.8.2 Chuỗi kích thích/phản hồi.** Tác vụ nền chạy theo lịch, gọi hệ thống lớn và ghi cache. Yêu cầu của người dùng chỉ đọc cache.

**4.8.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-SYNC-1 | Đồng bộ địa giới hằng ngày từ route công khai | Đã chốt nguồn, lịch là đề xuất |
| REQ-SYNC-2 | Chưa lấy `spatial-layers` trong bản đầu | Đã chốt |

### 4.9 Cung cấp kết quả cho hệ thống lớn

**4.9.1 Mô tả và độ ưu tiên.** Hệ thống không đẩy kết quả. Hệ thống lớn tự đọc qua API. Độ ưu tiên: Trung bình.

**4.9.2 Chuỗi kích thích/phản hồi.** Hệ thống lớn gọi `GET /api/jobs` và `GET /api/jobs/{id}`. Hệ thống trả trạng thái, diện tích và danh sách tệp.

**4.9.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-READ-1 | Hệ thống lớn đọc được kết quả qua API | Đã chốt |
| REQ-READ-2 | Cách xác thực khi hệ thống lớn đọc API: TBD-18 | Chưa rõ |

### 4.10 Sentinel-2

**4.10.1 Mô tả và độ ưu tiên.** Tra ngày có ảnh, tính biến động NDVI và hiển thị bản đồ trên web. Nội dung thầy muốn điều chỉnh chưa rõ (TBD-7). Độ ưu tiên: Cao.

**4.10.2 Chuỗi kích thích/phản hồi.** Người dùng chọn vùng, tra ngày ảnh và chọn 2 khoảng thời gian. Hệ thống tạo ảnh tổng hợp ít mây của mỗi khoảng trên Earth Engine, tính NDVI, phân lớp và xuất kết quả.

**4.10.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-S2-1 | Tra ngày có ảnh, kèm % mây | Đã chốt |
| REQ-S2-2 | Tính biến động NDVI giữa 2 khoảng thời gian, lấy ảnh tổng hợp ít mây | Đã chốt |
| REQ-S2-3 | Hiển thị theo lớp như UAV; giữ ngưỡng NDVI 0.2, 0.4, 0.6, 0.75 để xác định có cây | Đã chốt |
| REQ-S2-4 | Chọn vùng bằng tệp SHP/GeoJSON, vẽ trên bản đồ hoặc chọn tỉnh/huyện | Đã chốt |
| REQ-S2-5 | Ranh giới tỉnh/huyện từ nguồn công khai bản cũ, kèm cảnh báo | Đã chốt |
| REQ-S2-6 | Đăng nhập Earth Engine bằng Service Account | Đã chốt |
| REQ-S2-7 | Quy tắc SHP 0/1 như UAV; giữ cảnh báo khi vùng vượt 50 tile | Đề xuất |

### 4.11 Form thông tin việc

**4.11.1 Mô tả và độ ưu tiên.** Người dùng nhập thông tin mô tả cho từng việc, lưu vào cơ sở dữ liệu của hệ thống. Độ ưu tiên: Trung bình.

**4.11.2 Chuỗi kích thích/phản hồi.** Khi tạo việc, người dùng điền form. Hệ thống kiểm tra và lưu cùng việc.

**4.11.3 Yêu cầu chức năng.**

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| REQ-DB-1 | Form gồm khu vực (tỉnh, huyện từ danh mục), ngày chụp trước và sau, người và đơn vị, ghi chú | Đã chốt |
| REQ-DB-2 | Lưu tài khoản, việc, thông tin mô tả và polygon kết quả trong PostgreSQL có PostGIS | Đã chốt |

## 5. Other Nonfunctional Requirements

### 5.1 Yêu cầu hiệu năng (Performance Requirements)

Thầy yêu cầu cân nhắc tốc độ tính, nhưng chưa có con số mục tiêu. Các giá trị dưới đây là mặc định trong cấu hình.

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| NFR-1 | Quét thư mục mỗi 5 giây, chờ tệp ổn định 10 giây | Đề xuất, giữ theo code |
| NFR-2 | Mỗi việc tối đa 120 phút | Đề xuất, giữ theo code |
| NFR-3 | Tối đa 16 triệu ô phân tích, bằng 100 ha ở lưới 0,25 m. Vùng lớn hơn tự giảm độ phân giải. Mốc này tăng sau được, cần thêm RAM hoặc chia khối | Đề xuất, giữ theo code |
| NFR-4 | Timeout gọi `auth/me` 5 giây | Đề xuất |
| NFR-5 | Số việc song song và số người dùng (TBD-9) | Chưa rõ |

### 5.2 Yêu cầu an toàn (Safety Requirements)

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| NFR-6 | Lỗi nặng của một việc không làm sập máy chủ | Đề xuất, giữ theo code |
| NFR-7 | Ảnh tải dở không được coi là ảnh hoàn chỉnh | Đề xuất, giữ theo code |
| NFR-8 | Thao tác xóa không đụng tới ảnh thư viện | Đề xuất |

### 5.3 Yêu cầu bảo mật (Security Requirements)

| Mã | Yêu cầu | Trạng thái |
| --- | --- | --- |
| NFR-9 | Mọi `/api/*` trừ `/api/health` và route đăng nhập cần phiên hợp lệ. Code hiện để mở mọi GET và tệp kết quả | Đề xuất |
| NFR-10 | Mật khẩu tài khoản riêng tối thiểu 12 ký tự, lưu dạng băm, không ghi mật khẩu và token vào log | Đề xuất |
| NFR-11 | Không lưu mật khẩu và token TBU sau khi xác thực | Đã chốt |
| NFR-12 | Form nhập tài khoản TBU chỉ dùng qua localhost hoặc HTTPS, vì mật khẩu đi qua hệ thống | Đề xuất |
| NFR-13 | Khóa Service Account và thông tin DB đọc từ biến môi trường, không commit vào repo | Đề xuất |
| NFR-14 | Cookie phiên dùng `HttpOnly`, `SameSite=Lax`, có `Secure` khi chạy HTTPS | Đề xuất |
| NFR-19 | Giới hạn đăng nhập sai: 5 lần trong 15 phút theo tài khoản và IP, áp dụng cả route TBU | Đề xuất |
| NFR-20 | Giới hạn số pixel của ảnh trước khi đọc; đọc ảnh trong tiến trình con có giới hạn thời gian | Đề xuất |
| NFR-21 | Tệp vùng tính tối đa 20 MB; zip giới hạn dung lượng giải nén và số tệp, chặn đường dẫn thoát thư mục | Đề xuất |
| NFR-22 | Chỉ nhận định dạng ảnh trong danh sách cho phép, không nhận `.vrt` từ người dùng, không nhận đường dẫn `/vsi` | Đề xuất |
| NFR-23 | Thoát HTML mọi nội dung người dùng trên web và báo cáo; đặt CSP, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` | Đề xuất |
| NFR-24 | PostGIS chỉ nghe trên `127.0.0.1` hoặc mạng nội bộ của Docker; mật khẩu DB không để mặc định | Đề xuất |
| NFR-25 | Chạy dịch vụ bằng tài khoản không phải admin; từ chối tải lên khi đĩa gần đầy | Đề xuất |
| NFR-26 | Token phiên ngẫu nhiên 256 bit; tạo phiên mới khi đăng nhập; khóa tài khoản thì hủy mọi phiên; thời hạn mặc định 24 giờ | Đề xuất |
| NFR-27 | Ghi nhật ký đăng nhập, liên kết, xóa job: ai, khi nào, kết quả | Đề xuất |
| NFR-28 | Chỉ dùng truy vấn có tham số khi truy cập DB | Đề xuất |

### 5.4 Thuộc tính chất lượng (Software Quality Attributes)

**Độ chính xác.** Thầy mong nhầm lẫn dưới 3–4 %, lý tưởng 1–2 %. Ngưỡng 8 % ban đầu chỉ là con số thầy đề xuất khi thử nghiệm. Chỉ số đã chốt là tỉ lệ nhầm.

Kết quả hiện tại, lấy giá trị lớn nhất trên mọi loại và kịch bản:

| Chuẩn đối chiếu | Sai số diện tích (%) | Bỏ sót (%) | Nhầm (%) |
| --- | --- | --- | --- |
| Chuẩn nghiêm (bỏ qua vùng mơ hồ) | 4,4 | 5,8 | 3,5 |
| Chuẩn theo luật (tính cả viền đổi nhẹ) | 8,7 | 12,7 | 14,4 |

Chỉ tỉ lệ nhầm theo chuẩn nghiêm đạt dưới 4 %. Số liệu tính theo 4 loại cũ, cần chạy lại với các lớp mới. Riêng hai lớp tăng cây và mất cây, sai số diện tích theo chuẩn tính cả viền là 7,8 %; các giá trị còn lại không đổi. Các số trên đo trên ảnh một thời kỳ làm sai ngẫu nhiên, không phải cặp ảnh thật, và không có điểm kiểm tra thực địa. Chuẩn đo trên dữ liệu thật là giải đoán mù theo mẫu ngẫu nhiên phân tầng.

| Mã | Thuộc tính | Yêu cầu | Trạng thái |
| --- | --- | --- | --- |
| NFR-15 | Độ chính xác | Nhầm lẫn dưới 3–4 % | Đã chốt: tính theo tỉ lệ nhầm, chuẩn là giải đoán mù |
| NFR-16 | Tính di động | Chạy trên Windows và Linux | Đã chốt |
| NFR-17 | Độ tin cậy | Khởi động lại không mất việc đang chờ | Đề xuất |
| NFR-18 | Khả năng bảo trì | Định dạng dữ liệu hệ thống lớn chỉ xử lý ở một module | Đề xuất |

### 5.5 Quy tắc nghiệp vụ (Business Rules)

- Thay đổi nhỏ hơn 50 m² không được xét, trừ flycam dùng ngưỡng pixel.
- SHP ghi `THAY_DOI`: 0 là không thay đổi, 1 là thay đổi.
- Không đánh giá sinh trưởng tốt/xấu.
- Chỉ giữ kết quả; ảnh gốc người dùng tải lên bị xóa sau khi tính.
- Mọi tài khoản xem mọi việc. Người tạo và quản trị được xóa.

## 6. Other Requirements

| Mã | Nhóm | Yêu cầu | Trạng thái |
| --- | --- | --- | --- |
| OTH-1 | Cài đặt | Có file setup tự dò và cài thư viện Python | Đã chốt |
| OTH-2 | Cài đặt | Thay cách khởi động bằng `.bat` | Đã chốt |
| OTH-3 | Cài đặt | Dùng `uv` và một lệnh `cds`; PostGIS chạy bằng Docker Compose | Đã chốt phần Docker Compose |
| OTH-4 | Cơ sở dữ liệu | PostgreSQL có PostGIS lưu tài khoản, việc, thông tin mô tả, polygon; tệp kết quả trên đĩa | Đã chốt |
| OTH-5 | Ngôn ngữ | API tiếng Anh, tên nội bộ Python tiếng Việt | Đã chốt |
| OTH-6 | Ngôn ngữ | Giao diện, thông báo lỗi, `status_label` tiếng Việt | Đề xuất |
| OTH-7 | Thời hạn | Bản đầu hoàn thành trước 2026-11-12, làm đủ mọi phần | Đã chốt |
| OTH-8 | Mã nguồn | Repo chuyển sang hệ thống; gắn tag bản plugin cuối rồi xóa plugin khỏi nhánh chính | Đã chốt |

## Appendix A: Glossary

| Thuật ngữ | Giải thích |
| --- | --- |
| API | Giao diện lập trình ứng dụng |
| CSP | Content Security Policy, chính sách bảo mật nội dung của trình duyệt |
| ExG | Excess Green, chỉ số độ xanh tính từ ảnh RGB |
| Flycam | Thiết bị bay chụp ảnh, ở đây là ảnh không có tọa độ |
| GeoTIFF | Ảnh TIFF có kèm tọa độ |
| Hệ thống lớn | Hệ thống quản lý tài nguyên TBU |
| JWT | JSON Web Token, mã xác thực người dùng |
| M6 | Thuật toán lai được chọn sau khi so 6 phương pháp |
| NDVI | Chỉ số thực vật chuẩn hóa |
| RTK | Đo tọa độ chính xác cao ngoài thực địa |
| SHP | Shapefile, định dạng dữ liệu vector |
| TBU | Đơn vị vận hành hệ thống lớn, theo tên miền `tbu.edu.vn` |
| UAV | Thiết bị bay không người lái |
| VN-2000 | Hệ tọa độ quốc gia Việt Nam |
| OAuth | Cơ chế ủy quyền đăng nhập qua bên thứ ba, kiểu Login with Google |
| PostGIS | Phần mở rộng dữ liệu không gian của PostgreSQL |
| Service Account | Tài khoản dành cho máy của Google Cloud, dùng để gọi Earth Engine |

## Appendix B: Analysis Models

Hệ thống đề xuất là modular monolith: một codebase, hai vai trò chạy là API và worker. Mô hình dưới đây là đề xuất kỹ thuật, chưa triển khai.

### B.1 Kiến trúc

Sơ đồ kiến trúc nằm ở [SAD mục 4](sad.md).

API và bộ quét cùng gọi Dịch vụ việc. Worker lấy việc từ PostgreSQL và chạy Lõi tính toán trong tiến trình con.

### B.2 Trạng thái việc

Sơ đồ trạng thái nằm ở [SAD mục 6.1](sad.md).

Việc đang `running` không được xóa. Việc `done` hoặc `failed` được người tạo xóa.

### B.3 Design pattern

| Pattern | Áp dụng ở đâu | Lý do |
| --- | --- | --- |
| Job Queue và Worker | Bảng việc trong PostgreSQL | Khởi động lại không mất việc |
| State Machine | Bảng chuyển trạng thái | Chặn thao tác sai trạng thái |
| Service Layer | Tạo, gửi, xóa việc | API và bộ quét dùng chung một luồng |
| Process Isolation | Tiến trình con cho mỗi việc | Lỗi nặng không sập máy chủ |
| Strategy | Pipeline UAV, flycam, Sentinel-2 | Ba loại việc cùng một hàng đợi và cách báo tiến độ |
| Adapter | Liên kết TBU | Đổi từ form sang OAuth mà không sửa phần còn lại |
| Anti-Corruption Layer | Module tích hợp TBU | Định dạng không thống nhất chỉ nằm một chỗ |
| Policy | File quyền xem và xóa | Đổi quy tắc ở một chỗ |

Không dùng: microservices, Celery/Redis, CQRS, Event Sourcing, DI container.

## Appendix C: To Be Determined List

| Mã | Nội dung | Trạng thái |
| --- | --- | --- |
| TBD-7 | Nội dung thầy muốn "điều chỉnh lại" ở phần Sentinel-2 | Còn mở, chờ thầy trao đổi |
| TBD-9 | Cấu hình máy riêng, số việc chạy song song, số người dùng | Còn mở |
| TBD-18 | Cách hệ thống lớn xác thực khi đọc API | Còn mở |
| TBD-19 | Thời điểm TBU có trang ủy quyền kiểu OAuth | Còn mở |
| TBD-20 | Nguồn ranh giới 34 tỉnh | Còn mở |
| TBD-1 | Yêu cầu ảnh flycam | Đã đóng: so 2 ảnh, báo pixel |
| TBD-2 | Chỉ số nghiệm thu | Đã đóng: tỉ lệ nhầm |
| TBD-3 | Dữ liệu chuẩn | Đã đóng: giải đoán mù |
| TBD-4 | Ngưỡng mất cây | Đã đóng: không còn tán mới tính |
| TBD-5 | Giới hạn ảnh đầu vào | Đã đóng: nhận tất cả, thêm bước xử lý |
| TBD-6 | Diện tích khu bay | Đã đóng: giữ 100 ha, tăng sau được |
| TBD-8 | Thư mục quét | Đã đóng: trên máy chủ |
| TBD-10 | Tệp giữ lại | Đã đóng: tất cả kết quả |
| TBD-11 | Tự xóa | Đã đóng: không |
| TBD-12 | Cách xóa | Đã đóng: xóa hẳn, có xác nhận |
| TBD-13 | PostgreSQL | Đã đóng: form thông tin việc, lưu PostGIS |
| TBD-14 | Phân quyền | Đã đóng: xem hết, người tạo và quản trị xóa |
| TBD-15 | Thời hạn | Đã đóng: 2026-11-12 |
| TBD-16 | Đẩy kết quả | Đã đóng: TBU tự đọc API |
| TBD-17 | Đăng nhập bằng cookie | Đã đóng: không dùng, vì đặt trên subdomain |
