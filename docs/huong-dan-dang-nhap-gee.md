# Hướng dẫn cấu hình khóa Google Earth Engine trên web

Chức năng phân tích **Sentinel-2 (Vệ tinh)** kết nối trực tiếp tới Google Earth Engine thông qua tệp khóa **Service Account (JSON)** do từng người dùng tự nạp trên trang **Hồ sơ** (`#/profile`). Các chức năng **UAV** và **Flycam** chạy hoàn toàn trên máy chủ và không cần khóa Earth Engine.

![Mục cấu hình Google Earth Engine tại trang Hồ sơ](images/ho-so-gee.png)

---

## 1. Chuẩn bị tệp khóa Service Account (JSON)

Nếu chưa có tệp khóa Service Account hợp lệ cho Google Earth Engine, thực hiện một lần trên Google Cloud Console:

1. Mở [Google Cloud Console](https://console.cloud.google.com/) và chọn hoặc tạo một Google Cloud project.
2. Bật **Google Earth Engine API** tại thư viện API của project (`earthengine.googleapis.com`) và đăng ký project với Earth Engine (mục đích phi thương mại/nghiên cứu hoặc thương mại theo nhu cầu).
3. Vào **IAM & Admin → Service Accounts → Create service account**, đặt tên và tạo tài khoản dịch vụ.
4. Vào **IAM & Admin → IAM → Grant access**, chọn email tài khoản dịch vụ vừa tạo (dạng `<ten>@<project-id>.iam.gserviceaccount.com`) và cấp các vai trò cần thiết để truy vấn Earth Engine:
   - **Earth Engine Resource Viewer**
   - **Service Usage Consumer**
5. Quay lại mục **Service Accounts**, mở tài khoản vừa tạo → **Keys → Add key → Create new key → JSON** để tải tệp `.json` về máy.

> **Lưu ý bảo mật:** Tệp JSON chứa khóa riêng tư (`private_key`). Không gửi qua kênh công khai, không đưa lên Git và không dùng chung khóa cá nhân cho người khác.

---

## 2. Nạp khóa lên hệ thống web

1. Đăng nhập vào hệ thống web và mở mục **Hồ sơ** trên thanh điều hướng bên trái (`#/profile`).
2. Kéo tới phần **Google Earth Engine**.
3. Bấm chọn tệp ở ô **Tệp khóa JSON của tài khoản dịch vụ Google (service account)** và chọn tệp `.json` vừa tải.
4. Trình duyệt tự đọc mã dự án (`project_id`) và email dịch vụ (`client_email`) từ tệp để hiển thị xác nhận (`Đã đọc tệp: dự án ..., tài khoản .... Bấm Lưu để mã hóa và lưu.`). Khóa riêng tư chỉ được gửi khi bạn bấm lưu.
5. Bấm **Lưu khóa Earth Engine**. Khuyến nghị thực hiện thao tác này qua kết nối HTTPS.

Sau khi lưu thành công:
- Máy chủ mã hóa tệp khóa theo từng người dùng trước khi lưu vào cơ sở dữ liệu; khóa riêng tư không bao giờ được hiển thị lại trên giao diện.
- Khi cần ngừng sử dụng hoặc thay khóa khác, bấm **Xóa khóa** tại cùng mục này.

---

## 3. Lỗi thường gặp liên quan đến khóa Earth Engine

| Thông báo / Mã lỗi | Nguyên nhân | Cách xử lý |
|---|---|---|
| **HTTP 409** — `Khóa Earth Engine đã lưu không còn đọc được. Vào Hồ sơ và tải lại tệp JSON khóa.` | Khóa mã hóa chủ (`CDS_SECRETS_KEY`) trên máy chủ đã thay đổi (ví dụ dựng lại container mà chưa cố định khóa trong `.env`) hoặc dữ liệu khóa lưu trước đó bị hỏng. | Bấm liên kết **Mở Hồ sơ để tải lại khóa** (hoặc vào `#/profile`), chọn lại tệp `.json` và bấm **Lưu khóa Earth Engine**. |
| Chưa cấu hình khóa riêng | Tài khoản chưa tải tệp JSON lên trang Hồ sơ (và máy chủ không có khóa mặc định). | Thực hiện Mục 2 để nạp tệp JSON của bạn. |
| Lỗi đọc tệp JSON trên trình duyệt | Tệp chọn không phải JSON hợp lệ hoặc thiếu trường `type: "service_account"`, `project_id`, `client_email`, `private_key`. | Tải lại đúng tệp khóa Service Account từ Google Cloud Console. |
| `Caller does not have required permission...` | Service Account chưa được cấp quyền truy cập Earth Engine trên project tương ứng. | Kiểm tra lại vai trò **Earth Engine Resource Viewer** và **Service Usage Consumer** trong IAM. |
