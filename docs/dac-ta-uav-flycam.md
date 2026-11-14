# Đặc tả chức năng Phân tích UAV và Flycam

Tài liệu này mô tả hành vi hiện có trong `cds/algorithm/thuat_toan.py`,
`cds/algorithm/xuat_ket_qua.py`, `cds/flycam/phan_tich.py`,
`cds/flycam/phat_hien.py`, `cds/worker.py` và các route việc trong `cds/app.py`.

## 1. Phạm vi chung

Hệ thống tạo một việc trong CSDL, nhận tệp vào thư mục việc, đưa việc vào hàng
đợi và chạy thuật toán trong tiến trình con. Hai loại việc trong tài liệu này là:

- `uav`: so sánh hai ảnh UAV RGB có tọa độ.
- `flycam`: phân tích một hoặc nhiều ảnh Flycam không có tọa độ.

### 1.1. Luồng UI, API và worker

1. Người dùng đăng nhập rồi gửi `POST /api/jobs` với `job_type`, `name`, `params`
   và `metadata`.
2. API kiểm tra tham số, dung lượng đĩa còn trống và tạo việc ở trạng thái
   `waiting_images`.
3. UI tải tệp qua `PUT /api/jobs/{job_id}/images/{role}`. Header bắt buộc là
   `Content-Length` và tên tệp nằm trong `X-File-Name`. Flycam có thêm
   `X-Image-Name` để đặt nhãn ảnh.
4. API đọc thử tệp bằng rasterio, yêu cầu ít nhất ba băng, sau đó đổi tên tệp
   tạm thành tệp đầu vào chính thức.
5. UI gọi `POST /api/jobs/{job_id}/submit`. API đổi trạng thái sang `queued`.
6. Worker lấy việc theo thứ tự `queued_at`, đổi sang `running`, cập nhật
   `progress` và `step`, rồi tạo tiến trình con bằng multiprocessing `spawn`.
7. Tiến trình con gửi các bản tin `progress`, `done` hoặc `error` qua queue.
   Worker lưu kết quả vào CSDL và đổi trạng thái thành `done` hoặc `failed`.
8. UI đọc `GET /api/jobs/{job_id}`. Khi `detail=true` nội dung `result` và
   danh sách tệp được trả về. Tệp tải qua
   `GET /api/jobs/{job_id}/files/{name}`.

Trạng thái việc: `waiting_images`, `submitted`, `queued`, `running`, `done`,
`failed`. Worker giới hạn thời gian 120 phút (`JOB_TIMEOUT_SECONDS`). Khi việc
thành công, worker xóa thư mục `in` chứa ảnh gốc. Việc đã lưu trữ được giữ bảy
ngày (`ARCHIVE_DAYS`) trước khi xóa dữ liệu và bản ghi.

Giới hạn chung:

- Dung lượng mỗi request tải tệp tối đa 4 GB (`MAX_UPLOAD`).
- API yêu cầu máy còn ít nhất 3 GB trống trước khi nhận việc.
- Lỗi không dự kiến trong tiến trình con trả thông báo an toàn
  `Không xử lý được ảnh. Vui lòng kiểm tra lại dữ liệu.`; traceback chỉ ghi log.

## 2. Phân tích UAV

### 2.1. Mục đích

Phát hiện biến động tán cây từ cặp ảnh UAV RGB trước và sau. Kết quả ở dạng
raster lớp, vùng đa giác, bảng diện tích, ảnh xem và bản đồ. Thuật toán không
dùng QGIS hoặc GDAL Python API.

### 2.2. Input và giới hạn

UI UAV chỉ nhận `.tif` hoặc `.tiff`. API dùng hai vai trò `before` và `after`.
Mỗi ảnh phải thỏa các điều kiện sau:

- Mở được bằng rasterio.
- Có ít nhất ba băng màu.
- Có CRS và transform khác `Affine.identity()`.
- Có phần chồng lấp với ảnh còn lại.

API nhận `params.min_area_m2`; giá trị mặc định là `50.0`. Giá trị phải là số
dương. `metadata` có thể chứa `area_name`, `province_id`, `district_id`,
`captured_before`, `captured_after`, `operator_name`, `organization` và `note`.

Ảnh có `ColorInterp.red`, `green`, `blue` được dùng đúng băng tương ứng. Nếu
không có thông tin này, ba băng đầu được dùng theo thứ tự R, G, B. Ảnh địa lý
theo đơn vị độ hoặc ảnh có lưới xoay được nắn thành lưới mét hướng bắc. CRS địa
lý được đổi sang UTM theo múi tại tâm ảnh. CRS phẳng giữ nguyên CRS và kích
thước pixel.

Ảnh `uint8` giữ thang 0–255. Ảnh 16 bit hoặc số thực được đổi thang theo phân
vị 99,8% của từng băng, đọc trên ảnh thu nhỏ tối đa 2048 cột.

### 2.3. Thuật toán từng bước

1. **Mở và chuẩn hóa ảnh.** `Anh` kiểm tra tệp, băng, CRS và transform; xác
   định khung ảnh, kích thước pixel và hệ số đổi thang.
2. **Tạo lưới phân tích.** `tao_luoi` lấy phần giao của hai khung, căn lưới
   theo ảnh trước và dùng độ phân giải mục tiêu `0.25 m`. Số ô mặc định tối đa
   là `16_000_000`, có thể đổi bằng `CDS_SO_O_TOI_DA`; khi vượt giới hạn,
   kích thước ô được tăng tự động. Lưới nhỏ hơn `40 x 40` ô bị từ chối.
3. **Tổng hợp khối.** `tong_hop_khoi` đọc theo cửa sổ, gộp pixel gốc thành
   trung bình R, G, B, Y, Y² và tỷ lệ pixel hợp lệ. Ảnh sau được đọc trực tiếp
   nếu cùng lưới; nếu khác lưới hoặc khác CRS, ảnh được gộp rồi reproject về
   lưới phân tích. Chênh lệch độ phân giải quá lớn bị từ chối.
4. **Kiểm tra dữ liệu chồng lấp.** Mỗi ô phải có trên `99%` pixel hợp lệ ở cả
   hai ảnh. Tổng số ô hợp lệ phải đạt ít nhất `1000`.
5. **Đăng ký hình học.** `dang_ky_hinh_hoc` dùng tương quan pha trên vùng giữa
   ảnh, tối đa `2048 x 2048` ô. Dịch chuyển chỉ áp dụng khi đáp ứng: phản hồi
   tương quan ít nhất `0.05`, độ dịch lớn hơn `0.1` ô và nhỏ hơn một phần tư
   kích thước vùng.
6. **Bù lệch cục bộ.** `truong_lech_cuc_bo` đo tương quan trên khối `64 x 64`
   ô, bước `32` ô. Khối cần ít nhất `90%` dữ liệu hợp lệ, phản hồi ít nhất
   `0.05`, độ lệch nhỏ hơn `3` ô. Các lệch khác lân cận quá `0.5` ô bị loại;
   trường còn lại được làm trơn và nội suy.
7. **Chuẩn hóa bức xạ.** Hồi quy tuyến tính bền trên tối đa `400000` ô, lặp
   tối đa sáu lần, loại phần dư vượt `2.5 * max(1.4826 * MAD, 0.5)`. Sau đó
   sửa thay đổi sáng chậm theo vùng bằng tỷ số log R, G, B, Y; điều kiện màu
   dùng ngưỡng `0.06`, độ trơn mặc định `10 m`, hệ số sửa bị giới hạn trong
   `[-0.7, 0.7]` theo log.
8. **Tạo đặc trưng.** `dan_xuat` tạo L*, a*, b*, độ xanh
   `g = (2G - R - B) / (R + G + B) * 100` và độ nhám từ phương sai cục bộ Y.
9. **Phát hiện thay đổi.** Tính vector chênh lệch của g, L*, a*, b* và độ
   nhám. Làm trơn với sigma `0.7` ô rồi dùng hysteresis với ngưỡng thấp `1.2`
   và ngưỡng cao `2.0` lần mức nhiễu. Đóng hình thái bán kính `2` ô; giữ vùng
   có tỷ lệ thực vật ít nhất `0.3` và thay đổi độ xanh trung bình ít nhất `1.0`.
10. **Gán lớp.** Mã lớp nội bộ được ánh xạ như sau:
    - `0`: Không thay đổi.
    - `1`: Tăng cây.
    - `2`: Mất cây.
    - `3`: Thay đổi trên tán cũ.
    Mất cây yêu cầu có tán ở ảnh trước. Tăng cây yêu cầu có tán ở ảnh sau.
    Lớp 3 có thể tắt bằng `CDS_CLASS3_ENABLED=0`; khi tắt, lớp 3 được đưa về
    lớp 0.
11. **Lọc diện tích.** Thành phần liên thông 4 nhỏ hơn
    `min_area_m2 / pixel_area` bị bỏ. Mảnh nhỏ nằm trong vùng lớn được gộp vào
    lớp lân cận, tối đa tám vòng. Lỗ nhỏ hơn `5.0 m²` được lấp trong bước phát
    hiện.
12. **Xuất kết quả.** `xuat_tat_ca` ghi raster, đa giác, bảng, JSON, ảnh xem,
    bản đồ và gói ZIP vào thư mục `out`.

### 2.4. Bảng tham số UAV mặc định

Các giá trị dưới đây lấy trực tiếp từ `THAM_SO_MAC_DINH`. Chỉ
`dien_tich_toi_thieu_m2` nhận từ API; tham số này ghi đè bằng `min_area_m2`.

| Tham số | Giá trị | Vai trò |
|---|---:|---|
| `do_phan_giai_m` | `0.25` | Kích thước ô phân tích mong muốn (m) |
| `so_o_toi_da` | `16_000_000` | Giới hạn số ô; đổi bằng `CDS_SO_O_TOI_DA` |
| `dien_tich_toi_thieu_m2` | `50.0` | Diện tích thay đổi tối thiểu |
| `k_thap`, `k_cao` | `1.2`, `2.0` | Ngưỡng thấp/cao hysteresis |
| `lam_tron_o` | `0.7` | Sigma làm trơn vector thay đổi (ô) |
| `san_xanh`, `san_a`, `san_b`, `san_L` | `0.8`, `1.0`, `1.0`, `2.0` | Sàn nhiễu cho đặc trưng |
| `san_nham_ti_le` | `0.115` | Sàn nhiễu độ nhám theo độ lệch tán |
| `xanh_toi_thieu` | `1.0` | Độ xanh thay đổi tối thiểu |
| `ti_le_thuc_vat` | `0.3` | Tỷ lệ thực vật tối thiểu trong vùng |
| `ban_kinh_dong_o` | `2` | Bán kính đóng hình thái |
| `nguong_cat_vien` | `0.6` | Ngưỡng giữ viền thay đổi |
| `ban_kinh_vien_o` | `2` | Bán kính kiểm tra viền |
| `lo_toi_da_m2` | `5.0` | Lỗ nhỏ hơn giá trị này được lấp |
| `ban_kinh_dac_trung_o` | `3.5` | Sigma đặc trưng vùng |
| `nguong_nham_ti_le` | `0.385` | Tỷ lệ độ nhám dùng gán lớp |
| `nguong_z` | `0.5` | Ngưỡng thay đổi L* + b* |
| `bien_xanh` | `1.0` | Biên xác định có tán |
| `uu_the_vung` | `1.0` | Tỷ lệ ưu thế lớp trong vùng |
| `ban_kinh_dong_nhat_o` | `1.5` | Sigma lọc lớp cuối |
| `dang_ky` | `True` | Bật đăng ký hình học |
| `chuan_hoa` | `True` | Bật chuẩn hóa bức xạ hai vòng |
| `doi_xanh_lop3` | `2.5` | Độ xanh tối thiểu cho lớp 3 |
| `sigma_sang_m` | `10.0` | Sigma sửa sáng cục bộ (m) |

### 2.5. Output

`bao_cao.json` có các trường:

- `algorithm_version`: hiện tại `1.1`.
- `width`, `height`, `pixel_m`.
- `bounds`: khung kết quả theo WGS84.
- `areas`: bốn phần tử, mỗi phần tử có `class`, `class_name`, `area_m2`,
  `area_ha`.
- `total_area_m2`, `polygon_count`.

Các tệp kết quả UAV:

- `lop_bien_dong.tif`: raster một băng `uint8`, CRS và transform của lưới,
  NoData `255`, có bảng màu.
- `bien_dong.shp`, `.shx`, `.dbf`, `.prj`, `.cpg`: đa giác liên thông 4 của
  lớp 1–3. Trường SHP là `CLASS`, `CLASS_NAME`, `AREA_M2`.
- `change_polygons.gpkg`: tệp vector chuẩn GeoPackage OGC chứa đầy đủ các lớp
  đa giác biến động, hỗ trợ mở trực tiếp trên QGIS và ArcGIS.
- `dien_tich.csv`: `class`, `class_name`, `area_m2`, `area_ha`.
- `danh_sach_vung.csv`: `id`, `class`, `area_m2`, `centroid_lon`,
  `centroid_lat`.
- `bao_cao.json`: thống kê tổng hợp ở trên.
- `bao_cao_nhanh.pdf`: báo cáo kết quả tóm tắt trực quan định dạng PDF.
- `ban_do_bien_dong.png`: bản đồ nền ảnh sau, lớp màu, chú giải diện tích,
  thước tỷ lệ, mũi tên bắc, CRS và phiên bản thuật toán.
- `preview_matrix.png`: ảnh ma trận tổng hợp ảnh trước, ảnh sau và lớp phủ.
- `xem_anh_truoc.jpg`, `xem_anh_sau.jpg`: ảnh thu nhỏ để xem trên web.
- `xem_lop_phu.png`: lớp phủ RGBA trong suốt.
- `ket_qua.zip`: gồm SHP, GPKG, TIF, hai CSV, JSON, PDF và bản đồ PNG.

API trả `areas`, trạng thái, tiến độ, bước hiện tại, cảnh báo, metadata và danh
sách tệp. Ảnh trước/sau hiển thị bằng `xem_anh_truoc.jpg` và
`xem_anh_sau.jpg`; bộ chọn ảnh trên UI dùng `aria-pressed` để đổi ảnh đang xem.

### 2.6. Lỗi thường gặp

- Không mở được ảnh, thiếu băng, thiếu CRS hoặc transform chưa nắn.
- Hai ảnh không chồng lấp, phần giao nhỏ hơn `40 x 40` ô hoặc có dưới `1000`
  ô hợp lệ.
- CRS/lưới ảnh sau khác quá xa để đặt lên lưới ảnh trước.
- Ảnh có dữ liệu hợp lệ quá ít.
- Tiến trình vượt 120 phút.

Worker đặt `PROJ_LIB`, `PROJ_DATA` và `GDAL_DATA` theo gói rasterio trong tiến
trình con trước khi import thuật toán. Cách này tránh dùng nhầm `proj.db` của
PostGIS.

## 3. Phân tích Flycam

### 3.1. Mục đích

Phân tích phủ xanh, mật độ và tán cây trên ảnh Flycam không có tọa độ. Kết quả
không đổi thành diện tích và không đại diện cho số cây của toàn ảnh khi chạy
chế độ cổ điển.

### 3.2. Input và giới hạn

UI nhận nhiều ảnh `.jpg`, `.jpeg`, `.png`, `.tif` hoặc `.tiff`. API lưu ảnh theo
vai trò số `1` đến `100` (`MAX_FLYCAM_IMAGES=100`). Mỗi ảnh có tên hiển thị riêng
và `params.min_pixels`; mặc định `100`, phải là số dương.

`analyze_many` có thể dùng model ONNX nếu đặt `CDS_FLYCAM_MODEL`. Cấu hình model:

- `CDS_FLYCAM_CONF`, mặc định `0.25`.
- `CDS_FLYCAM_SCALES`, mặc định `1`.
- `CDS_FLYCAM_FLIP`, đặt `1` để suy luận thêm ảnh lật.
- `CDS_FLYCAM_THREADS`, số luồng ONNX Runtime.

Không đặt `CDS_FLYCAM_MODEL` thì dùng bộ phát hiện cổ điển. Model ONNX chạy CPU
qua `onnxruntime`.

### 3.3. Thuật toán từng bước

1. **Đọc ảnh.** OpenCV đọc BGR. Ảnh vượt `100_000_000` pixel bị từ chối.
   Ảnh có cạnh dài hơn `3000` pixel được thu nhỏ để xử lý; tọa độ khung kết
   quả được đổi lại theo kích thước ảnh gốc.
2. **Tách thực vật.** Đổi sang RGB và tính ExG
   `2G/(R+G+B) - R/(R+G+B) - B/(R+G+B)`. Pixel có độ sáng trung bình không
   quá `40` bị loại. Ngưỡng xanh là giá trị Otsu, nhưng không thấp hơn `0.03`
   (`EXG_MIN`). Mặt nạ xanh được mở hình thái bằng kernel `3 x 3`.
3. **Lọc vùng nhỏ và tính mật độ.** Thành phần xanh nhỏ hơn `min_pixels` sau
   quy đổi kích thước bị bỏ. `density_grid` có `32` cột; số hàng là
   `round(32 * height / width)`. Mỗi ô là tỷ lệ xanh trên pixel hợp lệ; ô có
   dưới `50%` pixel hợp lệ nhận `null`.
4. **Phát hiện tán cổ điển.** Chỉ xét vùng gần ống kính, bắt đầu từ `60%`
   chiều cao ảnh (`NEAR_FROM=0.6`). ExG được làm trơn Gaussian sigma
   `0.007 * width`; đỉnh dùng khoảng cách tối thiểu
   `max(2, round(0.011 * width))` và ngưỡng ExG đã tính. Watershed tách vùng.
   Vùng có diện tích ít hơn `min_pixels` bị bỏ. Hộp vuông quanh tâm có đường
   kính tương đương được đổi về tọa độ ảnh gốc.
5. **Phát hiện bằng model.** Ảnh được cắt thành ô `1024` pixel với chồng lấp
   `25%`. Khung chạm mép ô trong phạm vi `3` pixel bị bỏ, trừ khi đó là mép
   ảnh. Model trả hộp YOLO và điểm tin cậy; các hộp được gộp bằng NMS IoU
   `0.5`. Multi-scale và flip dùng đúng cấu hình môi trường.
6. **Tạo ảnh kết quả.** Nửa trái phủ mặt nạ xanh, hộp tán màu đỏ và đường vùng
   gần ống kính màu vàng. Nửa phải là ảnh xám phủ heatmap mật độ. Ảnh ghép có
   chiều rộng tối đa `2400` pixel.
7. **Ghi JSON.** Mỗi ảnh ghi một JSON; `analyze_many` ghi thêm thống kê toàn bộ
   ảnh. Ảnh lỗi không dừng các ảnh còn lại. Nếu tất cả ảnh lỗi, việc thất bại
   với lỗi đầu tiên.

### 3.4. Output

Với tên ảnh sau khi chuẩn hóa thành slug an toàn, mỗi ảnh có:

- `<slug>.png`: ảnh ghép kết quả.
- `<slug>.json`:
  - `name`, `width`, `height`.
  - `green_cover_pct`, `exg_threshold`, `density_grid`.
  - `near_zone.from_y`, `near_zone.crown_count`, `near_zone.note`.
  - `source`: `classical` hoặc `model`.
  - `boxes`: `[x_min, y_min, x_max, y_max]` theo ảnh gốc.
  - `box_format`.
  - Chế độ model thêm `scores` và `total_count`.

`thong_ke.json` có:

- `images`: mỗi phần tử có `name`, `file_base`, tên PNG/JSON, kích thước,
  `green_cover_pct`, `crown_count`, `source` và `error`.
- `failed`: số ảnh lỗi.
- `note`: ghi rõ giới hạn đếm vùng gần ống kính hoặc giới hạn model.

API cho phép tải tệp Flycam có tên khớp `[A-Za-z0-9_-]+\.(png|json)`. Kết quả
không có CRS, centroid hoặc diện tích.

### 3.5. Lỗi thường gặp

- Tệp không đọc được: dùng JPEG, PNG hoặc TIFF.
- Ảnh vượt `100_000_000` pixel.
- `min_pixels` không phải số dương.
- Ảnh quá tối hoặc không có nội dung: dưới `100` pixel hợp lệ.
- Tất cả ảnh thất bại: worker trả lỗi và không ghi trạng thái `done`.
- Model ONNX thiếu hoặc cấu hình sai: lỗi khởi tạo model được worker bắt và
  trả thông báo lỗi chung; kiểm tra `CDS_FLYCAM_MODEL` và các biến model.

## 4. Phân biệt UAV và Flycam

| Nội dung | UAV | Flycam |
|---|---|---|
| Input | Hai GeoTIFF RGB có CRS | Một hoặc nhiều ảnh RGB, không cần CRS |
| Tham số chính | `min_area_m2`, mặc định `50` | `min_pixels`, mặc định `100` |
| Kết quả | Lớp biến động, diện tích, đa giác, bản đồ | Phủ xanh, mật độ, hộp tán, JSON |
| Đơn vị | m², ha, tọa độ WGS84 | pixel ảnh; không đổi ra diện tích |
| Xóa input sau thành công | Có | Có |
| Tiến trình | Worker queue, tối đa 120 phút | Worker queue, tối đa 120 phút |

