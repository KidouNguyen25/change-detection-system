# Test Cases - Hệ thống biến động

Phiên bản 0.3, ngày 2026-11-11. Kế hoạch: [test-plan.md](test-plan.md).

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
| TC-UAV-17 | NFR-2 | U | T | Vùng vượt giới hạn số ô | Tự tăng kích thước ô, có cảnh báo |
| TC-UAV-18 | REQ-UAV-5, REQ-UAV-6 | M | C | Cài trên máy sạch, không có QGIS | Không cần QGIS, không cần GPU |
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

## 3. Sentinel-2

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-S2-01 | REQ-S2-1, REQ-S2-2 | I | C | Gọi `GET /api/sentinel2/pair` với ngày mục tiêu, AOI, cloud_threshold=15 | Trả cặp cảnh, `cloud_threshold_used: 15` |
| TC-S2-02 | REQ-S2-2 | U | C | Gọi `pair` với `cloud_threshold=-1` hoặc `101` | `400` |
| TC-S2-03 | REQ-S2-2 | U | C | Gọi `pair` với `cloud_threshold=NaN` | `400` |
| TC-S2-04 | REQ-S2-5 | I | C | AOI không có cảnh đạt mây/phủ/B4 | `422`, lỗi nêu tiêu chí và cảnh gần nhất kèm số liệu |
| TC-S2-05 | REQ-S2-5 | I | C | Có cảnh đạt mây/phủ/B4 nhưng không có triều xuống | `422`, lỗi nêu thiếu triều và cảnh gần nhất |
| TC-S2-06 | REQ-S2-6 | I | C | Chạy job Sentinel-2 với pipeline giả | Job `done`, có `s2_bien_dong.png`, `s2_thong_ke.json` |
| TC-S2-07 | REQ-S2-7 | I | C | Đọc tệp xuất vector (`s2_vung_bien_dong.shp`, `.csv`, `.txt`, `.kml`, `.kmz`) | Tệp tồn tại, diện tích tính bằng m² trên EPSG:32648, lọc <0.1 ha |
| TC-S2-08 | REQ-S2-8 | I | C | PUT EE key user A, GET user B credentials | User B `get_user_ee_credentials` trả `None` |
| TC-S2-09 | REQ-S2-9 | I | C | GET `/api/profile/earth-engine` sau khi PUT | Chỉ `configured`, `fingerprint`, `project`; không có khóa |
| TC-S2-10 | REQ-S2-10 | I | C | PUT EE key qua HTTP remote (không phải loopback) | `400` |
| TC-S2-11 | NFR-23 | U | C | Gọi `pair` với `cloud_threshold=150` | `400` |
| TC-S2-12 | NFR-24 | U | C | Gọi `pair` với AOI GeoJSON sai (Point, đỉnh >2000, tự giao, ngoài ranh) | `400` |
| TC-S2-13 | NFR-25 | I | C | Tải tệp không trong whitelist Sentinel-2 (`evil.exe`, `../etc/passwd`) | `400` |
| TC-S2-14 | NFR-25 | I | C | Tải tệp trong whitelist (`.png`, `.json`, `.csv`, `.geojson`, `.shp`, `.kml`, `.kmz`) | Không `400` (có thể `404` nếu chưa có file) |

## 4. Xuất kết quả

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-OUT-01 | REQ-OUT-1 | I | C | Đọc SHP sau job | Một tệp SHP, `THAY_DOI` chỉ có 0 và 1, đúng theo lớp |
| TC-OUT-02 | REQ-OUT-2 | I | C | Đọc SHP | Có `GHI_CHU`, `MA_LOAI`, `LOAI`, `DIEN_TICH` |
| TC-OUT-03 | REQ-OUT-3 | I | C | Xem thư mục kết quả | Mọi tệp nằm trong `data/results/<job>/` |
| TC-OUT-04 | REQ-OUT-4 | M | C | Mở bản đồ PNG, PDF | Đúng màu, có chú giải 4 lớp |
| TC-OUT-05 | REQ-OUT-5 | I | C | So `dien_tich.csv` với tổng `DIEN_TICH` trong SHP | Khớp |
| TC-OUT-06 | REQ-OUT-1 | M | T | Mở SHP bằng QGIS | Mở được, đúng vị trí |

## 5. Nhận ảnh và xử lý job

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-JOB-01 | REQ-JOB-1 | I | C | Tạo job, tải 2 ảnh, gọi `submit` | Lần lượt `waiting_images`, `queued`, `running`, `done` |
| TC-JOB-02 | REQ-JOB-1 | I | C | `submit` khi thiếu ảnh sau | `400` |
| TC-JOB-03 | REQ-JOB-1 | I | T | Tải ảnh vào job đã `queued` | `409` |
| TC-JOB-08 | REQ-VIEW-3 | E | C | Tải 2 ảnh trên web rồi theo dõi job | Thấy tiến độ và kết quả |
| TC-JOB-09 | REQ-JOB-4 | I | T | 2 ảnh tên không rõ trước/sau | Không áp dụng (API yêu cầu `before`/`after` rõ ràng) |
| TC-JOB-10 | REQ-JOB-5, NFR-17 | I | C | Tắt worker khi job `running`, khởi động lại | Job được chạy lại, không mất |
| TC-JOB-11 | REQ-JOB-5 | I | C | Hai worker cùng lấy một job | Chỉ một worker lấy được |
| TC-JOB-12 | REQ-JOB-6, NFR-1 | I | C | Đặt giới hạn thời gian rất nhỏ | Job `failed`, tiến trình con bị dừng |
| TC-JOB-13 | REQ-JOB-6, NFR-6 | I | C | Tiến trình con chết đột ngột | Job `failed`, worker vẫn chạy |
| TC-JOB-14 | REQ-JOB-3, NFR-3 | M | C | Tải tệp vượt 4 GB theo `Content-Length` | Chưa kiểm chứng tự động; mã trả `413` theo giới hạn 4 GB |
| TC-JOB-15 | NFR-7 | I | C | Ngắt kết nối giữa lúc tải | Không có ảnh hoàn chỉnh, được tải lại |
| TC-JOB-16 | REQ-JOB-2 | I | C | `X-File-Name` chứa `../` | Tệp vẫn nằm trong thư mục job |

## 5. Xem và tải kết quả

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-VIEW-01 | REQ-VIEW-1 | E | C | Mở job xong | Bản đồ nhiều màu, có chú thích, ẩn/hiện được lớp |
| TC-VIEW-02 | REQ-VIEW-2 | E | C | Mở job xong | Bảng diện tích từng lớp khớp `dien_tich.csv` |
| TC-VIEW-03 | REQ-VIEW-3 | I | C | Đọc job đang chạy | `progress` tăng dần, `step` thay đổi |
| TC-VIEW-04 | REQ-VIEW-4 | I | T | `limit=2&offset=2` | Đúng trang, `total` đúng |
| TC-VIEW-05 | REQ-VIEW-4 | I | T | `limit=500` | Tối đa 200 |
| TC-VIEW-06 | NFR-9 | I | C | Tải tệp với tên chứa `..` | `400`, không truy cập tài nguyên ngoài phạm vi xác thực |

## 6. Xóa dữ liệu

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-DATA-01 | REQ-DATA-1 | I | C | Sau job xong | Còn đủ tệp kết quả và ảnh xem trước |
| TC-DATA-02 | REQ-DATA-3 | I | C | Sau job xong | Ảnh tải lên đã bị xóa (khi `done`), giữ lại khi `failed` |
| TC-DATA-03 | REQ-DATA-4 | I | C | Xóa job `running` | `409`, job còn nguyên |
| TC-DATA-04 | REQ-DATA-2, REQ-DATA-5, REQ-DATA-6 | I | C | Người tạo xóa job | `204`, bản ghi bị xóa; thư mục dữ liệu chưa kiểm chứng độc lập |
| TC-DATA-05 | REQ-DATA-4 | I | C | Quản trị yêu cầu xóa job `running` | `409`, job còn nguyên |
| TC-DATA-06 | REQ-DATA-5 | I | C | Người khác xóa job | `403` |
| TC-DATA-07 | REQ-DATA-5 | I | C | Quản trị xóa job của người khác | `204` |
| TC-DATA-08 | REQ-DATA-2 | E | C | Bấm xóa rồi hủy xác nhận trên web | Job còn nguyên |
| TC-DATA-09 | REQ-DATA-7 | M | C | Để job `done` quá lâu rồi kiểm tra lại | Kết quả còn nguyên, không có tác vụ tự xóa (chưa kiểm chứng) |

## 7. Tài khoản, đổi mật khẩu và khóa API

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-AUTH-01 | REQ-AUTH-1, OTH-2 | I | C | `cds create-user` | Tài khoản đăng nhập được |
| TC-AUTH-02 | NFR-10 | I | C | Đọc DB | Chỉ có giá trị băm Argon2 |
| TC-AUTH-03 | REQ-AUTH-2 | I | C | Đăng nhập sai mật khẩu | `401` |
| TC-AUTH-04 | REQ-AUTH-2 | I | C | Tài khoản bị khóa | `401`, phiên cũ mất hiệu lực |
| TC-AUTH-05 | NFR-9 | I | C | Gọi route cần xác thực khi không có cookie hoặc khóa Bearer | `401` |
| TC-AUTH-06 | NFR-9 | I | C | Gọi `/api/health` khi không có cookie | `200` |
| TC-AUTH-18 | NFR-11 | I | C | `POST` có `Origin` lạ | Bị từ chối |
| TC-AUTH-19 | REQ-AUTH-3 | I | C | Đổi mật khẩu: nhập sai mật khẩu cũ | Lỗi 401 trên form, không bị đá ra login |
| TC-AUTH-20 | REQ-AUTH-3 | I | C | Đổi mật khẩu: mật khẩu mới < 12 ký tự | `400` |
| TC-AUTH-21 | REQ-AUTH-3 | I | C | Đổi mật khẩu: xác nhận không khớp | Lỗi trên form |
| TC-AUTH-22 | REQ-AUTH-3 | I | C | Đổi mật khẩu: trùng mật khẩu cũ | Lỗi trên form |
| TC-AUTH-23 | REQ-AUTH-3 | I | C | Đổi mật khẩu thành công | 200, chuyển về login, mật khẩu cũ bị từ chối |
| TC-AUTH-24 | REQ-AUTH-4, NFR-19 | I | C | Đăng nhập sai 5 lần trong 15 phút (`tests_cds/test_rate_limit.py`) | Lần 6 trả `429` |
| TC-AUTH-25 | REQ-AUTH-4, NFR-19 | I | C | Rate limit theo username + IP | Đúng cặp username+IP bị chặn |
| TC-AUTH-26 | REQ-AUTH-4, NFR-19 | I | C | Rate limit reset sau 15 phút | Được thử lại sau thời gian chờ |
| TC-AUTH-27 | REQ-AUTH-5, OTH-3 | I | C | Tạo khóa API (`cds key create`) | Khóa `cds_...` hiện 1 lần |
| TC-AUTH-28 | REQ-AUTH-5 | I | C | Liệt kê khóa | Trả prefix, created_at, expires_at, last_used_at |
| TC-AUTH-29 | REQ-AUTH-5 | I | C | Thu hồi khóa | `204`, khóa không dùng được |
| TC-AUTH-30 | REQ-AUTH-6 | I | C | Khóa Bearer xác thực API | Phép truy cập theo quyền tài khoản |
| TC-AUTH-31 | REQ-AUTH-6 | I | C | Khóa Bearer không quản lý khóa | `403` khi gọi `/api/keys` |
| TC-AUTH-32 | REQ-AUTH-7 | E | C | Trang đổi mật khẩu (`#/profile/password`) hiển thị form 3 trường, validation client, gọi API, thành công chuyển về login | Hiển thị lỗi 401 trên form khi sai mật khẩu cũ, không bị đá ra login; thành công chuyển về login; ảnh `tmp/web_stage3_*` |

## 8. Form thông tin việc và cơ sở dữ liệu

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-DB-01 | REQ-DB-1 | I | C | Tạo job có đủ `metadata` | Lưu và trả đúng |
| TC-DB-04 | REQ-DB-2 | I | C | Sau job UAV/flycam | Metadata, trạng thái và kết quả được lưu trong PostgreSQL; tệp ở thư mục dữ liệu theo job |
| TC-DB-05 | OTH-4 | I | C | Chạy `cds init-db` trên DB trống | Đủ bảng và extension |

## 9. Phi chức năng và cài đặt

| Mã | Yêu cầu | Mức | Ưu tiên | Bước và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| TC-NFR-01 | NFR-1 | I | T | Đặt thời gian xử lý vượt 120 phút | Job chuyển `failed`, tiến trình con bị dừng |
| TC-NFR-02 | NFR-12, OTH-5 | I | C | Cấu hình `CDS_DATABASE_URL`, `CDS_DATA_DIR` và `CDS_SO_O_TOI_DA` qua môi trường | Dùng đúng cấu hình, không ghi thông tin xác thực vào tài liệu |
| TC-NFR-03 | NFR-16, OTH-1 | M | C | Máy Windows sạch, làm theo README để chạy `cds serve` | Chạy được |
| TC-NFR-04 | NFR-16, OTH-1 | M | C | Máy Linux sạch, làm theo README | Chạy được |
| TC-NFR-05 | NFR-17 | I | C | Khởi động lại toàn bộ | Job đang chờ vẫn còn |
| TC-NFR-06 | OTH-2 | M | T | Chạy `cds create-user --help` | CLI hiển thị cú pháp tạo tài khoản |
| TC-NFR-07 | OTH-6 | I | T | Gọi API gây lỗi xác thực hoặc dữ liệu không hợp lệ | Lỗi có dạng `{"error": "..."}` bằng tiếng Việt |
| TC-NFR-09 | NFR-4 | I | T | Tạo nhiều job cùng lúc trên một worker | Mỗi worker chỉ tính một job tại một thời điểm |
| TC-NFR-11 | OTH-4 | M | C | Chạy `uv sync`, khởi động PostGIS rồi `cds init-db` | Môi trường và schema sẵn sàng |

## 10. Yêu cầu chưa kiểm thử được

| Yêu cầu | Lý do |
|---|---|
| REQ-JOB-5 (khôi phục job `running` sau restart) | Chưa có test tích hợp full-stack |
| REQ-DATA-7 (tự xóa kết quả cũ) | Không có cơ chế tự động |
| REQ-DATA-6 (xóa thư mục dữ liệu của job) | Chưa kiểm chứng độc lập |
| REQ-FLY-2 (flycam thực tế) | Chưa có dữ liệu flycam thực tế để kiểm chứng |
| NFR-4 (số tiến trình song song) | Worker đơn luồng, chưa cấu hình concurrency |
| NFR-15 (độ chính xác < 3-4%) | Chỉ có hồi quy trên dữ liệu giả lập, chưa nghiệm thu thực địa |
| NFR-16 (Linux) | Chỉ test trên Windows |
| NFR-17 (tin cậy khi restart) | Chưa test full-stack |