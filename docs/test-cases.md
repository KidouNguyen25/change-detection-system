# Danh sách ca kiểm thử

## Quy ước

Trạng thái “chưa kiểm chứng” nghĩa là chưa có bằng chứng thực thi cho đúng yêu cầu đó; không suy ra đạt chỉ vì bộ test chung chạy thành công. Các kết quả hồi quy UAV bên dưới là dữ liệu giả lập, không thay thế nghiệm thu bằng dữ liệu thực địa.

## Ca kiểm thử

| ID | Thực hiện | Kết quả mong đợi / bằng chứng |
|---|---|---|
| TC-UAV-01 | Gửi job UAV với ảnh trước/sau hợp lệ, tọa độ và thông tin khảo sát | Job hoàn thành, có kết quả phân tích; chưa kiểm chứng theo ca tích hợp độc lập |
| TC-UAV-02 | Chạy bộ ảnh giả lập cho bốn lớp thay đổi | Báo cáo hồi quy ghi nhận kết quả từng lớp; 12 lần chạy trên 6 kịch bản, sai số diện tích lớn nhất ở chế độ nghiêm ngặt là 23,13% |
| TC-UAV-03 | Thay đổi ngưỡng diện tích tối thiểu và so sánh vùng được giữ lại | Kết quả phản ánh ngưỡng; chưa kiểm chứng độc lập |
| TC-UAV-04 | Dùng ảnh có GSD 25 cm và kiểm tra diện tích quy đổi | Diện tích quy đổi theo GSD; chưa kiểm chứng độc lập |
| TC-UAV-05 | Kiểm tra phụ thuộc runtime của phân tích UAV trên môi trường sạch | Không yêu cầu mô hình AI nặng; chưa kiểm chứng trên máy sạch |
| TC-UAV-06 | Gửi ảnh có CRS dạng độ, ảnh lưới xoay và ảnh cần đọc vị trí từ metadata | Ảnh được chuẩn hóa theo tọa độ; chưa kiểm chứng độc lập |
| TC-UAV-07 | Gửi cặp ảnh thể hiện các điều kiện mất tán xanh, mất kết cấu hoặc tối đi | Kết quả phân loại mất cây theo quy tắc; chưa kiểm chứng độc lập |
| TC-UAV-08 | Gửi ảnh thiếu kênh màu hoặc cặp ảnh không chồng lấp | API từ chối yêu cầu với lỗi tiếng Việt; chưa kiểm chứng độc lập |
| TC-UAV-09 | Gửi tham số ngoài danh sách được hỗ trợ | Chỉ tham số được hỗ trợ có tác dụng; chưa kiểm chứng độc lập |
| TC-FLY-01 | Tạo job flycam với ảnh hợp lệ | Job nhận đúng loại phân tích; chưa kiểm chứng độc lập |
| TC-FLY-02 | Gửi cặp ảnh flycam có điểm đặc trưng tương ứng rồi thử cặp khớp kém | Cặp đạt được căn chỉnh; cặp khớp kém báo lỗi; chưa kiểm chứng độc lập |
| TC-FLY-03 | So sánh kết quả flycam trước/sau | Kiểm tra các chỉ số tăng/giảm theo pixel được nêu trong yêu cầu; chưa kiểm chứng |
| TC-FLY-04 | Thay đổi ngưỡng lọc vùng nhỏ theo pixel | Vùng dưới ngưỡng bị loại; chưa kiểm chứng độc lập |
| TC-FLY-05 | Hoàn tất phân tích hai ảnh flycam | Có bản đồ PNG và thống kê JSON, không có SHP; chưa kiểm chứng độc lập |
| TC-OUT-01 | Mở SHP kết quả và kiểm tra trường `THAY_DOI` | Giá trị 0/1 phản ánh vùng không đổi/thay đổi; chưa kiểm chứng độc lập |
| TC-OUT-02 | Mở SHP kết quả và kiểm tra các trường thuộc tính | Có `GHI_CHU`, `MA_LOAI`, `LOAI`, `DIEN_TICH`; chưa kiểm chứng độc lập |
| TC-OUT-03 | Hoàn tất job và kiểm tra thư mục đầu ra | Các sản phẩm kết quả được lưu trong một thư mục; chưa kiểm chứng độc lập |
| TC-OUT-04 | Mở bản đồ biến động kết quả | Bản đồ nhiều màu có chú giải; chưa kiểm chứng độc lập |
| TC-OUT-05 | Đọc báo cáo diện tích của job hoàn tất | Có diện tích theo từng loại; chưa kiểm chứng độc lập |
| TC-JOB-01 | Tạo job bằng client/API với dữ liệu hợp lệ | Job được tạo và có mã định danh; chưa kiểm chứng độc lập |
| TC-JOB-02 | Tải đủ ảnh lên và gọi `submit` | Ảnh được nhận qua API và job được xếp hàng; chưa kiểm chứng độc lập |
| TC-JOB-03 | Kiểm tra giới hạn kích thước tải lên | Yêu cầu vượt giới hạn bị từ chối; chưa kiểm chứng độc lập |
| TC-JOB-04 | Tạo job flycam với 100 ảnh và thử 101 ảnh; tạo job UAV với ảnh trước/sau | Flycam giới hạn 100 ảnh; UAV yêu cầu đủ hai ảnh; chưa kiểm chứng độc lập |
| TC-JOB-05 | Khởi động lại worker khi job đang chạy | Job được khôi phục theo trạng thái thiết kế; chưa kiểm chứng toàn trình |
| TC-JOB-06 | Để worker xử lý job quá thời hạn | Job bị đánh dấu thất bại khi hết thời hạn; test `tests_cds/test_worker_robust.py::test_run_marks_job_failed_after_timeout` |
| TC-VIEW-01 | Mở bản đồ biến động kết quả trên web | Bản đồ nhiều màu và chú thích hiển thị; chưa kiểm chứng |
| TC-VIEW-02 | Mở báo cáo diện tích của kết quả trên web | Diện tích từng loại hiển thị; chưa kiểm chứng |
| TC-VIEW-03 | Theo dõi job đang xử lý trên web | `status`, `progress`, `step` được hiển thị; chưa kiểm chứng |
| TC-VIEW-04 | Yêu cầu danh sách job với `limit`, `offset` và đọc `total` | Kết quả tuân theo phân trang; chưa kiểm chứng độc lập |
| TC-DATA-01 | Đọc kết quả và tệp của job hoàn tất | Dữ liệu còn truy cập được theo quyền; chưa kiểm chứng độc lập |
| TC-DATA-02 | Xóa job từ API; trên web xác nhận thao tác xóa | API xóa theo quyền; `tests_cds/test_api.py::test_delete_permission` kiểm tra quyền và bản ghi; xác nhận trên web chưa kiểm chứng |
| TC-DATA-03 | Hoàn tất job rồi kiểm tra thư mục ảnh đầu vào | Thư mục đầu vào được dọn; test `tests_cds/test_worker_robust.py::test_run_removes_input_dir_after_done` |
| TC-DATA-04 | Yêu cầu xóa job đang ở trạng thái `running` | Hệ thống từ chối và giữ nguyên job; chưa kiểm chứng |
| TC-DATA-05 | Chủ sở hữu, quản trị và người dùng khác lần lượt yêu cầu xóa cùng một job | Chủ sở hữu/quản trị được xóa, người dùng khác bị từ chối; chưa kiểm chứng độc lập |
| TC-DATA-06 | Xóa job và kiểm tra bản ghi cùng thư mục dữ liệu | Test `tests_cds/test_api.py::test_delete_permission` xác nhận bản ghi; việc xóa thư mục dữ liệu chưa được kiểm chứng |
| TC-DATA-07 | Kiểm tra dữ liệu job cũ sau thời gian lưu giữ | Chính sách tự dọn dữ liệu cũ chưa được kiểm chứng |
| TC-AUTH-01 | Chạy `cds create-user --help` và tạo tài khoản thử nghiệm trong môi trường kiểm thử | CLI hiển thị hướng dẫn và tạo tài khoản theo đầu vào; chưa kiểm chứng thao tác tạo |
| TC-AUTH-02 | Đăng nhập, lấy thông tin tài khoản hiện tại rồi đăng xuất | Phiên đăng nhập được cấp, truy vấn tài khoản hoạt động, đăng xuất vô hiệu phiên; chưa kiểm chứng độc lập |
| TC-AUTH-03 | Đăng nhập với mật khẩu sai hoặc tài khoản bị vô hiệu hóa | Từ chối truy cập và trả lỗi phù hợp; chưa kiểm chứng độc lập |
| TC-AUTH-04 | Đăng nhập nhiều lần sai liên tiếp | Có giới hạn tốc độ; chưa kiểm chứng tại đây |
| TC-AUTH-05 | Tạo, liệt kê, thu hồi API key | Key chỉ hiển thị theo quy tắc một lần và key bị thu hồi không dùng được; chưa kiểm chứng độc lập |
| TC-AUTH-06 | Gọi API được bảo vệ bằng key hợp lệ, key sai và không có key | Phân quyền đúng; chưa kiểm chứng độc lập |
| TC-AUTH-07 | Trên trình duyệt, đổi mật khẩu với mật khẩu hiện tại sai rồi đổi thành công; đăng nhập lại bằng mật khẩu mới | Mật khẩu hiện tại sai không đổi dữ liệu; đổi thành công chuyển về trang đăng nhập và mật khẩu mới dùng được. Flowborn đã xác nhận trên trình duyệt; ảnh đối soát ở `tmp/web_stage3_*`. Giới hạn độ dài và hủy mọi phiên cũ chưa kiểm chứng |
| TC-DB-01 | Tạo job có metadata khảo sát và đọc lại | Metadata được lưu/trả đúng; chưa kiểm chứng độc lập |
| TC-DB-02 | Lưu tài khoản, trạng thái, metadata và kết quả job; kiểm tra tệp trong thư mục theo job | Bản ghi nằm trong PostgreSQL, ảnh/kết quả trong thư mục dữ liệu; chưa kiểm chứng độc lập |
| TC-NFR-01 | Cho worker chạy thuật toán vượt quá thời hạn cấu hình | Worker dừng tác vụ và đánh dấu job thất bại; test `tests_cds/test_worker_robust.py::test_run_marks_job_failed_after_timeout` |
| TC-NFR-02 | Thay đổi `CDS_SO_O_TOI_DA` rồi chạy thuật toán | Thuật toán dùng giá trị cấu hình; test `tests_cds/test_worker_robust.py::test_algorithm_reads_so_o_toi_da_from_environment` |
| TC-NFR-03 | Tải ảnh vượt giới hạn 4 GB | Từ chối yêu cầu mà không lưu tệp vượt giới hạn; chưa kiểm chứng độc lập |
| TC-NFR-04 | Gửi nhiều job đồng thời trong giới hạn worker | Các job được xử lý theo cấu hình đồng thời; chưa kiểm chứng độc lập |
| TC-NFR-06 | Gây lỗi trong tiến trình worker và kiểm tra log | Log có traceback để chẩn đoán; test `tests_cds/test_worker_robust.py::test_unexpected_child_error_is_logged_with_traceback` |
| TC-NFR-07 | Ngắt một lượt tải ảnh và kiểm tra tệp tạm | Ảnh tải dở không được coi là ảnh hoàn chỉnh; tệp tạm được dọn sau lỗi; chưa kiểm chứng |
| TC-NFR-09 | Gọi endpoint được bảo vệ bằng phiên và thông tin xác thực không hợp lệ | Không tiết lộ dữ liệu khi không được xác thực; chưa kiểm chứng độc lập |
| TC-NFR-10 | Kiểm tra lưu mật khẩu, quy tắc độ dài mật khẩu mới và thuộc tính cookie | Mật khẩu được băm; cookie có `HttpOnly`, `SameSite=Lax` và `Secure` khi HTTPS; chưa kiểm chứng độc lập |
| TC-NFR-11 | Gửi yêu cầu từ Origin không được phép | Yêu cầu bị từ chối theo cấu hình; chưa kiểm chứng độc lập |
| TC-NFR-12 | Khởi chạy với cấu hình môi trường hợp lệ/thiếu và rà soát tài liệu cấu hình | Ứng dụng dùng cấu hình môi trường, không đưa bí mật vào tài liệu; chưa kiểm chứng đầy đủ |
| TC-NFR-15 | Chạy hồi quy độ chính xác trên dữ liệu giả lập bốn lớp | Đã đo 12 lần chạy/6 kịch bản; sai số diện tích lớn nhất 23,13%, chưa đạt ngưỡng mục tiêu. Dữ liệu thực địa chưa được kiểm chứng |
| TC-NFR-16 | Chạy bộ test trên Windows và Linux | Windows: baseline `pytest tests_cds client -q` báo 92 passed, 0 skipped; Linux chưa kiểm chứng |
| TC-NFR-17 | Khởi động lại ứng dụng khi còn job chờ | Job vẫn còn trong PostgreSQL sau khởi động lại; chưa kiểm chứng toàn trình |
| TC-NFR-19 | Gửi chuỗi đăng nhập sai vượt ngưỡng cho phép | Bị giới hạn tốc độ và trả lỗi phù hợp; chưa kiểm chứng tại đây |
| TC-CLI-01 | Chạy `cds serve --help` | Hiển thị tùy chọn chạy API; chưa kiểm chứng |
| TC-CLI-02 | Chạy `cds create-user --help` | Hiển thị tùy chọn tạo tài khoản; chưa kiểm chứng |
| TC-CLI-03 | Chạy `cds key --help` | Hiển thị lệnh quản lý API key; chưa kiểm chứng |
| TC-CLI-04 | Chạy `cds init-db --help` và khởi tạo trên CSDL kiểm thử | Hiển thị hướng dẫn và khởi tạo schema; chưa kiểm chứng trong tài liệu này |
| TC-CLI-05 | Thay đổi cấu hình qua biến môi trường và khởi chạy ứng dụng | Các thiết lập được nạp từ môi trường; chưa kiểm chứng đầy đủ |
| TC-CLI-06 | Gọi API gây lỗi xác thực hoặc dữ liệu không hợp lệ | Lỗi có dạng `{"error": "..."}` và thông báo tiếng Việt; chưa kiểm chứng độc lập |

## Ma trận truy vết yêu cầu

| Yêu cầu trong SRS | Ca kiểm thử | Trạng thái/bằng chứng |
|---|---|---|
| REQ-UAV-1 | TC-UAV-01 | Chưa kiểm chứng độc lập |
| REQ-UAV-2 | TC-UAV-02 | Đã chạy hồi quy giả lập bốn lớp; sai số lớn nhất 23,13% |
| REQ-UAV-3 | TC-UAV-03 | Chưa kiểm chứng độc lập |
| REQ-UAV-4 | TC-UAV-04 | Chưa kiểm chứng độc lập |
| REQ-UAV-5 | TC-UAV-05 | Chưa kiểm chứng trên máy sạch |
| REQ-UAV-6 | TC-UAV-06 | Chưa kiểm chứng độc lập |
| REQ-UAV-7 | TC-UAV-07 | Chưa kiểm chứng độc lập |
| REQ-UAV-8 | TC-UAV-08 | Chưa kiểm chứng độc lập |
| REQ-UAV-9 | TC-UAV-09 | Chưa kiểm chứng độc lập |
| REQ-FLY-1 | TC-FLY-01 | Chưa kiểm chứng độc lập |
| REQ-FLY-2 | TC-FLY-02 | Chưa kiểm chứng độc lập |
| REQ-FLY-3 | TC-FLY-03 | Chưa kiểm chứng |
| REQ-FLY-4 | TC-FLY-04 | Chưa kiểm chứng độc lập |
| REQ-FLY-5 | TC-FLY-05 | Chưa kiểm chứng độc lập |
| REQ-OUT-1 | TC-OUT-01 | Chưa kiểm chứng độc lập |
| REQ-OUT-2 | TC-OUT-02 | Chưa kiểm chứng độc lập |
| REQ-OUT-3 | TC-OUT-03 | Chưa kiểm chứng độc lập |
| REQ-OUT-4 | TC-OUT-04 | Chưa kiểm chứng độc lập |
| REQ-OUT-5 | TC-OUT-05 | Chưa kiểm chứng độc lập |
| REQ-JOB-1 | TC-JOB-01 | Chưa kiểm chứng độc lập |
| REQ-JOB-2 | TC-JOB-02 | Chưa kiểm chứng độc lập |
| REQ-JOB-3 | TC-JOB-03 | Chưa kiểm chứng độc lập |
| REQ-JOB-4 | TC-JOB-04 | Chưa kiểm chứng độc lập |
| REQ-JOB-5 | TC-JOB-05 | Chưa kiểm chứng toàn trình |
| REQ-JOB-6 | TC-JOB-06 | Test worker hết thời hạn có sẵn |
| REQ-VIEW-1 | TC-VIEW-01 | Chưa kiểm chứng |
| REQ-VIEW-2 | TC-VIEW-02 | Chưa kiểm chứng |
| REQ-VIEW-3 | TC-VIEW-03 | Chưa kiểm chứng |
| REQ-VIEW-4 | TC-VIEW-04 | Chưa kiểm chứng độc lập |
| REQ-DATA-1 | TC-DATA-01 | Chưa kiểm chứng độc lập |
| REQ-DATA-2 | TC-DATA-02 | Có test quyền xóa và xóa bản ghi |
| REQ-DATA-3 | TC-DATA-03 | Có test dọn thư mục ảnh đầu vào sau xử lý thành công |
| REQ-DATA-4 | TC-DATA-04 | Chưa kiểm chứng |
| REQ-DATA-5 | TC-DATA-05 | Chưa kiểm chứng độc lập |
| REQ-DATA-6 | TC-DATA-06 | Bản ghi có test; thư mục dữ liệu chưa kiểm chứng |
| REQ-DATA-7 | TC-DATA-07 | Chưa kiểm chứng |
| REQ-AUTH-1 | TC-AUTH-01 | Chưa kiểm chứng thao tác tạo tài khoản |
| REQ-AUTH-2 | TC-AUTH-02, TC-AUTH-03 | Chưa kiểm chứng độc lập |
| REQ-AUTH-3 | TC-AUTH-07 | Trang đổi mật khẩu đã xác nhận trên trình duyệt; giới hạn mật khẩu và hủy phiên chưa kiểm chứng |
| REQ-AUTH-4 | TC-AUTH-04 | Chưa kiểm chứng tại đây |
| REQ-AUTH-5 | TC-AUTH-05 | Chưa kiểm chứng độc lập |
| REQ-AUTH-6 | TC-AUTH-06 | Chưa kiểm chứng độc lập |
| REQ-AUTH-7 | TC-AUTH-07 | Đã xác nhận trên trình duyệt; ảnh ở `tmp/web_stage3_*` |
| REQ-DB-1 | TC-DB-01 | Chưa kiểm chứng độc lập |
| REQ-DB-2 | TC-DB-02 | Chưa kiểm chứng độc lập |
| NFR-1 | TC-NFR-01 | Có test worker hết thời hạn |
| NFR-2 | TC-NFR-02 | Có test đọc cấu hình `CDS_SO_O_TOI_DA` |
| NFR-3 | TC-NFR-03 | Chưa kiểm chứng độc lập |
| NFR-4 | TC-NFR-04 | Chưa kiểm chứng độc lập |
| NFR-6 | TC-NFR-06 | Có test ghi traceback |
| NFR-7 | TC-NFR-07 | Tải dở và dọn tệp tạm sau lỗi chưa kiểm chứng |
| NFR-9 | TC-AUTH-03, TC-NFR-09 | Chưa kiểm chứng độc lập |
| NFR-10 | TC-NFR-10 | Chưa kiểm chứng độc lập |
| NFR-11 | TC-NFR-11 | Chưa kiểm chứng độc lập |
| NFR-12 | TC-NFR-12, TC-CLI-05 | Chưa kiểm chứng đầy đủ |
| NFR-15 | TC-NFR-15 | Đã đo trên dữ liệu giả lập; chưa đạt ngưỡng, dữ liệu thực địa chưa kiểm chứng |
| NFR-16 | TC-NFR-16 | Windows 92 passed, 0 skipped; Linux chưa kiểm chứng |
| NFR-17 | TC-NFR-17 | Chưa kiểm chứng toàn trình |
| NFR-19 | TC-AUTH-04 | Chưa kiểm chứng tại đây |
| OTH-1 | TC-CLI-01 | Chưa kiểm chứng |
| OTH-2 | TC-CLI-02 | Chưa kiểm chứng |
| OTH-3 | TC-CLI-03 | Chưa kiểm chứng |
| OTH-4 | TC-CLI-04 | Chưa kiểm chứng trong tài liệu này |
| OTH-5 | TC-CLI-05 | Chưa kiểm chứng đầy đủ |
| OTH-6 | TC-CLI-06 | Chưa kiểm chứng độc lập |
