# API Specification - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản API | 1.0, bản nháp |
| Ngày | 2026-11-09 |
| Trạng thái | Thiết kế. Chưa có code |

Khi code xong, FastAPI sinh OpenAPI tại `/openapi.json`. Tài liệu này là chuẩn để đối chiếu.

## 1. Quy ước chung

| Nội dung | Quy ước |
|---|---|
| Base URL | Máy riêng: `http://localhost:8765`. TBU: `https://<subdomain>` |
| Định dạng | JSON UTF-8, trừ tải ảnh và tải tệp |
| Tên trường | `snake_case`, tiếng Anh |
| Thời gian | ISO 8601 UTC, ví dụ `2026-11-09T07:30:00Z` |
| Ngày | `YYYY-MM-DD` |
| Danh sách | `{"items": [...], "total": 0, "limit": 50, "offset": 0}` |
| Phân trang | `limit` mặc định 50, tối đa 200; `offset` mặc định 0 |

### 1.1 Lỗi

Mọi lỗi trả JSON, nội dung tiếng Việt:

```json
{"error": "Chưa có ảnh sau."}
```

| Mã | Ý nghĩa |
|---|---|
| 400 | Dữ liệu không hợp lệ |
| 401 | Chưa đăng nhập, sai tài khoản hoặc phiên hết hạn |
| 403 | Không có quyền |
| 404 | Không tìm thấy |
| 409 | Trạng thái hiện tại không cho phép thao tác |
| 411 | Thiếu `Content-Length` |
| 413 | Tệp vượt giới hạn |
| 500 | Lỗi máy chủ |
| 503 | Dịch vụ ngoài (TBU, Earth Engine) hoặc DB không phản hồi |

### 1.2 Xác thực

Đăng nhập tạo cookie `cds_session`: `HttpOnly`, `SameSite=Lax`, có `Secure` khi chạy HTTPS. Mọi route cần phiên, trừ `/api/health`, `/api/auth/login`, `/api/auth/tbu/login`.

Yêu cầu `POST`, `PUT`, `DELETE` từ trình duyệt phải có `Origin` trùng với host của hệ thống.

Script có thể gửi `Authorization: Bearer cds_...` thay cho cookie, xem mục 8. Yêu cầu có header này không kiểm tra `Origin`.

## 2. Đối tượng dữ liệu

### 2.1 Job

```json
{
  "job_id": "7f2d9c1e-3a44-4c1b-9a53-2b6d1e0f8a11",
  "job_type": "uav",
  "name": "Khu A tháng 11",
  "source": "web",
  "status": "done",
  "status_label": "Hoàn thành",
  "progress": 1.0,
  "step": "Hoàn thành",
  "message": "",
  "params": {"min_area_m2": 50},
  "before_image": "truoc.tif",
  "after_image": "sau.tif",
  "created_by": {"id": "b1c2...", "username": "nguyenvana"},
  "created_at": "2026-11-09T07:30:00Z",
  "queued_at": "2026-11-09T07:31:00Z",
  "started_at": "2026-11-09T07:31:05Z",
  "finished_at": "2026-11-09T07:42:10Z",
  "warnings": [],
  "metadata": {
    "area_name": "Khu A",
    "province_id": "fdca33cf-...",
    "district_id": "6c9e1e03-...",
    "captured_before": "2026-05-01",
    "captured_after": "2026-11-01",
    "operator_name": "Nguyễn Văn A",
    "organization": "Đơn vị A",
    "note": ""
  },
  "areas": {"1": 1200.5, "2": 840.0, "3": 310.2},
  "result": {},
  "files": ["bien_dong.shp", "ket_qua.zip"]
}
```

`result` và `files` chỉ có ở `GET /api/jobs/{id}` khi job `done`. Với flycam, `areas` là `null` và `result.images` liệt kê từng ảnh (xem mục 6, tệp flycam).

| `status` | `status_label` |
|---|---|
| `waiting_images` | Chờ tải ảnh |
| `submitted` | Đã ghi nhận, chờ xử lý |
| `queued` | Trong hàng đợi |
| `running` | Đang tính |
| `done` | Hoàn thành |
| `failed` | Lỗi |

| Mã lớp | Lớp |
|---|---|
| 0 | Không thay đổi |
| 1 | Tăng cây |
| 2 | Mất cây |
| 3 | Thay đổi trên tán cũ |

### 2.2 User

```json
{
  "id": "b1c2...",
  "username": "nguyenvana",
  "display_name": "Nguyễn Văn A",
  "role": "user",
  "tbu_link": {"tbu_username": "cb_nguyenvana", "linked_at": "2026-11-09T07:00:00Z"}
}
```

`tbu_link` là `null` khi chưa liên kết. `role` là `user` hoặc `admin`.

### 2.3 AOI

Một trong hai dạng:

```json
{"kind": "geometry", "source": "draw", "geometry": {"type": "Polygon", "coordinates": []}}
```

```json
{"kind": "boundary", "boundary_id": "c3d4..."}
```

`source` là `draw` hoặc `upload`. Tọa độ theo EPSG:4326.

## 3. Hệ thống

### `GET /api/health`

Không cần đăng nhập.

```json
{
  "status": "ok",
  "version": "1.0.0",
  "time": "2026-11-09T07:30:00Z",
  "database": "ok",
  "queue": {"queued": 2, "running": 1},
  "last_scan_at": "2026-11-09T07:29:55Z"
}
```

DB lỗi: `503`, `status` là `degraded`.

## 4. Tài khoản

### `POST /api/auth/login`

```json
{"username": "nguyenvana", "password": "..."}
```

`200` trả User và đặt cookie. Sai tài khoản hoặc tài khoản bị khóa: `401`.

### `POST /api/auth/logout`

`204`, hủy phiên.

### `GET /api/auth/me`

`200` trả User.

### `POST /api/auth/tbu/login`

Đăng nhập bằng tài khoản TBU đã liên kết.

```json
{"username": "tai-khoan-tbu", "password": "..."}
```

| Mã | Khi nào |
|---|---|
| 200 | Trả User và đặt cookie |
| 401 | TBU từ chối tài khoản |
| 403 | Tài khoản TBU chưa liên kết |
| 503 | TBU không phản hồi trong 5 giây |

### `POST /api/auth/tbu/link`

Cần phiên. Body giống `POST /api/auth/tbu/login`.

| Mã | Khi nào |
|---|---|
| 200 | Trả User đã có `tbu_link` |
| 401 | TBU từ chối tài khoản |
| 409 | Tài khoản riêng đã liên kết, hoặc tài khoản TBU đã gắn với người khác |
| 503 | TBU không phản hồi |

### `DELETE /api/auth/tbu/link`

`204`. Chưa liên kết: `404`.

### `POST /api/auth/password/change`

Đổi mật khẩu tài khoản riêng. Cần phiên (cookie).

```json
{"current_password": "...", "new_password": "..."}
```

| Mã | Khi nào |
|---|---|
| 200 | Đổi thành công, mọi phiên cũ bị hủy, phải đăng nhập lại |
| 400 | Mật khẩu mới quá ngắn (<12 ký tự) hoặc trùng mật khẩu cũ |
| 401 | Mật khẩu hiện tại không đúng |
| 403 | Dùng khóa API (chỉ cho phép cookie) |

Mật khẩu mới: tối thiểu 12 ký tự, tối đa 128 ký tự, phải khác mật khẩu cũ.

## 5. Danh mục

| Route | Tham số | Phần tử |
|---|---|---|
| `GET /api/library` | | `path`, `name`, `size_mb`, `width`, `height`, `band_count`, `pixel_m`, `crs` |
| `GET /api/regions/provinces` | | `id`, `name`, `central_meridian` |
| `GET /api/regions/districts` | `province_id` | `id`, `name`, `province_id` |
| `GET /api/regions/areas` | `province_id`, `district_id`, `area_type` | `id`, `name`, `latitude`, `longitude`, `province_id`, `district_id`, `area_type` |
| `GET /api/regions/boundaries` | `level`, `name` | `id`, `level`, `name`, `source` |

`GET /api/regions/boundaries` kèm trường `warning` báo ranh giới có thể không khớp 34 tỉnh.

## 6. Job UAV và flycam

### `POST /api/jobs`

```json
{
  "job_type": "uav",
  "name": "Khu A tháng 11",
  "params": {"min_area_m2": 50},
  "before_image": null,
  "after_image": null,
  "metadata": {
    "area_name": "Khu A",
    "province_id": null,
    "district_id": null,
    "captured_before": "2026-05-01",
    "captured_after": "2026-11-01",
    "operator_name": "Nguyễn Văn A",
    "organization": "Đơn vị A",
    "note": ""
  }
}
```

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `job_type` | Có | `uav` hoặc `flycam` |
| `name` | Không | Tối đa 120 ký tự |
| `params.min_area_m2` | Không | Chỉ `uav`, mặc định 50 |
| `params.min_pixels` | Không | Chỉ `flycam`, mặc định 100. Vùng xanh và tán nhỏ hơn số điểm ảnh này bị bỏ |
| `before_image`, `after_image` | Không | Đường dẫn từ `/api/library`. Có thì phải có cả hai, và job vào hàng đợi ngay |
| `metadata` | Không | Xem REQ-DB-1 |

`201`:

```json
{
  "job": {},
  "upload_urls": {
    "before": "/api/jobs/7f2d.../images/before",
    "after": "/api/jobs/7f2d.../images/after"
  },
  "submit_url": "/api/jobs/7f2d.../submit"
}
```

### `PUT /api/jobs/{id}/images/{role}`

`role` là `before` hoặc `after` với `uav`. Với `flycam`, `role` là số thứ tự ảnh từ 1 đến 100, tải được nhiều ảnh, và `upload_urls` của job là `{}`. Thân yêu cầu là nội dung tệp.

| Header | Bắt buộc | Ghi chú |
|---|---|---|
| `Content-Length` | Có | Tối đa 4 GB |
| `X-File-Name` | Có | Tên tệp, mã hóa URL |
| `X-Image-Name` | Không | Chỉ `flycam`. Tên ảnh, mã hóa URL, tối đa 120 ký tự. Bỏ trống thì lấy tên tệp bỏ phần mở rộng |

`200`:

```json
{"job_id": "7f2d...", "role": "before", "file_name": "truoc.tif", "width": 12000, "height": 9000, "band_count": 3}
```

Với `flycam`, ảnh là JPEG, PNG hoặc TIFF, không cần tọa độ. Lỗi: `400` tệp không đọc được hoặc sai định dạng; `404` (kể cả `role` flycam ngoài 1 đến 100); `409` job không ở `waiting_images`; `411`; `413`.

### `POST /api/jobs/{id}/submit`

`200` trả `{"job": {...}}`. Thiếu ảnh: `400` (`flycam` cần ít nhất một ảnh). Sai trạng thái: `409`.

### `GET /api/jobs`

Tham số: `limit`, `offset`, `status`, `job_type`, `created_by=me`. `200` trả danh sách Job, mới nhất trước.

### `GET /api/jobs/{id}`

`200` trả Job.

### `DELETE /api/jobs/{id}`

Xóa hẳn job và tệp kết quả. Giao diện phải hỏi xác nhận trước khi gọi.

| Mã | Khi nào |
|---|---|
| 204 | Đã xóa |
| 403 | Không phải người tạo hoặc quản trị |
| 404 | Không tìm thấy |
| 409 | Job đang `running` |

### `GET /api/jobs/{id}/files/{name}`

Trả nội dung tệp. Thêm `?download=1` để trình duyệt tải về. Tên không hợp lệ: `400`. Không có tệp: `404`.

Tệp UAV và Sentinel-2: `bien_dong.shp` cùng các tệp đi kèm, `lop_bien_dong.tif`, `ban_do_bien_dong.png`, `ban_do_bien_dong.pdf`, `bao_cao.html`, `bao_cao.json`, `dien_tich.csv`, `danh_sach_vung.csv`, `ket_qua.zip`.

Tệp flycam, với mỗi ảnh đặt tên `<tên>`:

- `<tên>.png`: ảnh chồng lớp gồm hai nửa. Nửa trái: vùng xanh, khung bao tán (đỏ), vạch ngang là ranh giới vùng gần ống kính. Nửa phải: bản đồ mật độ phủ xanh tương đối.
- `<tên>.json`: dữ liệu khung bao và thống kê của ảnh.
- `thong_ke.json`: tóm tắt mọi ảnh.

`<tên>` là tên ảnh bỏ dấu, ký tự ngoài chữ, số, `_`, `-` đổi thành `_`; trùng tên thì thêm `_2`, `_3`. Danh sách tệp có trong `files` của `GET /api/jobs/{id}`.

`result` của job flycam:

```json
{
  "images": [
    {"name": "Rừng đước", "file_base": "Rung_duoc", "png": "Rung_duoc.png", "json": "Rung_duoc.json",
     "width": 2000, "height": 1498, "green_cover_pct": 34.7, "crown_count": 105,
     "source": "classical", "error": null}
  ],
  "failed": 0,
  "note": "Ước lượng cho vùng gần ống kính, không đổi ra diện tích. Không phải số cây của cả ảnh."
}
```

Ảnh lỗi có `error` và không có tệp kết quả, các ảnh khác vẫn chạy. Mọi ảnh lỗi thì job `failed`.

`<tên>.json`:

| Trường | Ý nghĩa |
|---|---|
| `name`, `width`, `height` | Tên ảnh và kích thước ảnh gốc, điểm ảnh |
| `green_cover_pct` | Tỉ lệ điểm ảnh xanh trên vùng ảnh hợp lệ, % |
| `exg_threshold` | Ngưỡng chỉ số xanh ExG đã dùng |
| `density_grid` | Mật độ phủ xanh tương đối, lưới 32 cột, mỗi ô từ 0 đến 1, `null` nếu ô quá tối |
| `near_zone` | `from_y` (hàng bắt đầu vùng gần ống kính, 60 % chiều cao), `crown_count` (số tán có tâm ở vùng gần), `note` |
| `source` | `classical` (thuật toán cổ điển, chỉ có khung ở vùng gần ống kính) hoặc `model` (model ONNX, phát hiện trên cả ảnh) |
| `boxes` | Khung bao tán `[x_min, y_min, x_max, y_max]`, điểm ảnh của ảnh gốc |
| `scores` | Chỉ khi `source` là `model`. Điểm tin cậy của từng khung |
| `total_count` | Chỉ khi `source` là `model`. Số khung trên cả ảnh |

Với `source` là `classical`, số tán là ước lượng cho vùng gần ống kính, không đổi ra diện tích và không phải số cây của cả ảnh. Với `model`, `crown_count` trong `result.images` là `total_count`. Cách cấu hình model: `docs/flycam-huan-luyen.md`. Ảnh chụp xiên không có độ cao nên không có đơn vị mét.

Ảnh web: `xem_anh_truoc.jpg`, `xem_anh_sau.jpg`, `xem_lop_phu.png`.

## 7. Sentinel-2

### `POST /api/sentinel2/aoi`

`multipart/form-data`, trường `file`, chứa `.geojson` hoặc `.zip` của SHP.

`200`:

```json
{"geometry": {"type": "MultiPolygon", "coordinates": []}, "area_km2": 12.5}
```

Tệp không đọc được hoặc không có polygon: `400`.

### `POST /api/sentinel2/dates`

```json
{"aoi": {}, "start_date": "2026-10-01", "end_date": "2026-10-31", "cloud_max": 100}
```

`200`:

```json
{"items": [{"date": "2026-10-01", "image_count": 2, "cloud_percent": 12.4}], "total": 1}
```

Earth Engine lỗi: `503`.

### `POST /api/sentinel2/jobs`

```json
{
  "name": "Thái Bình 2025-2026",
  "aoi": {},
  "period_before": {"start": "2025-01-01", "end": "2025-12-31"},
  "period_after": {"start": "2026-01-01", "end": "2026-10-31"},
  "params": {"cloud_max": 10},
  "metadata": {}
}
```

`period_before` phải kết thúc trước `period_after`. `201` trả `{"job": {...}}`, job vào hàng đợi ngay với `job_type` là `sentinel2`. Vùng vượt 50 tile có cảnh báo trong `warnings`.

## 8. Khóa API

Khóa API cho script gọi API mà không cần cookie. Mỗi tài khoản có tối đa 10 khóa đang dùng (chưa thu hồi, chưa hết hạn).

Khóa có dạng `cds_` và 40 ký tự URL-safe. Hệ thống chỉ lưu giá trị băm SHA-256, nên mã đầy đủ chỉ hiện một lần lúc tạo. `prefix` là 12 ký tự đầu, để nhận ra khóa trong danh sách.

```
Authorization: Bearer cds_...
```

| Quy tắc | Nội dung |
|---|---|
| Phạm vi | Mọi route cần phiên, trừ `/api/keys`. Quyền bằng quyền của người tạo khóa |
| Quản lý khóa | Chỉ làm được bằng cookie. Dùng khóa gọi `/api/keys`: `403` |
| Khóa sai, thu hồi, hết hạn, hoặc tài khoản bị khóa | `401`, không quay về cookie |
| `last_used_at` | Cập nhật tối đa một lần mỗi phút cho mỗi khóa |

Tạo khóa bằng dòng lệnh: `cds key create <username> --name <tên> [--days <số ngày>]`. Xem khóa: `cds key list <username>`. Thu hồi: `cds key revoke <id>`.

### 8.1 Đối tượng Key

```json
{
  "id": "e5f6...",
  "name": "Máy trạm",
  "prefix": "cds_a1B2c3D4",
  "created_at": "2026-11-09T07:30:00Z",
  "expires_at": "2027-02-07T07:30:00Z",
  "last_used_at": null
}
```

`expires_at` là `null` khi khóa không hết hạn.

### `GET /api/keys`

Cần cookie. `200` trả `{"items": [Key]}` gồm khóa của người đang đăng nhập, chưa thu hồi, mới nhất trước.

### `POST /api/keys`

Cần cookie.

```json
{"name": "Máy trạm", "expires_in_days": 90}
```

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `name` | Có | 1 đến 60 ký tự |
| `expires_in_days` | Không | 1 đến 365. `null` hoặc bỏ trống: không hết hạn |

`201`:

```json
{"key": {}, "secret": "cds_..."}
```

`secret` chỉ có trong phản hồi này. Đã đủ 10 khóa đang dùng: `409`.

### `DELETE /api/keys/{id}`

Cần cookie. Thu hồi khóa, không khôi phục được.

| Mã | Khi nào |
|---|---|
| 204 | Đã thu hồi |
| 403 | Không phải chủ khóa hoặc quản trị |
| 404 | Không tìm thấy, hoặc đã thu hồi |

## 9. Đối chiếu với API cũ

| Cũ | Mới |
|---|---|
| `GET /api/suc-khoe` | `GET /api/health` |
| `GET /api/thu-vien` | `GET /api/library` |
| `GET, POST /api/viec` | `GET, POST /api/jobs` |
| `GET /api/viec/<ma>` | `GET /api/jobs/{id}` |
| `PUT /api/viec/<ma>/anh/truoc` | `PUT /api/jobs/{id}/images/before` |
| `PUT /api/viec/<ma>/anh/sau` | `PUT /api/jobs/{id}/images/after` |
| `POST /api/viec/<ma>/gui` | `POST /api/jobs/{id}/submit` |
| `GET /api/viec/<ma>/tep/<ten>?tai=1` | `GET /api/jobs/{id}/files/{name}?download=1` |
| `X-Ten-Tep` | `X-File-Name` |
| `X-Khoa-API` | Cookie phiên, hoặc `Authorization: Bearer cds_...` cho script |
