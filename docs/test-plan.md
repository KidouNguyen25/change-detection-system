# Kế hoạch kiểm thử hệ thống Change Detection System (CDS)

| Mục | Giá trị |
|---|---|
| **Phiên bản** | 1.0.0 |
| **Ngày cập nhật** | 2026-11-14 |
| **Áp dụng cho** | Phiên bản bàn giao sản phẩm 1.0.0 |
| **Danh mục ca kiểm thử** | [test-cases.md](test-cases.md) |
| **Đặc tả yêu cầu** | [SRS](srs.md) |

---

## 1. Mục tiêu kiểm thử

Xác thực và kiểm chứng chất lượng toàn diện của hệ thống CDS phiên bản 1.0.0, bao gồm:
- Tính đúng đắn của các thuật toán lõi: UAV 4 lớp biến động, Flycam tự khớp ảnh không tọa độ, và phân tích ảnh vệ tinh Sentinel-2 qua Google Earth Engine.
- Độ bền vững của cơ sở dữ liệu PostgreSQL/PostGIS thực tế, tính toàn vẹn của dữ liệu không gian GeoPackage/Shapefile.
- Cơ chế bảo mật và phân quyền: băm mật khẩu Argon2id, khóa API SHA-256, mã hóa khóa Service Account Earth Engine độc lập từng người dùng, phòng chống tấn công Path Traversal qua danh sách tệp cho phép (whitelist).
- Tính ổn định của hàng đợi và tiến trình tính toán ngầm (Worker), khả năng phục hồi khi dừng dịch vụ đột ngột.
- Toàn bộ **216 bài kiểm thử tự động** trong bộ test suite phải đạt 100% trong môi trường tích hợp CI/CD.

---

## 2. Phạm vi kiểm thử phiên bản 1.0.0

### Trong phạm vi kiểm thử:
1. **Phân hệ Xác thực & Quản trị người dùng:**
   - Đăng nhập, đổi mật khẩu, cơ chế phiên Cookie và thu hồi phiên.
   - Quản lý cấp phát, liệt kê và thu hồi khóa API độc lập (`api_keys`).
   - Giới hạn tần suất đăng nhập sai (Rate limiting: 5 lần/15 phút).
2. **Phân hệ Xử lý biến động UAV & Flycam:**
   - Tải lên ảnh cặp GeoTIFF có tọa độ hoặc chùm ảnh Flycam không tọa độ.
   - Chuẩn hóa bức xạ hai vòng, đăng ký hình học, phát hiện vi sai quang phổ và phân loại 4 lớp biến động.
   - Cơ chế tạo và xuất các định dạng kết quả: GeoTIFF, Shapefile, GeoPackage, PDF báo cáo, PNG ma trận xem trước, gói ZIP.
3. **Phân hệ Phân tích vệ tinh Sentinel-2:**
   - Bộ lọc ảnh quang học mây thấp (Cloud Score+ $\ge 0.60$).
   - Mô hình triều phân vị $\le 30$ trong cửa sổ $\pm 60$ ngày.
   - Phân loại rừng ngập mặn với Random Forest huấn luyện lại và tính diện tích biến động.
4. **Phân hệ Lưu trữ & Vòng đời công việc (Retention Policy):**
   - Giám sát dung lượng đĩa: kích hoạt cảnh báo và từ chối tải ảnh (HTTP 507) khi dung lượng trống dưới 3.0 GB.
   - Vòng đời lưu trữ tự động: việc tạm dọn dẹp sau 7 ngày, việc đã lưu giữ 30 ngày (`saved_at`), việc xóa mềm dọn sạch sau 7 ngày (`archived_at`).
   - Kiểm soát quyền truy cập tải tệp kết quả theo danh sách cho phép (whitelist).
5. **Hợp đồng giao diện lập trình (API Contract):**
   - Đối chiếu đầy đủ 20 endpoints theo chuẩn OpenAPI.

### Ngoài phạm vi kiểm thử:
- Đánh giá sai số diện tích trên thực địa ngoài thiên nhiên khi chưa có dữ liệu gán nhãn đo đạc thực tế (được ghi nhận trong [Rủi ro và hạn chế](ban-giao/rui-ro-va-han-che.md)).

---

## 3. Các cấp độ kiểm thử (Test Levels)

| Cấp độ | Ký hiệu | Môi trường / Công cụ | Nội dung thực thi |
|---|---|---|---|
| **Unit Test** | `U` | `pytest` | Kiểm thử đơn vị các hàm thuật toán hình học, biến đổi ma trận, phân loại raster, chuẩn hóa CRS và tiền xử lý đầu vào. |
| **Integration Test** | `I` | `pytest` + PostgreSQL/PostGIS container thật | Kiểm thử tích hợp toàn bộ các endpoint API, thao tác cơ sở dữ liệu, hàng đợi việc, mã hóa khóa GEE và hệ thống tệp lưu trữ. |
| **API Contract Test** | `C` | Python script + OpenAPI schema | Sinh schema OpenAPI từ `create_app()` và xác thực đầy đủ 20 routes chuẩn của hệ thống. |
| **Bảo mật & Tĩnh** | `S` | `ruff`, `pip-audit`, `gitleaks` | Kiểm tra cú pháp, quét mã độc, quét phụ thuộc dễ bị tấn công và quét rò rỉ khóa bí mật. |
| **Thủ công / E2E** | `M` | Trình duyệt Web + CLI | Kiểm tra giao diện người dùng, luồng tải ảnh, tải kết quả và các thao tác quản trị qua lệnh `cds`. |

---

## 4. Dữ liệu và môi trường kiểm thử

- **Môi trường thực thi chuẩn:** Python 3.12, PostgreSQL 16 có extension PostGIS 3.4.
- **Dữ liệu kiểm thử mẫu:** Thư mục `du-lieu-mau/` đi kèm repo, bao gồm:
  - Cặp ảnh UAV GeoTIFF 3 băng màu RGB tại Thái Thụy (trước và sau).
  - Chùm ảnh Flycam không tọa độ mẫu.
  - Cặp dữ liệu mẫu Sentinel-2 đã tải sẵn để kiểm thử ngoại tuyến không cần kết nối mạng.
  - Tệp mẫu ranh giới hành chính và điểm huấn luyện.
- **Số liệu kiểm thử tự động:**
  - Bộ kiểm thử tự động `tests_cds/` gồm **đúng 216 bài kiểm thử**.
  - Lệnh thực thi: `uv run pytest tests_cds -q`.
  - Kết quả nghiệm thu: **216 passed, 0 failed, 0 skipped**.

---

## 5. Tiêu chí hoàn thành và chấp nhận bàn giao (Exit Criteria)

1. **Bộ kiểm thử tự động:** Đạt 100% (216/216 bài test) trên môi trường có PostGIS thực tế.
2. **Quy chuẩn mã nguồn và bảo mật:**
   - Lệnh `uvx ruff check cds client tests_cds` không phát hiện lỗi.
   - Lệnh `uvx pip-audit --strict` không phát hiện lỗ hổng phụ thuộc.
   - Quét Gitleaks không phát hiện rò rỉ bí mật.
3. **Hợp đồng API:** 20/20 endpoints khớp hoàn toàn giữa tài liệu [API Specification](api-specification.md) và OpenAPI sinh từ mã nguồn.
4. **Kiểm tra nghiệp vụ:**
   - Chạy thành công toàn bộ kịch bản kiểm thử mẫu UAV, Flycam và Sentinel-2.
   - Xuất đầy đủ các định dạng kết quả quy chuẩn (`bien_dong.shp`, `lop_bien_dong.tif`, `ban_do_bien_dong.pdf`, `ban_do_bien_dong.png`, `bao_cao.json`, `ket_qua.zip`,...).
5. **Tài liệu bàn giao:** Đầy đủ bộ tài liệu tiếng Việt, cập nhật chính xác cho bản 1.0.0, không còn sót thông tin dự kiến hoặc dữ liệu chưa kiểm chứng.
