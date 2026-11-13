# Đặc tả API - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản API | 1.0.0 |
| Ngày | 2026-11-10 |
| Mã nguồn | `cds.app:create_app` |

Đặc tả này mô tả các route có trong ứng dụng FastAPI hiện tại. TBU, Sentinel-2/Earth Engine, thư viện ảnh máy chủ và danh mục địa giới không thuộc API của bản này. OpenAPI được cung cấp tại `/openapi.json`.

## 1. Quy ước chung

| Nội dung | Quy ước |
|---|---|
| Base URL | Mặc định `http://127.0.0.1:8765`; thay đổi bằng `cds serve --host --port` |
| Định dạng | JSON UTF-8, trừ nội dung tải ảnh và tải tệp |
| Tên trường | Tiếng Anh `snake_case` |
| Thời gian | ISO 8601 UTC, ví dụ `2026-11-10T07:30:00Z` |
| Lỗi | JSON có trường `error`, thông báo tiếng Việt |
| Xác thực | Cookie phiên `cds_session` hoặc `Authorization: Bearer <api_key>` |

Ví dụ lỗi:

```json
{"error": "Chưa đăng nhập hoặc phiên đã hết hạn."}
```

| Mã | Ý nghĩa |
|---|---|
| 400 | Dữ liệu không hợp lệ |
| 401 | Chưa đăng nhập, thông tin đăng nhập sai hoặc khóa/phiên không hợp lệ |
| 403 | Không có quyền hoặc nguồn yêu cầu không hợp lệ |
| 404 | Không tìm thấy tài nguyên |
| 409 | Trạng thái hiện tại không cho phép thao tác hoặc giới hạn khóa đã đạt |
| 411 | Thiếu `Content-Length` khi tải ảnh |
| 413 | Ảnh vượt giới hạn 4 GB |
| 429 | Vượt giới hạn đăng nhập |
| 500 | Lỗi máy chủ |
| 503 | Cơ sở dữ liệu không phản hồi |

Lỗi xác thực đầu vào của FastAPI cũng được chuyển thành `400` với `{"error": "Dữ liệu không hợp lệ."}`.

### 1.1 Xác thực và nguồn yêu cầu

- `/api/health`, `/api/auth/login` và `/api/auth/logout` không cần phiên hợp lệ.
- Các route khác cần cookie phiên còn hạn hoặc khóa Bearer hợp lệ.
- Tạo/liệt kê/thu hồi khóa và đổi mật khẩu chỉ chấp nhận cookie phiên; dùng khóa Bearer trả `403`.
- Với yêu cầu `POST`, `PUT`, `DELETE` không có `Authorization`, nếu có header `Origin` thì host phải trùng `Host`; nếu không trùng trả `403`.
- Đăng nhập tạo cookie `HttpOnly`, `SameSite=Lax`, hết hạn sau 8 giờ; đặt `Secure` khi URL là HTTPS.
- Sau 5 lần đăng nhập sai trong 15 phút theo tên đăng nhập chuẩn hóa và IP, lần tiếp theo trả `429`.

## 2. Route hệ thống và tài khoản

| Phương thức | Đường dẫn | Xác thực | Thành công |
|---|---|---|---|
| GET | `/api/health` | Không | `200` khi DB hoạt động, `503` khi DB lỗi |
| POST | `/api/auth/login` | Không | `200`, trả thông tin tài khoản và cookie |
| POST | `/api/auth/logout` | Không bắt buộc | `204`, xóa cookie và phiên tương ứng nếu có |
| GET | `/api/auth/me` | Cookie hoặc Bearer | `200`, trả tài khoản hiện tại |
| POST | `/api/auth/password/change` | Cookie | `200`, đổi mật khẩu và xóa toàn bộ phiên |

### `GET /api/health`

Phản hồi gồm `status`, `version`, `time`, `database`, `queue.queued`, `queue.running`, `last_scan_at`. `last_scan_at` hiện là `null` vì không có bộ quét thư mục.

### `POST /api/auth/login`

Yêu cầu:

```json
{"username": "nguyenvana", "password": "..."}
```

Thành công trả `200` với:

```json
{
  "id": "b1c2...",
  "username": "nguyenvana",
  "display_name": "Nguyễn Văn A",
  "role": "user",
  "tbu_link": null
}
```

Sai thông tin hoặc tài khoản không hoạt động trả `401`. Tài khoản không hỗ trợ liên kết TBU; `tbu_link` luôn là `null`.

### `POST /api/auth/password/change`

Yêu cầu phiên cookie:

```json
{"current_password": "...", "new_password": "..."}
```

Mật khẩu mới từ 12 đến 128 ký tự, phải khác mật khẩu hiện tại. Thành công trả `200` với thông báo yêu cầu đăng nhập lại. Mật khẩu hiện tại sai trả `401`; mật khẩu mới không hợp lệ trả `400`. Khóa Bearer trả `403`.

## 3. Khóa API

| Phương thức | Đường dẫn | Xác thực | Thành công |
|---|---|---|---|
| GET | `/api/keys` | Cookie | `200`, `{"items": [Key]}` |
| POST | `/api/keys` | Cookie | `201`, trả thông tin khóa và `secret` một lần |
| DELETE | `/api/keys/{key_id}` | Cookie | `204`, thu hồi khóa |

Yêu cầu tạo khóa:

```json
{"name": "Máy trạm", "expires_in_days": 90}
```

`name` dài 1–60 ký tự. `expires_in_days` có thể bỏ trống (không hết hạn) hoặc nằm trong 1–365. Mỗi tài khoản có tối đa 10 khóa đang hoạt động. Khi đạt giới hạn, trả `409`.

Phản hồi tạo khóa:

```json
{
  "key": {
    "id": "e5f6...",
    "name": "Máy trạm",
    "prefix": "cds_a1B2c3D4",
    "created_at": "2026-11-10T07:30:00Z",
    "expires_at": "2027-02-08T07:30:00Z",
    "last_used_at": null
  },
  "secret": "cds_..."
}
```

Chỉ `secret` trong phản hồi tạo khóa là mã đầy đủ; CSDL chỉ lưu hash SHA-256. `GET /api/keys` chỉ liệt kê khóa chưa thu hồi của người đang đăng nhập. Quản trị có thể thu hồi khóa của tài khoản khác; khóa không tồn tại/đã thu hồi trả `404`.

Gửi khóa khi gọi API:

```http
Authorization: Bearer cds_...
```

Khóa có cùng quyền truy cập job như tài khoản sở hữu. Nếu có header `Authorization` không hợp lệ, hệ thống không quay về xác thực cookie.

## 4. Job UAV và flycam

### 4.1 Tạo job

`POST /api/jobs` cần cookie hoặc khóa Bearer, trả `201`.

```json
{
  "job_type": "uav",
  "name": "Khu A tháng 11",
  "params": {"min_area_m2": 50},
  "metadata": {
    "area_name": "Khu A",
    "captured_before": "2026-05-01",
    "captured_after": "2026-11-01",
    "operator_name": "Nguyễn Văn A",
    "organization": "Đơn vị A",
    "note": ""
  }
}
```

`job_type` là `uav` hoặc `flycam`; tên tối đa 120 ký tự. Với UAV, `params.min_area_m2` là số dương, mặc định 50. Với flycam, `params.min_pixels` là số dương, mặc định 100. Trường `before_image`/`after_image` được nhận trong schema nhưng chọn ảnh thư viện chưa được hỗ trợ; gửi giá trị không rỗng trả `400`.

Metadata tùy chọn gồm `area_name`, `province_id`, `district_id`, `captured_before`, `captured_after`, `operator_name`, `organization`, `note`. `province_id` và `district_id` chỉ được giữ như metadata, không tra cứu hay xác thực với danh mục.

Phản hồi gồm:

```json
{
  "job": {},
  "upload_urls": {
    "before": "/api/jobs/<job_id>/images/before",
    "after": "/api/jobs/<job_id>/images/after"
  },
  "submit_url": "/api/jobs/<job_id>/submit"
}
```

Với flycam, `upload_urls` là `{}`; client tạo URL ảnh đánh số từ 1 đến 100.

### 4.2 Tải ảnh

`PUT /api/jobs/{job_id}/images/{role}` cần cookie hoặc khóa Bearer của chủ job/quản trị; job phải ở `waiting_images`.

- UAV: `role` là `before` hoặc `after`.
- Flycam: `role` là số thứ tự ASCII từ 1 đến 100.
- Nội dung yêu cầu là byte của tệp, tối đa 4 GB; cần `Content-Length` và `X-File-Name`.
- Flycam có thể gửi thêm `X-Image-Name` (tối đa 120 ký tự).
- UAV yêu cầu GeoTIFF đọc được; flycam nhận JPEG, PNG hoặc TIFF. Ảnh cần tối thiểu 3 băng.

Thành công trả `200` gồm `job_id`, `role`, `file_name`, `width`, `height`, `band_count`. Thiếu `Content-Length` trả `411`; tệp quá giới hạn trả `413`; tệp không đọc được, rỗng hoặc thiếu băng trả `400`; sai role trả `404`; job không còn chờ ảnh trả `409`.

### 4.3 Submit và quản lý job

| Phương thức | Đường dẫn | Mục đích |
|---|---|---|
| POST | `/api/jobs/{job_id}/submit` | Xếp job vào hàng đợi |
| GET | `/api/jobs` | Liệt kê job |
| GET | `/api/jobs/{job_id}` | Xem chi tiết job |
| DELETE | `/api/jobs/{job_id}` | Xóa job |
| GET | `/api/jobs/{job_id}/files/{name}` | Tải tệp kết quả |

`POST .../submit` trả `200` với job đã xếp hàng. UAV cần đủ `before` và `after`; flycam cần ít nhất một ảnh. Thiếu ảnh trả `400`; trạng thái không phù hợp trả `409`. Chỉ chủ job hoặc quản trị được submit.

`GET /api/jobs` hỗ trợ `limit` (1–200, mặc định 50), `offset` (mặc định 0), `status`, `job_type`, `created_by=me`. Phản hồi có `items`, `total`, `limit`, `offset`. Mọi tài khoản đã xác thực có thể xem mọi job; bộ lọc `created_by=me` giới hạn theo chủ tài khoản.

`GET /api/jobs/{job_id}` cũng cho mọi tài khoản đã xác thực xem job. Phản hồi job có các trường:

`job_id`, `job_type`, `name`, `source`, `status`, `status_label`, `progress`, `step`, `message`, `error`, `params`, `before_image`, `after_image`, `created_by`, `created_at`, `queued_at`, `started_at`, `finished_at`, `warnings`, `metadata`, `areas`.

Các trạng thái: `waiting_images`, `submitted`, `queued`, `running`, `done`, `failed`. Với job `done`, phản hồi chi tiết thêm `result` và `files`.

Chỉ chủ job hoặc quản trị được xóa. Job `running` trả `409`; không có quyền trả `403`; thành công trả `204`. Xóa job sẽ xóa bản ghi và thử xóa thư mục dữ liệu của job.

Tải tệp chỉ cho người dùng đã xác thực; tên tệp ngoài danh sách hợp lệ trả `400`, tệp không tồn tại trả `404`. Có thể gửi `?download=1` để tải về.

## 5. Kết quả

### UAV

Các tệp có thể có: `bien_dong.shp` và các tệp thành phần, `lop_bien_dong.tif`, `ban_do_bien_dong.png`, `ban_do_bien_dong.pdf`, `bao_cao.html`, `bao_cao.json`, `dien_tich.csv`, `danh_sach_vung.csv`, `ket_qua.zip`, `xem_anh_truoc.jpg`, `xem_anh_sau.jpg`, `xem_lop_phu.png`.

`areas` là diện tích theo lớp; `result` chứa dữ liệu tóm tắt và các trường kết quả hiện có. Giá trị cụ thể phụ thuộc thuật toán và được mô tả trong phản hồi OpenAPI.

### Flycam

`areas` là `null`. `result.images` liệt kê ảnh đã phân tích, tệp PNG/JSON, số liệu theo pixel và lỗi từng ảnh nếu có. Có thể có `thong_ke.json`. Ảnh lỗi riêng lẻ không ngăn các ảnh khác chạy; nếu tất cả ảnh lỗi, job `failed`. Không có đầu ra SHP hoặc diện tích thực địa.

## 5b. Sentinel-2 và khóa Earth Engine

Mọi route cần đăng nhập (cookie phiên) trừ khi ghi khác. Lỗi trả JSON `{"error": "..."}`.

### `GET /api/sentinel2/scenes`
Tham số: `date` (YYYY-MM-DD), `aoi` (GeoJSON Polygon/MultiPolygon, kinh độ 106–107, vĩ độ 20–21, diện tích ≤ 0,05 độ², ≤ 2000 đỉnh, nằm trong ranh giới nghiên cứu), `limit`. Trả `items`: các cảnh ứng viên quanh ngày, kèm mây trong ranh, độ phủ, B4. Không lọc theo ngưỡng.

### `GET /api/sentinel2/pair`
Tham số: `date`, `aoi`, `cloud_threshold` (0–100, mặc định 20). Chọn cặp cảnh năm hiện tại và năm trước theo ngày gần nhất trong ±60 ngày, mây AOI ≤ ngưỡng, phủ ≥ 99%, ≥ 95% điểm mẫu sạch và điều kiện triều (mực triều thuộc 30% thấp nhất trong ±60 ngày, Open-Meteo Marine).
- 200: `before`, `after` (ngày, `scene_id`, mây, phủ, `sample_clean_pct`, `tide_level_m`, `tide_rate_m_per_hour`, `tide_percentile`), `cloud_threshold_used`, `tide_delta_m`, `tide_source`, `tide_notice`, `tide_rule_met` (boolean), `fallback` (boolean), `warnings` (mảng chuỗi). Khi cả hai cảnh đạt triều thấp thì `tide_rule_met: true`, `fallback: false`, `warnings: []`. Khi không có cặp đạt điều kiện triều, chọn cặp gần nhất chỉ bỏ điều kiện triều và trả 200 kèm `tide_rule_met: false`, `fallback: true` và `warnings` nêu rõ cảnh báo triều không thấp kèm phân vị triều của từng cảnh.
- 400: tham số sai, ngưỡng ngoài 0–100, AOI sai hoặc nằm ngoài ranh giới.
- 409: khóa Earth Engine đã lưu không còn đọc được (vào Hồ sơ và tải lại tệp JSON khóa).
- 422: không có cảnh nào đạt tiêu chí chất lượng ảnh (mây, phủ, điểm mẫu sạch); lỗi nêu tiêu chí và các cảnh gần nhất kèm số liệu.
- 503: Earth Engine chưa cấu hình, hoặc không có dữ liệu triều.

### `POST /api/jobs` với `job_type = "sentinel2"`
`params`: `aoi`, `target_date`, `cloud_threshold` (hoặc cặp cảnh đã chọn). Việc chạy bằng Earth Engine; phân loại bằng Random Forest huấn luyện lại từ mẫu của thầy (500 cây, seed 42), đầu ra là nhãn lớp, không phải xác suất. Tải tệp `GET /api/jobs/{id}/files/{name}`, `name` chỉ thuộc danh sách cho phép: `s2_truoc.png`, `s2_sau.png`, `s2_bien_dong.png`, `s2_thong_ke.json`, `s2_thong_ke.csv`, `s2_bien_dong.geojson`, `s2_vung_bien_dong.{csv,txt,shp,shx,dbf,prj,cpg,kml,kmz}`. Tên khác trả 400 hoặc 404.

### Khóa Earth Engine của người dùng
- `PUT /api/profile/earth-engine`: thân `{project, service_account_json}` (≤ 64 KB). Server mã hóa (Fernet, khóa riêng từng người dùng dẫn xuất bằng HKDF từ `CDS_SECRETS_KEY`) rồi lưu bản mã. Chỉ nhận qua HTTPS hoặc loopback; khác thì 400 (trừ khi đặt `CDS_ALLOW_INSECURE_SECRETS=1`, chỉ dùng thử cục bộ).
- `GET /api/profile/earth-engine`: chỉ trả `configured`, `fingerprint`, `project`; không bao giờ trả khóa.
- `DELETE /api/profile/earth-engine`: xóa khóa đã lưu.

## 6. Route ngoài phạm vi

Các route `/api/library`, `/api/regions/*`, `/api/auth/tbu/*` và route đồng bộ TBU không tồn tại trong phiên bản này. Không dùng các trường metadata địa giới để suy ra có danh mục hoặc xác thực tỉnh/huyện.
