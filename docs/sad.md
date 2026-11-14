# Tài liệu kiến trúc phần mềm (SAD) - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 1.0.0 |
| Ngày | 2026-11-15 |
| Trạng thái | Mô tả kiến trúc thực tế của bản phát hành 1.0.0 |
| Tài liệu liên quan | [SRS](srs.md), [API Specification](api-specification.md), [ERD](erd.md), [Hướng dẫn phát triển](huong-dan-phat-trien.md) |

---

## 1. Mục đích và phạm vi

Tài liệu này mô tả kiến trúc tổng thể của Hệ thống phát hiện biến động rừng ngập mặn và tán cây phiên bản 1.0.0. Hệ thống là một giải pháp hoàn chỉnh, độc lập, không phụ thuộc vào phần mềm bên ngoài như QGIS hay các broker hàng đợi phức tạp. 

Hệ thống cung cấp:
- Giao diện Web tương tác và API REST chuẩn hóa.
- Quản lý tài khoản nội bộ và khóa API máy trạm.
- Ba luồng xử lý dữ liệu chuyên biệt: **UAV RGB** (ảnh trực giao có tọa độ), **Flycam** (ảnh chụp thường không tọa độ) và **Sentinel-2** (ảnh vệ tinh quang học qua Google Earth Engine).
- Cơ chế bảo mật lưu trữ thông tin xác thực Google Earth Engine cô lập theo từng người dùng.
- Chính sách quản trị vòng đời và lưu trữ dữ liệu tự động.

---

## 2. Bối cảnh hệ thống (System Context)

```mermaid
flowchart TD
    user["Người dùng Web<br/>(Trình duyệt)"]
    client["Máy trạm / Client API<br/>(Python Script, QGIS...)"]
    admin["Quản trị viên<br/>(CLI trên máy chủ / Docker)"]
    
    subgraph CDS["Hệ thống biến động (CDS)"]
        app["Dịch vụ Ứng dụng<br/>FastAPI + Web Assets"]
        db[("Cơ sở dữ liệu<br/>PostgreSQL 16 + PostGIS")]
        worker["Worker hàng đợi<br/>(Background Task)"]
        subprocess["Tiến trình con tính toán<br/>(Child Process)"]
        storage[("Thư mục dữ liệu<br/>data/jobs/<id>")]
        secrets["Quản lý bí mật<br/>Fernet + HKDF"]
    end

    gee["Google Earth Engine<br/>(Dịch vụ viễn thám)"]
    tide["Trạm Hải văn / Open-Meteo<br/>(Dữ liệu thủy triều)"]

    user -->|HTTP(S), Cookie phiên| app
    client -->|REST API, Bearer Key| app
    admin -->|cds CLI| db
    
    app --> db
    app --> storage
    app --> secrets
    app --> worker
    
    worker -->|FOR UPDATE SKIP LOCKED| db
    worker --> subprocess
    
    subprocess --> storage
    subprocess -->|Earth Engine API| gee
    subprocess -->|Dữ liệu triều| tide
```

Hệ thống được đóng gói thành container Docker tự chứa hoặc triển khai trực tiếp bằng công cụ `uv`. Mọi dữ liệu phân tích, ảnh tải lên và tệp đầu ra được lưu trữ có cấu trúc trong thư mục dữ liệu cục bộ; cơ sở dữ liệu PostgreSQL chịu trách nhiệm quản lý phiên, khóa API, hàng đợi và siêu dữ liệu việc.

---

## 3. Thành phần và cấu trúc mã nguồn

Mã nguồn được phân tách theo các trách nhiệm rõ ràng:

| Thành phần | Trách nhiệm chính |
|---|---|
| `cds/app.py` | Điểm vào ứng dụng FastAPI, xử lý định tuyến HTTP, xác thực cookie/Bearer, phục vụ tài nguyên web tĩnh và quản lý vòng đời ứng dụng |
| `cds/cli.py` | Giao diện dòng lệnh `cds`: `serve`, `create-user`, `key`, `init-db` |
| `cds/db.py` | Quản lý kết nối PostgreSQL qua `psycopg`, khởi tạo schema và thực thi hàm dọn dẹp dữ liệu `purge()` |
| `cds/worker.py` | Vòng lặp lấy việc từ hàng đợi CSDL, cô lập việc thực thi vào tiến trình con độc lập và cập nhật tiến độ |
| `cds/algorithm/` | Thuật toán đối soát cặp ảnh UAV trực giao, phân tích hồi quy 4 lớp và xuất bộ sản phẩm bản đồ/báo cáo |
| `cds/flycam/` | Thuật toán đối soát ảnh flycam không tọa độ, phát hiện tăng/mất cây và xuất thống kê |
| `cds/sentinel2/` | Tích hợp viễn thám Sentinel-2: chọn cặp cảnh tối ưu quang học và mực triều, phân loại Random Forest, xuất dữ liệu vector đa định dạng (GPKG, SHP, KML/KMZ, GeoJSON) |
| `cds/secrets.py` | Cơ chế mã hóa và giải mã khóa Google Earth Engine Service Account của người dùng |
| `cds/data/` | Dữ liệu tĩnh phục vụ tra cứu địa giới 63 tỉnh/thành phố và quận/huyện |
| `client/` | Thư viện client Python độc lập (`cds_client.py`) sử dụng thuần thư viện chuẩn |
| `web/` | Giao diện người dùng Web SPA (HTML5, Tailwind CSS, JavaScript thuần) |

---

## 4. Quá trình vận hành và Vai trò tiến trình (Process Roles)

Lệnh `cds serve` khởi động máy chủ ASGI (Uvicorn). Hệ thống hỗ trợ phân tách vai trò qua tham số `--role`:

| Vai trò (`--role`) | Chức năng thực hiện |
|---|---|
| `all` (Mặc định) | Chạy đồng thời cả API Server phục vụ người dùng và Worker xử lý việc nền trong cùng một tiến trình |
| `api` | Chỉ chạy API Server phục vụ yêu cầu HTTP và giao diện web, không chạy worker xử lý tính toán |
| `worker` | Chạy worker liên tục kiểm tra hàng đợi CSDL để thực thi việc nền |

Trong môi trường container Docker chuẩn, cấu hình mặc định sử dụng `--role all` để triển khai một lệnh duy nhất. Trong các mô hình mở rộng quy mô lớn, có thể chạy riêng container API và các container Worker độc lập cùng trỏ về một cơ sở dữ liệu PostgreSQL chung.

---

## 5. Vòng đời và Luồng xử lý việc (Job Workflow)

### 5.1 Luồng xử lý việc UAV và Flycam
1. **Khởi tạo**: Người dùng tạo việc qua `POST /api/jobs`, hệ thống cấp mã định danh `job_id` ở trạng thái `waiting_images`.
2. **Tải dữ liệu**: Ảnh được truyền trực tiếp qua `PUT /api/jobs/{job_id}/images/{role}` vào thư mục tạm `in/`.
3. **Xếp hàng**: Người dùng gọi `POST /api/jobs/{job_id}/submit`. Khi đủ điều kiện ảnh, job chuyển sang trạng thái `queued`.
4. **Nhận việc (Claim)**: Worker sử dụng câu lệnh `SELECT ... FOR UPDATE SKIP LOCKED` để nhận độc quyền một job, chuyển trạng thái sang `running`.
5. **Thực thi cô lập**: Worker khởi chạy một tiến trình con riêng biệt (`multiprocessing.Process`) để chạy thuật toán tính toán nhằm tránh rò rỉ bộ nhớ và đảm bảo an toàn tiến trình chính.
6. **Hoàn tất và xuất kết quả**: Kết quả phân tích được lưu vào thư mục `out/`, cập nhật kết quả tóm tắt vào trường `result` và chuyển trạng thái sang `done`. Các tệp tạm trong `in/` được tự động thu dọn.
7. **Bảo vệ thời gian chạy**: Mỗi job bị giới hạn thời gian chạy tối đa 120 phút. Quá thời hạn trên, worker sẽ tự động ngắt tiến trình con và đánh dấu `failed`.

### 5.2 Luồng xử lý viễn thám Sentinel-2
1. **Tra cứu & Chọn cặp cảnh**: Người dùng nhập vùng nghiên cứu (AOI), ngày mục tiêu và ngưỡng mây. Hệ thống gọi `GET /api/sentinel2/pair` để tìm kiếm cặp cảnh cùng mùa tối ưu nhất (thỏa mãn mây thấp và mực triều thuộc 30% thấp nhất).
2. **Khởi tạo & Tự động xếp hàng**: Job Sentinel-2 được tạo và tự động chuyển sang `queued`.
3. **Thực thi trên Cloud**: Worker giải mã khóa Earth Engine của người dùng, kết nối Google Earth Engine API, thực hiện lọc ảnh, phân loại lớp phủ bằng mô hình Random Forest (500 cây quyết định) huấn luyện từ tập mẫu thực địa.
4. **Trích xuất Vector & Bản đồ**: Tải dữ liệu phân loại và chuyển đổi thành các định dạng vector: GeoPackage (`.gpkg`), Shapefile (`.shp`), KML/KMZ, GeoJSON, CSV và ảnh bản đồ PNG.

---

## 6. Kiến trúc Bảo mật và Quyền hạn

Hệ thống được thiết kế theo các nguyên tắc bảo mật phòng thủ chiều sâu (Defense-in-Depth):

### 6.1 Xác thực và Phiên làm việc
- Mật khẩu người dùng được băm bằng thuật toán **Argon2id** với tham số an toàn cao.
- Phiên đăng nhập web sử dụng cookie `cds_session` với các cờ `HttpOnly`, `SameSite=Lax` và tự động kích hoạt `Secure` khi phát hiện HTTPS.
- Phòng chống tấn công dò mật khẩu (Brute-force): Giới hạn 5 lần đăng nhập thất bại trong 15 phút trên mỗi cặp `(username, IP)`.

### 6.2 Quản lý Khóa API máy trạm
- Khóa bí mật (`secret`) chỉ được hiển thị **duy nhất một lần** cho người tạo.
- Cơ sở dữ liệu chỉ lưu trữ mã băm SHA-256 (`key_hash`) và tiền tố nhận dạng 8 ký tự (`prefix`).
- Khóa Bearer API bị ngăn chặn thực hiện các thao tác quản trị nhạy cảm (đổi mật khẩu, cấp/thu hồi khóa API).

### 6.3 Cô lập Bí mật Earth Engine theo Người dùng
- Thông tin tài khoản dịch vụ Google Earth Engine của người dùng được mã hóa đối xứng bằng thuật toán **Fernet (AES-128-CBC + HMAC-SHA256)**.
- Khóa mã hóa được dẫn xuất riêng biệt cho từng người dùng bằng thuật toán **HKDF SHA-256** kết hợp giữa khóa chủ máy chủ (`CDS_SECRETS_KEY`) và định danh người dùng (`user_id`).
- Hệ thống **tuyệt đối không bao giờ** trả lại nội dung khóa qua API sau khi đã lưu.

---

## 7. Chính sách Quản trị Dữ liệu (Retention Policy)

Hệ thống quản trị vòng đời tệp việc tự động qua hàm `purge()` trong `cds/db.py`:
- **Việc thông thường**: Tự động dọn dẹp sau **7 ngày** kể từ khi hoàn thành (`finished_at`).
- **Việc được đánh dấu "Lưu" (`saved_at`)**: Được bảo vệ lưu trữ an toàn trong vòng **30 ngày**.
- **Việc bị "Xóa mềm" (`archived_at`)**: Ngay lập tức ẩn khỏi giao diện người dùng và tự động xóa sạch vĩnh viễn trên đĩa sau **7 ngày**.
