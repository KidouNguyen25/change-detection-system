# Việc cần làm tiếp

Danh sách dựa trên hạn chế đã biết ([rui-ro-va-han-che.md](rui-ro-va-han-che.md)) và trạng thái sản phẩm. Chưa có việc nào bên dưới được cam kết hay thực hiện.

## Giải thuật và kiểm chứng

1. Kiểm chứng tiêu chuẩn triều (phân vị ≤ 30 trên ±60 ngày) bằng số liệu trạm triều thực địa. Hiện dùng mô hình triều dự báo, chưa hiệu chỉnh.
2. Kiểm chứng kết quả phân loại và diện tích biến động trên dữ liệu thực địa. Mọi thay đổi hiện chỉ là thay đổi nhãn phân loại biểu kiến.
3. Cân nhắc đầu ra xác suất (0 đến 1) thay cho nhãn cứng ở chức năng Sentinel-2.
4. Xác nhận định nghĩa "lõi rừng kín" với nhóm nghiên cứu cho các cảnh biên.
5. Đánh giá thêm cặp cảnh khác mùa khi không có cặp triều thấp sạch giữa hai năm (hệ thống đang gợi ý cặp gần nhất kèm cảnh báo).

## Sản phẩm

6. Nút khôi phục việc đã Xóa trên giao diện (hiện chỉ quản trị viên khôi phục được trong 7 ngày).
7. Cấu hình đường dẫn asset Earth Engine qua biến môi trường thay vì hằng số trong mã.
8. Sửa thông báo log khi khởi động lại container: in "tạo tài khoản thất bại" dù tài khoản đã tồn tại.
9. Kiểm chứng dựng từ đầu trên Linux và dựng lần đầu không có bộ nhớ đệm Docker.
10. Kiểm tra truy cập (accessibility) và hiển thị trên màn hình nhỏ cho bảng danh sách việc.
