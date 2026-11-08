# Entity Relationship Diagram - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1, bản nháp |
| Ngày | 2026-11-09 |
| Cơ sở dữ liệu | PostgreSQL có PostGIS |
| Trạng thái | Thiết kế. Migration chưa được viết |

## 1. Sơ đồ

```mermaid
erDiagram
    users ||--o{ sessions : "có"
    users ||--o| tbu_links : "liên kết"
    users ||--o{ jobs : "tạo"
    jobs ||--o| job_metadata : "mô tả"
    jobs ||--o| sentinel2_requests : "tham số"
    jobs ||--o{ change_polygons : "kết quả"
    provinces ||--o{ districts : "gồm"
    provinces ||--o{ areas : "chứa"
    districts ||--o{ areas : "chứa"
    provinces ||--o{ job_metadata : "gắn"
    districts ||--o{ job_metadata : "gắn"
    admin_boundaries ||--o{ sentinel2_requests : "chọn vùng"

    users {
        uuid id PK
        citext username UK
        text password_hash
        text display_name
        text role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
        timestamptz last_login_at
    }
    sessions {
        uuid id PK
        uuid user_id FK
        text token_hash UK
        timestamptz created_at
        timestamptz expires_at
        timestamptz last_seen_at
    }
    tbu_links {
        uuid id PK
        uuid user_id FK,UK
        integer tbu_user_id UK
        text tbu_username
        timestamptz linked_at
    }
    jobs {
        uuid id PK
        text name
        text job_type
        text status
        text source
        numeric progress
        text step
        text message
        jsonb params
        text before_image
        text after_image
        text source_crs
        jsonb warnings
        jsonb result_summary
        text result_dir
        uuid created_by FK
        text worker_id
        integer attempts
        timestamptz created_at
        timestamptz queued_at
        timestamptz started_at
        timestamptz finished_at
    }
    job_metadata {
        uuid job_id PK,FK
        text area_name
        uuid province_id FK
        uuid district_id FK
        date captured_before
        date captured_after
        text operator_name
        text organization
        text note
    }
    sentinel2_requests {
        uuid job_id PK,FK
        geometry aoi
        text aoi_source
        uuid boundary_id FK
        date before_start
        date before_end
        date after_start
        date after_end
        numeric cloud_max
    }
    change_polygons {
        bigint id PK
        uuid job_id FK
        smallint class_code
        smallint changed
        double area_m2
        geometry geom
    }
    provinces {
        uuid id PK
        text name
        numeric central_meridian
        timestamptz synced_at
    }
    districts {
        uuid id PK
        uuid province_id FK
        text name
        timestamptz synced_at
    }
    areas {
        integer id PK
        text name
        double latitude
        double longitude
        uuid province_id FK
        uuid district_id FK
        text area_type
        timestamptz synced_at
    }
    admin_boundaries {
        uuid id PK
        text level
        text name
        text source
        geometry geom
        timestamptz imported_at
    }
```

## 2. Từ điển dữ liệu

### 2.1 `users`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `username` | `citext` | NOT NULL, UNIQUE | Không phân biệt hoa thường |
| `password_hash` | `text` | NOT NULL | Argon2 |
| `display_name` | `text` | | |
| `role` | `text` | NOT NULL, CHECK `user`, `admin` | Mặc định `user` |
| `is_active` | `boolean` | NOT NULL | Mặc định `true` |
| `created_at`, `updated_at` | `timestamptz` | NOT NULL | |
| `last_login_at` | `timestamptz` | | |

### 2.2 `sessions`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `user_id` | `uuid` | FK `users`, ON DELETE CASCADE | |
| `token_hash` | `text` | NOT NULL, UNIQUE | SHA-256 của giá trị cookie |
| `created_at`, `expires_at`, `last_seen_at` | `timestamptz` | NOT NULL | |

### 2.3 `tbu_links`

Mỗi tài khoản riêng liên kết tối đa một tài khoản TBU, và ngược lại. Không có cột mật khẩu hoặc token TBU.

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `user_id` | `uuid` | FK `users`, UNIQUE, ON DELETE CASCADE | |
| `tbu_user_id` | `integer` | NOT NULL, UNIQUE | `id` từ `auth/me` |
| `tbu_username` | `text` | | Chỉ để hiển thị |
| `linked_at` | `timestamptz` | NOT NULL | |

### 2.4 `jobs`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | `uuid` | PK | Trả ra API là `job_id` |
| `name` | `text` | NOT NULL | |
| `job_type` | `text` | NOT NULL, CHECK `uav`, `flycam`, `sentinel2` | |
| `status` | `text` | NOT NULL, CHECK sáu trạng thái | Xem SAD §6.1 |
| `source` | `text` | NOT NULL, CHECK `web`, `api`, `scan` | |
| `progress` | `numeric(4,3)` | NOT NULL, 0 đến 1 | |
| `step`, `message` | `text` | | Tiếng Việt |
| `params` | `jsonb` | NOT NULL | Mặc định `{}` |
| `before_image`, `after_image` | `text` | | Tên hiển thị của ảnh |
| `source_crs` | `text` | | CRS gốc của kết quả |
| `warnings` | `jsonb` | NOT NULL | Mặc định `[]` |
| `result_summary` | `jsonb` | | Diện tích hoặc số pixel theo lớp |
| `result_dir` | `text` | | Tương đối với thư mục dữ liệu |
| `created_by` | `uuid` | FK `users`, ON DELETE SET NULL | NULL với job từ thư mục quét |
| `worker_id` | `text` | | Worker đang giữ job |
| `attempts` | `integer` | NOT NULL | Mặc định 0 |
| `created_at` | `timestamptz` | NOT NULL | |
| `queued_at`, `started_at`, `finished_at` | `timestamptz` | | |

Chỉ mục: `(status, queued_at)` cho hàng đợi, `(created_at DESC)` cho danh sách, `(created_by)`.

Worker lấy job:

```sql
SELECT id FROM jobs
WHERE status = 'queued'
ORDER BY queued_at
FOR UPDATE SKIP LOCKED
LIMIT 1;
```

### 2.5 `job_metadata`

Form thông tin việc (REQ-DB-1). Một dòng cho mỗi job.

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `job_id` | `uuid` | PK, FK `jobs`, ON DELETE CASCADE | |
| `area_name` | `text` | | |
| `province_id` | `uuid` | FK `provinces`, ON DELETE SET NULL | |
| `district_id` | `uuid` | FK `districts`, ON DELETE SET NULL | |
| `captured_before`, `captured_after` | `date` | | |
| `operator_name`, `organization`, `note` | `text` | | |

### 2.6 `sentinel2_requests`

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `job_id` | `uuid` | PK, FK `jobs`, ON DELETE CASCADE | |
| `aoi` | `geometry(MultiPolygon, 4326)` | NOT NULL | Index GIST |
| `aoi_source` | `text` | NOT NULL, CHECK `upload`, `draw`, `boundary` | |
| `boundary_id` | `uuid` | FK `admin_boundaries`, ON DELETE SET NULL | Khi chọn tỉnh/huyện |
| `before_start`, `before_end`, `after_start`, `after_end` | `date` | NOT NULL | Kỳ trước kết thúc trước kỳ sau |
| `cloud_max` | `numeric(5,2)` | NOT NULL | Mặc định 10 |

### 2.7 `change_polygons`

Polygon kết quả của UAV và Sentinel-2. Flycam không có dòng trong bảng này.

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | `bigint` | PK, identity | |
| `job_id` | `uuid` | FK `jobs`, ON DELETE CASCADE | Index |
| `class_code` | `smallint` | NOT NULL, CHECK 1 đến 3 | 1 tăng cây, 2 mất cây, 3 thay đổi trên tán cũ |
| `changed` | `smallint` | NOT NULL, CHECK 0, 1 | Trường `THAY_DOI` trong SHP |
| `area_m2` | `double precision` | NOT NULL | Tính ở CRS mét |
| `geom` | `geometry(MultiPolygon, 4326)` | NOT NULL | Index GIST |

### 2.8 `provinces`, `districts`, `areas`

Đồng bộ từ route công khai của TBU. Khóa chính giữ nguyên giá trị từ TBU.

| Bảng | Nguồn |
|---|---|
| `provinces` | `areas/public/provinces` |
| `districts` | `areas/public/districts` |
| `areas` | `areas/public/all`; chỉ lấy `province` và `district` dạng id |

Dòng không còn trong nguồn được giữ lại, vì `job_metadata` có thể đang tham chiếu.

### 2.9 `admin_boundaries`

Ranh giới từ nguồn công khai, có thể không khớp 34 tỉnh. Nhập bằng `cds boundaries import`.

| Cột | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `id` | `uuid` | PK | |
| `level` | `text` | NOT NULL, CHECK `province`, `district` | |
| `name` | `text` | NOT NULL | |
| `source` | `text` | NOT NULL | Tên và phiên bản nguồn |
| `geom` | `geometry(MultiPolygon, 4326)` | NOT NULL | Index GIST |
| `imported_at` | `timestamptz` | NOT NULL | |

## 3. Quy tắc toàn vẹn

- Xóa job xóa theo `job_metadata`, `sentinel2_requests`, `change_polygons`; thư mục kết quả do dịch vụ job xóa.
- Không xóa được job đang `running`. Quy tắc này nằm ở tầng dịch vụ.
- Ảnh trong thư viện máy chủ không có bản ghi và không bao giờ bị xóa.
- Xóa tài khoản không xóa job; `created_by` thành NULL.

## 4. Extension cần có

`postgis`, `citext`, `pgcrypto`.
