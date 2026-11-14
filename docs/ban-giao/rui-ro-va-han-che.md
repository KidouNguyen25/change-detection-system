# Báo cáo rủi ro và các hạn chế kỹ thuật đã biết

Tài liệu ghi nhận các rủi ro kỹ thuật, phạm vi giới hạn của giải thuật và những lưu ý vận hành quan trọng khi bàn giao hệ thống Change Detection System (CDS) phiên bản **1.0.0**.

---

## 1. Giới hạn về mô hình thủy triều và dữ liệu hải văn

1. **Mô hình triều chưa được kiểm chứng bằng trạm đo thực địa:**
   - Dữ liệu mực nước triều trong phân hệ phân tích Sentinel-2 được truy vấn từ API mô hình hải văn toàn cầu **Open-Meteo Marine**.
   - Đây là mô hình tính toán mô phỏng toán học, không phải số liệu đo đạc thực tế từ trạm khí tượng thủy văn ven biển tại địa phương. Do đó, thời điểm đỉnh triều và chân triều thực tế tại vùng bãi bồi ven biển có thể có độ lệch pha và chênh lệch độ cao nước do ảnh hưởng của địa hình đáy biển, luồng lạch cục bộ và gió mùa.
2. **Khó khăn trong việc tìm cặp cảnh triều thấp sạch mây giữa hai năm:**
   - Tại vùng ven biển nhiệt đới ẩm, việc tìm kiếm đồng thời hai cảnh Sentinel-2 vừa đạt tiêu chuẩn sạch mây (độ che phủ mây thấp), vừa trùng vào chu kỳ triều rút sâu (triều phân vị $\le 30$) tại cùng một khoảng thời gian trong năm là một thách thức lớn.
   - Khi không tìm thấy cặp cảnh lý tưởng, hệ thống buộc phải nới rộng cửa sổ tìm kiếm ($\pm 60$ ngày) hoặc đề xuất cặp cảnh gần nhất kèm cảnh báo kỹ thuật. Người dùng cần kiểm tra kỹ ảnh xem trước để tránh nhầm lẫn giữa biến động thảm thực vật thật và hiện tượng ngập triều làm chìm tán cây.

---

## 2. Bản chất của kết quả phân tích biến động

1. **Thay đổi phát hiện là biến động nhãn biểu kiến (Apparent Surface Change):**
   - Mọi kết quả phân lớp biến động (tăng thực vật, mất thực vật, thay đổi trên tán) đều dựa trên sự biến thiên của phản xạ quang phổ và kết cấu điểm ảnh giữa hai thời điểm chụp.
   - Đây là sự thay đổi biểu kiến ghi nhận từ cảm biến quang học từ xa; hệ thống cung cấp dữ liệu hỗ trợ phát hiện sớm và định hướng kiểm tra, **không thay thế hoàn toàn công tác khảo sát, đo đạc trắc địa và xác minh thực địa**.
2. **Sai số do điều kiện khí quyển và góc chiếu sáng:**
   - Sự khác biệt về độ ẩm không khí, góc chiếu mặt trời giữa mùa khô và mùa mưa, hoặc hiện tượng bóng mây/bóng địa hình có thể gây ra các biến động giả ở quy mô nhỏ. Hệ thống đã tích hợp các bộ lọc hình thái học và diện tích tối thiểu, tuy nhiên người dùng vẫn nên kết hợp kiểm tra ảnh xem trước trực quan.

---

## 3. Quản lý khóa Google Earth Engine cá nhân hóa

1. **Cơ chế tự chủ khóa:**
   - Hệ thống được thiết kế theo mô hình mỗi người dùng tự quản lý và nạp khóa Service Account Google Earth Engine của riêng mình.
   - Hệ thống đảm bảo an toàn tuyệt đối cho khóa (mã hóa đối xứng Fernet hai tầng với khóa con suy dẫn qua HKDF, chỉ giải mã trong bộ nhớ tiến trình Worker và không ghi xuống đĩa).
2. **Trách nhiệm hạn mức và dự án Google Cloud:**
   - Quản trị viên và người dùng tự chịu trách nhiệm về hạn mức tính toán (quota), chi phí tài nguyên (nếu có) và tính hợp lệ của tài khoản Google Cloud Project của mình. Hệ thống sẽ báo lỗi `503 Service Unavailable` hoặc thông báo lỗi từ phía Google nếu tài khoản bị khóa, hết quota hoặc chưa kích hoạt Earth Engine API.

---

## 4. Yêu cầu an toàn thông tin khi bàn giao hạ tầng mới

Khi tiếp nhận mã nguồn và triển khai hệ thống trên máy chủ hoặc môi trường vận hành mới, quản trị viên **bắt buộc phải thực hiện các bước sau**:

1. **Thay đổi toàn bộ mật khẩu mặc định:**
   - Thay đổi mật khẩu tài khoản quản trị hệ thống (`CDS_ADMIN_PASSWORD`).
   - Đặt mật khẩu cơ sở dữ liệu PostgreSQL/PostGIS mạnh và độc lập cho môi trường sản xuất.
2. **Khởi tạo khóa chủ mã hóa mới (`CDS_SECRETS_KEY`):**
   - Sinh một chuỗi khóa master Fernet 32-byte ngẫu nhiên hoàn toàn mới cho máy chủ mới. Tuyệt đối không dùng lại khóa thử nghiệm.
3. **Kích hoạt kết nối bảo mật HTTPS:**
   - Trước khi đưa hệ thống vào phục vụ người dùng qua mạng nội bộ hoặc Internet, bắt buộc phải cấu hình Reverse Proxy (Caddy, Nginx hoặc IIS) với chứng chỉ số TLS hợp lệ.
   - Không được mở cổng ứng dụng trực tiếp (`8765`) hay cổng CSDL (`5432`) ra Internet.
4. **Vệ sinh tài khoản và dữ liệu thử:**
   - Xóa bỏ toàn bộ các tài khoản thử nghiệm và các công việc phân tích mẫu tạo ra trong quá trình kiểm thử trước khi bàn giao đưa vào khai thác chính thức.
