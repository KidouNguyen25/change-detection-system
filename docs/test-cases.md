# Danh mục ca kiểm thử (Test Cases) - Change Detection System (CDS)

Phiên bản **1.0.0**, cập nhật ngày 2026-11-14. Kế hoạch kiểm thử: [test-plan.md](test-plan.md).

Quy ước phân loại:
- **Cấp độ:** `U` (Unit test), `I` (Integration test), `E` (End-to-End test), `M` (Manual / Thủ công), `A` (Accuracy / Độ chính xác).
- **Mức ưu tiên:** `C` (Cao), `T` (Trung bình), `L` (Thấp).
- **Trạng thái thực tế:** Toàn bộ **216 bài kiểm thử tự động** trong bộ test suite `tests_cds/` đã đạt **100% Pass** (`uv run pytest tests_cds -q`).

---

## 1. Phân tích biến động ảnh UAV (GeoTIFF)

| Mã ca test | Yêu cầu | Cấp độ | Mức | Bước thực hiện và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| **TC-UAV-01** | REQ-UAV-1 | `I` | `C` | Gửi việc phân tích với cặp ảnh GeoTIFF nhỏ mẫu trong `du-lieu-mau/uav/` | Việc đạt trạng thái `done`, phát hiện chính xác các cụm biến động. |
| **TC-UAV-02** | REQ-UAV-1 | `U` | `C` | Đưa vào hai ảnh giống hệt nhau (không có biến động) | Không phát hiện polygon biến động nào, diện tích thay đổi bằng 0. |
| **TC-UAV-03** | REQ-UAV-2 | `U` | `C` | Vùng đất trống chuyển sang có tán cây xanh | Phân loại chính xác vào **Lớp 1** (Tăng thực vật). |
| **TC-UAV-04** | REQ-UAV-2 | `U` | `C` | Vùng có tán cây chuyển sang mất hoàn toàn tán xanh và mất kết cấu | Phân loại chính xác vào **Lớp 2** (Mất thực vật). |
| **TC-UAV-05** | REQ-UAV-2 | `U` | `C` | Vùng tán cây bị suy giảm độ xanh nhưng vẫn còn kết cấu thảm | Phân loại vào **Lớp 3** (Biến động trên tán cũ/thực vật khác). |
| **TC-UAV-06** | REQ-UAV-2 | `U` | `C` | Vùng cây xanh sẵn có tăng mạnh chỉ số xanh | Phân loại vào **Lớp 3** (Thực vật khác/sinh trưởng). |
| **TC-UAV-07** | REQ-UAV-2 | `U` | `T` | Đặt cấu hình `CDS_CLASS3_ENABLED=0` | Các biến động Lớp 3 bị loại bỏ khỏi kết quả, chỉ giữ Lớp 1 và 2. |
| **TC-UAV-08** | REQ-UAV-3 | `U` | `C` | Kiểm tra ngưỡng diện tích tối thiểu `min_area_m2 = 50.0` | Vùng diện tích < 50 m² bị lọc bỏ; vùng $\ge$ 50 m² được giữ lại. |
| **TC-UAV-09** | REQ-UAV-4 | `U` | `C` | Đưa vào ảnh có độ phân giải gốc 5 cm/pixel | Thuật toán tự động tái mẫu về lưới phân tích tối ưu khoảng 25 cm/pixel. |
| **TC-UAV-10** | REQ-UAV-6 | `I` | `C` | Cặp ảnh sử dụng hệ tọa độ địa lý WGS84 (`EPSG:4326`) | Tự động chuyển đổi sang UTM mét phù hợp, diện tích tính bằng mét vuông. |
| **TC-UAV-11** | REQ-UAV-6 | `I` | `C` | Cặp ảnh bị xoay góc lưới hoặc transform lệch | Hệ thống đăng ký lại hình học và nắn khớp về lưới chuẩn. |
| **TC-UAV-12** | REQ-UAV-8 | `U` | `T` | Tải ảnh đơn sắc 1 kênh (Grayscale) thay vì ảnh 3 kênh RGB | Trả về thông báo lỗi tiếng Việt rõ ràng, việc chuyển trạng thái `failed`. |
| **TC-UAV-13** | REQ-UAV-8 | `U` | `T` | Đưa vào hai ảnh hoàn toàn không chồng lấp không gian | Báo lỗi không có phần giao không gian, việc chuyển `failed`. |
| **TC-UAV-14** | NFR-2 | `U` | `C` | Vùng ảnh rất lớn vượt giới hạn ô (`CDS_SO_O_TOI_DA`) | Tự động nâng kích thước ô phân tích để đảm bảo không tràn RAM và ghi log cảnh báo. |

---

## 2. Phân tích biến động ảnh Flycam không tọa độ

| Mã ca test | Yêu cầu | Cấp độ | Mức | Bước thực hiện và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| **TC-FLY-01** | REQ-FLY-1 | `I` | `C` | Tải lên danh sách ảnh JPEG chụp từ Flycam không có tọa độ GIS | Tiếp nhận việc thành công, chuyển sang xử lý khớp ảnh cục bộ. |
| **TC-FLY-02** | REQ-FLY-2 | `U` | `C` | Khớp hai ảnh Flycam cùng khu vực chụp ở hai góc lệch nhẹ | Thuật toán trích xuất đặc trưng khớp thành công và bù biến dạng. |
| **TC-FLY-03** | REQ-FLY-2 | `U` | `C` | Đưa vào các ảnh thuộc hai khu vực địa lý hoàn toàn khác nhau | Phát hiện khớp kém, việc chuyển trạng thái `failed` kèm thông báo. |
| **TC-FLY-04** | REQ-FLY-3 | `U` | `C` | Phân tích biến động trên hệ quy chiếu pixel | Kết quả thống kê biến động theo số lượng pixel (`result.pixels`). |
| **TC-FLY-05** | REQ-FLY-5 | `I` | `C` | Kiểm tra các tệp kết quả xuất cho Flycam | Xuất ảnh xem trước `xem_bien_dong.png`, tệp số liệu `thong_ke.json`, không xuất Shapefile (do không có CRS). |

---

## 3. Phân tích ảnh vệ tinh Sentinel-2 (Google Earth Engine)

| Mã ca test | Yêu cầu | Cấp độ | Mức | Bước thực hiện và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| **TC-S2-01** | REQ-S2-1 | `I` | `C` | Gọi `GET /api/sentinel2/pair` với ngày mục tiêu, AOI và `cloud_threshold=15` | Trả về cặp cảnh phù hợp nhất, kèm `cloud_threshold_used: 15`. |
| **TC-S2-02** | REQ-S2-2 | `U` | `C` | Gọi `pair` với `cloud_threshold=-1` hoặc `101` | Trả về mã lỗi **HTTP 400 Bad Request**. |
| **TC-S2-03** | REQ-S2-2 | `U` | `C` | Gọi `pair` với `cloud_threshold=NaN` | Trả về mã lỗi **HTTP 400 Bad Request**. |
| **TC-S2-04** | REQ-S2-5 | `I` | `C` | AOI không có cảnh nào đạt tiêu chí mây/độ phủ | Trả về mã lỗi **HTTP 422**, thông báo tiêu chí và cảnh gần nhất kèm số liệu. |
| **TC-S2-05** | REQ-S2-5 | `I` | `C` | Có cảnh đạt mây nhưng không có cảnh trong cửa sổ triều thấp | Trả về mã lỗi **HTTP 422**, thông báo rõ ràng về điều kiện triều. |
| **TC-S2-06** | REQ-S2-6 | `I` | `C` | Chạy pipeline phân tích Sentinel-2 ngoại tuyến với dữ liệu mẫu | Việc hoàn thành `done`, sinh đủ `s2_bien_dong.png`, `s2_thong_ke.json`. |
| **TC-S2-07** | REQ-S2-7 | `I` | `C` | Kiểm tra các tệp vector xuất (`s2_vung_bien_dong.shp`, `.csv`, `.geojson`, `.kml`, `.kmz`) | Tệp xuất đầy đủ, diện tích tính bằng mét vuông trên hệ UTM 48N (`EPSG:32648`), lọc bỏ vùng < 0.1 ha. |
| **TC-S2-08** | REQ-S2-8 | `I` | `C` | Người dùng A nhập khóa EE cá nhân, kiểm tra truy cập từ Người dùng B | Người dùng B hoàn toàn không đọc hoặc giải mã được khóa của Người dùng A. |
| **TC-S2-09** | REQ-S2-9 | `I` | `C` | Gọi `GET /api/profile/earth-engine` sau khi nạp khóa | Chỉ trả về thông tin `configured: true`, `project`, `fingerprint`; tuyệt đối không trả khóa thô. |
| **TC-S2-10** | REQ-S2-10 | `I` | `C` | Nạp khóa Service Account EE qua kết nối HTTP từ xa (không phải loopback) | Trả về mã lỗi **HTTP 400**, bắt buộc phải truyền qua kết nối bảo mật HTTPS. |
| **TC-S2-11** | NFR-24 | `U` | `C` | Gọi `pair` với đối tượng GeoJSON AOI sai (Point, tự giao nhau, số đỉnh > 2000) | Trả về mã lỗi **HTTP 400 Bad Request**. |
| **TC-S2-12** | NFR-25 | `I` | `C` | Yêu cầu tải tệp không nằm trong whitelist (`evil.exe`, `../etc/passwd`) | Trả về mã lỗi **HTTP 400 Bad Request**, chặn hoàn toàn tấn công Path Traversal. |
| **TC-S2-13** | NFR-25 | `I` | `C` | Yêu cầu tải tệp hợp lệ trong whitelist (`.png`, `.json`, `.csv`, `.geojson`, `.shp`, `.kml`, `.kmz`) | Phản hồi hợp lệ, gửi tệp hoặc trả 404 nếu việc chưa có tệp. |

---

## 4. Quản lý lưu trữ và vòng đời công việc (Retention Policy)

| Mã ca test | Yêu cầu | Cấp độ | Mức | Bước thực hiện và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| **TC-RET-01** | REQ-RET-1 | `I` | `C` | Kiểm tra việc chưa bấm lưu (`saved_at IS NULL`) sau 7 ngày | Hệ thống tự động xóa các tệp kết quả trên đĩa để giải phóng dung lượng. |
| **TC-RET-02** | REQ-RET-2 | `I` | `C` | Người dùng gọi `POST /api/jobs/{id}/save` để lưu việc | Cập nhật `saved_at`, việc được bảo vệ lưu trữ trong vòng 30 ngày. |
| **TC-RET-03** | REQ-RET-3 | `I` | `C` | Người dùng bấm "Bỏ lưu việc" (`POST /api/jobs/{id}/save` lần 2) | Đặt lại `saved_at = NULL`, quay về thời hạn dọn dẹp theo 7 ngày. |
| **TC-RET-04** | REQ-RET-4 | `I` | `C` | Người dùng thao tác xóa việc (`DELETE /api/jobs/{id}`) | Cập nhật `archived_at`, việc bị ẩn ngay trên Web; dữ liệu đĩa và bản ghi DB dọn dẹp vĩnh viễn sau 7 ngày. |
| **TC-RET-05** | REQ-RET-5 | `I` | `C` | Giả lập dung lượng đĩa máy chủ còn dưới 3.0 GB | Endpoint `/api/health` báo `storage.low = true`; yêu cầu tạo việc hoặc tải ảnh trả về mã lỗi **HTTP 507 Insufficient Storage**. |

---

## 5. Xuất kết quả và xem trước

| Mã ca test | Yêu cầu | Cấp độ | Mức | Bước thực hiện và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| **TC-OUT-01** | REQ-OUT-1 | `I` | `C` | Kiểm tra thuộc tính Shapefile kết quả UAV (`bien_dong.shp`) | Bảng thuộc tính chứa đủ các trường: `CLASS`, `CLASS_NAME`, `AREA_M2`. |
| **TC-OUT-02** | REQ-OUT-2 | `I` | `C` | Kiểm tra bản đồ xuất `ban_do_bien_dong.png` và `ban_do_bien_dong.pdf` | Đúng bảng màu 4 lớp, có chú giải diện tích, thước tỷ lệ, mũi tên bắc. |
| **TC-OUT-03** | REQ-OUT-3 | `I` | `C` | So sánh diện tích trong `dien_tich.csv` với tổng `AREA_M2` trong `bien_dong.shp` | Khớp số liệu 100%. |
| **TC-OUT-04** | REQ-OUT-4 | `M` | `C` | Kiểm tra tệp xem trước `xem_anh_truoc.jpg`, `xem_anh_sau.jpg` và `xem_lop_phu.png` | Hiển thị rõ ràng trên giao diện web, lớp phủ RGBA trong suốt. |
| **TC-OUT-05** | REQ-OUT-5 | `I` | `C` | Tải gói tổng hợp `ket_qua.zip` | Gói nén chứa đầy đủ SHP, TIF, hai CSV, JSON, HTML, PDF và bản đồ PNG. |

---

## 6. Xác thực, bảo mật tài khoản và khóa API

| Mã ca test | Yêu cầu | Cấp độ | Mức | Bước thực hiện và dữ liệu | Kết quả mong đợi |
|---|---|---|---|---|---|
| **TC-AUTH-01** | REQ-AUTH-1 | `I` | `C` | Tạo tài khoản mới bằng lệnh `cds create-user` | Tài khoản được tạo thành công, đăng nhập hợp lệ. |
| **TC-AUTH-02** | NFR-10 | `I` | `C` | Kiểm tra trường mật khẩu trong bảng `users` | Chỉ lưu chuỗi băm an toàn **Argon2id**, không thể giải mã ngược. |
| **TC-AUTH-03** | REQ-AUTH-2 | `I` | `C` | Đăng nhập với mật khẩu sai | Trả về mã lỗi **HTTP 401 Unauthorized**. |
| **TC-AUTH-04** | REQ-AUTH-4 | `I` | `C` | Đăng nhập sai liên tiếp 5 lần trong 15 phút | Lần thử thứ 6 bị khóa tạm thời, trả về mã lỗi **HTTP 429 Too Many Requests**. |
| **TC-AUTH-05** | REQ-AUTH-3 | `I` | `C` | Người dùng thực hiện đổi mật khẩu trên giao diện Hồ sơ | Đổi thành công, phiên cũ bị hủy, bắt buộc đăng nhập lại với mật khẩu mới. |
| **TC-AUTH-06** | REQ-AUTH-5 | `I` | `C` | Tạo khóa API qua lệnh `cds key create` | Khóa `cds_...` chỉ hiển thị 1 lần duy nhất; CSDL chỉ lưu chuỗi băm SHA-256. |
| **TC-AUTH-07** | REQ-AUTH-5 | `I` | `C` | Thu hồi khóa API qua lệnh `cds key revoke` | Khóa bị vô hiệu hóa ngay lập tức, mọi yêu cầu dùng khóa đó đều trả về 401. |
| **TC-AUTH-08** | REQ-AUTH-6 | `I` | `C` | Sử dụng khóa API qua Bearer Token gọi API quản lý khóa | Trả về mã lỗi **HTTP 403 Forbidden** (khóa API không được phép cấp hoặc thu hồi khóa khác). |

---

## 7. Tổng kết kết quả kiểm thử phiên bản 1.0.0

| Nhóm kiểm thử | Số ca kiểm thử tự động | Tỷ lệ đạt | Ghi chú |
|---|---|---|---|
| **Thuật toán UAV & Hệ tọa độ** | 48 tests | 100% Pass | `test_algorithm.py`, `test_algorithm_he_toa_do.py`, `test_algorithm_nhieu.py` |
| **Flycam không tọa độ** | 12 tests | 100% Pass | `test_flycam.py` |
| **Sentinel-2 & Earth Engine** | 76 tests | 100% Pass | Toàn bộ các test trong `test_sentinel2_*.py` |
| **API, Hàng đợi & Worker** | 35 tests | 100% Pass | `test_api.py`, `test_worker.py`, `test_worker_robust.py` |
| **Xác thực, Khóa API & Bảo mật** | 25 tests | 100% Pass | `test_keys.py`, `test_rate_limit.py`, `test_secrets.py` |
| **Dữ liệu mẫu & Địa giới hành chính**| 20 tests | 100% Pass | `test_du_lieu_mau.py`, `test_regions.py`, `test_cli.py`, `test_cds_client.py` |
| **Tổng cộng bộ test suite** | **216 tests** | **100% Pass** | Chạy kiểm thử tự động trên PostgreSQL/PostGIS thực tế |
