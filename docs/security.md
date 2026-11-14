# Đặc tả an toàn và bảo mật hệ thống Change Detection System (CDS)

| Mục | Giá trị |
|---|---|
| **Phiên bản** | 1.0.0 |
| **Ngày cập nhật** | 2026-11-14 |
| **Trạng thái** | Đã triển khai và kiểm thử tự động toàn diện trong phiên bản 1.0.0 |
| **Tài liệu liên quan** | [SRS](srs.md), [SAD](sad.md), [Runbook](runbook.md), [Test Cases](test-cases.md), [ADR-0005](adr/0005-quan-ly-tai-khoan-noi-bo.md) |

---

## 1. Phạm vi áp dụng

Tài liệu này xác định các tài sản thông tin cần bảo vệ, mô hình mối đe dọa (STRIDE), các biện pháp kiểm soát kỹ thuật và quy trình xử lý sự cố an toàn thông tin cho hệ thống phát hiện biến động bề mặt đất (CDS) phiên bản 1.0.0.

Phạm vi bảo vệ bao gồm: giao diện Web, hệ thống API RESTful, hàng đợi và tiến trình tính toán ngầm (Worker), cơ sở dữ liệu PostgreSQL/PostGIS, cùng cơ chế mã hóa lưu trữ khóa Google Earth Engine của từng người dùng.

---

## 2. Tài sản và phân loại cấp độ an toàn dữ liệu

| Nhóm dữ liệu | Cấp độ | Vị trí lưu trữ | Biện pháp bảo vệ bắt buộc |
|---|---|---|---|
| **Khóa Service Account Earth Engine của người dùng** | Tối mật | Bảng `user_secrets` trong PostgreSQL | Mã hóa đối xứng **Fernet** với khóa con riêng cho từng người dùng (sinh bằng **HKDF** từ khóa chủ `CDS_SECRETS_KEY`). Chỉ giải mã trong bộ nhớ tiến trình Worker khi chạy tác vụ. Không ghi xuống đĩa, không ghi nhật ký. |
| **Khóa chủ hệ thống (`CDS_SECRETS_KEY`)** | Tối mật | Biến môi trường hoặc tệp ngoài repo | Không commit vào git. Khởi tạo một lần và lưu trữ bảo mật. |
| **Mật khẩu tài khoản người dùng** | Tối mật | Bảng `users` trong PostgreSQL | Băm bằng thuật toán **Argon2id** với salt ngẫu nhiên; không thể giải mã ngược, chỉ cho phép đặt lại. |
| **Khóa API (API Keys)** | Tối mật | Bảng `api_keys` trong PostgreSQL | Chỉ hiển thị bản rõ một lần duy nhất lúc tạo; cơ sở dữ liệu chỉ lưu chuỗi băm **SHA-256**. |
| **Cookie phiên làm việc** | Tối mật | Trình duyệt người dùng; DB lưu SHA-256 | Thiết lập thuộc tính `HttpOnly`, `SameSite=Lax`, cờ `Secure` khi chạy HTTPS. CSDL chỉ lưu chuỗi băm SHA-256 của token phiên. |
| **Chuỗi kết nối CSDL và mật khẩu PostgreSQL** | Tối mật | Tệp `.env` / Biến môi trường | Phân quyền tệp chỉ người quản trị đọc được; chặn hoàn toàn trong `.gitignore`. |
| **Ảnh UAV, Flycam, đa giác và kết quả phân tích** | Nội bộ | Thư mục `data/jobs/<id>/` | Phân quyền truy cập theo tài khoản: người dùng chỉ xem và tải kết quả việc do chính mình tạo ra; quản trị viên có quyền xem toàn hệ thống. |
| **Danh mục địa giới hành chính (tỉnh/huyện)** | Công khai | Bảng CSDL / Tệp cấu hình | Dữ liệu mở, phục vụ bộ lọc tìm kiếm. |

---

## 3. Ranh giới tin cậy (Trust Boundaries)

```mermaid
flowchart LR
    subgraph Untrusted["Vùng không tin cậy"]
        Client["Trình duyệt / Client API"]
        Uploads["Tệp ảnh / GeoTIFF / Zip"]
    end

    subgraph AppBoundary["Ranh giới ứng dụng (API Gateway)"]
        FastAPI["FastAPI App<br/>(Auth, Rate Limit, Validation)"]
    end

    subgraph Internal["Vùng dịch vụ nội bộ"]
        Worker["Tiến trình Worker tính toán"]
        Postgres[("PostgreSQL / PostGIS")]
        Storage["Thư mục lưu trữ: data/jobs/"]
    end

    subgraph ExternalServices["Dịch vụ đám mây bên ngoài"]
        GEE["Google Earth Engine API"]
    end

    Client -->|B1: Session / API Key / HTTPS| FastAPI
    Uploads -->|B2: Whitelist, Kiểm tra kích thước| FastAPI
    FastAPI -->|B3: Mạng nội bộ loopback| Postgres
    FastAPI -->|B4: Đọc/Ghi có kiểm soát| Storage
    Worker -->|B3: Lấy việc và lưu kết quả| Postgres
    Worker -->|B4: Xử lý raster/vector| Storage
    Worker -->|B5: Khóa mã hóa Fernet qua HTTPS| GEE
```

- **Ranh giới B1 (Client $\rightarrow$ API):** Mọi yêu cầu đều phải xác thực qua Cookie phiên hoặc Bearer Token API (trừ `/api/health` và `/api/auth/login`).
- **Ranh giới B2 (Tệp tải lên):** Xác thực định dạng theo danh sách cho phép (whitelist), chặn tệp `.vrt`, kiểm tra kích thước trước khi lưu đĩa.
- **Ranh giới B3 (Hệ thống $\rightarrow$ CSDL):** CSDL PostGIS chỉ lắng nghe kết nối nội bộ loopback hoặc mạng Docker cô lập, không mở cổng 5432 ra Internet.
- **Ranh giới B4 (Hệ thống $\rightarrow$ Lưu trữ đĩa):** Chặn tấn công thoát thư mục (Path Traversal), kiểm tra dung lượng trống tối thiểu 3.0 GB.
- **Ranh giới B5 (Worker $\rightarrow$ Earth Engine):** Kết nối mã hóa qua TLS tới máy chủ Google, khóa xác thực được giải mã trực tiếp trong bộ nhớ.

---

## 4. Mô hình mối đe dọa (STRIDE) và Biện pháp kiểm soát

| Mã mối đe dọa | Phân loại | Mô tả nguy cơ | Mức độ | Biện pháp kiểm soát kỹ thuật |
|---|---|---|---|---|
| **T-01** | Giả mạo (Spoofing) | Dò mật khẩu tài khoản người dùng qua brute-force | Cao | Giới hạn tần suất đăng nhập (Rate limiting): sai quá 5 lần trong 15 phút sẽ bị tạm khóa IP và tài khoản 15 phút (mã lỗi 429). Mật khẩu yêu cầu độ phức tạp cao, băm Argon2id. |
| **T-02** | Giả mạo (Spoofing) | Đánh cắp hoặc chiếm đoạt Cookie phiên | Cao | Cookie được cấu hình `HttpOnly`, `SameSite=Lax`. Khi chạy trên HTTPS kích hoạt thuộc tính `Secure`. Token phiên là chuỗi ngẫu nhiên 256-bit an toàn mật mã học, CSDL chỉ lưu chuỗi băm SHA-256. |
| **T-03** | Giả mạo (Spoofing) | Tấn công CSRF trên các thao tác thay đổi dữ liệu | Trung bình | Kiểm tra nghiêm ngặt tiêu đề `Origin` trên mọi yêu cầu `POST`, `PUT`, `DELETE`. |
| **T-04** | Can thiệp (Tampering) | Tấn công thoát thư mục (Path Traversal) khi tải tệp kết quả | Cao | Chuẩn hóa đường dẫn bằng `os.path.abspath`, kiểm tra tiền tố bắt buộc phải nằm trong thư mục việc `data/jobs/<id>/out`. Chỉ cho phép tải các tệp nằm trong danh sách cho phép (whitelist). |
| **T-05** | Can thiệp (Tampering) | Tấn công tiêm mã SQL (SQL Injection) | Cao | 100% các câu truy vấn cơ sở dữ liệu đều được tham số hóa thông qua ORM hoặc thư viện điều khiển CSDL; không ghép chuỗi SQL thô. |
| **T-06** | Can thiệp (Tampering) | Tệp nén Zip chứa đường dẫn độc hại hoặc bom nén (Zip-bomb) | Cao | Khi giải nén, kiểm tra kích thước tối đa, giới hạn số lượng tệp và chặn tuyệt đối các đường dẫn có chứa `../` hoặc đường dẫn tuyệt đối. |
| **T-07** | Tiết lộ (Info Disclosure) | Rò rỉ thông tin đăng nhập, khóa bí mật qua nhật ký hoặc API | Cao | Bộ lọc nhật ký tự động làm sạch (redact) mật khẩu, token và khóa. Phản hồi lỗi API tuyệt đối không trả lại nội dung khóa hoặc chuỗi nhạy cảm. |
| **T-08** | Tiết lộ (Info Disclosure) | Người dùng xem trộm hoặc giải mã khóa Earth Engine của người khác | Cao | Khóa Service Account của mỗi người dùng được mã hóa bằng khóa riêng suy dẫn từ HKDF (`info = earth-engine:<user_id>`). Người dùng A không thể giải mã khóa của người dùng B kể cả khi truy cập được CSDL. |
| **T-09** | Từ chối dịch vụ (DoS) | Tải tệp cực lớn hoặc gửi việc ồ ạt làm tê liệt ổ đĩa | Cao | Bộ giám sát đĩa tự động từ chối yêu cầu tạo việc hoặc tải ảnh với mã **HTTP 507 Insufficient Storage** khi ổ cứng máy chủ còn dưới 3.0 GB trống. Giới hạn dung lượng tải ảnh tối đa 4 GB/ảnh. |
| **T-10** | Leo thang đặc quyền | Người dùng thông thường xóa hoặc xem việc của người khác | Cao | Kiểm tra quyền sở hữu chặt chẽ: chỉ tài khoản tạo việc hoặc tài khoản có quyền Quản trị viên (`admin`) mới được phép truy cập và thực hiện thao tác xóa. |

---

## 5. Chính sách quản lý lưu trữ và vòng đời công việc (Retention Policy)

Nhằm bảo vệ hệ thống khỏi nguy cơ cạn kiệt tài nguyên lưu trữ và đảm bảo tuân thủ an toàn dữ liệu, hệ thống tự động áp dụng vòng đời lưu trữ theo quy tắc:

```mermaid
stateDiagram-v2
    [*] --> Running: Tạo việc & Phân tích
    Running --> Finished: Hoàn thành (finished_at)
    
    state Finished {
        [*] --> Unsaved: Việc tạm thời (saved_at IS NULL)
        Unsaved --> Expired7Days: Quá 7 ngày
        Expired7Days --> Deleted: Tự động dọn dẹp ổ đĩa
        
        Unsaved --> Saved: Người dùng bấm "Lưu việc" (POST /save)
        Saved --> Kept30Days: Duy trì an toàn 30 ngày
        Kept30Days --> Deleted: Hết hạn 30 ngày dọn dẹp
    }

    Finished --> Archived: Người dùng bấm "Xóa" (archived_at)
    Archived --> SoftDeleted: Ẩn ngay lập tức trên giao diện
    SoftDeleted --> Deleted: Xóa vĩnh viễn sau 7 ngày
```

- **Việc tạm thời (`saved_at IS NULL`):** Tự động dọn dẹp và thu hồi dung lượng đĩa sau **7 ngày** kể từ thời điểm phân tích xong (`finished_at`).
- **Việc được lưu (`saved_at IS NOT NULL`):** Được duy trì lưu trữ an toàn trong vòng **30 ngày** kể từ ngày lưu (`saved_at`).
- **Việc xóa mềm (`archived_at IS NOT NULL`):** Ngay khi người dùng thao tác xóa, việc được đánh dấu `archived_at` và ẩn ngay khỏi giao diện người dùng. Bản ghi và dữ liệu đĩa sẽ được dọn sạch hoàn toàn sau **7 ngày**.

---

## 6. Bảo mật khóa Earth Engine cá nhân hóa

1. **Nhập khóa an toàn:** Người dùng nạp tệp khóa Service Account JSON thông qua giao diện Hồ sơ cá nhân (`PUT /api/profile/earth-engine`). Yêu cầu bắt buộc phải truyền qua giao thức HTTPS (ngoại trừ môi trường `localhost` khi thử nghiệm phát triển).
2. **Cơ chế mã hóa hai tầng:**
   - Hệ thống sử dụng khóa chủ bí mật `CDS_SECRETS_KEY` (32 bytes).
   - Khi mã hóa khóa cho người dùng có `user_id = X`, thuật toán HKDF sinh ra một khóa Fernet chuyên biệt cho `user_id` đó.
   - Bản mã được lưu trong bảng `user_secrets`.
3. **Truy vấn an toàn:** Endpoint `GET /api/profile/earth-engine` tuyệt đối không bao giờ trả về nội dung khóa, mà chỉ trả về trạng thái cấu hình (`configured: true`), định danh dự án (`project`) và dấu vân tay SHA-256 của khóa (`fingerprint`).
4. **Giải mã trong bộ nhớ:** Khi Worker thực thi tác vụ Sentinel-2, khóa được giải mã trực tiếp trong bộ nhớ RAM của tiến trình và nạp cho thư viện Google Earth Engine (`ee.Initialize`), không ghi ra tệp tạm trên đĩa.

---

## 7. Danh sách tệp tải về được phép (Download Whitelist)

Nhằm ngăn chặn triệt để lỗ hổng Path Traversal và rò rỉ mã nguồn, hệ thống chỉ cho phép tải về các tệp có đuôi mở rộng và mẫu tên nằm trong danh mục kiểm soát nghiêm ngặt:

| Loại tệp | Mẫu tên tệp được phép tải |
|---|---|
| **Bản đồ ảnh và xem trước** | `lop_bien_dong.tif`, `ban_do_bien_dong.png`, `ban_do_bien_dong.pdf`, `xem_anh_truoc.jpg`, `xem_anh_sau.jpg`, `xem_lop_phu.png`, `[A-Za-z0-9_-]+\.png`, `s2_*.png` |
| **Dữ liệu vector không gian** | `bien_dong.{shp,shx,dbf,prj,cpg}`, `flycam_khung_bao.{shp,shx,dbf,prj,cpg,zip}`, `s2_vung_bien_dong.{gpkg,shp,shx,dbf,prj,cpg,kml,kmz}`, `s2_bien_dong.geojson` |
| **Báo cáo và số liệu** | `bao_cao.json`, `bao_cao.html`, `dien_tich.csv`, `danh_sach_vung.csv`, `thong_ke.json`, `flycam_khung_bao.csv`, `flycam_khung_bao_README.txt`, `[A-Za-z0-9_-]+\.json`, `s2_*.json`, `s2_*.csv`, `s2_*.txt` |
| **Gói dữ liệu nén tổng hợp** | `ket_qua.zip`, `flycam_khung_bao.zip`, `s2_*.zip` |

Mọi yêu cầu tải tệp có tên không nằm trong danh mục trên hoặc cố tình chứa các ký tự chuyển hướng (`..`, `/`, `\`) đều bị từ chối ngay lập tức với mã lỗi **HTTP 400 Bad Request**.

---

## 8. Quy trình kiểm tra bảo mật trong CI/CD

Trước khi mã nguồn được hợp nhất vào nhánh chính, pipeline GitHub Actions tự động thực thi các cổng kiểm tra bảo mật nghiêm ngặt:
1. **Kiểm tra tệp nhạy cảm:** Tự động phát hiện và chặn đứng mọi commit chứa tệp cấu hình môi trường `.env`, khóa cá nhân `*.pem`, `*.key` hoặc thư mục cấu hình AI/IDE.
2. **Quét rò rỉ bí mật với Gitleaks:** Quét toàn bộ lịch sử commit để phát hiện chuỗi khóa bí mật, mật khẩu hoặc khóa API.
3. **Quét lỗ hổng phụ thuộc:** Chạy lệnh `uvx pip-audit --strict` để phát hiện và ngăn chặn các thư viện bên thứ ba có lỗ hổng bảo mật đã công bố trong cơ sở dữ liệu PyPI Advisory.
