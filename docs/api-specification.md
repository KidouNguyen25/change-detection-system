# Đặc tả API - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản API | 1.0.0 |
| Ngày | 2026-11-15 |
| Khung ứng dụng | FastAPI 0.115+, Uvicorn 0.30+ |
| Điểm vào mã nguồn | `cds.app:create_app` |
| OpenAPI Schema | `/openapi.json`, Swagger UI tại `/docs` |

Đặc tả này mô tả toàn bộ các route có trong ứng dụng FastAPI phiên bản 1.0.0, bao gồm: xác thực tài khoản và khóa API, quản lý việc phân tích (UAV, Flycam, Sentinel-2), tải ảnh và xuất tệp kết quả, chính sách lưu trữ (Lưu / Xóa mềm), quản lý khóa Earth Engine cá nhân, và danh mục địa giới hành chính Việt Nam.

---

## 1. Quy ước chung

| Nội dung | Quy ước |
|---|---|
| Base URL | Mặc định `http://127.0.0.1:8765`; thay đổi bằng `cds serve --host --port` |
| Định dạng | JSON UTF-8 cho yêu cầu và phản hồi, trừ luồng stream tải ảnh và tải tệp |
| Tên trường | Tiếng Anh dạng `snake_case` |
| Thời gian | Chuẩn ISO 8601 theo múi giờ UTC, ví dụ `2026-11-15T07:30:00Z` |
| Cấu trúc lỗi | JSON có trường `error` chứa thông điệp lỗi rõ ràng bằng tiếng Việt |
| Xác thực | Cookie phiên `cds_session` (trình duyệt) hoặc header `Authorization: Bearer <api_key>` (máy trạm / client) |

Ví dụ phản hồi lỗi chuẩn:
```json
{"error": "Chưa đăng nhập hoặc phiên đã hết hạn."}
```

### 1.1 Bảng mã trạng thái HTTP

| Mã | Ý nghĩa trong hệ thống |
|---|---|
| 200 | Thao tác thành công, trả về dữ liệu tương ứng |
| 201 | Tạo mới tài nguyên thành công (Job, API Key) |
| 204 | Thao tác thành công không cần dữ liệu trả về (Đăng xuất, Xóa job, Xóa khóa) |
| 400 | Dữ liệu đầu vào không hợp lệ hoặc thiếu thông tin bắt buộc |
| 401 | Chưa đăng nhập, sai thông tin tài khoản hoặc phiên/khóa không hợp lệ |
| 403 | Không đủ quyền truy cập (không phải chủ việc/quản trị, hoặc vi phạm kiểm tra Origin) |
| 404 | Không tìm thấy tài nguyên (Job, tệp kết quả, tỉnh/thành) |
| 409 | Xung đột trạng thái (ví dụ: Job đang chạy không thể xóa, khóa Earth Engine không đọc được) |
| 411 | Thiếu header `Content-Length` khi tải ảnh lên |
| 413 | Dung lượng tệp tải lên vượt quá giới hạn (tối đa 4 GB cho ảnh UAV/Flycam) |
| 422 | Không có dữ liệu thỏa mãn điều kiện thuật toán (ví dụ: không có cặp cảnh Sentinel-2 đạt ngưỡng mây) |
| 429 | Vượt quá giới hạn tần suất yêu cầu (Rate limit: quá 5 lần đăng nhập sai trong 15 phút) |
| 500 | Lỗi nội bộ máy chủ |
| 503 | Dịch vụ cơ sở dữ liệu PostgreSQL hoặc Earth Engine không sẵn sàng |

### 1.2 Nguyên tắc bảo mật và phiên làm việc
- Các route công khai: `GET /api/health`, `POST /api/auth/login`, `POST /api/auth/logout`. Mọi route khác đều yêu cầu phiên cookie hợp lệ hoặc khóa Bearer API.
- Các thao tác quản trị tài khoản cá nhân (tạo/liệt kê/thu hồi khóa API, đổi mật khẩu, nạp khóa Earth Engine) **bắt buộc dùng phiên cookie**, từ chối truy cập bằng khóa Bearer API (trả về `403`).
- Cookie phiên `cds_session`: thiết lập `HttpOnly`, `SameSite=Lax`, tự động gán cờ `Secure` khi chạy qua HTTPS, thời gian sống 8 giờ kể từ lúc đăng nhập.
- Kiểm tra Origin: Đối với các yêu cầu `POST`, `PUT`, `DELETE` dùng cookie, nếu có header `Origin` thì host phải khớp với header `Host`, ngược lại từ chối với mã `403`.
- Giới hạn thử sai đăng nhập: Ghi nhận số lần đăng nhập sai theo tên người dùng và địa chỉ IP trong bảng `login_attempts`. Nếu vượt quá 5 lần trong 15 phút, chặn yêu cầu tiếp theo với mã `429`.

---

## 2. Hệ thống và Tài khoản

### 2.1 Kiểm tra trạng thái hệ thống: `GET /api/health`
- **Xác thực**: Không yêu cầu.
- **Phản hồi 200**:
  ```json
  {
    "status": "ok",
    "version": "1.0.0",
    "time": "2026-11-15T07:30:00Z",
    "database": "ok",
    "queue": {"queued": 0, "running": 1},
    "last_scan_at": null,
    "storage": {"free_gb": 45.2, "low": false}
  }
  ```
  Khi CSDL mất kết nối, trả về mã `503` với `"status": "degraded"`, `"database": "error"`.

### 2.2 Đăng nhập: `POST /api/auth/login`
- **Xác thực**: Không yêu cầu.
- **Yêu cầu**:
  ```json
  {
    "username": "nguyenvana",
    "password": "MatKhauBaoMat123!"
  }
  ```
- **Phản hồi 200**: Trả thông tin tài khoản và đính kèm cookie `cds_session`:
  ```json
  {
    "id": "b1c2d3e4-f5a6-7b8c-9d0e-1f2a3b4c5d6e",
    "username": "nguyenvana",
    "display_name": "Nguyễn Văn A",
    "role": "user"
  }
  ```
- **Lỗi 401**: Sai tên đăng nhập hoặc mật khẩu.

### 2.3 Đăng xuất: `POST /api/auth/logout`
- **Xác thực**: Không bắt buộc (xóa cookie và bản ghi phiên trong CSDL nếu có).
- **Phản hồi 204**: Không có nội dung.

### 2.4 Thông tin tài khoản hiện tại: `GET /api/auth/me`
- **Xác thực**: Cookie phiên hoặc Bearer API Key.
- **Phản hồi 200**: Trả thông tin tài khoản người dùng đang đăng nhập.

### 2.5 Đổi mật khẩu: `POST /api/auth/password/change`
- **Xác thực**: Bắt buộc Cookie phiên.
- **Yêu cầu**:
  ```json
  {
    "current_password": "MatKhauCu123!",
    "new_password": "MatKhauMoiBaoMat456!"
  }
  ```
- **Quy tắc**: Mật khẩu mới từ 12 đến 128 ký tự, phải khác mật khẩu cũ.
- **Phản hồi 200**: Đổi mật khẩu thành công và vô hiệu hóa toàn bộ phiên đăng nhập hiện có.

---

## 3. Quản lý Khóa API (API Keys)

Khóa API cho phép các máy trạm hoặc script tự động tương tác với hệ thống mà không cần đăng nhập tương tác.

| Phương thức | Đường dẫn | Xác thực | Mục đích |
|---|---|---|---|
| GET | `/api/keys` | Cookie | Liệt kê các khóa chưa thu hồi của người dùng |
| POST | `/api/keys` | Cookie | Tạo khóa mới, trả về chuỗi bí mật một lần duy nhất |
| DELETE | `/api/keys/{key_id}` | Cookie | Thu hồi vĩnh viễn một khóa API |

### Tạo khóa mới: `POST /api/keys`
- **Yêu cầu**:
  ```json
  {
    "name": "Máy trạm xử lý Flycam 01",
    "expires_in_days": 90
  }
  ```
  `name`: 1 đến 60 ký tự. `expires_in_days`: từ 1 đến 365, hoặc bỏ trống (không hết hạn). Mỗi tài khoản tối đa 10 khóa hoạt động (vượt quá trả `409`).
- **Phản hồi 201**:
  ```json
  {
    "key": {
      "id": "e5f6a1b2-c3d4-4e5f-6a7b-8c9d0e1f2a3b",
      "name": "Máy trạm xử lý Flycam 01",
      "prefix": "cds_a1B2c3D4",
      "created_at": "2026-11-15T07:30:00Z",
      "expires_at": "2027-02-13T07:30:00Z",
      "last_used_at": null
    },
    "secret": "cds_a1B2c3D4_9f8e7d6c5b4a3..."
  }
  ```
  *Lưu ý:* `secret` chỉ xuất hiện một lần duy nhất lúc tạo. CSDL chỉ lưu mã băm SHA-256 (`key_hash`).

---

## 4. Quản lý Việc Xử Lý (Jobs)

Hệ thống hỗ trợ 3 loại việc: `uav` (ảnh trực giao có tọa độ), `flycam` (ảnh chụp thường không tọa độ) và `sentinel2` (ảnh viễn thám vệ tinh qua Google Earth Engine).

### 4.1 Tạo việc mới: `POST /api/jobs`
- **Xác thực**: Cookie hoặc Bearer API Key.
- **Yêu cầu đối với UAV**:
  ```json
  {
    "job_type": "uav",
    "name": "Phân tích rừng Cồn Đen tháng 11/2026",
    "params": {"min_area_m2": 50.0},
    "metadata": {
      "area_name": "Cồn Đen",
      "province_id": "34",
      "district_id": "344",
      "captured_before": "2026-05-01",
      "captured_after": "2026-11-01",
      "operator_name": "Kỹ sư Trắc địa A",
      "organization": "Chi cục Kiểm lâm",
      "note": "Ảnh bay UAV Phantom 4 RTK"
    }
  }
  ```
- **Yêu cầu đối với Sentinel-2**:
  ```json
  {
    "job_type": "sentinel2",
    "name": "Biến động rừng Thái Thụy 2025-2026",
    "params": {
      "aoi": {
        "type": "Polygon",
        "coordinates": [[[106.55, 20.52], [106.60, 20.52], [106.60, 20.58], [106.55, 20.58], [106.55, 20.52]]]
      },
      "target_date": "2026-10-15",
      "compare_date": "2025-10-20",
      "cloud_threshold": 20.0
    }
  }
  ```
  `compare_date` là tham số tùy chọn (định dạng `YYYY-MM-DD`). Nếu được cung cấp, hệ thống sẽ tìm cảnh cơ sở gần ngày này nhất thay vì mặc định cùng kỳ năm trước. Phải thỏa mãn `compare_date < target_date`, nếu vi phạm hệ thống trả về lỗi `400` với thông báo `"Ngày so sánh phải trước ngày mục tiêu."`.
- **Phản hồi 201**: Trả về chi tiết đối tượng job cùng các đường dẫn tải ảnh lên (`upload_urls`) và đường dẫn xếp hàng (`submit_url`).

### 4.2 Tải ảnh lên: `PUT /api/jobs/{job_id}/images/{role}`
- **Xác thực**: Cookie hoặc Bearer của chủ việc hoặc quản trị viên.
- **Điều kiện**: Job đang ở trạng thái `waiting_images`.
- **Tham số**:
  - Đối với UAV: `role` là `before` hoặc `after`. Header bắt buộc: `Content-Length`, `X-File-Name`.
  - Đối với Flycam: `role` là số thứ tự từ `1` đến `100`. Header bổ sung tùy chọn: `X-Image-Name`.
- **Dung lượng**: Tối đa 4 GB mỗi tệp.
- **Phản hồi 200**: Trả thông tin kích thước và số băng của ảnh đã nhận.

### 4.3 Xếp hàng việc: `POST /api/jobs/{job_id}/submit`
- **Xác thực**: Cookie hoặc Bearer của chủ việc hoặc quản trị viên.
- **Điều kiện**: UAV phải đủ 2 ảnh `before` và `after`; Flycam phải có ít nhất 1 ảnh; Sentinel-2 được xếp hàng tự động.
- **Phản hồi 200**: Job được chuyển trạng thái sang `queued` và đưa vào hàng đợi xử lý.

### 4.4 Danh sách việc: `GET /api/jobs`
- **Tham số truy vấn**:
  - `limit`: Số bản ghi mỗi trang (1 đến 200, mặc định 50).
  - `offset`: Vị trí bắt đầu (mặc định 0).
  - `status`: Lọc theo trạng thái (`waiting_images`, `submitted`, `queued`, `running`, `done`, `failed`).
  - `job_type`: Lọc theo loại (`uav`, `flycam`, `sentinel2`).
  - `created_by=me`: Chỉ lấy các việc do chính tài khoản hiện tại tạo ra.
- **Phản hồi 200**: Trả danh sách việc kèm tổng số bản ghi (`total`). Các việc bị xóa mềm (`archived_at IS NOT NULL`) sẽ tự động bị ẩn khỏi danh sách đối với người dùng thông thường.

### 4.5 Chi tiết việc: `GET /api/jobs/{job_id}`
- **Phản hồi 200**: Trả toàn bộ thông tin chi tiết của việc:
  - Thông tin định danh: `job_id`, `name`, `job_type`, `source`, `created_by`.
  - Tiến độ: `status`, `status_label`, `progress` (0.0 đến 1.0), `step`, `message`, `error`.
  - Mốc thời gian: `created_at`, `queued_at`, `started_at`, `finished_at`.
  - Chính sách lưu trữ: `saved_at` (null nếu chưa lưu, timestamptz khi đã lưu), `archived_at` (null nếu chưa xóa mềm).
  - Kết quả (khi `done`): `areas` (diện tích các lớp; đối với Sentinel-2 chỉ bao gồm diện tích dự báo tăng `gain` và giảm `loss`, không thống kê rừng ổn định), `result` (chi tiết số liệu), `files` (danh sách tệp kết quả sẵn sàng tải).

### 4.6 Lưu việc (Đánh dấu giữ lâu dài): `POST /api/jobs/{job_id}/save`
- **Xác thực**: Bắt buộc là chủ của việc.
- **Điều kiện**: Job phải ở trạng thái `done`.
- **Cơ chế**: Ghi nhận `saved_at = now()`. Việc đã lưu sẽ được hệ thống bảo lưu trong vòng **30 ngày** (thay vì bị dọn tự động sau 7 ngày).
- **Phản hồi 200**: Trả về thông tin chi tiết của job với trường `saved_at` đã cập nhật.

### 4.7 Bỏ lưu việc: `DELETE /api/jobs/{job_id}/save`
- **Xác thực**: Bắt buộc là chủ của việc.
- **Cơ chế**: Đặt `saved_at = NULL`. Hạn lưu việc quay trở về mặc định: **7 ngày** tính từ mốc `finished_at`.
- **Phản hồi 200**: Trả về chi tiết job đã hủy đánh dấu lưu.

### 4.8 Xóa việc: `DELETE /api/jobs/{job_id}`
- **Xác thực**: Chủ việc hoặc Quản trị viên (`admin`).
- **Cơ chế**:
  - Đối với người dùng (chủ việc): Thực hiện **xóa mềm** (`archived_at = now()`). Việc bị ẩn ngay lập tức khỏi danh sách việc của người dùng, và sẽ bị tiến trình dọn dẹp xóa vĩnh viễn sau **7 ngày**.
  - Đối với quản trị viên: Thực hiện xóa vĩnh viễn ngay lập tức (xóa bản ghi trong PostgreSQL và giải phóng thư mục tệp trên đĩa).
- **Phản hồi 204**: Thao tác thành công.
- **Lỗi 409**: Không thể xóa việc đang ở trạng thái `running`.

### 4.9 Tải tệp kết quả: `GET /api/jobs/{job_id}/files/{name}`
- **Xác thực**: Người dùng đã đăng nhập.
- **Tham số**: `name` là tên tệp trong danh sách kết quả cho phép. Truyền thêm `?download=1` để trình duyệt tải tệp về đĩa.
- **Danh sách tệp cho phép theo loại việc**:
  - **UAV**: `bien_dong.{shp,shx,dbf,prj,cpg}`, `lop_bien_dong.tif`, `ban_do_bien_dong.{png,pdf}`, `bao_cao.{html,json}`, `dien_tich.csv`, `danh_sach_vung.csv`, `ket_qua.zip`, `xem_anh_truoc.jpg`, `xem_anh_sau.jpg`, `xem_lop_phu.png`.
  - **Flycam**: `flycam_khung_bao.{shp,shx,dbf,prj,cpg,zip,csv}`, `flycam_khung_bao_README.txt`, `thong_ke.json`, `image_*.{png,json}`, `ket_qua.zip`, `xem_anh_*.jpg`.
  - **Sentinel-2**: `s2_truoc.png`, `s2_sau.png`, `s2_bien_dong.png`, `s2_truy_van.json`, `s2_thong_ke.json`, `s2_thong_ke.csv`, `s2_bien_dong.geojson`, `s2_vung_bien_dong.{gpkg,csv,txt,shp,shx,dbf,prj,cpg,kml,kmz}`. Số liệu hiển thị và các tệp tải về đồng nhất một bộ số thống kê diện tích và số lượng mảng biến động (`gain_count`, `loss_count`, `gain_ha`, `loss_ha`) tính theo các mảng vector đã lọc nhiễu diện tích tối thiểu (≥ 0.3 ha), không áp dụng bộ lọc xác suất/độ tin cậy.

---

## 5. Dịch vụ Viễn thám Sentinel-2 & Google Earth Engine

### 5.1 Tra cứu danh mục cảnh ứng viên: `GET /api/sentinel2/scenes`
- **Tham số**:
  - `date`: Ngày mục tiêu định dạng `YYYY-MM-DD`.
  - `aoi`: (Tùy chọn) Chuỗi GeoJSON (Polygon hoặc MultiPolygon, diện tích ≤ 0.05 độ², ≤ 2000 đỉnh). Nếu bỏ qua, hệ thống mặc định dùng toàn bộ ranh nghiên cứu `Ranh_RNM_TB`.
  - `limit`: Số lượng cảnh trả về (tối đa 50).
- **Phản hồi 200**: Danh sách các cảnh vệ tinh Sentinel-2 L2A quanh ngày mục tiêu kèm thông tin tỷ lệ mây, độ phủ và chỉ số phản xạ băng đỏ B4.

### 5.2 Tự động tìm cặp cảnh tối ưu: `GET /api/sentinel2/pair`
- **Tham số**:
  - `date`: Ngày mục tiêu quan sát (`YYYY-MM-DD`).
  - `compare_date`: (Tùy chọn) Ngày so sánh mong muốn (`YYYY-MM-DD`). Phải nhỏ hơn `date`. Nếu cung cấp `compare_date >= date`, trả về lỗi `400` kèm thông báo `"Ngày so sánh phải trước ngày mục tiêu."`. Nếu bỏ qua, hệ thống mặc định tìm theo cùng kỳ năm trước.
  - `aoi`: (Tùy chọn) GeoJSON vùng nghiên cứu. Nếu bỏ qua, hệ thống mặc định dùng toàn bộ ranh nghiên cứu `Ranh_RNM_TB`.
  - `cloud_threshold`: Ngưỡng mây tối đa trong ranh (0 đến 100%, mặc định 10%).
- **Tiêu chuẩn lựa chọn**:
  1. Cặp ảnh giữa ngày so sánh (mặc định cùng kỳ năm trước hoặc theo `compare_date` nếu chỉ định) và ngày mục tiêu (trong khoảng ±45 ngày quanh mốc so sánh, tự động mở rộng thêm ±15 ngày thành ±60 ngày nếu chưa tìm thấy cảnh đạt chuẩn).
  2. Mây trong ranh ≤ ngưỡng yêu cầu (mặc định 10%); độ phủ ranh ≥ 90%; độ mù B4 lõi rừng kín ≤ 0.025 (tỷ lệ điểm kiểm tra sạch mây được hiển thị tham khảo).
  3. Tiêu chuẩn triều xuống: Mực nước đang rút (tốc độ ≤ -0.02 m/h) hoặc thuộc 30% mức triều thấp nhất trong chu kỳ quan sát (tích hợp dữ liệu trạm khí tượng hải văn Open-Meteo Marine).
  4. Thứ tự ưu tiên: Cảnh năm nay gần ngày mục tiêu nhất; cảnh năm trước ưu tiên mực triều gần cảnh năm nay nhất, rồi đến gần ngày mục tiêu.
- **Phản hồi 200**:
  - Khi thỏa mãn các tiêu chuẩn: `tide_rule_met: true`, `fallback: false`, `warnings: []`.
  - Khi không tìm thấy cặp đạt chuẩn triều: Tự động chọn cặp có chênh triều nhỏ nhất và trả về `tide_rule_met: false`, `fallback: true` kèm danh sách cảnh báo chi tiết `warnings`. Cung cấp `tide_delta_m` là độ chênh triều giữa hai cảnh.
- **Lỗi thường gặp**:
  - `400`: Tọa độ AOI nằm ngoài phạm vi nghiên cứu hoặc tham số không hợp lệ.
  - `409`: Khóa Earth Engine của người dùng không thể giải mã (cần nạp lại khóa).
  - `422`: Không có cặp cảnh nào đạt yêu cầu chất lượng quang học.
  - `503`: Máy chủ chưa cấu hình khóa Earth Engine hoặc mất kết nối dịch vụ ngoài.

### 5.3 Tải lên và chuẩn hóa tệp AOI: `POST /api/sentinel2/aoi`
- **Mục đích**: Nhận tệp vùng nghiên cứu từ người dùng (hỗ trợ Shapefile nén `.zip`, GeoJSON, KML, KMZ), tự động chuyển đổi hệ tọa độ về WGS84 (EPSG:4326) và trả về đối tượng GeoJSON chuẩn.
- **Giới hạn**: Dung lượng tệp tối đa 10 MB.

### 5.4 Lấy ảnh xem trước của cảnh: `POST /api/sentinel2/scene-image`
- **Yêu cầu**: Nhận `scene_id`, `aoi` và định dạng mong muốn (`png` hoặc `geotiff`).
- **Phản hồi 200**: Trả về ảnh màu tự nhiên RGB của cảnh đã cắt theo AOI.

### 5.5 Quản lý khóa Earth Engine cá nhân
Hệ thống áp dụng kiến trúc cô lập bí mật người dùng (Multi-tenant Credential Isolation):

- **Lưu khóa mới**: `PUT /api/profile/earth-engine`
  - Body: `{"project": "ten-gcp-project", "service_account_json": "..."}`.
  - Khóa được mã hóa bằng thuật toán Fernet với khóa dẫn xuất riêng cho từng người dùng qua HKDF SHA-256 từ `CDS_SECRETS_KEY`.
  - Chỉ chấp nhận qua kết nối bảo mật HTTPS hoặc Loopback nội bộ máy chủ.
- **Kiểm tra trạng thái khóa**: `GET /api/profile/earth-engine`
  - Phản hồi: `{"configured": true, "unreadable": false, "fingerprint": "a1b2...", "project": "..."}`.
  - Tuyệt đối không bao giờ trả về nội dung khóa nguyên bản. Nếu khóa bị lỗi giải mã (do đổi khóa chủ), trả về `unreadable: true`.
- **Xóa khóa**: `DELETE /api/profile/earth-engine`
  - Xóa sạch bản ghi khóa trong bảng `user_secrets`.

---

## 6. Danh mục Địa giới Hành chính

Dữ liệu địa giới 63 tỉnh/thành phố và quận/huyện được tích hợp sẵn từ nguồn dữ liệu mở của Tổng cục Thống kê (GSO):

### 6.1 Danh sách tỉnh/thành: `GET /api/regions/provinces`
- **Xác thực**: Yêu cầu đăng nhập.
- **Phản hồi 200**:
  ```json
  [
    {"id": 1, "code": "01", "name": "Thành phố Hà Nội", "level": "thanh-pho-trung-uong"},
    {"id": 34, "code": "34", "name": "Tỉnh Thái Bình", "level": "tinh"}
  ]
  ```

### 6.2 Danh sách quận/huyện theo tỉnh: `GET /api/regions/provinces/{code}/districts`
- **Xác thực**: Yêu cầu đăng nhập.
- **Phản hồi 200**: Danh sách các quận, huyện, thị xã thuộc tỉnh có mã `code`. Trả về `404` nếu mã tỉnh không tồn tại.

### 6.3 Tra cứu quận/huyện: `GET /api/regions/districts`
- **Tham số tùy chọn**: `?province_id=<id>`.
- **Phản hồi 200**: Danh sách toàn bộ quận/huyện, hoặc lọc theo tỉnh tương ứng.

---

## 7. Các chức năng không thuộc phạm vi

- Hệ thống không hỗ trợ tự do duyệt thư mục cục bộ của máy chủ (`/api/library`).
- Không hỗ trợ tự đăng ký tài khoản tự do (tài khoản được quản lý tập trung bởi Quản trị viên qua CLI).
- Không có webhook chủ động đẩy dữ liệu sang bên ngoài; toàn bộ quá trình tích hợp sử dụng cơ chế kéo dữ liệu (Pull model) thông qua REST API tiêu chuẩn.
