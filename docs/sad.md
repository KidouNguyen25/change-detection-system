# Tài liệu kiến trúc phần mềm - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.2 |
| Ngày | 2026-11-10 |
| Trạng thái | Mô tả kiến trúc đang có trong mã |
| Tài liệu liên quan | [SRS](srs.md), [API Specification](api-specification.md), [Test Plan](test-plan.md), [Test Cases](test-cases.md) |

## 1. Mục đích và phạm vi

Tài liệu mô tả hệ thống trong mã nguồn hiện tại: API và web, tài khoản, khóa API, client, xử lý job UAV/flycam và lưu trữ kết quả. TBU, Sentinel-2/Earth Engine và danh mục địa giới ngoài phạm vi bản này; không có tích hợp hoặc đồng bộ các hệ thống đó.

## 2. Bối cảnh hệ thống

```mermaid
flowchart LR
    user["Người dùng<br/>trình duyệt"]
    client["Client API"]
    admin["Quản trị<br/>CLI trên máy chủ"]
    app["Dịch vụ CDS<br/>FastAPI và web tĩnh"]
    db[("PostgreSQL")]
    worker["Worker"]
    child["Tiến trình con"]
    files[("Thư mục dữ liệu")]
    algorithm["Thuật toán UAV/flycam"]

    user -->|HTTP(S), cookie hoặc khóa API| app
    client -->|HTTP API, khóa Bearer| app
    admin -->|cds CLI| db
    app --> db
    app --> files
    app --> worker
    worker --> db
    worker --> child
    child --> algorithm
    child --> files
```

Hệ thống là một gói Python duy nhất, không phụ thuộc QGIS, broker hàng đợi hay dịch vụ bên ngoài để xử lý UAV/flycam. PostgreSQL lưu tài khoản, phiên, khóa API và trạng thái/metadata job; ảnh tải lên và tệp kết quả nằm trong thư mục dữ liệu theo job.

## 3. Thành phần và cấu trúc mã

| Thành phần | Trách nhiệm |
|---|---|
| `cds/app.py` | Tạo ứng dụng FastAPI, xác thực, route API, khởi tạo DB/worker theo vai trò và phục vụ web tĩnh |
| `cds/cli.py` | Lệnh `serve`, `create-user`, `key create|list|revoke`, `init-db` |
| `cds/db.py` | Kết nối PostgreSQL, khởi tạo schema và xác định thư mục dữ liệu/job |
| `cds/worker.py` | Lấy job đã xếp hàng, chạy tiến trình con, cập nhật trạng thái và ghi log |
| `cds/algorithm/` | Phân tích ảnh UAV và xuất tệp kết quả |
| `cds/flycam/` | Phân tích ảnh flycam; có thể dùng detector ONNX nếu được cấu hình |
| `client/` | Client gọi API |
| `web/` | Giao diện tĩnh HTML/CSS/JavaScript dùng API |

Không có mô-đun quét thư mục inbox, liên kết tài khoản TBU, đồng bộ địa giới hoặc xử lý Sentinel-2.

## 4. Tiến trình và khởi động

Lệnh `cds serve` khởi động ứng dụng FastAPI bằng Uvicorn, mặc định ở `127.0.0.1:8765`. `--host`, `--port` và `--role` có thể đặt trên dòng lệnh. Ứng dụng khởi tạo schema khi bắt đầu.

| `--role` | Hành vi |
|---|---|
| `all` | Chạy API/web và khởi chạy worker; mặc định |
| `api` | Chạy API/web, không khởi chạy worker |
| `worker` | Chạy API/web và khởi chạy worker |

Vai trò chỉ quyết định việc ứng dụng có khởi chạy worker hay không; kể cả `worker`, tiến trình `cds serve` vẫn mở API. Chạy nhiều bản sao vai trò worker không tạo giới hạn đồng thời chung ngoài cơ chế claim job trong PostgreSQL.

## 5. Luồng job

1. Client tạo job qua `POST /api/jobs`; job chờ ảnh ở trạng thái `waiting_images`.
2. Ảnh UAV được tải theo vai trò `before`/`after`; flycam nhận ảnh theo số thứ tự. Hệ thống giới hạn mỗi ảnh 4 GB.
3. Client gọi `POST /api/jobs/{job_id}/submit`; job đủ ảnh được đưa vào hàng đợi PostgreSQL.
4. Worker claim một job bằng khóa hàng (`FOR UPDATE SKIP LOCKED`), cập nhật trạng thái và chạy thuật toán trong tiến trình con.
5. Worker lưu trạng thái, kết quả và tệp. Job `done` sẽ được dọn thư mục `in/`; job `failed` giữ ảnh đầu vào để phục vụ điều tra.
6. Giới hạn chạy mỗi job là 120 phút. Khi quá hạn, worker dừng tiến trình con và đánh dấu job `failed`.

Trạng thái sử dụng: `waiting_images`, `submitted`, `queued`, `running`, `done`, `failed`. Dữ liệu hàng đợi nằm trong DB; tính phục hồi sau khi khởi động lại cần được kiểm chứng bằng ca kiểm thử tương ứng.

## 6. Xác thực và quyền

- Tài khoản được quản trị tạo bằng `cds create-user`; không có API tự đăng ký.
- Đăng nhập tạo cookie phiên `HttpOnly`, `SameSite=Lax`; khi cấu hình HTTPS cookie có `Secure`.
- Khóa API gửi qua `Authorization: Bearer`. Cơ sở dữ liệu lưu hash, khóa bí mật chỉ được trả một lần lúc tạo. Mỗi tài khoản có tối đa 10 khóa đang hoạt động.
- Khóa Bearer có quyền của tài khoản nhưng không được dùng để quản lý khóa hay đổi mật khẩu; các thao tác đó yêu cầu cookie phiên.
- Chủ job và quản trị được xóa job; job đang chạy không thể xóa.
- Đăng nhập bị giới hạn: sau 5 lần sai trong 15 phút theo tên đăng nhập chuẩn hóa và IP, lần tiếp theo trả `429`.
- Đổi mật khẩu yêu cầu mật khẩu hiện tại; mật khẩu mới 12–128 ký tự, phải khác mật khẩu cũ. Sau đổi, các phiên hiện có bị xóa.

## 7. Dữ liệu và API

API hiện có các nhóm route:

| Nhóm | Chức năng |
|---|---|
| `/api/health` | Kiểm tra dịch vụ |
| `/api/auth/*` | Đăng nhập, đăng xuất, xem tài khoản, đổi mật khẩu |
| `/api/keys` | Tạo, liệt kê và thu hồi khóa API |
| `/api/jobs` | Tạo, liệt kê, xem, xóa job; tải ảnh, submit và tải tệp kết quả |

Chi tiết request/response và lỗi nằm trong [API Specification](api-specification.md). API dùng tên trường tiếng Anh `snake_case`; lỗi có dạng `{"error": "..."}` với thông báo tiếng Việt.

Job và metadata được lưu trong PostgreSQL. Ảnh tải lên và kết quả được lưu trong thư mục dữ liệu theo job; xóa job xóa bản ghi liên quan và thử dọn thư mục đó. Không có thư viện ảnh máy chủ hay danh mục tỉnh/huyện.

## 8. Thuật toán và giới hạn

- **UAV:** so sánh hai ảnh có tọa độ, đưa về lưới chung, phân lớp biến động và xuất các tệp raster/vector/báo cáo theo mã hiện có. Giới hạn mặc định là 16 triệu ô; `CDS_SO_O_TOI_DA` cấu hình ngưỡng, còn VPS dự kiến dùng 4 triệu ô.
- **Flycam:** xử lý ảnh không tọa độ, xuất PNG và JSON theo từng ảnh cùng thống kê. Đây không phải phép đo diện tích thực địa.
- **Độ chính xác:** hồi quy bốn lớp trên dữ liệu giả lập dùng để phát hiện thay đổi giữa các phiên bản; chưa chứng minh độ chính xác trên dữ liệu thật.

## 9. Lỗi, nhật ký và cấu hình

Lỗi HTTP được trả dưới dạng JSON với trường `error`. Worker ghi lỗi và traceback qua logger; khi chạy bằng cấu hình triển khai, đầu ra tiến trình được chuyển vào nhật ký máy chủ. Cấu hình kết nối DB, thư mục dữ liệu, giới hạn thuật toán và detector đọc từ cấu hình/môi trường theo mã hiện tại; xem [Runbook](runbook.md).

## 10. Các điểm chưa kiểm chứng

| Điểm | Trạng thái |
|---|---|
| Độ chính xác UAV/flycam trên ảnh thực địa có nhãn chuẩn | Chưa kiểm chứng |
| Thời lượng và bộ nhớ trên VPS mục tiêu | Chưa kiểm chứng |
| Phục hồi job khi khởi động lại, chạy nhiều worker và tranh chấp claim | Cần chạy ca tích hợp trong [Test Cases](test-cases.md) |
| Trang đổi mật khẩu trên trình duyệt | Cần kiểm chứng end-to-end |
