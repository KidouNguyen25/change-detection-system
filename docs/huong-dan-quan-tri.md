# Hướng dẫn quản trị

Phiên bản 1.0.0. Dành cho người vận hành hệ thống: tài khoản, khóa, dữ liệu, dung lượng. Cài đặt xem [huong-dan-cai-dat.md](huong-dan-cai-dat.md); sao lưu, nâng cấp, quay lui xem [van-hanh.md](van-hanh.md).

Các lệnh dưới đây chạy trong container ứng dụng. Với bản cài bằng Docker, thêm tiền tố `docker compose exec app` (hoặc `docker exec <tên container>`). Với bản cài bằng `uv`, dùng `uv run cds ...`. Ví dụ dưới viết dạng `uv run --no-sync cds ...`.

## 1. Tài khoản

Hệ thống không có đăng ký công khai. Quản trị viên tạo tài khoản bằng lệnh:

```bash
export MAT_KHAU='<mật-khẩu>'
uv run --no-sync cds create-user <tên-đăng-nhập> --name "Tên hiển thị" --password-env MAT_KHAU
```

- Thêm `--admin` để cấp quyền quản trị.
- Bỏ `--password-env` thì lệnh hỏi mật khẩu tương tác (nhập hai lần).
- Tên đăng nhập đã tồn tại thì lệnh báo "Tên đăng nhập đã tồn tại".
- Tài khoản đầu tiên có thể tạo tự động khi container khởi động: đặt `CDS_ADMIN_USERNAME` và `CDS_ADMIN_PASSWORD` trong `.env` (xem `.env.example`). Mỗi lần khởi động lại, nếu tài khoản đã có, nhật ký in "tạo tài khoản thất bại (đã tồn tại hoặc lỗi DB)"; đó là bình thường.
- Người dùng tự đổi mật khẩu trong giao diện web (`#/profile/password`); mật khẩu mới phải từ 12 ký tự. Đổi mật khẩu làm mất hiệu lực các phiên đăng nhập cũ.
- Đăng nhập sai nhiều lần liên tiếp bị khóa tạm theo tài khoản và địa chỉ IP (chi tiết trong [security.md](security.md)).

## 2. Khóa API

Dùng cho máy khách dòng lệnh `client/cds_client.py` và tích hợp tự động.

```bash
uv run --no-sync cds key create <tên-đăng-nhập> --name "tên khóa" [--days 90]
uv run --no-sync cds key list <tên-đăng-nhập>
uv run --no-sync cds key revoke <mã-khóa>
```

- `key create` in mã khóa dạng `cds_...` **một lần duy nhất**; hệ thống chỉ lưu bản băm. Mất khóa thì tạo khóa mới.
- `key list` hiển thị mã khóa, tiền tố, hạn dùng, lần dùng cuối và tên.
- `key revoke` thu hồi ngay.

## 3. Khóa Earth Engine của từng người dùng

Chức năng Sentinel-2 dùng Google Earth Engine. Mỗi người dùng nạp khóa riêng, không dùng chung.

- Người dùng nạp ở giao diện web: trang Hồ sơ (`#/profile`), chọn tệp JSON khóa service account. Hệ thống đọc `project_id` và `client_email` để người dùng xác nhận, không hiển thị khóa riêng. Hướng dẫn chi tiết: [huong-dan-dang-nhap-gee.md](huong-dan-dang-nhap-gee.md).
- Khóa được mã hóa (Fernet, khóa dẫn xuất bằng HKDF từ `CDS_SECRETS_KEY`) trước khi lưu vào bảng `user_secrets`. Quản trị viên không đọc lại được khóa.
- Service account phải được cấp quyền đọc asset ranh giới và bộ phân loại trên Earth Engine (xem [du-lieu-va-ban-quyen.md](du-lieu-va-ban-quyen.md)).
- Trạng thái "Khóa đã lưu không còn đọc được" (HTTP 409) nghĩa là `CDS_SECRETS_KEY` đã đổi hoặc dữ liệu hỏng. Người dùng cần nạp lại tệp JSON.

### CDS_SECRETS_KEY

- Bản Docker: để trống trong `.env`, container tự sinh khóa ở lần chạy đầu và lưu vào volume `cds-secrets` (`/app/secrets/CDS_SECRETS_KEY`). Dựng lại container không đổi khóa. Không xóa volume này.
- Đặt giá trị cố định khi chuyển sang máy khác: sao chép khóa cũ, nếu không mọi khóa Earth Engine đã lưu thành không đọc được.
- Đổi khóa chủ là thao tác có hệ quả: toàn bộ người dùng phải nạp lại khóa Earth Engine.

## 4. Lưu trữ việc và dung lượng

Quy tắc giữ dữ liệu (worker kiểm tra mỗi giờ):

| Trạng thái việc | Thời hạn giữ |
|---|---|
| Đã xong, chưa lưu | 7 ngày kể từ lúc xong, rồi xóa hẳn |
| Đã bấm Lưu | 30 ngày kể từ lúc lưu, rồi xóa hẳn |
| Đã bấm Xóa | Ẩn ngay khỏi danh sách; xóa hẳn sau 7 ngày kể từ lúc xóa |

- Xóa hẳn gồm cả bản ghi trong CSDL và thư mục kết quả trên đĩa.
- Người dùng bỏ Lưu thì việc quay về hạn 7 ngày. Giao diện chưa có chức năng khôi phục việc đã Xóa; quản trị viên có thể khôi phục trong 7 ngày bằng cách đặt lại `archived_at` của việc về `NULL` trong bảng `jobs`.
- Khi dung lượng trống của ổ dữ liệu dưới 3 GB, hệ thống từ chối nhận ảnh hoặc việc mới (HTTP 507, thông báo tiếng Việt). Theo dõi bằng `GET /api/health`, trường `storage.free_gb` và `storage.low`.

Kiểm tra nhanh:

```bash
curl -s http://127.0.0.1:8765/api/health
```

## 5. Theo dõi và sự cố thường gặp

| Hiện tượng | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| `/api/health` báo `database` lỗi | CSDL chưa lên hoặc sai `CDS_DATABASE_URL` | Kiểm tra container `db`, chạy lại `cds init-db` |
| 507 khi tải ảnh | Ổ dữ liệu trống dưới 3 GB | Giải phóng đĩa, hoặc đợi hệ thống dọn việc hết hạn |
| 409 ở chức năng Sentinel-2 | Khóa Earth Engine không đọc được | Người dùng nạp lại khóa ở Hồ sơ |
| Không đăng nhập được sau nhiều lần sai | Khóa tạm do đăng nhập sai | Đợi hết thời gian khóa |
| Việc báo "failed" | Đọc `message` của việc và nhật ký `docker compose logs app` | Xem [van-hanh.md](van-hanh.md) |
