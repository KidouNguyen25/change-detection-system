# Tính năng web hiện có và đối chiếu yêu cầu Sentinel-2

**Ngày rà soát:** 11/11/2026  
**Mục đích:** Thầy có thể đánh dấu các tính năng đã đủ hoặc cần đổi trước khi nhóm tiếp tục phát triển.

## Phạm vi rà soát

Danh sách mô tả ứng dụng CDS hiện tại trong `web/`. Ảnh, bản đồ và KMZ trong `tmp/` là tài liệu tham khảo hoặc kết quả làm tay; chúng không đồng nghĩa với chức năng đã tích hợp vào website.

## Tính năng web hiện có

- **Tài khoản:** đăng nhập, đăng xuất, đổi mật khẩu.
- **Quản lý việc phân tích:** xem danh sách và chi tiết việc, theo dõi trạng thái và tiến độ, xóa việc theo quyền tài khoản.
- **Phân tích UAV:** tạo việc, tải hai ảnh có tọa độ lên, gửi xử lý và tải tệp kết quả.
- **Phân tích Flycam:** tải nhiều ảnh JPEG/PNG/TIFF không có tọa độ, đặt tên ảnh, theo dõi tiến độ tải và gửi xử lý.
- **Khóa API:** tạo khóa có hạn dùng, xem danh sách, sao chép khóa mới một lần và thu hồi khóa.
- **Sentinel-2:** nhập AOI GeoJSON, nhập ngày ảnh trước và sau riêng biệt, tìm cảnh theo từng ngày, xem mã cảnh/ngày/% mây/% pixel sạch trong AOI, chọn thủ công mỗi cảnh và gửi việc.
- **Kết quả Sentinel-2:** xem ba ảnh PNG trước/sau/biến động; phóng to, thu nhỏ và rê ảnh; xem diện tích rừng tăng, mất, ổn định theo m² và ha; xem tỷ lệ pixel không hợp lệ; đọc cảnh báo giới hạn mô hình; tải ba PNG, JSON và CSV.
- **Hồ sơ Earth Engine:** giao diện cho nhập Project ID và Service Account JSON bằng dán nội dung hoặc chọn tệp; xem trạng thái và dấu vân tay; xóa khóa. Phần lưu khóa mã hóa phía máy chủ đang được triển khai, chưa nghiệm thu đầu cuối.

## Đối chiếu yêu cầu mới của thầy

| Yêu cầu | Hiện trạng trong CDS web | Đánh giá |
|---|---|---|
| Nhập một ngày quan tâm; tự chọn cảnh đạt điều kiện gần ngày nhất | Website yêu cầu ngày trước và ngày sau riêng biệt. Người dùng tìm cảnh theo ngày chính xác rồi chọn thủ công. | Chưa đáp ứng |
| Cả hai cảnh có mây dưới 10% | Có Cloud Score+ với ngưỡng pixel sạch `cs >= 0.60`; danh sách hiện cả % mây toàn cảnh và % pixel sạch AOI. Chưa lọc cảnh theo ngưỡng mây tối đa 10% trên AOI. | Một phần |
| So sánh với cảnh cùng mùa của năm liền trước | Chưa tự tìm cặp năm trước; người dùng tự chọn ngày và cảnh cho cả hai phía. | Chưa đáp ứng |
| Ghép cảnh theo điều kiện triều và mực triều gần nhau | Chưa có dữ liệu triều hoặc bộ lọc triều trong luồng CDS hiện tại. | Chưa đáp ứng |
| RF dùng 10 kênh Sentinel-2 và bốn chỉ số | Pipeline có 14 đặc trưng: B2, B3, B4, B5, B6, B7, B8, B8A, B11, B12, EVI2, MSAVI2, MNDWI và NDRE. | Đã có trong mã |
| Mô hình đầu ra 0–1 cho rừng/không rừng | Hiện dùng RF phân loại bốn lớp; lớp 0 là rừng, các lớp còn lại được gộp thành không rừng khi tính biến động. Chưa có mô hình hồi quy/xác suất 0–1 mới. | Chưa đáp ứng |
| Bản đồ tăng/giảm, thống kê diện tích | Có ảnh raster PNG và số liệu tăng/mất/ổn định theo m², ha. | Một phần |
| Google Maps làm nền; vùng biến động là vector, rê chuột xem diện tích | Trang kết quả dùng trình xem ảnh PNG có zoom/pan. Chưa có nền Google Maps, lớp polygon tương tác hoặc thông tin diện tích khi rê chuột. | Chưa đáp ứng |
| Tải thống kê, SHP và KML/KMZ | Hiện cho tải PNG, JSON và CSV cơ bản. Chưa xuất SHP, KML/KMZ, TXT hoặc DOC/DOCX. | Một phần |
| Báo ngày ảnh, mây và triều của hai cảnh | Danh sách cảnh có ngày và thông tin mây; kết quả có metadata cảnh. Chưa có thông tin mực triều, xu thế triều và mức chênh triều. | Một phần |

## Kết quả tham khảo trong `tmp/`

- `QUY_TRINH_BIEN_DONG_RNM_S2.md` mô tả luồng đầy đủ, 14 đặc trưng, mô hình bốn lớp đang có, mô hình 0–1 cần xây, quy tắc mây/triều và các định dạng đầu ra còn thiếu.
- Hai ảnh JPG và tệp KMZ minh họa bản đồ/kết quả đã làm tay. Chúng chưa được website tạo hoặc cung cấp để tải.
- Ảnh `local_s2_*.png` minh họa giao diện với dữ liệu giả. Chúng xác nhận bố cục và tương tác UI, không xác nhận truy vấn Earth Engine thật.

Lần kiểm tra Earth Engine thật được báo cáo gần nhất trả 403 khi liệt kê thư mục asset; classifier và asset ranh trả 404. Vì vậy chưa xác nhận được xử lý bằng cảnh và mô hình thật. Không nên bỏ kiểm tra ranh để vượt lỗi này.

## Đề xuất trước khi triển khai tiếp

1. Chốt năm so sánh là năm liền trước hay năm liền sau. Ví dụ của thầy so 2026 với 2025, nên đề xuất dùng năm liền trước.
2. Chốt ngưỡng mây tính trên toàn cảnh hay trong AOI, và cách quy đổi Cloud Score+ thành phần trăm mây. Đề xuất lọc theo tỷ lệ mây trong AOI.
3. Chốt khoảng ngày tìm cảnh, quy tắc phá hòa, nguồn dữ liệu triều, ngưỡng chênh triều tối đa và cách xử lý khi không có cặp cảnh phù hợp.
4. Chốt mô hình 0–1 biểu thị xác suất rừng hay tỷ lệ che phủ rừng; chọn nhãn huấn luyện và ngưỡng tách rừng. Tài liệu trong `tmp/` nêu hai cách khác nhau: `rnm` nhị phân hoặc `frac_rnm` liên tục.
5. Xác nhận ảnh mẫu UAV được xử lý ở 25 cm hay 16 cm trước khi tổng hợp lên lưới 10 m. Tin nhắn của thầy và tài liệu tham khảo ghi khác nhau.
6. Khôi phục hoặc xác nhận quyền truy cập asset classifier và ranh trên Earth Engine. Sau đó chạy kiểm thử thật trước khi nghiệm thu đầu cuối.
7. Chia phần việc thành: tự chọn cặp cảnh và lọc triều; huấn luyện/kiểm định mô hình; tạo polygon và các tệp tải; thêm bản đồ tương tác và thống kê chi tiết. Giữ kiểm thử bằng adapter giả độc lập với quyền truy cập Earth Engine.

**Cần thầy xác nhận:** các mục “Chưa đáp ứng” và “Một phần” có thuộc phạm vi bản tiếp theo không, cùng các quyết định ở bước 1–5.
