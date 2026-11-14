# ADR-0005: Quản lý tài khoản nội bộ độc lập, bảo mật cao

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09 (Cập nhật chuẩn hóa: 2026-11-15)

## Bối cảnh

Hệ thống cần quản lý định danh người dùng, kiểm soát quyền truy cập dữ liệu và thực thi phân tích mà không bị phụ thuộc vào hạ tầng xác thực bên ngoài. Việc phụ thuộc vào dịch vụ xác thực bên ngoài gây rủi ro đứt đoạn hoạt động khi dịch vụ ngoài bảo trì hoặc thay đổi chính sách.

## Quyết định

- Hệ thống tự chủ quản lý tài khoản nội bộ, tài khoản do quản trị viên cấp phát qua lệnh CLI (`cds create-user`).
- Mật khẩu người dùng được băm an toàn bằng thuật toán **Argon2id**.
- Hỗ trợ cấp phát khóa API (`api_keys`) độc lập cho từng người dùng để phục vụ các luồng tự động hóa.
- Quản trị viên kiểm soát hoàn toàn danh sách người dùng được phép sử dụng hệ thống. Không hỗ trợ tự do đăng ký tài khoản công khai.

## Hệ quả

- Hệ thống hoạt động độc lập, tự chủ hoàn toàn, không có điểm nghẽn phụ thuộc vào bên thứ ba.
- Cơ chế bảo vệ đăng nhập chặt chẽ: giới hạn 5 lần thử sai trong 15 phút theo tài khoản và IP.
- Quản trị viên có toàn quyền kiểm soát người dùng và thu hồi khóa API khi cần.

## Phương án đã loại

- **Phụ thuộc xác thực bên ngoài:** Dễ mất quyền kiểm soát và dừng hoạt động khi hệ thống ngoài không sẵn sàng.
- **Tự do đăng ký tài khoản:** Khó kiểm soát tải hệ thống và an toàn tài nguyên máy chủ tính toán.
