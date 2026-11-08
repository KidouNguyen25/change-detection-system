# Software Architecture Document - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1, bản nháp |
| Ngày | 2026-11-09 |
| Trạng thái | Thiết kế. Chưa có code theo kiến trúc này |
| Đặc tả liên quan | [SRS](srs.md) phiên bản 0.4, [ERD](erd.md), [API Specification](api-specification.md), [ADR](adr/README.md) |

## 1. Mục đích và phạm vi

Tài liệu này mô tả kiến trúc của Hệ thống biến động, bản 1.0. Hệ thống nhận ảnh UAV, ảnh flycam hoặc vùng Sentinel-2, tính vùng biến động, rồi trả bản đồ, SHP và báo cáo diện tích.

Tài liệu không lặp lại yêu cầu chức năng; các yêu cầu nằm trong SRS.

## 2. Bối cảnh hệ thống

```mermaid
flowchart LR
    user["Người dùng<br/>trình duyệt"]
    admin["Quản trị<br/>CLI trên máy chủ"]
    operator["Người vận hành<br/>chép ảnh vào thư mục quét"]
    tbuClient["Client của TBU<br/>đọc kết quả"]
    cds["Hệ thống biến động"]
    tbu["Hệ thống lớn TBU<br/>xác thực, địa giới công khai"]
    gee["Google Earth Engine<br/>Sentinel-2"]

    user -->|HTTPS| cds
    admin -->|cds user| cds
    operator -->|tệp ảnh| cds
    tbuClient -->|HTTPS, API| cds
    cds -->|auth/login, auth/me, areas/public| tbu
    cds -->|earthengine-api| gee
```

| Hệ thống ngoài | Vai trò | Khi lỗi |
|---|---|---|
| Hệ thống lớn TBU | Xác thực khi liên kết tài khoản, cung cấp tỉnh, huyện, khu vực | Tài khoản riêng vẫn đăng nhập được; dùng dữ liệu địa giới đã đồng bộ |
| Google Earth Engine | Ảnh và tính toán Sentinel-2 | Tính năng Sentinel-2 báo lỗi; UAV và flycam không bị ảnh hưởng |

## 3. Động lực kiến trúc

| Động lực | Ảnh hưởng tới kiến trúc |
|---|---|
| Hạn bản đầu 2026-11-12 | Một codebase, không tách service, không thêm message broker |
| Không dùng QGIS, chạy Windows và Linux | Dùng wheel Python; PostGIS chạy trong Docker |
| Job dài tới 120 phút, RAM lớn | Worker tách khỏi API, mỗi job một tiến trình con |
| Không mất việc khi khởi động lại | Hàng đợi nằm trong PostgreSQL |
| TBU tự pull code về triển khai | Cấu hình bằng biến môi trường, không có đường dẫn cố định |
| Liên kết TBU sẽ đổi từ form sang OAuth | Xác thực TBU nằm sau một adapter |
| Lớp 3 có thể bị bỏ | Lớp 3 bật/tắt bằng cấu hình |

## 4. Kiến trúc tổng thể

Hệ thống là modular monolith, gồm một codebase và các tiến trình chạy theo vai trò. Chi tiết quyết định: [ADR-0001](adr/0001-modular-monolith.md).

```mermaid
flowchart TB
    browser["Web tĩnh<br/>HTML, JS, Leaflet"]

    subgraph app["Hệ thống biến động"]
        api["API<br/>FastAPI, uvicorn"]
        scanner["Bộ quét thư mục"]
        worker["Worker"]
        child["Tiến trình con<br/>một job mỗi tiến trình"]
        sync["Tác vụ đồng bộ địa giới"]
    end

    db[("PostgreSQL + PostGIS<br/>tài khoản, job, polygon, địa giới")]
    fs[("Thư mục dữ liệu<br/>inbox, uploads, results, logs")]
    tbu["Hệ thống lớn TBU"]
    gee["Google Earth Engine"]

    browser -->|REST, cookie phiên| api
    api --> db
    api --> fs
    api -->|xác thực liên kết| tbu
    scanner --> db
    scanner --> fs
    worker -->|lấy job bằng SKIP LOCKED| db
    worker --> child
    child --> fs
    child --> gee
    sync --> tbu
    sync --> db
```

Vai trò chạy, chọn bằng `cds serve --role`:

| Vai trò | Thành phần | Cách dùng |
|---|---|---|
| `all` | API, bộ quét, worker, đồng bộ | Một máy, mặc định |
| `api` | API | Khi tách máy tính toán |
| `worker` | Bộ quét, worker, đồng bộ | Khi tách máy tính toán; dùng chung DB và thư mục dữ liệu |

## 5. Cấu trúc module

```text
bien_dong/
  api/         định tuyến HTTP, schema vào/ra, phụ thuộc phiên
  viec/        dịch vụ job, trạng thái, kho dữ liệu, worker, bộ quét, phân quyền
  tai_khoan/   mật khẩu, phiên, liên kết TBU
  tinh_toan/   uav, flycam, sentinel2, xuất kết quả
  tich_hop/    client TBU, client Earth Engine
web/           trang tĩnh
migrations/    migration của Alembic
tests/
docs/
```

| Module | Trách nhiệm | Không được làm |
|---|---|---|
| `api` | Kiểm tra đầu vào, gọi dịch vụ, định dạng phản hồi | Truy vấn DB trực tiếp, gọi thuật toán |
| `viec` | Quy tắc job, chuyển trạng thái, hàng đợi, quyền | Biết định dạng JSON của TBU |
| `tai_khoan` | Băm mật khẩu, tạo phiên, liên kết | Lưu mật khẩu hoặc token TBU |
| `tinh_toan` | Thuật toán và xuất tệp; chỉ nhận đường dẫn và tham số | Truy cập DB, HTTP |
| `tich_hop` | Gọi hệ thống ngoài, chuyển dữ liệu sang dạng nội bộ | Chứa quy tắc nghiệp vụ |

Quy tắc phụ thuộc: `api` gọi `viec` và `tai_khoan`; `viec` gọi `tinh_toan` qua tiến trình con; chỉ `tich_hop` được gọi ra ngoài. Tên nội bộ dùng tiếng Việt, API dùng tiếng Anh ([ADR-0007](adr/0007-ngon-ngu-api.md)).

Giao diện chung của các pipeline tính toán:

```python
def chay(dau_vao, tham_so, bao_tien_do) -> KetQua: ...
```

Pipeline được chọn theo `job_type`: `uav`, `flycam`, `sentinel2`.

## 6. Luồng chạy

### 6.1 Job UAV hoặc flycam

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant A as API
    participant D as PostgreSQL
    participant F as Thư mục dữ liệu
    participant W as Worker
    participant C as Tiến trình con

    U->>A: POST /api/jobs
    A->>D: tạo job, waiting_images
    U->>A: PUT images/before, images/after
    A->>F: ghi tệp .part rồi đổi tên
    U->>A: POST submit
    A->>D: submitted rồi queued
    W->>D: lấy job queued, SKIP LOCKED, chuyển running
    W->>C: chạy pipeline theo job_type
    C->>F: ghi kết quả
    C-->>W: mã thoát
    W->>D: lưu polygon, tóm tắt, done hoặc failed
    W->>F: xóa ảnh gốc đã tải lên
    U->>A: GET /api/jobs/{id}
    A-->>U: trạng thái và danh sách tệp
```

Trạng thái job và quy tắc chuyển:

```mermaid
stateDiagram-v2
    [*] --> waiting_images
    waiting_images --> submitted: đủ 2 ảnh
    submitted --> queued: bộ điều phối ghi nhận
    queued --> running: worker lấy job
    running --> done
    running --> failed: lỗi hoặc quá 120 phút
    running --> submitted: máy chủ khởi động lại
    queued --> submitted: máy chủ khởi động lại
    done --> [*]: xóa
    failed --> [*]: xóa
```

Không được xóa job ở trạng thái `running`.

### 6.2 Liên kết và đăng nhập TBU

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant A as API
    participant T as TBU
    participant D as PostgreSQL

    U->>A: POST /api/auth/login
    A->>D: kiểm tra mật khẩu, tạo phiên
    U->>A: POST /api/auth/tbu/link, tài khoản TBU
    A->>T: POST auth/login
    T-->>A: token
    A->>T: GET auth/me, Bearer token
    T-->>A: id, username
    A->>D: lưu tbu_links
    Note over A: bỏ mật khẩu và token TBU
    A-->>U: đã liên kết
```

`POST /api/auth/tbu/login` đi qua hai bước gọi TBU giống trên, rồi tìm `tbu_links` theo `id` TBU và tạo phiên cho tài khoản riêng. Khi TBU có trang ủy quyền kiểu OAuth, chỉ thay adapter trong `tai_khoan` và `tich_hop` ([ADR-0005](adr/0005-tai-khoan-rieng-lien-ket-tbu.md)).

### 6.3 Flycam

1. Đọc 2 ảnh, không cần tọa độ.
2. Khớp điểm đặc trưng bằng OpenCV, ước lượng phép biến đổi bằng RANSAC.
3. Số điểm khớp đúng dưới ngưỡng: job `failed`, báo khớp kém.
4. Biến đổi ảnh sau về khung ảnh trước, phân lớp tăng cây và mất cây.
5. Lọc vùng dưới ngưỡng pixel, xuất PNG và JSON. Không có SHP.

### 6.4 Sentinel-2

1. Xác định vùng tính từ tệp tải lên, hình vẽ hoặc ranh giới hành chính.
2. Tạo ảnh tổng hợp ít mây của 2 khoảng thời gian trên Earth Engine, dùng lại phương pháp của plugin `ndvi_change`: `COPERNICUS/S2_SR_HARMONIZED`, mask Cloud Score+, median NDVI.
3. Xác định có cây bằng các ngưỡng NDVI 0.2, 0.4, 0.6, 0.75, phân lớp như UAV.
4. Tải kết quả theo tile, cảnh báo khi vượt 50 tile, xuất SHP và báo cáo.

## 7. Triển khai

```mermaid
flowchart TB
    subgraph phase1["Giai đoạn 1: máy riêng"]
        p1app["cds serve --role all<br/>cổng 8765"]
        p1db[("PostGIS trong Docker")]
        p1data[("data/")]
        p1app --> p1db
        p1app --> p1data
    end

    subgraph phase2["Giai đoạn 2: TBU tự triển khai"]
        proxy["Proxy HTTPS<br/>subdomain riêng"]
        p2app["cds serve"]
        p2db[("PostGIS")]
        p2data[("data/")]
        proxy --> p2app
        p2app --> p2db
        p2app --> p2data
    end
```

Giai đoạn 2 đặt trên subdomain riêng, nên không dùng được cookie của hệ thống lớn ([ADR-0006](adr/0006-trien-khai-subdomain.md)). Cách vận hành nằm trong [Runbook](runbook.md).

## 8. Dữ liệu

| Loại dữ liệu | Nơi lưu | Vòng đời |
|---|---|---|
| Tài khoản, phiên, liên kết TBU | PostgreSQL | Đến khi quản trị xóa hoặc phiên hết hạn |
| Job, thông tin mô tả, polygon | PostgreSQL + PostGIS | Đến khi người dùng xóa job |
| Địa giới TBU | PostgreSQL | Đồng bộ hằng ngày |
| Ranh giới hành chính | PostgreSQL + PostGIS | Nhập bằng lệnh CLI |
| Ảnh tải lên | `data/uploads/<job>/` | Xóa sau khi tính xong |
| Ảnh trong thư viện | Thư mục cấu hình | Hệ thống không xóa |
| Tệp kết quả | `data/results/<job>/` | Đến khi người dùng xóa job |

Lược đồ chi tiết: [ERD](erd.md).

## 9. Các khía cạnh chung

**Xác thực và phân quyền.** Phiên phía server, cookie `cds_session`. Mật khẩu băm bằng Argon2. Mọi quy tắc xem và xóa nằm trong `viec/quyen.py`.

**Bảo mật.** Không lưu mật khẩu hoặc token TBU. Form TBU chỉ dùng qua localhost hoặc HTTPS. Yêu cầu đổi trạng thái kiểm tra `Origin`. Khóa và mật khẩu đọc từ biến môi trường.

**Cấu hình.** Toàn bộ qua biến môi trường, liệt kê ở [Runbook](runbook.md). Tham số thuật toán có giá trị mặc định trong code.

**Nhật ký.** Ghi vào `data/logs/`, xoay vòng theo dung lượng. Mỗi job có `nhat_ky.txt` trong thư mục kết quả. Không ghi mật khẩu, token, phiên.

**Lỗi.** API trả `{"error": "..."}` với nội dung tiếng Việt. Job lỗi lưu thông điệp vào `message`.

**Thời gian.** Lưu và trả theo UTC, định dạng ISO 8601.

## 10. Design pattern

| Pattern | Áp dụng | Lý do |
|---|---|---|
| Job Queue và Worker | Bảng `jobs` | Không mất việc khi khởi động lại |
| State Machine | `viec/trang_thai.py` | Chặn thao tác sai trạng thái |
| Service Layer | `viec/dich_vu.py` | API và bộ quét dùng chung một luồng |
| Process Isolation | Tiến trình con cho mỗi job | Lỗi nặng không làm sập worker |
| Strategy | Pipeline theo `job_type` | Ba loại job dùng chung hàng đợi |
| Adapter | Xác thực TBU | Đổi từ form sang OAuth không ảnh hưởng phần khác |
| Anti-Corruption Layer | `tich_hop/tbu.py` | Định dạng không thống nhất của TBU chỉ nằm một chỗ |
| Policy | `viec/quyen.py` | Đổi quy tắc ở một chỗ |

Không dùng: microservices, Celery/Redis, CQRS, Event Sourcing, DI container.

## 11. Rủi ro kiến trúc

| Rủi ro | Mức | Biện pháp |
|---|---|---|
| Phạm vi lớn so với hạn 3 ngày | Cao | Làm theo thứ tự trong `PLAN.md` §12.8 |
| Chưa có cặp ảnh thật và người chấm để đo sai số | Cao | Đo lại trên dữ liệu giả lập, chuẩn bị bảng giải đoán mù |
| Khớp ảnh flycam kém vì tán cây có họa tiết lặp | Trung bình | Báo lỗi khi khớp kém, thử ngay khi có ảnh thật |
| Mật khẩu TBU đi qua hệ thống trong giai đoạn form | Trung bình | Chỉ localhost hoặc HTTPS, không lưu, chuyển sang OAuth khi có |
| Ảnh 25 cm làm giảm độ tin cậy của đặc trưng độ nhám | Trung bình | Thử thuật toán trên ảnh 25 cm |
| TBU đổi `auth/login` hoặc route công khai | Thấp | Chỉ sửa `tich_hop/tbu.py` |
| Ranh giới công khai không khớp 34 tỉnh | Thấp | Hiện cảnh báo, ưu tiên tải tệp hoặc vẽ vùng |
