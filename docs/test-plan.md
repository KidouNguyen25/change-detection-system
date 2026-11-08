# Test Plan - Hệ thống biến động

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1, bản nháp |
| Ngày | 2026-11-09 |
| Áp dụng cho | Bản 1.0.0 |
| Ca kiểm thử | [test-cases.md](test-cases.md) |

## 1. Mục tiêu

Xác nhận bản 1.0.0 đáp ứng các yêu cầu trong [SRS](srs.md) 0.4, không làm sai dữ liệu người dùng và không để lộ thông tin xác thực.

## 2. Phạm vi

**Trong phạm vi:** UAV, flycam, Sentinel-2, xuất kết quả, hàng đợi, thư mục quét, xóa, tài khoản, liên kết TBU, đồng bộ địa giới, form thông tin việc, web, cài đặt trên Windows và Linux.

**Ngoài phạm vi:** kiểm thử tải lớn, kiểm thử xâm nhập chính thức, hạ tầng của TBU.

## 3. Mức kiểm thử

| Mức | Ký hiệu | Công cụ | Nội dung | Chạy khi |
|---|---|---|---|---|
| Unit | U | `pytest` | Thuật toán, trạng thái, phân quyền, chuyển đổi dữ liệu | Mọi lần đẩy code |
| Integration | I | `pytest`, PostGIS thật | API, DB, worker, migration | Mọi lần đẩy code |
| End-to-end | E | Trình duyệt tự động | Luồng web đầy đủ | Trước khi phát hành |
| Thủ công | M | Người kiểm thử | Hệ thống thật của TBU, Earth Engine thật, bản đồ | Trước khi phát hành |
| Độ chính xác | A | Script đo sai số | So với dữ liệu chuẩn | Khi đổi thuật toán, trước khi phát hành |

## 4. Môi trường

| Môi trường | Cấu hình |
|---|---|
| CI | Ubuntu và Windows, Python 3.12, PostGIS trong service container |
| Máy riêng | Windows, Docker Compose |
| Linux sạch | Máy chưa cài thư viện, chạy theo README |

Không dùng tài khoản thật trong test tự động. TBU và Earth Engine được giả lập ở mức U và I.

## 5. Dữ liệu kiểm thử

| Dữ liệu | Nguồn | Tình trạng |
|---|---|---|
| Cặp UAV giả lập `_tang`, `_thaydoi` | Dữ liệu hiện có | Có |
| Biến thể "như chụp ngày khác" | `kiem_tra/tao_anh_ngay_khac.py` | Có |
| GeoTIFF nhỏ để test tự động | Sinh trong test | Cần tạo |
| Ảnh hệ độ, xoay lưới | Sinh từ GeoTIFF nhỏ | Cần tạo |
| Cặp UAV thật | Bên yêu cầu | Chưa có |
| Cặp flycam thật | Bên yêu cầu | Chưa có |
| Vùng Sentinel-2 mẫu | Tỉnh Thái Bình cũ | Có script tham chiếu |

## 6. Đo độ chính xác

Chỉ số chính là tỉ lệ nhầm của lớp tăng cây và mất cây, mục tiêu dưới 3–4 %, lý tưởng 1–2 %. Báo cáo kèm sai số diện tích và tỉ lệ bỏ sót để tham khảo.

| Giai đoạn | Chuẩn đối chiếu | Ý nghĩa |
|---|---|---|
| Hồi quy | Dữ liệu giả lập, chuẩn nghiêm và chuẩn tính cả viền | Phát hiện thuật toán xấu đi; chưa phải nghiệm thu |
| Nghiệm thu | Giải đoán mù trên cặp ảnh thật | Kết quả chính thức |

Quy trình giải đoán mù đề xuất:

1. Lấy mẫu ngẫu nhiên phân tầng theo lớp, tối thiểu 50 điểm mỗi lớp.
2. Người chấm xem hai ảnh, không xem kết quả của hệ thống, và ghi lớp.
3. Lập ma trận nhầm lẫn.
4. Tính tỉ lệ nhầm từng lớp, kèm khoảng tin cậy 95 %.

**Không thể nghiệm thu độ chính xác trong hạn 2026-11-12 nếu chưa có cặp ảnh thật và người chấm.**

## 7. Tiêu chí

**Bắt đầu kiểm thử hệ thống:** code đã merge, migration chạy được, CI xanh.

**Được phát hành khi:**

- Mọi ca mức U, I đạt.
- Mọi ca ưu tiên Cao mức E, M đạt, hoặc có ghi nhận chấp nhận.
- Không còn lỗi mức nghiêm trọng về mất dữ liệu hay lộ thông tin xác thực.
- Có báo cáo sai số hồi quy theo 4 lớp mới.
- Release note ghi rõ độ chính xác chưa được nghiệm thu trên dữ liệu thật, nếu vẫn chưa có.

**Tạm dừng khi:** migration lỗi, hoặc PostGIS không chạy được trên môi trường kiểm thử.

## 8. Mức độ lỗi

| Mức | Định nghĩa |
|---|---|
| Nghiêm trọng | Mất dữ liệu, lộ mật khẩu hoặc phiên, truy cập không cần đăng nhập |
| Cao | Tính năng chính không dùng được, kết quả sai |
| Trung bình | Có cách làm khác, sai thông báo |
| Thấp | Lỗi hiển thị |

## 9. Rủi ro

| Rủi ro | Biện pháp |
|---|---|
| Thiếu ảnh thật | Kiểm thử luồng bằng dữ liệu giả lập, ghi rõ trong release note |
| Docker chưa sẵn sàng trên máy riêng | Kiểm tra sớm theo Runbook |
| Không có Service Account khi kiểm thử | Giả lập ở mức U, I; ca thủ công đánh dấu chưa chạy |
| Tài khoản TBU thật không dùng được cho test | Giả lập; ca thủ công do người có tài khoản tự nhập |

## 10. Truy vết

Mỗi ca trong [test-cases.md](test-cases.md) ghi mã yêu cầu của SRS. Yêu cầu chưa có ca kiểm thử được coi là chưa kiểm chứng.
