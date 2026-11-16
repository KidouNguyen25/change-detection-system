# Hướng dẫn sử dụng hệ thống web

Tài liệu này hướng dẫn người dùng cuối thao tác trên giao diện web của hệ thống phát hiện biến động rừng ngập mặn và tán cây (phiên bản 1.0.0), bao gồm: đăng nhập, nạp khóa Google Earth Engine, tạo việc phân tích UAV / Flycam / Sentinel-2, đọc và tải kết quả, quản lý lưu trữ và xử lý các lỗi thường gặp.

---

## 1. Đăng nhập và điều hướng chính

1. Mở trình duyệt tới địa chỉ máy chủ (mặc định khi chạy Docker cục bộ là `http://localhost:8765`, hoặc cổng cấu hình `CDS_APP_PORT`).
2. Nhập **Tên đăng nhập** và **Mật khẩu** (do quản trị viên cấp) rồi bấm **Đăng nhập**.

![Màn hình đăng nhập](images/dang-nhap.png)

Sau khi đăng nhập, thanh điều hướng bên trái có 3 mục chính:
- **Việc** (`#/jobs`): xem danh sách việc, lọc, lưu hoặc xóa việc.
- **Phân tích** (`#/new`): tạo việc phân tích mới với 3 tab (`UAV, có tọa độ`, `Flycam, không tọa độ`, `Sentinel-2 (Vệ tinh)`).
- **Hồ sơ** (`#/profile`): đổi mật khẩu, nạp khóa Google Earth Engine và quản lý khóa API.

![Danh sách việc phân tích](images/danh-sach-viec.png)

---

## 2. Nạp khóa Google Earth Engine (chỉ cần cho Sentinel-2)

Các phân tích **UAV** và **Flycam** không cần khóa Earth Engine. Để chạy **Sentinel-2 (Vệ tinh)**:

1. Mở mục **Hồ sơ** (`#/profile`).
2. Tại phần **Google Earth Engine**, bấm **Choose File** ở ô *Tệp khóa JSON của tài khoản dịch vụ Google (service account)* và chọn tệp `.json` của bạn.
3. Kiểm tra thông tin `project_id` và `client_email` hiển thị xác nhận, sau đó bấm **Lưu khóa Earth Engine**.

![Cấu hình khóa Earth Engine tại trang Hồ sơ](images/ho-so-gee.png)

Xem hướng dẫn tạo tệp JSON Service Account chi tiết tại [Hướng dẫn cấu hình khóa Google Earth Engine](huong-dan-dang-nhap-gee.md).

---

## 3. Tạo việc phân tích mới

Hệ thống giữ trạng thái nhập liệu và tiến độ gửi việc ngay cả khi bạn chuyển qua lại giữa các tab trong mục **Phân tích**.

### 3.1. Phân tích UAV (ảnh có tọa độ GeoTIFF)

1. Vào **Phân tích → UAV, có tọa độ** (`#/new`).
2. Chọn 2 tệp GeoTIFF có hệ tọa độ địa lý: **Ảnh trước** và **Ảnh sau** (ví dụ `du-lieu-mau/uav/before.tif` và `after.tif`).
3. Điền thông tin việc: **Tên việc**, **Khu vực**, chọn **Tỉnh / Thành phố** và **Quận / Huyện**, **Ngày chụp ảnh trước / sau** (định dạng `YYYY-MM-DD`), **Ngưỡng diện tích tối thiểu (m²)**, ghi chú nếu có.
4. Bấm gửi để tải ảnh lên và đưa việc vào hàng đợi xử lý.

![Biểu mẫu tạo việc UAV](images/phan-tich-uav.png)

### 3.2. Phân tích Flycam (ảnh chụp xiên không tọa độ)

1. Vào **Phân tích → Flycam, không tọa độ** (`#/new/flycam`).
2. Chọn hoặc kéo-thả một hoặc nhiều ảnh **JPEG / PNG / TIFF** (ví dụ các ảnh trong `du-lieu-mau/flycam/`). Có thể đặt tên riêng cho từng ảnh.
3. Điều chỉnh **Ngưỡng vùng tối thiểu (pixel)** và thông tin mô tả việc.
4. Bấm gửi để hệ thống nhận diện vùng phủ xanh và đếm khung bao tán theo pixel.

![Biểu mẫu tạo việc Flycam](images/phan-tich-flycam.png)

### 3.3. Phân tích Sentinel-2 (vệ tinh trên Google Earth Engine)

1. Vào **Phân tích → Sentinel-2 (Vệ tinh)** (`#/new/sentinel2`).
2. Nhập **Tên việc** và **Khu vực**.
3. Ranh vùng nghiên cứu: Mặc định hệ thống cố định theo toàn bộ ranh `Ranh_RNM_TB` (33.742 ha) của đề tài và hiển thị đường ranh trên bản đồ xem trước (người dùng không cần vẽ hoặc nạp tệp AOI).
4. Chọn **Ngày phân tích mục tiêu (Năm nay)**, chọn cách xác định **Ngày kỳ trước** (**Tự động (hệ thống tìm cùng kỳ năm trước)** hoặc **Chọn ngày so sánh** rồi nhập ngày trước ngày mục tiêu), chỉnh **Ngưỡng mây (%)** (mặc định `10%`), rồi bấm **Tìm cặp cảnh tối ưu** (hệ thống chỉ tìm cặp cảnh khi bấm nút này, không tự chạy khi đổi ngày):
   - Hệ thống tìm trong cửa sổ ±45 ngày quanh ngày chọn (mở thêm ±15 ngày nếu không có cảnh đạt), với tiêu chí: mây trong ranh ≤ ngưỡng (mặc định 10%), độ phủ ranh ≥ 90%, độ mù B4 lõi rừng ≤ 0.025, và điều kiện triều xuống (đang rút hoặc phân vị ≤ 30%). Tỷ lệ điểm mẫu sạch được hiển thị để người dùng theo dõi chất lượng.
   - Cảnh năm nay được chọn là cảnh gần ngày mục tiêu nhất; cảnh năm trước ưu tiên mực triều gần cảnh năm nay nhất để hạn chế sai lệch diện tích bãi bùn/mặt nước. Nếu độ chênh triều vượt 0.3 m, hệ thống hiển thị cảnh báo kèm độ chênh.
5. Kiểm tra ảnh xem trước của cảnh trước/sau và bấm **Gửi tính toán** để tạo việc.

![Biểu mẫu tạo việc Sentinel-2](images/phan-tich-sentinel2.png)

---

## 4. Chạy thử nhanh bằng dữ liệu mẫu (CLI)

Kho mã nguồn cung cấp sẵn bộ dữ liệu mẫu giả lập tại `du-lieu-mau/` (không cần khóa Earth Engine) và script chạy thử `du-lieu-mau/run_sample_jobs.py`:

```bash
export CDS_URL=http://127.0.0.1:8765
export CDS_USERNAME=<ten-dang-nhap>
export CDS_PASSWORD=<mat-khau>
python du-lieu-mau/run_sample_jobs.py
```

Script tự động đăng nhập, tạo và chạy 1 việc **UAV** (`Mẫu UAV`) cùng 1 việc **Flycam** (`Mẫu Flycam`), chờ hoàn thành và in ra danh sách tệp kết quả.

---

## 5. Đọc kết quả và định dạng tải về

Bấm vào tên việc có trạng thái **Hoàn thành** trong danh sách để mở trang chi tiết (`#/jobs/<job_id>`).

### 5.1. Kết quả UAV
- **Xem trực quan:** chuyển đổi giữa **Ảnh trước** và **Ảnh sau**, kéo thanh trượt **Độ mờ lớp** để đối chiếu lớp biến động (Tăng cây, Mất cây, Thay đổi trên tán cũ), phóng to/thu nhỏ bản đồ.
- **Thống kê:** bảng diện tích theo từng lớp tính bằng `m²` và `ha`.

![Kết quả phân tích UAV](images/ket-qua-uav.png)

- **Tệp tải về:**
  - `ket_qua.zip`: gói đầy đủ chứa Shapefile (`bien_dong.shp`, `.shx`, `.dbf`, `.prj`, `.cpg`), ảnh GeoTIFF lớp biến động (`lop_bien_dong.tif`), bản đồ PNG/PDF và báo cáo.
  - `ban_do_bien_dong.png`: bản đồ biến động tổng hợp.
  - `bao_cao.json`: báo cáo số liệu dạng JSON.
  - `dien_tich.csv`: bảng tổng hợp diện tích theo lớp.
  - `danh_sach_vung.csv`: danh sách từng vùng biến động.

### 5.2. Kết quả Flycam
- **Xem trực quan:** chọn từng ảnh để xem vùng phủ xanh (màu xanh lá) và khung bao tán (khung đỏ), phóng to/thu nhỏ. Lưu ý số liệu Flycam tính theo tỷ lệ và đơn vị **pixel**, không quy đổi ra mét vuông hay hecta.

![Kết quả phân tích Flycam](images/ket-qua-flycam.png)

- **Tệp tải về:**
  - `thong_ke.json`: thống kê tổng hợp toàn bộ ảnh.
  - `flycam_khung_bao.csv`: danh sách khung bao tán theo tọa độ pixel.
  - `flycam_khung_bao.zip` (hoặc `flycam_khung_bao.shp`): gói Shapefile tọa độ pixel kèm `flycam_khung_bao_README.txt`.
  - Theo từng ảnh: ảnh kết quả `<tên>.png` và khung bao `<tên>.json`.

### 5.3. Kết quả Sentinel-2
- **Xem trực quan:** bản đồ tương tác Leaflet hiển thị đường ranh nghiên cứu cùng các vùng **Rừng tăng (dự báo)** và **Rừng mất (dự báo)**, kèm khung cảnh báo triều (nếu là cặp dự phòng) và lưu ý giới hạn mô hình Random Forest. Hệ thống phân loại trực tiếp theo mô hình Random Forest của đề tài (lớp 0 = rừng, các lớp khác = không rừng), chỉ thống kê hai lớp tăng và giảm diện tích (không có lớp rừng ổn định); số liệu hiển thị trên giao diện và trong tệp tải về là đồng nhất một bộ số.

![Kết quả phân tích Sentinel-2 (dự báo)](images/ket-qua-sentinel2.png)

- **Tệp tải về:**
  - `s2_bien_dong.png`, `s2_truoc.png`, `s2_sau.png`: ảnh xem trước bản đồ biến động dự báo và hai cảnh trước/sau.
  - `s2_truy_van.json`: thông số truy vấn (ngày mục tiêu, ngày so sánh nếu có, AOI, ngưỡng mây, `scene_id`, mực triều và phân vị triều).
  - `s2_thong_ke.json`, `s2_thong_ke.csv`: bảng thống kê diện tích tăng, giảm dự báo, số lượng mảng biến động (`gain_count`, `loss_count`, `feature_count`) và tỷ lệ pixel hợp lệ. Diện tích tính theo các mảng vector đã lọc nhiễu ≥ 0.3 ha.
  - `s2_vung_bien_dong.csv`, `s2_vung_bien_dong.txt`, `s2_vung_bien_dong.gpkg`, `s2_vung_bien_dong.shp`, `s2_vung_bien_dong.kml`, `s2_vung_bien_dong.kmz`: dữ liệu vector các mảng biến động dự báo ở nhiều định dạng GIS.

---

## 6. Chính sách lưu việc (7 ngày và 30 ngày)

Mỗi việc sau khi **Hoàn thành** có thời hạn lưu trữ tự động để kiểm soát dung lượng máy chủ:

- **Chưa lưu (mặc định):** kết quả được giữ **7 ngày** kể từ thời điểm hoàn thành, sau đó hệ thống tự động dọn.
- **Lưu (`Lưu`):** bấm **Lưu** ở danh sách việc hoặc trang chi tiết để gia hạn lưu giữ lên **30 ngày** (hiển thị nhãn **Đã lưu**). Có thể bấm **Bỏ lưu** để đưa lại về hạn 7 ngày.
- **Xóa (`Xóa`):** bấm **Xóa** để ẩn việc khỏi danh sách ngay lập tức (không thực hiện được khi việc đang ở trạng thái đang chạy). Dữ liệu được giữ trên máy chủ thêm **7 ngày** trước khi bị xóa hẳn khỏi đĩa và cơ sở dữ liệu.

---

## 7. Lỗi thường gặp và cách xử lý

| Mã / Tình huống | Thông báo trên giao diện | Nguyên nhân & Cách xử lý |
|---|---|---|
| **HTTP 401** | `Sai tên đăng nhập hoặc mật khẩu.` hoặc tự quay về `#/login` | Sai thông tin đăng nhập hoặc phiên làm việc đã hết hạn. Kiểm tra lại tài khoản hoặc đăng nhập lại. |
| **HTTP 409** (Sentinel-2) | `Khóa Earth Engine đã lưu không còn đọc được. Vào Hồ sơ và tải lại tệp JSON khóa.` | Khóa mã hóa trên máy chủ thay đổi hoặc khóa lưu bị lỗi. Bấm **Mở Hồ sơ để tải lại khóa** để nạp lại tệp `.json`. |
| **HTTP 422** (Sentinel-2) | Không tìm được cặp cảnh đạt ngưỡng mây / độ phủ | Không có cảnh nào đủ sạch trong cửa sổ ±60 ngày. Thử tăng **Ngưỡng mây (%)** hoặc chọn ngày mục tiêu khác. |
| **HTTP 507** | Máy chủ không đủ dung lượng trống (dưới 3 GB) | Ổ đĩa máy chủ còn dưới 3 GB trống nên hệ thống chặn tạo việc mới. Xóa bớt việc cũ hoặc báo quản trị viên giải phóng dung lượng. |
| **Trang chi tiết việc** | Không mở được kết quả sau khi hoàn thành | Kiểm tra lại trạng thái việc trong `#/jobs`; nếu việc báo **Thất bại**, đọc thông báo lỗi chi tiết hoặc kiểm tra định dạng ảnh/hệ tọa độ đầu vào (UAV yêu cầu GeoTIFF có CRS). |
