# ADR-0007: API tiếng Anh, tên nội bộ tiếng Việt

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

API hệ thống lớn dùng tiếng Anh cho đường dẫn, tên trường, enum và lỗi. API bản mẫu dùng tiếng Việt không dấu như `/api/viec`. Không có client ngoài nào đang gọi API cũ.

## Quyết định

- Đường dẫn, tên trường, enum: tiếng Anh. Tên trường dùng `snake_case`.
- Nội dung lỗi và `status_label`: tiếng Việt, vì web hiển thị thẳng cho người dùng.
- Tên module và hàm Python giữ tiếng Việt để đỡ sửa lõi tính toán.
- Đổi thẳng, không giữ đường dẫn cũ song song.

## Hệ quả

- Hệ thống lớn và hệ thống nhỏ có cùng hướng đặt tên.
- `web/app.js` và script kiểm thử phải sửa theo.
- Trong code có hai ngôn ngữ; ranh giới là tầng `api`.

## Phương án đã loại

- **Giữ tiếng Việt không dấu:** khó đọc với bên tích hợp.
- **Chép đúng kiểu đặt tên của TBU:** TBU trộn `snake_case`, `camelCase`, `PascalCase`.
