# Chức năng trên giao diện web (phiên bản 1.0.0)

Tài liệu này tổng hợp các chức năng hiện có trong mã nguồn giao diện `web/` của hệ thống phát hiện biến động rừng ngập mặn và tán cây phiên bản 1.0.0.

---

## 1. Đăng nhập và phiên làm việc (`#/login`)

| Chức năng | Trạng thái |
|---|---|
| Đăng nhập bằng tên tài khoản và mật khẩu; thông báo lỗi khi sai thông tin | Đã có |
| Nền trang đăng nhập kết hợp ảnh cảnh quan Thái Bình (biển Đồng Châu) và quả địa cầu 3D (`globe.gl`) chạy offline | Đã có |
| Đăng xuất và tự chuyển về màn hình đăng nhập khi phiên hết hạn | Đã có |
| Tự đăng ký hoặc quên mật khẩu qua email | Không có (tài khoản do quản trị viên tạo qua CLI `cds create-user`) |

---

## 2. Danh sách việc (`#/jobs`)

| Chức năng | Trạng thái |
|---|---|
| Xem danh sách việc: tên việc, loại (`UAV`, `Flycam`, `Sentinel-2`), trạng thái, khu vực, ngày tạo, người tạo | Đã có |
| Bộ lọc theo tên việc, trạng thái, loại phân tích và chỉ xem **Việc của tôi** | Đã có |
| Lưu việc (`Lưu` — giữ 30 ngày) và bỏ lưu (`Bỏ lưu` — chuyển về hạn 7 ngày), hiển thị nhãn **Đã lưu** và thời điểm hết hạn xóa | Đã có |
| Lưu trữ việc (`Lưu trữ` — ẩn khỏi danh sách ngay và xóa hẳn sau 7 ngày) | Đã có |
| Nút tạo việc mới (**Phân tích mới**) | Đã có |

---

## 3. Phân tích mới (`#/new`)

Giao diện giữ trạng thái nhập liệu và tiến độ chạy nền khi chuyển qua lại giữa các tab phân tích.

### Tab UAV, có tọa độ (`#/new`)

| Chức năng | Trạng thái |
|---|---|
| Tải lên 2 ảnh GeoTIFF trước và sau (`before.tif`, `after.tif`), hiển thị tiến độ tải | Đã có |
| Chọn **Tỉnh / Thành phố** và **Quận / Huyện** từ danh mục 63 tỉnh thành và 696 quận huyện (`/api/regions/*`) | Đã có |
| Nhập tên việc, khu vực, ngày chụp trước/sau (có kiểm tra định dạng ngày), người làm, đơn vị, ghi chú, ngưỡng diện tích tối thiểu (m²) | Đã có |

### Tab Flycam, không tọa độ (`#/new/flycam`)

| Chức năng | Trạng thái |
|---|---|
| Chọn hoặc kéo-thả nhiều ảnh JPEG/PNG/TIFF, đặt tên từng ảnh, hiển thị tiến độ tải | Đã có |
| Nhập ngưỡng vùng tối thiểu (pixel), tên việc, khu vực, người làm, đơn vị, ghi chú | Đã có |

### Tab Sentinel-2, Vệ tinh (`#/new/sentinel2`)

| Chức năng | Trạng thái |
|---|---|
| Xác định vùng nghiên cứu (AOI): tải tệp (Shapefile `.zip`, KML, KMZ, GeoJSON), dán GeoJSON, hoặc dùng ranh mặc định Thái Thụy, có bản đồ Leaflet xem trước AOI và tính diện tích (ha) | Đã có |
| Tìm cặp cảnh tối ưu tự động theo ngày mục tiêu và ngưỡng mây (%) trong cửa sổ ±60 ngày, kèm ảnh xem trước cảnh trước/sau | Đã có |
| Chế độ dự phòng (fallback) khi không có cặp triều thấp (≤ 30%): trả cặp gần nhất kèm khung cảnh báo vàng và phân vị triều từng cảnh | Đã có |
| Chọn chế độ chỉ định cặp cảnh thủ công (tìm danh sách cảnh theo ngày) | Đã có |
| Báo lỗi rõ khi khóa Earth Engine chưa cấu hình hoặc không đọc được (**HTTP 409**) kèm nút **Mở Hồ sơ để tải lại khóa** | Đã có |

---

## 4. Chi tiết việc và kết quả (`#/jobs/<job_id>`)

| Loại việc | Chức năng xem và tải kết quả |
|---|---|
| **Chung** | Xem trạng thái, tiến độ, thông tin việc, trạng thái lưu (7 ngày / 30 ngày), nút **Lưu** / **Bỏ lưu** và **Lưu trữ** |
| **UAV** | Chuyển đổi ảnh trước/sau, thanh trượt **Độ mờ lớp** biến động, phóng to/thu nhỏ, bảng diện tích 4 lớp (m² và ha), tải `ket_qua.zip`, `ban_do_bien_dong.png`, `bao_cao.json`, `dien_tich.csv`, `danh_sach_vung.csv` |
| **Flycam** | Chuyển xem từng ảnh kết quả (vùng xanh lá + khung bao đỏ), phóng to/thu nhỏ, thống kê độ phủ xanh và số tán ước lượng, tải `thong_ke.json`, `flycam_khung_bao.csv`, `flycam_khung_bao.zip` (hoặc `.shp`), ảnh PNG và khung bao JSON từng ảnh |
| **Sentinel-2** | Bản đồ Leaflet hiển thị lớp biến động (Rừng tăng / Rừng mất), cảnh báo triều (nếu là cặp dự phòng), bảng thống kê diện tích, lưu ý giới hạn mô hình RF, tải `s2_bien_dong.png`, `s2_thong_ke.json`, `s2_truy_van.json`, `s2_thong_ke.csv`, `s2_vung_bien_dong.csv`, `s2_vung_bien_dong.gpkg`, `s2_vung_bien_dong.txt`, `s2_vung_bien_dong.shp`, `s2_vung_bien_dong.kml`, `s2_vung_bien_dong.kmz`, `s2_truoc.png`, `s2_sau.png` |

---

## 5. Hồ sơ cá nhân (`#/profile`)

| Chức năng | Trạng thái |
|---|---|
| Xem thông tin tài khoản (tên đăng nhập, tên hiển thị, vai trò, quyền) | Đã có |
| Đổi mật khẩu (bắt buộc đăng nhập lại sau khi đổi) | Đã có |
| Tải tệp JSON Service Account Google Earth Engine để lưu mã hóa riêng theo tài khoản, xem trạng thái (`Chưa cấu hình` / `Đã cấu hình` / `Không đọc được`), xóa khóa | Đã có |
| Tạo khóa API (hạn 30 / 90 / 365 ngày hoặc không hết hạn), hiển thị khóa một lần để sao chép, thu hồi khóa | Đã có |
