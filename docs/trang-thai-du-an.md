# Trạng thái dự án Change Detection System (CDS)

| Mục | Giá trị |
|---|---|
| **Phiên bản** | 1.0.0 |
| **Ngày cập nhật** | 2026-11-14 |
| **Trạng thái tổng thể** | Sẵn sàng đóng gói và bàn giao sản phẩm |
| **Tài liệu liên quan** | [SRS](srs.md), [SAD](sad.md), [Hướng dẫn cài đặt](huong-dan-cai-dat.md), [Hướng dẫn vận hành](van-hanh.md), [Rủi ro và hạn chế](ban-giao/rui-ro-va-han-che.md) |

---

## 1. Hiện trạng các tính năng cốt lõi trong phiên bản 1.0.0

Toàn bộ các phân hệ chức năng dưới đây đã được lập trình hoàn thiện, kiểm thử tự động và tích hợp đầy đủ trong nhánh `main`:

| Phân hệ | Tính năng đã hiện thực | Tài liệu kỹ thuật |
|---|---|---|
| **Backend & Hàng đợi** | FastAPI RESTful API (20 routes chuẩn OpenAPI). Hàng đợi công việc chạy ngầm nằm trong PostgreSQL bằng khóa dòng `FOR UPDATE SKIP LOCKED`. Tiến trình Worker chạy độc lập, xử lý tính toán trong tiến trình con cô lập (`spawn`). | [SAD](sad.md), [API Specification](api-specification.md) |
| **Phân tích UAV** | Thuật toán phân loại 4 lớp biến động bề mặt đất: Lớp 1 (Tăng thực vật), Lớp 2 (Mất thực vật), Lớp 3 (Biến động trên tán/thực vật khác), Lớp 0 (Không đổi). Tự động chuẩn hóa bức xạ hai vòng, đăng ký hình học, sửa sáng cục bộ và hỗ trợ tái mẫu về lưới phân tích tối ưu. | [Đặc tả thuật toán UAV](dac-ta-uav-flycam.md) |
| **Phân tích Flycam** | Xử lý chùm ảnh chụp từ thiết bị bay Flycam không có tọa độ GIS. Tự động trích xuất đặc trưng, căn khớp ảnh cục bộ và tính toán thống kê biến động theo số lượng pixel. | [Đặc tả thuật toán UAV/Flycam](dac-ta-uav-flycam.md) |
| **Phân tích Sentinel-2** | Tích hợp Google Earth Engine API. Tự động chọn cặp ảnh tối ưu dựa trên chỉ số mây Cloud Score+ ($\ge 0.60$), độ che phủ và mô hình triều phân vị ($\le 30$) trong cửa sổ $\pm 60$ ngày. Phân loại rừng ngập mặn bằng mô hình Random Forest huấn luyện lại. | [Thuật toán Sentinel-2](thuat-toan-sentinel2.md) |
| **Xuất dữ liệu & Báo cáo** | Xuất đầy đủ các định dạng chuẩn: Shapefile (`bien_dong.shp`), GeoTIFF (`lop_bien_dong.tif`), bản đồ PDF (`ban_do_bien_dong.pdf`), bản đồ PNG (`ban_do_bien_dong.png`), báo cáo HTML (`bao_cao.html`), JSON (`bao_cao.json`), số liệu thống kê (`dien_tich.csv`, `danh_sach_vung.csv`) và gói nén tổng hợp (`ket_qua.zip`). | [API Specification](api-specification.md) |
| **Quản trị người dùng & Khóa API** | Tài khoản nội bộ cấp phát qua CLI, mật khẩu băm Argon2id. Quản lý phiên làm việc bằng Cookie bảo mật. Cấp phát và thu hồi khóa API độc lập (`api_keys`, mã băm SHA-256). Giới hạn tần suất đăng nhập sai (5 lần/15 phút). | [Bảo mật](security.md) |
| **Bảo mật khóa GEE per-user** | Mỗi người dùng tự nạp khóa Service Account GEE qua giao diện web. Khóa được mã hóa bằng Fernet hai tầng suy dẫn qua HKDF, chỉ giải mã trong bộ nhớ tiến trình Worker, không ghi đĩa, không ghi log. | [Bảo mật](security.md) |
| **Lưu trữ & Vòng đời việc (Retention)** | Bộ giám sát ổ đĩa kích hoạt mã lỗi HTTP 507 khi dung lượng trống dưới 3.0 GB. Chính sách dọn dẹp dữ liệu tự động: việc tạm dọn sau 7 ngày, việc đã lưu giữ 30 ngày (`saved_at`), việc xóa mềm dọn sạch sau 7 ngày (`archived_at`). Tải tệp theo danh mục cho phép (whitelist). | [Hướng dẫn vận hành](van-hanh.md) |
| **Giao diện Web & Client** | Giao diện Single Page Application (SPA) viết bằng Vanilla JavaScript thuần, nhẹ, không phụ thuộc framework ngoài. Đi kèm thư viện client Python (`client/cds_client.py`) chỉ sử dụng thư viện chuẩn. | [Hướng dẫn người dùng](huong-dan-nguoi-dung.md) |

---

## 2. Kết quả kiểm chứng kỹ thuật

- **Kiểm thử tự động tích hợp (CI/CD):**
  - Toàn bộ **216 bài kiểm thử tự động** trong thư mục `tests_cds/` đạt tỷ lệ **100% Pass** trên cơ sở dữ liệu PostgreSQL 16 có extension PostGIS 3.4.
  - Pipeline GitHub Actions vượt qua toàn bộ 6 jobs: `lint`, `test`, `security` (Gitleaks, pip-audit), `api-contract` (20 route OpenAPI), `docker` và `build`.
- **Kiểm chứng môi trường triển khai thực tế:**
  - Hệ thống đã được kiểm chứng hoạt động ổn định trên Docker Compose (với các cổng tùy biến `CDS_APP_PORT`, `CDS_DB_PORT`) và trên máy chủ Windows Server chạy dịch vụ nền Scheduled Task.
  - Đã xác thực thành công các thao tác sao lưu và khôi phục nhị phân (`pg_dump` / `pg_restore`).

---

## 3. Các hạn chế kỹ thuật và lưu ý khi vận hành

1. **Bản chất của phát hiện biến động:**
   - Kết quả phát hiện là biến động nhãn biểu kiến từ dữ liệu ảnh quang học, hỗ trợ định hướng và khoanh vùng sớm; không thay thế hoàn toàn việc kiểm tra, khảo sát thực địa.
2. **Dữ liệu thủy triều mô phỏng:**
   - Mô hình thủy triều trong phân hệ Sentinel-2 sử dụng số liệu từ mô hình hải văn toàn cầu Open-Meteo Marine, chưa được hiệu chỉnh theo từng trạm đo mực nước thực tế tại bờ.
3. **Điều kiện thời tiết và ảnh sạch mây:**
   - Việc tìm kiếm cặp cảnh Sentinel-2 vừa sạch mây vừa có chu kỳ triều thấp rút sâu giữa hai năm phụ thuộc vào điều kiện tự nhiên; hệ thống sẽ đề xuất cặp cảnh tối ưu nhất kèm cảnh báo kỹ thuật khi không đạt mức lý tưởng.
4. **Yêu cầu bảo mật khi triển khai bàn giao:**
   - Khi bàn giao sang hạ tầng mới, bắt buộc phải thay đổi toàn bộ mật khẩu quản trị, sinh mới khóa chủ `CDS_SECRETS_KEY` và thiết lập kết nối HTTPS qua Reverse Proxy trước khi mở cho người dùng truy cập.
