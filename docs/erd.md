# Sơ đồ quan hệ thực thể (ERD) - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 1.0.0 |
| Ngày | 2026-11-15 |
| Cơ sở dữ liệu | PostgreSQL 16 có tiện ích mở rộng PostGIS |
| Tệp định nghĩa DDL | `cds/schema.sql` |
| Quản lý kết nối | `psycopg` (v3) với `dict_row` connection pool |

Tài liệu này mô tả chi tiết mô hình dữ liệu thực tế đang vận hành trong cơ sở dữ liệu PostgreSQL của Hệ thống biến động.

---

## 1. Sơ đồ thực thể liên kết (Mermaid ERD)

```mermaid
erDiagram
    users ||--o{ sessions : "sở hữu"
    users ||--o{ jobs : "tạo"
    users ||--o{ api_keys : "cấp"
    users ||--o| user_secrets : "lưu khóa bí mật"
    login_attempts }o--|| users : "ghi nhận truy cập"

    users {
        uuid id PK "gen_random_uuid()"
        text username "Tên đăng nhập chuẩn hóa"
        text password_hash "Mã băm Argon2id"
        text display_name "Tên hiển thị"
        text role "'user' hoặc 'admin'"
        boolean is_active "Trạng thái hoạt động"
        timestamptz created_at "Thời điểm tạo"
        timestamptz last_login_at "Lần đăng nhập cuối"
    }

    sessions {
        uuid id PK "gen_random_uuid()"
        uuid user_id FK "Tham chiếu users.id"
        text token_hash UK "SHA-256 băm token cookie"
        timestamptz created_at "Thời điểm tạo phiên"
        timestamptz expires_at "Thời điểm hết hạn (8h)"
    }

    jobs {
        uuid id PK "gen_random_uuid()"
        text name "Tên việc xử lý"
        text job_type "'uav', 'flycam', 'sentinel2'"
        text status "waiting_images, submitted, queued, running, done, failed"
        text source "'web', 'api', 'scan'"
        double_precision progress "Tiến độ 0.0 - 1.0"
        text step "Bước đang xử lý"
        text message "Thông báo hiện thời"
        jsonb params "Tham số thuật toán"
        jsonb metadata "Metadata địa bàn, người bay"
        text before_image "Đường dẫn ảnh trước"
        text after_image "Đường dẫn ảnh sau"
        jsonb warnings "Cảnh báo chất lượng"
        jsonb result "Kết quả tóm tắt"
        uuid created_by FK "Tham chiếu users.id"
        integer attempts "Số lần thử chạy"
        timestamptz created_at "Thời điểm tạo"
        timestamptz queued_at "Thời điểm vào hàng đợi"
        timestamptz started_at "Thời điểm bắt đầu chạy"
        timestamptz finished_at "Thời điểm hoàn thành/lỗi"
        timestamptz saved_at "Thời điểm đánh dấu Lưu (giữ 30 ngày)"
        timestamptz archived_at "Thời điểm Xóa mềm (dọn sau 7 ngày)"
    }

    api_keys {
        uuid id PK "gen_random_uuid()"
        uuid user_id FK "Tham chiếu users.id"
        text name "Tên gợi nhớ của khóa"
        text prefix "Tiền tố hiển thị (cds_xxxxxxxx)"
        text key_hash UK "Mã băm SHA-256 của secret"
        timestamptz created_at "Thời điểm cấp"
        timestamptz expires_at "Thời điểm hết hạn"
        timestamptz last_used_at "Lần sử dụng gần nhất"
        timestamptz revoked_at "Thời điểm thu hồi"
    }

    login_attempts {
        uuid id PK "gen_random_uuid()"
        text username "Tên tài khoản thử đăng nhập"
        text ip "Địa chỉ IP client"
        boolean success "Thành công hay thất bại"
        timestamptz created_at "Thời điểm thực hiện"
    }

    user_secrets {
        uuid id PK "gen_random_uuid()"
        uuid user_id FK "Tham chiếu users.id"
        text kind "Loại khóa: 'earth_engine'"
        text ciphertext "Bản mã Fernet chứa Service Account"
        text key_fingerprint "Fingerprint khóa chủ"
        text ee_project "Mã Google Cloud Project"
        timestamptz created_at "Thời điểm tạo"
        timestamptz updated_at "Thời điểm cập nhật"
    }
```

---

## 2. Chi tiết các bảng cơ sở dữ liệu

### 2.1 Bảng `users` (Tài khoản người dùng)
Lưu thông tin định danh và phân quyền của tài khoản trong hệ thống.

| Tên cột | Kiểu dữ liệu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `id` | `uuid` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Khóa chính duy nhất |
| `username` | `text` | `NOT NULL` | Tên đăng nhập (chỉ số duy nhất không phân biệt hoa thường) |
| `password_hash` | `text` | `NOT NULL` | Chuỗi băm mật khẩu bằng thuật toán Argon2id |
| `display_name` | `text` | `NOT NULL DEFAULT ''` | Tên hiển thị người dùng |
| `role` | `text` | `NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin'))` | Vai trò: `user` (người dùng) hoặc `admin` (quản trị) |
| `is_active` | `boolean` | `NOT NULL DEFAULT true` | Trạng thái kích hoạt tài khoản |
| `created_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm tạo tài khoản |
| `last_login_at` | `timestamptz` | `NULL` | Thời điểm đăng nhập thành công gần nhất |

**Chỉ mục (Indexes):**
- `users_username_key`: `UNIQUE INDEX ON users (lower(username))` đảm bảo tính duy nhất không phân biệt chữ hoa/thường.

---

### 2.2 Bảng `sessions` (Phiên làm việc web)
Quản lý phiên đăng nhập trên trình duyệt qua cookie `cds_session`.

| Tên cột | Kiểu dữ liệu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `id` | `uuid` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Khóa chính của phiên |
| `user_id` | `uuid` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Tài khoản sở hữu phiên |
| `token_hash` | `text` | `NOT NULL UNIQUE` | Mã băm SHA-256 của chuỗi token lưu trong cookie |
| `created_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm bắt đầu phiên |
| `expires_at` | `timestamptz` | `NOT NULL` | Thời điểm hết hạn phiên (mặc định 8 giờ kể từ lúc tạo) |

---

### 2.3 Bảng `jobs` (Việc xử lý phân tích biến động)
Bảng trung tâm lưu trữ toàn bộ vòng đời của các việc phân tích ảnh UAV, Flycam và viễn thám Sentinel-2.

| Tên cột | Kiểu dữ liệu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `id` | `uuid` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Định danh duy nhất của job |
| `name` | `text` | `NOT NULL DEFAULT ''` | Tên gợi nhớ của job |
| `job_type` | `text` | `NOT NULL CHECK (job_type IN ('uav', 'flycam', 'sentinel2'))` | Loại việc |
| `status` | `text` | `NOT NULL DEFAULT 'waiting_images' CHECK (...)` | Trạng thái: `waiting_images`, `submitted`, `queued`, `running`, `done`, `failed` |
| `source` | `text` | `NOT NULL DEFAULT 'web' CHECK (...)` | Nguồn tạo: `web`, `api`, `scan` |
| `progress` | `double precision` | `NOT NULL DEFAULT 0 CHECK (progress BETWEEN 0 AND 1)` | Tiến độ từ 0.0 đến 1.0 |
| `step` | `text` | `NOT NULL DEFAULT ''` | Tên bước kỹ thuật đang thực thi |
| `message` | `text` | `NOT NULL DEFAULT ''` | Thông báo trạng thái người dùng |
| `params` | `jsonb` | `NOT NULL DEFAULT '{}'` | Tham số phân tích (`min_area_m2`, `aoi`, `cloud_threshold`...) |
| `metadata` | `jsonb` | `NOT NULL DEFAULT '{}'` | Siêu dữ liệu (`area_name`, `province_id`, `district_id`, `operator_name`...) |
| `before_image` | `text` | `NULL` | Đường dẫn tệp ảnh trước |
| `after_image` | `text` | `NULL` | Đường dẫn tệp ảnh sau |
| `warnings` | `jsonb` | `NOT NULL DEFAULT '[]'` | Danh sách cảnh báo chất lượng ảnh hoặc thủy triều |
| `result` | `jsonb` | `NULL` | Kết quả tổng hợp sau khi xử lý thành công |
| `created_by` | `uuid` | `REFERENCES users(id) ON DELETE SET NULL` | Người tạo việc |
| `attempts` | `integer` | `NOT NULL DEFAULT 0` | Số lần worker đã nhận chạy việc này |
| `created_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm tạo |
| `queued_at` | `timestamptz` | `NULL` | Thời điểm xếp vào hàng đợi |
| `started_at` | `timestamptz` | `NULL` | Thời điểm worker bắt đầu chạy |
| `finished_at` | `timestamptz` | `NULL` | Thời điểm hoàn thành hoặc báo lỗi |
| `saved_at` | `timestamptz` | `NULL` | Mốc thời gian đánh dấu Lưu (bảo lưu 30 ngày) |
| `archived_at` | `timestamptz` | `NULL` | Mốc thời gian xóa mềm (ẩn khỏi UI, dọn vĩnh viễn sau 7 ngày) |

**Chỉ mục (Indexes):**
- `jobs_queue_idx`: `ON jobs (status, queued_at)` tối ưu hóa việc lấy job trong hàng đợi (`FOR UPDATE SKIP LOCKED`).
- `jobs_created_idx`: `ON jobs (created_at DESC)` tăng tốc hiển thị danh sách việc theo thời gian.
- `jobs_created_by_idx`: `ON jobs (created_by)` phục vụ lọc việc theo chủ sở hữu (`created_by=me`).
- `jobs_saved_idx`: `ON jobs (saved_at)` tối ưu hóa truy vấn kiểm tra việc được bảo lưu.

---

### 2.4 Bảng `api_keys` (Khóa xác thực API)
Quản lý khóa API cấp cho các hệ thống máy trạm hoặc ứng dụng tích hợp bên ngoài.

| Tên cột | Kiểu dữ liệu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `id` | `uuid` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Khóa chính của bản ghi khóa |
| `user_id` | `uuid` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Tài khoản sở hữu khóa |
| `name` | `text` | `NOT NULL CHECK (char_length(name) <= 60)` | Tên định danh của khóa |
| `prefix` | `text` | `NOT NULL` | 8 ký tự đầu để nhận dạng (ví dụ `cds_a1B2c3D4`) |
| `key_hash` | `text` | `NOT NULL UNIQUE` | Mã băm SHA-256 của chuỗi secret |
| `created_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm tạo |
| `expires_at` | `timestamptz` | `NULL` | Thời điểm hết hạn (null nếu vô thời hạn) |
| `last_used_at` | `timestamptz` | `NULL` | Thời điểm gọi API gần nhất |
| `revoked_at` | `timestamptz` | `NULL` | Thời điểm thu hồi khóa (null nếu đang hoạt động) |

**Chỉ mục (Indexes):**
- `api_keys_user_idx`: `ON api_keys (user_id)` tối ưu hóa liệt kê khóa của người dùng.

---

### 2.5 Bảng `login_attempts` (Nhật ký chống tấn công dò mật khẩu)
Theo dõi các lượt đăng nhập để thực thi chính sách Rate Limiting.

| Tên cột | Kiểu dữ liệu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `id` | `uuid` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Khóa chính |
| `username` | `text` | `NOT NULL` | Tên đăng nhập được thử |
| `ip` | `text` | `NOT NULL` | Địa chỉ IP gửi yêu cầu |
| `success` | `boolean` | `NOT NULL` | Kết quả đăng nhập (`true`/`false`) |
| `created_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm thực hiện |

**Chỉ mục (Indexes):**
- `login_attempts_check_idx`: `ON login_attempts (username, ip, created_at)` phục vụ đếm số lần thất bại trong cửa sổ 15 phút.

---

### 2.6 Bảng `user_secrets` (Khóa bí mật mã hóa cá nhân)
Lưu trữ thông tin xác thực Google Earth Engine của từng người dùng ở dạng mã hóa an toàn.

| Tên cột | Kiểu dữ liệu | Ràng buộc | Ý nghĩa |
|---|---|---|---|
| `id` | `uuid` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Khóa chính |
| `user_id` | `uuid` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` | Người dùng sở hữu khóa |
| `kind` | `text` | `NOT NULL CHECK (kind IN ('earth_engine'))` | Phân loại bí mật |
| `ciphertext` | `text` | `NOT NULL` | Chuỗi mã hóa Fernet của Service Account JSON |
| `key_fingerprint` | `text` | `NOT NULL` | Fingerprint của khóa chủ để phát hiện đổi khóa |
| `ee_project` | `text` | `NULL` | Tên dự án Google Cloud Platform |
| `created_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm tạo |
| `updated_at` | `timestamptz` | `NOT NULL DEFAULT now()` | Thời điểm cập nhật gần nhất |

**Ràng buộc & Chỉ mục:**
- `user_secrets_user_kind`: `UNIQUE (user_id, kind)` mỗi người dùng có tối đa 1 bản ghi cho mỗi loại bí mật.
- `user_secrets_user_idx`: `ON user_secrets (user_id)`.

---

## 3. Chính sách lưu trữ và dọn dẹp dữ liệu (Retention Policy)

Hàm dọn dẹp `purge()` trong `cds/db.py` thực thi tự động theo các tiêu chuẩn sau:

```sql
DELETE FROM jobs
WHERE (archived_at IS NOT NULL AND archived_at < now() - make_interval(days => 7))
   OR (finished_at IS NOT NULL AND saved_at IS NULL AND finished_at < now() - make_interval(days => 7))
   OR (saved_at IS NOT NULL AND saved_at < now() - make_interval(days => 30))
RETURNING id;
```

1. **Việc đã xóa mềm (`archived_at`):**
   - Khi chủ việc bấm "Xóa", hệ thống gán `archived_at = now()`.
   - Việc ngay lập tức bị ẩn khỏi màn hình danh sách của người dùng.
   - Sau **7 ngày** kể từ lúc xóa mềm, dữ liệu CSDL và toàn bộ thư mục tệp tương ứng trên đĩa (`data/jobs/<id>`) sẽ bị xóa vĩnh viễn.

2. **Việc hoàn thành nhưng chưa lưu (`finished_at` hợp lệ, `saved_at IS NULL`):**
   - Mặc định sau **7 ngày** kể từ khi việc kết thúc, hệ thống sẽ tự động dọn dẹp để tiết kiệm dung lượng lưu trữ.

3. **Việc đã đánh dấu Lưu (`saved_at IS NOT NULL`):**
   - Khi chủ việc bấm "Lưu", hệ thống gán `saved_at = now()`.
   - Việc được bảo vệ và lưu giữ trong vòng **30 ngày** kể từ thời điểm lưu.
   - Khi hết hạn 30 ngày, việc sẽ được tự động dọn dẹp.
