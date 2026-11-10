# Kế hoạch kiểm thử - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.2 |
| Ngày | 2026-11-10 |
| Áp dụng cho | Mã hiện tại; API báo phiên bản 1.0.0 |
| Ca kiểm thử | [test-cases.md](test-cases.md) |
| Yêu cầu | [SRS](srs.md) |

## 1. Mục tiêu

Kiểm chứng tính năng UAV/flycam, API, client, web, worker, tài khoản và khóa API theo mã hiện có. Đặc biệt kiểm tra dữ liệu bền vững với PostgreSQL thật, quyền truy cập, hành vi lỗi và báo cáo hồi quy UAV bốn lớp. Không tuyên bố độ chính xác đạt chuẩn trên dữ liệu thật khi chưa có dữ liệu gán nhãn để nghiệm thu.

## 2. Phạm vi

**Trong phạm vi:** API và khóa API; đăng nhập, đổi mật khẩu và quyền tài khoản; tạo/tải/xử lý/xóa job UAV/flycam; lưu trữ PostgreSQL và tệp; web và client; lệnh CLI; hồi quy bốn lớp trên dữ liệu giả lập.

**Ngoài phạm vi bản này:** TBU, Sentinel-2/Earth Engine, danh mục và ranh giới tỉnh/huyện, tích hợp hệ thống ngoài, kiểm thử triển khai VPS/TLS, kiểm thử xâm nhập chính thức và đánh giá độ chính xác trên ảnh thực địa.

## 3. Mức kiểm thử

| Mức | Ký hiệu | Công cụ/môi trường | Nội dung |
|---|---|---|---|
| Unit | U | `pytest` | Thuật toán, cấu hình, kiểm tra đầu vào và xử lý trạng thái |
| Integration | I | `pytest` và PostgreSQL thật | API, schema, khóa/phiên, upload, worker và lưu trữ |
| End-to-end | E | Trình duyệt thật hoặc tự động | Đăng nhập, gửi job, xem kết quả, xóa job, đổi mật khẩu |
| Thủ công | M | Máy Windows/Linux | CLI, cài đặt và xác nhận giao diện |
| Hồi quy độ chính xác | A | `tools/danh_gia_uav.py` và dữ liệu giả lập | Báo cáo bốn lớp để so sánh phiên bản, không dùng làm nghiệm thu thực địa |

## 4. Môi trường và dữ liệu

| Môi trường/dữ liệu | Yêu cầu |
|---|---|
| Python | Python 3.12 theo cấu hình dự án |
| Cơ sở dữ liệu | PostgreSQL thật; dùng cấu hình dự án/Docker Compose, không thay bằng SQLite |
| Tệp ảnh tự động | GeoTIFF nhỏ và ảnh RGB được sinh trong test |
| Hồi quy UAV | Bộ dữ liệu giả lập hiện có; lưu lệnh, số lượt, thời lượng, bộ nhớ và kết quả từng lớp |
| Dữ liệu thực địa | Chưa có ảnh thật và nhãn chuẩn; không dùng để kết luận độ chính xác |
| Bí mật | Dùng tài khoản và khóa thử nghiệm; không ghi secret vào log/tài liệu |

Baseline đã được chạy trước giai đoạn này: `pytest tests_cds client -q` — **92 passed, 0 skipped**. Baseline này không chứng minh mọi ca trong tài liệu đã được chạy; từng ca chưa có bằng chứng phải giữ trạng thái chưa kiểm chứng.

## 5. Trình tự kiểm thử

1. Cài phụ thuộc theo lockfile và khởi động PostgreSQL/PostGIS bằng cấu hình dự án.
2. Chạy kiểm thử đơn vị liên quan tới thuật toán, cấu hình giới hạn ô, xác thực và worker.
3. Chạy integration tests với DB thật; gồm khởi tạo schema, tạo user/job, upload, submit, xử lý, quyền, xóa và khôi phục.
4. Chạy `pytest tests_cds client -q`; lưu đầu ra đầy đủ và mã thoát.
5. Kiểm tra API specification với OpenAPI được sinh từ `cds.app:create_app`.
6. Chạy trình duyệt thật cho luồng đổi mật khẩu và các luồng web thuộc phạm vi.
7. Chạy hồi quy UAV bốn lớp; lưu báo cáo và nêu rõ dùng dữ liệu giả lập.

## 6. Hồi quy và nghiệm thu độ chính xác UAV

Hồi quy hiện dùng dữ liệu giả lập để phát hiện thay đổi giữa các phiên bản. Báo cáo cần có ma trận nhầm lẫn bốn lớp, chỉ số từng lớp, tổng sai số, cấu hình, thời lượng và giới hạn bộ nhớ. Mục tiêu sai số dưới 3–4 % không được ghi là đã đạt nếu chỉ có dữ liệu giả lập.

Nghiệm thu độ chính xác trên thực địa cần ảnh thật có nhãn chuẩn và quy trình giải đoán độc lập. Hiện chưa có dữ liệu/người chấm phù hợp; vì vậy nghiệm thu thực địa **chưa thực hiện**.

## 7. Tiêu chí hoàn thành

- Các ca liên quan được chạy trên mã hiện tại, kết quả và lệnh được ghi lại; ca chưa chạy ghi rõ **chưa kiểm chứng**.
- Integration tests chạy với PostgreSQL thật, không có lỗi chưa xử lý.
- Kiểm tra trình duyệt xác nhận trang đổi mật khẩu hoạt động và phiên cũ bị xóa.
- Hồi quy có báo cáo bốn lớp trên dữ liệu giả lập; không suy rộng sang dữ liệu thực địa.
- API Specification khớp OpenAPI về route, method, schema và status code.
- Release note nêu rõ giới hạn và việc chưa nghiệm thu độ chính xác trên dữ liệu thật.

## 8. Điều kiện dừng và mức độ lỗi

| Mức | Ví dụ | Hành động |
|---|---|---|
| Nghiêm trọng | Mất dữ liệu, lộ mật khẩu/khóa/phiên, bỏ qua xác thực | Dừng nghiệm thu, sửa trước |
| Cao | Không tạo/xử lý job hoặc kết quả sai nghiêm trọng | Dừng luồng liên quan |
| Trung bình | Sai phản hồi, thiếu trạng thái hoặc thao tác có cách thay thế | Ghi lỗi và đánh giá |
| Thấp | Lỗi trình bày không cản trở chức năng | Ghi nhận |

Dừng kiểm thử integration khi PostgreSQL không sẵn sàng hoặc schema không khởi tạo được. Không thay bằng SQLite để báo ca PostgreSQL đạt.

## 9. Rủi ro và truy vết

| Rủi ro | Cách xử lý |
|---|---|
| Chưa có ảnh thật/nhãn chuẩn | Chỉ báo cáo hồi quy giả lập; ghi chưa nghiệm thu thực địa |
| Chưa kiểm thử trên VPS mục tiêu | Ghi chưa kiểm chứng, không khẳng định hiệu năng triển khai |
| Chưa chạy trình duyệt thật | Ghi chưa kiểm chứng cho các ca E |
| Thay đổi API nhưng tài liệu không cập nhật | So sánh OpenAPI với [API Specification](api-specification.md) |

Mã ca trong [test-cases.md](test-cases.md) truy vết yêu cầu trong [SRS](srs.md). Các tính năng ngoài phạm vi không có ca nghiệm thu ở phiên bản này.
