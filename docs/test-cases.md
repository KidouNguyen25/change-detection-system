# Test Cases - Hệ thống biến động

Phiên bản 0.2, bản nháp, ngày 2026-11-10. Kế hoạch: [test-plan.md](test-plan.md).

Mức: U unit, I integration, E end-to-end, M thủ công, A độ chính xác. Ưu tiên: C cao, T trung bình, L thấp.

## 1. Phân tích UAV

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-UAV-01 | REQ-UAV-1 | I | C | Chạy job với cặp GeoTIFF nhỏ có vùng thay đổi đã biết | Job `done`, tìm thấy vùng thay đổi |
| TC-UAV-02 | REQ-UAV-1 | U | C | Hai ảnh giống hệt nhau | Không có vùng thay đổi |
| TC-UAV-03 | REQ-UAV-2 | U | C | Vùng từ nền trống sang có tán | Lớp 1 |
| TC-UAV-04 | REQ-UAV-2, REQ-UAV-7 | U | C | Vùng từ có tán sang không còn tán xanh, mất kết cấu | Lớp 2 |
| TC-UAV-05 | REQ-UAV-2, REQ-UAV-7 | U | C | Tán giảm xanh nhưng còn kết cấu | Lớp 3, không phải lớp 2 |
| TC-UAV-06 | REQ-UAV-2 | U | C | Tán sẵn có xanh lên | Lớp 3 |
| TC-UAV-07 | REQ-UAV-2 | U | T | `CDS_CLASS3_ENABLED=false`, dữ liệu của TC-UAV-05 | Lớp 0 |
| TC-UAV-08 | REQ-UAV-3 | U | C | Vùng thay đổi 49 m² và 50 m² | 49 m² bị bỏ, 50 m² được giữ |
| TC-UAV-09 | REQ-UAV-4 | U | C | Ảnh pixel 5 cm | Lưới phân tích khoảng 25 cm |
| TC-UAV-10 | REQ-UAV-4 | U | C | Ảnh pixel 25 cm | Chạy được, mỗi ô một pixel |
| TC-UAV-11 | REQ-UAV-6 | I | C | Ảnh hệ EPSG:4326 | Chuyển sang CRS mét, job `done`, diện tích đúng |
| TC-UAV-12 | REQ-UAV-6 | I | C | Ảnh xoay lưới | Chuyển về lưới chuẩn, job `done` |
| TC-UAV-13 | REQ-UAV-6 | I | T | Hai ảnh khác CRS | Kết quả nằm đúng vị trí |
| TC-UAV-14 | REQ-UAV-8 | U | T | Ảnh 1 kênh | Lỗi tiếng Việt, job `failed` |
| TC-UAV-15 | REQ-UAV-8 | U | T | Hai ảnh không chồng lấp | Lỗi tiếng Việt, job `failed` |
| TC-UAV-16 | REQ-UAV-9 | I | T | Gửi `params` có tham số khác `min_area_m2` | `400` |
| TC-UAV-17 | NFR-3 | U | T | Vùng vượt 16 triệu ô | Tự tăng kích thước ô, có cảnh báo |
| TC-UAV-18 | REQ-UAV-5, UAV-06 | M | C | Cài trên máy sạch, không có QGIS | Không cần QGIS, không cần GPU |
| TC-UAV-19 | NFR-15 | A | C | Chạy trên dữ liệu giả lập | Có báo cáo sai số theo 4 lớp mới |
| TC-UAV-20 | NFR-15 | A | C | Giải đoán mù trên cặp ảnh thật | Tỉ lệ nhầm dưới 3–4 % (chưa nghiệm thu thực địa) |

## 2. Flycam

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-FLY-01 | REQ-FLY-1 | I | C | Hai ảnh JPEG không tọa độ | Job được nhận |
| TC-FLY-02 | REQ-FLY-2 | U | C | Ảnh sau là ảnh trước đã dịch và xoay nhẹ | Căn đúng, sai lệch nhỏ |
| TC-FLY-03 | REQ-FLY-2 | U | C | Hai ảnh của hai khu khác nhau | Job `failed`, báo khớp kém |
| TC-FLY-04 | REQ-FLY-3 | U | C | Vùng thay đổi đã biết số pixel | `result.pixels` đúng, `areas` là `null` |
| TC-FLY-05 | REQ-FLY-4 | U | T | Vùng nhỏ hơn và bằng `min_pixels` | Vùng nhỏ hơn bị bỏ |
| TC-FLY-06 | REQ-FLY-5 | I | C | Job xong | Có PNG và `thong_ke.json`, không có SHP |
| TC-FLY-07 | REQ-FLY-2 | M | C | Cặp flycam thật | Căn đúng hoặc báo khớp kém |

## 3. Xuất kết quả

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-OUT-01 | REQ-OUT-1 | I | C | Đọc SHP sau job | Một tệp SHP, `THAY_DOI` chỉ có 0 và 1, đúng theo lớp |
| TC-OUT-02 | REQ-OUT-2 | I | C | Đọc SHP | Có `GHI_CHU`, `MA_LOAI`, `LOAI`, `DIEN_TICH` |
| TC-OUT-03 | REQ-OUT-3 | I | C | Xem thư mục kết quả | Mọi tệp nằm trong `data/results/<job>/` |
| TC-OUT-04 | REQ-OUT-4 | M | C | Mở bản đồ PNG, PDF | Đúng màu, có chú giải 4 lớp |
| TC-OUT-05 | REQ-OUT-5 | I | C | So `dien_tich.csv` với tổng `DIEN_TICH` trong SHP | Khớp |
| TC-OUT-06 | REQ-OUT-1 | M | T | Mở SHP bằng QGIS | Mở được, đúng vị trí |

## 4. Nhận ảnh và xử lý job

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-JOB-01 | REQ-JOB-1 | I | C | Tạo job, tải 2 ảnh, gọi `submit` | Lần lượt `waiting_images`, `queued`, `running`, `done` |
| TC-JOB-02 | REQ-JOB-1 | I | C | `submit` khi thiếu ảnh sau | `400` |
| TC-JOB-03 | REQ-JOB-1 | I | T | Tải ảnh vào job đã `queued` | `409` |
| TC-JOB-04 | REQ-JOB-1 | I | C | Tạo job từ 2 ảnh trong thư viện | Không hỗ trợ (API hiện chỉ tải trực tiếp) |
| TC-JOB-05 | REQ-JOB-1 | I | C | `before_image` nằm ngoài thư viện | `400` |
| TC-JOB-06 | REQ-JOB-2 | I | C | Chép 2 ảnh có `truoc`, `sau` vào inbox | Không hỗ trợ (không có bộ quét thư mục) |
| TC-JOB-07 | REQ-JOB-2 | I | T | Ảnh đang chép dở | Không hỗ trợ |
| TC-JOB-08 | REQ-JOB-3 | E | C | Tải 2 ảnh trên web | Thấy tiến độ và kết quả |
| TC-JOB-09 | REQ-JOB-4 | I | T | 2 ảnh tên không rõ trước/sau | Không áp dụng (API yêu cầu `before`/`after` rõ ràng) |
| TC-JOB-10 | REQ-JOB-5 | I | C | Tắt worker khi job `running`, khởi động lại | Job được chạy lại, không mất |
| TC-JOB-11 | REQ-JOB-5 | I | C | Hai worker cùng lấy một job | Chỉ một worker lấy được |
| TC-JOB-12 | REQ-JOB-6, NFR-2 | I | C | Đặt giới hạn thời gian rất nhỏ | Job `failed`, tiến trình con bị dừng |
| TC-JOB-13 | REQ-JOB-6, NFR-6 | I | C | Tiến trình con chết đột ngột | Job `failed`, worker vẫn chạy |
| TC-JOB-14 | REQ-JOB-7 | I | C | Tải tệp vượt 4 GB theo `Content-Length` | `413`, không ghi đĩa |
| TC-JOB-15 | NFR-7 | I | C | Ngắt kết nối giữa lúc tải | Không có ảnh hoàn chỉnh, được tải lại |
| TC-JOB-15 | REQ-JOB-1 | I | C | `X-File-Name` chứa `../` | Tệp vẫn nằm trong thư mục job |

## 5. Xem và tải kết quả

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-VIEW-01 | REQ-VIEW-1 | E | C | Mở job xong | Bản đồ nhiều màu, có chú thích, ẩn/hiện được lớp |
| TC-VIEW-02 | REQ-VIEW-2 | E | C | Mở job xong | Bảng diện tích từng lớp khớp `dien_tich.csv` |
| TC-VIEW-03 | REQ-VIEW-3 | I | C | Đọc job đang chạy | `progress` tăng dần, `step` thay đổi |
| TC-VIEW-04 | REQ-VIEW-4 | I | T | `limit=2&offset=2` | Đúng trang, `total` đúng |
| TC-VIEW-05 | REQ-VIEW-4 | I | T | `limit=500` | Tối đa 200 |
| TC-VIEW-06 | REQ-AUTH-5 | I | C | Tải tệp với tên chứa `..` | `400` |

## 6. Xóa dữ liệu

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-DATA-01 | REQ-DATA-1 | I | C | Sau job xong | Còn đủ tệp kết quả và ảnh xem trước |
| TC-DATA-02 | REQ-DATA-3 | I | C | Sau job xong | Ảnh tải lên đã bị xóa (khi `done`), giữ lại khi `failed` |
| TC-DATA-03 | REQ-DATA-4, NFR-8 | I | C | Xóa job dùng ảnh thư viện | Không áp dụng (không có thư viện ảnh máy chủ) |
| TC-DATA-04 | REQ-DATA-2, REQ-DATA-6 | I | C | Người tạo xóa job | `204`, mất bản ghi, polygon và thư mục kết quả |
| TC-DATA-05 | REQ-DATA-5 | I | C | Xóa job `running` | `409` |
| TC-DATA-06 | REQ-DATA-5 | I | C | Người khác xóa job | `403` |
| TC-DATA-07 | REQ-DATA-5 | I | C | Quản trị xóa job của người khác | `204` |
| TC-DATA-08 | REQ-DATA-8 | E | C | Bấm xóa rồi hủy xác nhận | Job còn nguyên |

## 7. Tài khoản, đổi mật khẩu và khóa API

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-AUTH-01 | REQ-AUTH-1 | I | C | `cds user create` | Tài khoản đăng nhập được |
| TC-AUTH-02 | NFR-10 | I | C | Đọc DB | Chỉ có giá trị băm Argon2 |
| TC-AUTH-03 | REQ-AUTH-1 | I | C | Đăng nhập sai mật khẩu | `401` |
| TC-AUTH-04 | REQ-AUTH-1 | I | C | Tài khoản bị khóa | `401`, phiên cũ mất hiệu lực |
| TC-AUTH-05 | REQ-AUTH-5, NFR-9 | I | C | Gọi mọi route cần phiên khi không có cookie | `401` |
| TC-AUTH-06 | REQ-AUTH-5 | I | C | Gọi `/api/health` khi không có cookie | `200` |
| TC-AUTH-07 | REQ-AUTH-2 | I | C | Liên kết TBU | Không trong phạm vi |
| TC-AUTH-08 | REQ-AUTH-3 | I | C | Liên kết TBU | Không trong phạm vi |
| TC-AUTH-09 | REQ-AUTH-3, NFR-4 | I | C | TBU timeout | Không trong phạm vi |
| TC-AUTH-10 | REQ-AUTH-2 | I | C | TBU đã gắn với người khác | Không trong phạm vi |
| TC-AUTH-11 | REQ-AUTH-3 | I | C | TBU login | Không trong phạm vi |
| TC-AUTH-12 | REQ-AUTH-3 | I | C | TBU chưa liên kết | Không trong phạm vi |
| TC-AUTH-13 | REQ-AUTH-4, NFR-11 | I | C | Sau liên kết, tìm mật khẩu/token trong DB | Không trong phạm vi |
| TC-AUTH-14 | REQ-AUTH-6 | I | C | Người dùng thứ hai đọc danh sách job | Thấy mọi job |
| TC-AUTH-15 | NFR-14 | I | C | Xem `Set-Cookie` | Có `HttpOnly`, `SameSite=Lax` |
| TC-AUTH-16 | NFR-12 | M | C | Form TBU qua HTTP từ máy khác | Không trong phạm vi |
| TC-AUTH-17 | REQ-AUTH-3 | M | C | TBU thật | Không trong phạm vi |
| TC-AUTH-18 | REQ-AUTH-5 | I | C | `POST` có `Origin` lạ | Bị từ chối |
| TC-AUTH-19 | REQ-AUTH-3 | I | C | Đổi mật khẩu: nhập sai mật khẩu cũ | Lỗi 401 trên form, không bị đá ra login |
| TC-AUTH-20 | REQ-AUTH-3 | I | C | Đổi mật khẩu: mật khẩu mới < 12 ký tự | `400` |
| TC-AUTH-21 | REQ-AUTH-3 | I | C | Đổi mật khẩu: xác nhận không khớp | Lỗi trên form |
| TC-AUTH-22 | REQ-AUTH-3 | I | C | Đổi mật khẩu: trùng mật khẩu cũ | Lỗi trên form |
| TC-AUTH-23 | REQ-AUTH-3 | I | C | Đổi mật khẩu thành công | 200, chuyển về login, mật khẩu cũ bị từ chối |
| TC-AUTH-24 | REQ-AUTH-4 | I | C | Đăng nhập sai 5 lần trong 15 phút | Lần 6 trả `429` |
| TC-AUTH-25 | REQ-AUTH-4 | I | C | Rate limit theo username + IP | Đúng cặp username+IP bị chặn |
| TC-AUTH-26 | REQ-AUTH-4 | I | C | Rate limit reset sau 15 phút | Được thử lại sau thời gian chờ |
| TC-AUTH-27 | REQ-AUTH-5 | I | C | Tạo khóa API (`cds key create`) | Khóa `cds_...` hiện 1 lần |
| TC-AUTH-28 | REQ-AUTH-5 | I | C | Liệt kê khóa | Trả prefix, created_at, expires_at, last_used_at |
| TC-AUTH-29 | REQ-AUTH-5 | I | C | Thu hồi khóa | `204`, khóa không dùng được |
| TC-AUTH-29 | REQ-AUTH-6 | I | C | Khóa Bearer xác thực API | Phép truy cập theo quyền tài khoản |
| TC-AUTH-30 | REQ-AUTH-6 | I | C | Khóa Bearer không quản lý khóa | `403` khi gọi `/api/keys` |
| TC-AUTH-31 | REQ-AUTH-7 | E | C | Trang đổi mật khẩu (`#/profile/password`) hiển thị form 3 trường, validation client, gọi API, thành công chuyển về login | Hiển thị lỗi 401 trên form khi sai mật khẩu cũ, không bị đá ra login; thành công chuyển về login; ảnh `tmp/web_stage3_*` |

## 8. Đọc API (ngoài phạm vi)

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-READ-01 | REQ-READ-1 | I | C | Client đọc `/api/jobs`, `/api/jobs/{id}` | Trả đúng theo API Specification |

## 9. Sentinel-2 (ngoài phạm vi)

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-S2-01 đến TC-S2-13 | REQ-S2-* | - | - | Sentinel-2/Earth Engine | Không trong phạm vi bản này |

## 10. Form thông tin việc và cơ sở dữ liệu

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-DB-01 | REQ-DB-1 | I | C | Tạo job có đủ `metadata` | Lưu và trả đúng |
| TC-DB-02 | REQ-DB-1 | I | T | `province_id` không tồn tại | Không validate (không có danh mục) |
| TC-DB-03 | REQ-DB-1 | E | C | Chọn tỉnh, huyện trên form | Không có danh mục tỉnh/huyện |
| TC-DB-04 | REQ-DB-2 | I | C | Sau job UAV | Polygon trong `change_polygons`, tổng diện tích khớp |
| TC-DB-05 | OTH-4 | I | C | Chạy migration trên DB trống | Đủ bảng và extension |
| TC-DB-06 | OTH-4 | I | T | Xóa tài khoản đã tạo job | Job còn, `created_by` là NULL |

## 11. Phi chức năng và cài đặt

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-NFR-01 | NFR-1 | I | T | Thả ảnh vào inbox | Không có bộ quét thư mục |
| TC-NFR-02 | NFR-13 | I | C | Quét repo | Không có khóa hay mật khẩu |
| TC-NFR-03 | NFR-16, OTH-1 | M | C | Máy Windows sạch, làm theo README | Chạy được |
| TC-NFR-04 | NFR-16, OTH-1 | M | C | Máy Linux sạch, làm theo README | Chạy được |
| TC-NFR-05 | NFR-17 | I | C | Khởi động lại toàn bộ | Job đang chờ vẫn còn |
| TC-NFR-06 | OTH-2 | M | T | Kiểm tra repo | Không cần tệp `.bat` để chạy |
| TC-NFR-07 | OTH-5 | I | T | So OpenAPI với API Specification | Khớp đường dẫn và tên trường |
| TC-NFR-08 | OTH-6 | E | L | Gây lỗi trên web | Thông báo tiếng Việt |
| TC-NFR-09 | NFR-5 | I | T | `CDS_WORKER_CONCURRENCY=2`, tạo 3 job | Chỉ 1 worker đơn luồng |
| TC-NFR-10 | NFR-18 | U | T | Kiểm tra import trong code | Chỉ `tich_hop` gọi hệ thống ngoài |
| TC-NFR-11 | OTH-3 | M | C | Chạy `uv sync`, `docker compose up -d db` trên máy sạch | Môi trường và PostGIS sẵn sàng |
| TC-NFR-12 | OTH-8 | M | C | Xem nhánh chính và tag sau khi gỡ plugin | Plugin không còn ở nhánh chính, vẫn lấy được từ tag |

## 12. Yêu cầu chưa kiểm thử được

| Yêu cầu | Lý do |
|---|---|
| REQ-JOB-5 (khôi phục job `running` sau restart) | Chưa có test tích hợp full-stack |
| REQ-DATA-7 (tự xóa kết quả cũ) | Không có cơ chế tự động |
| NFR-4 (số tiến trình song song) | Worker đơn luồng, chưa cấu hình concurrency |
| NFR-15 (độ chính xác < 3-4%) | Chỉ có hồi quy trên dữ liệu giả lập, chưa nghiệm thu thực địa |
| NFR-16 (Linux) | Chỉ test trên Windows |
| NFR-17 (tin cậy khi restart) | Chưa test full-stack |