# ADR-0005: Tài khoản riêng, liên kết tài khoản TBU

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Hệ thống chạy trên máy riêng trước, sau đó trên subdomain riêng. Cookie `auth_token` của TBU không có `Domain`, nên chỉ host chính nhận được. TBU chưa có trang ủy quyền kiểu OAuth, chỉ có `POST auth/login`.

## Quyết định

- Hệ thống có tài khoản riêng, do quản trị cấp bằng lệnh CLI. Mật khẩu băm bằng Argon2.
- Người dùng đã đăng nhập có thể bấm liên kết. Hệ thống lưu `id` TBU.
- Trước mắt, xác thực TBU qua form và `POST auth/login` từ server. Khi TBU có trang ủy quyền thì chuyển sang OAuth.
- Không lưu mật khẩu và token TBU.

## Hệ quả

- Hệ thống hoạt động được khi TBU không phản hồi.
- Trong giai đoạn form, mật khẩu TBU đi qua hệ thống. Form chỉ được dùng qua localhost hoặc HTTPS.
- Mọi xử lý TBU nằm sau một adapter, nên đổi sang OAuth không ảnh hưởng phần còn lại.

## Phương án đã loại

- **Dùng cookie TBU qua route nginx cùng host:** không dùng được khi đặt trên subdomain riêng.
- **Tự khớp tài khoản theo email:** chưa biết email TBU có được xác minh không.
- **Tự tạo tài khoản khi đăng nhập TBU lần đầu:** quản trị mất quyền kiểm soát ai được dùng hệ thống.
- **Chờ TBU làm OAuth:** không kịp hạn.
