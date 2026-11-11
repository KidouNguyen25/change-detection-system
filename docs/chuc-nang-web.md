# Chức năng hiện có trên web CDS

Tài liệu này mô tả giao diện trong `web/` ở thời điểm 11/11/2026. “Đã có” chỉ xác nhận chức năng có trong mã giao diện; không khẳng định dịch vụ bên ngoài như Earth Engine đang truy cập được.

## Đăng nhập

| Chức năng | Trạng thái |
|---|---|
| Đăng nhập bằng tên tài khoản và mật khẩu; báo lỗi khi đăng nhập thất bại | Đã có |
| Đăng xuất và chuyển về màn hình đăng nhập khi phiên hết hạn | Đã có |
| Tự đăng ký, quên hoặc đặt lại mật khẩu qua email | Chưa có |

## Danh sách việc

| Chức năng | Trạng thái |
|---|---|
| Xem danh sách việc, loại phân tích, trạng thái, khu vực, ngày tạo và người tạo | Đã có |
| Lọc theo tên, trạng thái, loại UAV/Flycam/Sentinel-2 và việc của tôi | Đã có |
| Xem tiến độ và thông báo lỗi của việc đang chạy hoặc thất bại | Đã có |
| Tạo việc phân tích mới; xóa việc không còn chạy sau xác nhận | Đã có |

## Phân tích mới

| Loại | Chức năng | Trạng thái |
|---|---|---|
| UAV | Chọn/tải lên hai ảnh GeoTIFF trước-sau; nhập tên, khu vực, địa giới, ngày ảnh, người thực hiện, đơn vị, ghi chú và diện tích tối thiểu; xem tiến độ tải | Đã có |
| UAV | Tự động xác nhận ảnh đã tải lên có chồng lấp hay chưa trên form | Chưa có; form đang ghi “Chưa kiểm tra” |
| Flycam | Chọn hoặc kéo-thả nhiều ảnh JPEG/PNG/TIFF; đặt tên từng ảnh; đặt ngưỡng vùng tối thiểu theo pixel; nhập thông tin việc và xem tiến độ tải | Đã có |
| Sentinel-2 | Nhập AOI GeoJSON, chọn ngày trước và sau, tìm cảnh theo từng ngày, xem ngày chụp/% mây/% sạch AOI và tự chọn cảnh trong danh sách | Đã có |
| Sentinel-2 | Kiểm tra đầu vào trên form, gửi việc và hiện lỗi API (bao gồm thông báo Earth Engine trả về) | Đã có |
| Sentinel-2 | Tự chọn cảnh gần ngày nhất, tự ghép cùng mùa/cùng ngưỡng triều, hoặc chỉ chọn cảnh có mây dưới 10% | Chưa có; người dùng hiện tự tìm và chọn cảnh |
| Sentinel-2 | Tự cấu hình/lưu khóa Earth Engine từ trang web | Đang làm; giao diện đã có, phần lưu mã hóa và dùng khóa đang được kiểm thử |

## Chi tiết việc và kết quả

| Chức năng | Trạng thái |
|---|---|
| Xem trạng thái, tiến độ, thông tin việc; tự làm mới khi việc đang xếp hàng/chạy | Đã có |
| Xóa việc sau xác nhận (không cho xóa khi đang chạy) | Đã có |
| UAV: xem ảnh trước và lớp biến động chồng phủ, chỉnh độ mờ; xem diện tích theo lớp | Đã có |
| Flycam: chọn ảnh kết quả, xem ảnh phủ xanh/khung bao và thông tin phát hiện | Đã có |
| Sentinel-2: chuyển giữa ảnh phân loại trước/sau và bản đồ biến động; phóng to, thu nhỏ, kéo bản đồ | Đã có |
| Sentinel-2: bảng rừng tăng, rừng mất, rừng ổn định theo m²/ha; hiển thị tỷ lệ pixel không hợp lệ/mây nếu có | Đã có |
| Sentinel-2: hiển thị thông tin ngày/cảnh đã chọn và lưu ý giới hạn mô hình | Đã có |
| Bản đồ tương tác có nền Google Maps | Chưa có; hiện dùng ảnh xem trước PNG |
| Vector biến động tăng/giảm hiển thị trên bản đồ kết quả Sentinel-2 | Chưa có |

## Tải kết quả

| Loại | Tệp hiện có trên giao diện |
|---|---|
| UAV | Gói SHP ZIP, bản đồ PNG, báo cáo JSON, diện tích CSV |
| Flycam | Thống kê JSON; ảnh PNG và khung bao JSON theo từng ảnh thành công |
| Sentinel-2 | PNG biến động, PNG phân loại trước/sau, thống kê JSON và CSV |
| Sentinel-2 | TXT, SHP, KML/KMZ | Chưa có |

## Hồ sơ, khóa API và mật khẩu

| Chức năng | Trạng thái |
|---|---|
| Xem tên đăng nhập, tên hiển thị, vai trò và mô tả quyền | Đã có |
| Tạo khóa API; chọn hạn 30/90/365 ngày hoặc không hết hạn; hiện bí mật một lần và sao chép | Đã có |
| Xem danh sách khóa API, tiền tố, ngày tạo/hết hạn, lần dùng cuối; thu hồi khóa | Đã có |
| Đổi mật khẩu, kiểm tra xác nhận và buộc đăng nhập lại sau khi đổi | Đã có |
| Nhập Project ID, dán/chọn Service Account JSON; xem trạng thái và fingerprint; xóa khóa tại Hồ sơ | Đã có trên giao diện |
| Lưu mã hóa và dùng khóa Earth Engine theo tài khoản cho truy vấn Sentinel-2 | Đang làm; backend chưa qua kiểm thử bảo mật và nghiệm thu |

## Đối chiếu yêu cầu thầy ngày 11/11

| Yêu cầu | Trạng thái hiện tại trên web |
|---|---|
| Người dùng chọn ngày phân tích | Đã có; chọn hai ngày trước/sau |
| Tự chọn cảnh có mây dưới 10% | Chưa có; danh sách hiển thị % mây để người dùng tự chọn |
| Cảnh năm liền trước cùng mùa và cùng ngưỡng triều | Chưa có |
| Tự tìm ngày có ảnh gần nhất nếu ngày yêu cầu không có ảnh | Chưa có; hiện tìm cảnh theo đúng ngày được chọn |
| Mô hình đầu ra 0–1 (rừng/không rừng) | Chưa có trên luồng hiện tại; giao diện cảnh báo mô hình RF Sentinel-2 hiện có |
| Bản đồ nền Google Maps | Chưa có |
| Vector khu vực rừng tăng/giảm | Chưa có trên kết quả Sentinel-2 |
| Tải thống kê TXT | Chưa có |
| Tải thống kê CSV | Đã có |
| Tải SHP | Chưa có trên Sentinel-2; giao diện UAV có gói SHP ZIP |
| Tải KML/KMZ | Chưa có |
| Bảng thống kê diện tích tăng/giảm | Đã có; thêm diện tích ổn định, hiển thị m² và ha |
| Tỷ lệ mây/pixel không hợp lệ | Đã có; giao diện hiển thị tỷ lệ pixel không hợp lệ/mây nếu kết quả cung cấp |
| Ngày chụp ảnh trước và sau | Đã có |
| Mực triều tại thời điểm chụp | Chưa có |

**Lưu ý:** giao diện Sentinel-2 đã có nhưng khả năng chạy phân tích thật còn phụ thuộc cấu hình và quyền truy cập Earth Engine, classifier và asset ranh giới. Giao diện quản lý khóa Earth Engine cũng đã có; cơ chế lưu và sử dụng khóa theo người dùng chưa được nghiệm thu. Tài liệu này không xem các phần đó là đã nghiệm thu vận hành.
