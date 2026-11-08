# Test Cases - Hệ thống biến động

Phiên bản 0.1, bản nháp, ngày 2026-11-09. Kế hoạch: [test-plan.md](test-plan.md).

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
| TC-UAV-20 | NFR-15 | A | C | Giải đoán mù trên cặp ảnh thật | Tỉ lệ nhầm dưới 3–4 % |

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
| TC-JOB-04 | REQ-JOB-1 | I | C | Tạo job từ 2 ảnh trong thư viện | Vào hàng đợi ngay |
| TC-JOB-05 | REQ-JOB-1 | I | C | `before_image` nằm ngoài thư viện | `400` |
| TC-JOB-06 | REQ-JOB-2 | I | C | Chép 2 ảnh có `truoc`, `sau` vào inbox | Tự tạo job, đúng vai trò |
| TC-JOB-07 | REQ-JOB-2 | I | T | Ảnh đang chép dở | Chỉ tạo job sau khi tệp ổn định |
| TC-JOB-08 | REQ-JOB-3 | E | C | Tải 2 ảnh trên web | Thấy tiến độ và kết quả |
| TC-JOB-09 | REQ-JOB-4 | I | T | 2 ảnh tên không rõ trước/sau | Xếp theo tên, có cảnh báo |
| TC-JOB-10 | REQ-JOB-5 | I | C | Tắt worker khi job `running`, khởi động lại | Job được chạy lại, không mất |
| TC-JOB-11 | REQ-JOB-5 | I | C | Hai worker cùng lấy một job | Chỉ một worker lấy được |
| TC-JOB-12 | REQ-JOB-6, NFR-2 | I | C | Đặt giới hạn thời gian rất nhỏ | Job `failed`, tiến trình con bị dừng |
| TC-JOB-13 | REQ-JOB-6, NFR-6 | I | C | Tiến trình con chết đột ngột | Job `failed`, worker vẫn chạy |
| TC-JOB-14 | REQ-JOB-7 | I | C | Tải tệp vượt 4 GB theo `Content-Length` | `413`, không ghi đĩa |
| TC-JOB-15 | NFR-7 | I | C | Ngắt kết nối giữa lúc tải | Không có ảnh hoàn chỉnh, được tải lại |
| TC-JOB-16 | REQ-JOB-1 | I | C | `X-File-Name` chứa `../` | Tệp vẫn nằm trong thư mục job |

## 5. Xem và tải kết quả

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-VIEW-01 | REQ-VIEW-1 | E | C | Mở job xong | Bản đồ nhiều màu, có chú thích, ẩn/hiện được lớp |
| TC-VIEW-02 | REQ-VIEW-2 | E | C | Mở job xong | Bảng diện tích từng lớp khớp `dien_tich.csv` |
| TC-VIEW-03 | REQ-VIEW-3 | I | C | Đọc job đang chạy | `progress` tăng dần, `step` thay đổi |
| TC-VIEW-04 | REQ-VIEW-4 | I | T | `limit=2&offset=2` | Đúng trang, `total` đúng |
| TC-VIEW-05 | REQ-VIEW-4 | I | T | `limit=500` | Tối đa 200 hoặc `400`, theo API Specification |
| TC-VIEW-06 | REQ-AUTH-5 | I | C | Tải tệp với tên chứa `..` | `400` |

## 6. Xóa dữ liệu

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-DATA-01 | REQ-DATA-1 | I | C | Sau job xong | Còn đủ tệp kết quả và ảnh xem trước |
| TC-DATA-02 | REQ-DATA-3 | I | C | Sau job xong | Ảnh tải lên đã bị xóa |
| TC-DATA-03 | REQ-DATA-4, NFR-8 | I | C | Xóa job dùng ảnh thư viện | Ảnh thư viện còn nguyên |
| TC-DATA-04 | REQ-DATA-2, REQ-DATA-8 | I | C | Người tạo xóa job | `204`, mất bản ghi, polygon và thư mục kết quả |
| TC-DATA-05 | REQ-DATA-5 | I | C | Xóa job `running` | `409` |
| TC-DATA-06 | REQ-DATA-6 | I | C | Người khác xóa job | `403` |
| TC-DATA-07 | REQ-DATA-6 | I | C | Quản trị xóa job của người khác | `204` |
| TC-DATA-08 | REQ-DATA-8 | E | C | Bấm xóa rồi hủy xác nhận | Job còn nguyên |
| TC-DATA-09 | REQ-DATA-7 | I | T | Job cũ để lâu, chạy tác vụ nền | Không bị xóa |

## 7. Tài khoản và liên kết TBU

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-AUTH-01 | REQ-AUTH-1 | I | C | `cds user create` | Tài khoản đăng nhập được |
| TC-AUTH-02 | NFR-10 | I | C | Đọc DB | Chỉ có giá trị băm Argon2 |
| TC-AUTH-03 | REQ-AUTH-1 | I | C | Đăng nhập sai mật khẩu | `401` |
| TC-AUTH-04 | REQ-AUTH-1 | I | C | Tài khoản bị khóa | `401`, phiên cũ mất hiệu lực |
| TC-AUTH-05 | REQ-AUTH-5, NFR-9 | I | C | Gọi mọi route cần phiên khi không có cookie | `401` |
| TC-AUTH-06 | REQ-AUTH-5 | I | C | Gọi `/api/health` khi không có cookie | `200` |
| TC-AUTH-07 | REQ-AUTH-2 | I | C | Liên kết, TBU giả lập trả `200` | Lưu `tbu_user_id` |
| TC-AUTH-08 | REQ-AUTH-3 | I | C | Liên kết, TBU giả lập trả `401` | `401`, không lưu gì |
| TC-AUTH-09 | REQ-AUTH-3, NFR-4 | I | C | TBU giả lập quá 5 giây | `503` |
| TC-AUTH-10 | REQ-AUTH-2 | I | C | Tài khoản TBU đã gắn với người khác | `409` |
| TC-AUTH-11 | REQ-AUTH-3 | I | C | `POST /api/auth/tbu/login` với tài khoản đã liên kết | `200`, đúng tài khoản riêng |
| TC-AUTH-12 | REQ-AUTH-3 | I | C | Tài khoản TBU chưa liên kết | `403` |
| TC-AUTH-13 | REQ-AUTH-4, NFR-11 | I | C | Sau liên kết, tìm mật khẩu và token trong DB, log, tệp | Không có |
| TC-AUTH-14 | REQ-AUTH-6 | I | C | Người dùng thứ hai đọc danh sách job | Thấy mọi job |
| TC-AUTH-15 | NFR-14 | I | C | Xem `Set-Cookie` | Có `HttpOnly`, `SameSite=Lax` |
| TC-AUTH-16 | NFR-12 | M | C | Mở form TBU qua HTTP từ máy khác | Bị chặn hoặc có cảnh báo, không gửi được |
| TC-AUTH-17 | REQ-AUTH-3 | M | C | Liên kết với tài khoản TBU thật, người có tài khoản tự nhập | Liên kết thành công |
| TC-AUTH-18 | REQ-AUTH-5 | I | C | `POST` có `Origin` lạ | Bị từ chối |

## 8. Đồng bộ và đọc API

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-SYNC-01 | REQ-SYNC-1 | I | C | TBU giả lập trả danh sách | Lưu tỉnh, huyện, khu vực |
| TC-SYNC-02 | REQ-SYNC-1 | I | T | Chạy đồng bộ hai lần | Không trùng dòng |
| TC-SYNC-03 | REQ-SYNC-1 | I | T | TBU lỗi khi đồng bộ | Giữ dữ liệu cũ, có log |
| TC-SYNC-04 | REQ-SYNC-1 | U | T | Dữ liệu có cả `province` và `Province` | Đọc đúng |
| TC-SYNC-05 | REQ-SYNC-2 | I | L | Kiểm tra lời gọi ra ngoài | Không gọi `spatial-layers` |
| TC-READ-01 | REQ-READ-1 | I | C | Client đọc `/api/jobs`, `/api/jobs/{id}` | Trả đúng theo API Specification |

## 9. Sentinel-2

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-S2-01 | REQ-S2-1 | I | C | Earth Engine giả lập, tra ngày | Danh sách ngày có `cloud_percent` |
| TC-S2-02 | REQ-S2-2 | U | C | Hai khoảng thời gian | Đúng khoảng ngày gửi lên Earth Engine |
| TC-S2-03 | REQ-S2-2 | I | C | `period_before` kết thúc sau `period_after` | `400` |
| TC-S2-04 | REQ-S2-3 | U | C | Giá trị NDVI hai kỳ | Đúng lớp theo ngưỡng |
| TC-S2-05 | REQ-S2-4 | I | C | Tải GeoJSON polygon | Trả `geometry` |
| TC-S2-06 | REQ-S2-4 | I | C | Tải zip SHP | Trả `geometry` |
| TC-S2-07 | REQ-S2-4 | I | C | Tệp không có polygon | `400` |
| TC-S2-08 | REQ-S2-4 | E | C | Vẽ vùng trên bản đồ | Tạo được job |
| TC-S2-09 | REQ-S2-4, REQ-S2-5 | I | C | Chọn ranh giới | Tạo được job, có cảnh báo về nguồn |
| TC-S2-10 | REQ-S2-6 | I | C | Thiếu khóa Service Account | Lỗi rõ ràng, khóa không xuất hiện trong log |
| TC-S2-11 | REQ-S2-7 | I | T | Vùng vượt 50 tile | Có `warnings` |
| TC-S2-12 | REQ-S2-1, REQ-S2-2 | M | C | Earth Engine thật, tỉnh Thái Bình cũ | Ra kết quả và bản đồ web |
| TC-S2-13 | REQ-S2-6 | I | T | Earth Engine hết hạn mức | Job `failed`, thông báo rõ |

## 10. Form thông tin việc và cơ sở dữ liệu

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-DB-01 | REQ-DB-1 | I | C | Tạo job có đủ `metadata` | Lưu và trả đúng |
| TC-DB-02 | REQ-DB-1 | I | T | `province_id` không tồn tại | `400` |
| TC-DB-03 | REQ-DB-1 | E | C | Chọn tỉnh, huyện trên form | Huyện lọc theo tỉnh |
| TC-DB-04 | REQ-DB-2 | I | C | Sau job UAV | Polygon trong `change_polygons`, tổng diện tích khớp |
| TC-DB-05 | OTH-4 | I | C | Chạy migration trên DB trống | Đủ bảng và extension |
| TC-DB-06 | OTH-4 | I | T | Xóa tài khoản đã tạo job | Job còn, `created_by` là NULL |

## 11. Phi chức năng và cài đặt

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-NFR-01 | NFR-1 | I | T | Thả ảnh vào inbox | Job xuất hiện trong khoảng chu kỳ quét cộng thời gian ổn định |
| TC-NFR-02 | NFR-13 | I | C | Quét repo | Không có khóa hay mật khẩu |
| TC-NFR-03 | NFR-16, OTH-1 | M | C | Máy Windows sạch, làm theo README | Chạy được |
| TC-NFR-04 | NFR-16, OTH-1 | M | C | Máy Linux sạch, làm theo README | Chạy được |
| TC-NFR-05 | NFR-17 | I | C | Khởi động lại toàn bộ | Job đang chờ vẫn còn |
| TC-NFR-06 | OTH-2 | M | T | Kiểm tra repo | Không cần tệp `.bat` để chạy |
| TC-NFR-07 | OTH-5 | I | T | So OpenAPI với API Specification | Khớp đường dẫn và tên trường |
| TC-NFR-08 | OTH-6 | E | L | Gây lỗi trên web | Thông báo tiếng Việt |
| TC-NFR-09 | NFR-5 | I | T | `CDS_WORKER_CONCURRENCY=2`, tạo 3 job | Tối đa 2 job `running` cùng lúc |
| TC-NFR-10 | NFR-18 | U | T | Kiểm tra import trong code | Chỉ `tich_hop` gọi hệ thống ngoài |
| TC-NFR-11 | OTH-3 | M | C | Chạy `uv sync`, `docker compose up -d db` trên máy sạch | Môi trường và PostGIS sẵn sàng |
| TC-NFR-12 | OTH-8 | M | C | Xem nhánh chính và tag sau khi gỡ plugin | Plugin không còn ở nhánh chính, vẫn lấy được từ tag |

## 12. Yêu cầu chưa kiểm thử được

| Yêu cầu | Lý do |
|---|---|
| REQ-READ-2 | Cách hệ thống lớn xác thực khi đọc API chưa chốt (TBD-18) |
| OTH-7 | Là mốc thời gian, không phải chức năng |
