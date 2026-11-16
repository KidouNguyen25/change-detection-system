# Báo cáo Thuật toán Hệ thống Phát hiện Biến động (Change Detection System - CDS)

**Phiên bản hệ thống:** 1.0.13  
**Phạm vi:** Trình bày các phân hệ phân tích đang hoạt động trên giao diện Web (`web/`) và cách thức thực thi thuật toán tương ứng trong `cds/`.

---

## 1. Tổng quan luồng xử lý trên Web

Giao diện Web cung cấp 3 chức năng phân tích tại mục **Phân tích mới**:

| Tab trên Web | Loại việc (`job_type`) | Đầu vào trên Web | Gói thuật toán thực thi |
|---|---|---|---|
| **UAV, có tọa độ** | `uav` | 2 ảnh GeoTIFF RGB (`.tif`, `.tiff`) trước & sau, diện tích tối thiểu (`min_area_m2`, mặc định `50`) | `cds/algorithm/` |
| **Flycam, không tọa độ** | `flycam` | 1 đến 100 ảnh RGB (`.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`), số pixel tối thiểu (`min_pixels`, mặc định `100`) | `cds/flycam/` |
| **Sentinel-2 (Vệ tinh)** | `sentinel2` | Ngày mục tiêu, ngưỡng mây, ranh nghiên cứu (hoặc ranh mặc định) & khóa Google Earth Engine | `cds/sentinel2/` |

Khi người dùng bấm gửi phân tích, API tạo việc và đưa vào hàng đợi PostgreSQL. Tiến trình `cds/worker.py` lấy việc và chạy thuật toán trong tiến trình con cô lập (`multiprocessing` chế độ `spawn`), cập nhật tiến độ theo thời gian thực lên giao diện Web.

---

## 2. Phân hệ 1: Phân tích ảnh UAV RGB có tọa độ

**Mã nguồn thực thi:** `cds/algorithm/thuat_toan.py`, `cds/algorithm/xuat_ket_qua.py` (`algorithm_version: 1.1`)

### 2.1. Đầu vào và chuẩn hóa trên Web
- Nhận cặp ảnh **Trước** (`before`) và **Sau** (`after`) định dạng GeoTIFF có hệ tọa độ (CRS) và phép biến đổi không gian hợp lệ, tối thiểu 3 băng màu.
- Tham số chính: `min_area_m2` (mặc định `50.0 m²`).
- Nếu ảnh dùng hệ tọa độ địa lý (độ) hoặc lưới bị xoay, hệ thống tự động nắn về lưới mét hướng bắc (UTM theo múi tại tâm ảnh). Ảnh 16-bit hoặc số thực được chuẩn hóa về thang `0–255` theo phân vị `99.8%`.

### 2.2. Các bước thuật toán
1. **Tạo lưới phân tích (`tao_luoi`):** Lấy phần giao giữa hai ảnh, căn theo lưới ảnh trước ở độ phân giải mục tiêu `0.25 m/pixel` (tối đa `16_000_000` ô; tự động nới kích thước ô nếu vượt ngưỡng; từ chối nếu nhỏ hơn `40 × 40` ô).
2. **Tổng hợp khối (`tong_hop_khoi`):** Gộp pixel gốc thành trung bình R, G, B, độ chói $Y$, $Y^2$ và tỷ lệ pixel hợp lệ. Nếu ảnh sau khác lưới/CRS, hệ thống tái chiếu về lưới phân tích. Yêu cầu mỗi ô có trên `99%` pixel hợp lệ và tối thiểu `1000` ô hợp lệ.
3. **Đăng ký hình học & bù lệch cục bộ (`dang_ky_hinh_hoc`, `truong_lech_cuc_bo`):**
   - Khớp dịch chuyển toàn cục bằng tương quan pha (phase correlation) trên vùng trung tâm tối đa `2048 × 2048` ô.
   - Đo lệch cục bộ trên khối `64 × 64` ô (bước `32` ô), loại bỏ nhiễu ngoại lai và nội suy trường dịch chuyển để căn chỉnh chính xác hai thời điểm.
4. **Chuẩn hóa bức xạ hai vòng:**
   - **Vòng 1:** Hồi quy tuyến tính bền (tối đa `400.000` ô, lặp tối đa 6 lần) để cân bằng độ sáng tổng thể.
   - **Vòng 2:** Sửa chênh lệch chiếu sáng cục bộ theo vùng bằng tỷ số log trên R, G, B, Y (sigma làm trơn `10.0 m`).
5. **Trích xuất đặc trưng (`dan_xuat`):** Chuyển sang không gian màu $L^*, a^*, b^*$, tính chỉ số độ xanh $g = \frac{2G - R - B}{R + G + B} \times 100$ và độ nhám từ phương sai cục bộ của $Y$.
6. **Phát hiện biến động & phân 4 lớp:**
   - Tính vector chênh lệch $(g, L^*, a^*, b^*, \text{độ nhám})$, làm trơn Gaussian ($\sigma = 0.7$ ô) và phân ngưỡng hai mức hysteresis ($k_{\text{thấp}} = 1.2$, $k_{\text{cao}} = 2.0$).
   - Đóng hình thái bán kính `2` ô, lấp lỗ nhỏ hơn `5.0 m²`, giữ các vùng có tỷ lệ thực vật $\ge 0.3$ và độ đổi xanh $\ge 1.0$.
   - Gán 4 lớp kết quả: **0** (Không đổi), **1** (Tăng cây), **2** (Mất cây), **3** (Thay đổi trên tán cũ).
7. **Lọc diện tích & xuất kết quả (`xuat_tat_ca`):** Loại bỏ vùng nhỏ hơn `min_area_m2`, gộp mảnh nhỏ lọt trong vùng lớn vào lớp lân cận (tối đa 8 vòng).

### 2.3. Kết quả trả về trên Web
- Xem trực tiếp ảnh trước/sau (`xem_anh_truoc.jpg`, `xem_anh_sau.jpg`), lớp phủ biến động (`xem_lop_phu.png`), bảng thống kê diện tích theo $\text{m}^2$ và $\text{ha}$.
- Tải về: `lop_bien_dong.tif`, `bien_dong.shp` (cùng `.shx`, `.dbf`, `.prj`, `.cpg`), `dien_tich.csv`, `danh_sach_vung.csv`, `bao_cao.json`, `bao_cao.html`, `ban_do_bien_dong.png`, `ban_do_bien_dong.pdf` và gói nén `ket_qua.zip`.

---

## 3. Phân hệ 2: Phân tích ảnh Flycam không tọa độ

**Mã nguồn thực thi:** `cds/flycam/phan_tich.py`

### 3.1. Đầu vào và giới hạn trên Web
- Nhận từ 1 đến 100 ảnh RGB (`.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`), cho phép đặt tên hiển thị cho từng ảnh.
- Tham số chính: `min_pixels` (mặc định `100` pixel).
- Ảnh vượt `100_000_000` pixel bị từ chối; ảnh có cạnh dài hơn `3000` pixel được thu nhỏ khi xử lý rồi quy đổi tọa độ hộp kết quả về kích thước ảnh gốc.

### 3.2. Các bước thuật toán
1. **Tách thảm thực vật (ExG + Otsu):**
   - Tính chỉ số Excess Green trên kênh màu chuẩn hóa:
     $$\text{ExG} = \frac{2G - R - B}{R + G + B}$$
   - Loại bỏ các pixel tối ở góc ống kính (độ sáng trung bình $\le 40$). Yêu cầu ảnh có tối thiểu `100` pixel hợp lệ.
   - Tự động chọn ngưỡng bằng thuật toán **Otsu**, đặt ngưỡng sàn `EXG_MIN = 0.03` để tránh nhận nhầm ảnh không có cây.
   - Mở hình thái bằng kernel `3 × 3` và loại bỏ các vùng xanh nhỏ hơn `min_pixels`.
2. **Tính bản đồ mật độ phủ xanh (`density_grid`):**
   - Chia ảnh thành lưới `32` cột (số hàng $\text{round}(32 \times \text{height} / \text{width})$), mỗi ô tính tỷ lệ pixel xanh trên số pixel hợp lệ (ô có dưới `50%` pixel hợp lệ trả `null`).
3. **Phát hiện và đếm tán cây vùng gần ống kính:**
   - Xét vùng gần ống kính từ `60%` chiều cao ảnh trở xuống (`NEAR_FROM = 0.6`).
   - Làm trơn bản đồ ExG bằng Gaussian ($\sigma = 0.007 \times \text{width}$), tìm cực đại cục bộ với khoảng cách tối thiểu $\max(2, \text{round}(0.011 \times \text{width}))$.
   - Dùng giải thuật **Watershed** để tách từng tán cây trong mặt nạ xanh, loại bỏ vùng nhỏ hơn `min_pixels` và tạo khung bao hình vuông quanh tâm tán.

### 3.3. Kết quả trả về trên Web
- Hiển thị tỷ lệ phủ xanh (%), số tán cây ước lượng ở vùng gần ống kính và ảnh ghép kết quả `<slug>.png` (nửa trái phủ mặt nạ xanh + khung bao tán + ranh vùng gần; nửa phải là heatmap mật độ).
- Tải về tệp dữ liệu từng ảnh (`<slug>.json`), thống kê tổng hợp (`thong_ke.json`), bảng khung bao (`flycam_khung_bao.csv`) và tệp GIS khung bao (`flycam_khung_bao.zip` / `.shp`).

---

## 4. Phân hệ 3: Phân tích ảnh vệ tinh Sentinel-2 (Google Earth Engine)

**Mã nguồn thực thi:** `cds/sentinel2/` (`pipeline.py`, `chon_canh.py`, `aoi_file.py`, `vector.py`)

### 4.1. Nguồn dữ liệu và chỉ số quang phổ
- Dữ liệu ảnh bề mặt: `COPERNICUS/S2_SR_HARMONIZED` (10 băng phổ: `B2`, `B3`, `B4`, `B5`, `B6`, `B7`, `B8`, `B8A`, `B11`, `B12`).
- Mặt nạ chất lượng mây: `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`.
- Tính 4 chỉ số quang phổ bổ sung: **MSAVI2**, **MNDWI** $= \frac{B3 - B11}{B3 + B11}$, **NDRE** $= \frac{B8A - B5}{B8A + B5}$ và **EVI2** $= 2.5 \times \frac{B8 - B4}{B8 + 2.4 \times B4 + 1.0}$.

### 4.2. Tìm cặp cảnh tối ưu theo mây và thủy triều
1. **Lọc mây và độ phủ:** Giữ pixel có chỉ số `cs_cdf >= 0.60`. Cảnh hợp lệ phải có tỷ lệ mây trong ranh nghiên cứu $\le 10.0\%$, độ phủ không gian $\ge 90.0\%$ và trung vị băng `B4` trên lõi rừng kín $\le 0.025$.
2. **Lọc thủy triều (Open-Meteo Marine API):**
   - Lấy mực nước triều (`sea_level_height_msl`) tại vùng biển Thái Thụy ($20.55^\circ\text{N}, 106.72^\circ\text{E}$), lưu đệm 6 giờ.
   - Tìm cảnh trong cửa sổ mùa $\pm 45$ ngày (mở rộng tối đa $\pm 60$ ngày nếu thiếu cảnh) đáp ứng điều kiện **triều xuống** (tốc độ rút $\le -0.02\text{ m/h}$ hoặc phân vị $\le 30.0\%$).
   - Ưu tiên cặp cảnh giữa hai năm có độ chênh mực triều nhỏ nhất (cảnh báo nếu chênh vượt `0.3 m`).

### 4.3. Phân loại rừng ngập mặn và tính biến động
1. **Phân loại rừng / không rừng:** nạp mô hình Random Forest của thầy từ asset Earth Engine (`rf_rnm_S2_20260114_trieuthap_v2`, 500 cây, 14 đặc trưng: 10 băng phổ và 4 chỉ số trên). Mô hình cho lớp 0 (rừng ngập mặn), 1 (nước), 2 (bùn / đất trống), 3 (thực vật khác); hệ thống coi lớp 0 là rừng, còn lại là không rừng. Không có xác suất hay độ tin cậy. Nếu khóa Earth Engine chưa có quyền đọc asset, hệ thống huấn luyện lại cùng cấu hình từ `mau_huanluyen_nguong70_v2.geojson` và ghi cảnh báo.
   - Mỗi kỳ có thể ghép tối đa 3 cảnh: cảnh ưu tiên làm nền, pixel mây của cảnh nền được lấp bằng cảnh kế tiếp; chỉ so sánh trên vùng chung có dữ liệu ở cả hai kỳ.
   - Chế độ tái hiện: người dùng nhập danh sách cảnh cụ thể cho mỗi kỳ để lặp lại một phép tính, thay vì để hệ thống tự chọn cảnh.
2. **Tính biến động & xuất kết quả:**
   - Tổng hợp 2 lớp: **Tăng diện tích rừng (Gain)** và **Mất diện tích rừng (Loss)**.
   - Vector hóa và chuyển từ `EPSG:4326` sang **UTM Zone 48N (`EPSG:32648`)**, lọc bỏ các đa giác nhỏ hơn `0.1 ha` ($1000\text{ m}^2$).
   - Kết quả hiển thị trực tiếp trên bản đồ Web kèm bảng thống kê (`gain_ha`, `loss_ha`, `gain_count`, `loss_count`) và tải về qua `s2_thong_ke.json`, `s2_thong_ke.csv`, `s2_bien_dong.geojson`, `s2_vung_bien_dong.*`.

---

## 5. Chức năng quản lý trên Web

- **Tài khoản:** đăng nhập bằng tên và mật khẩu, đổi mật khẩu trong Hồ sơ. Quản trị viên tạo tài khoản. Khóa Earth Engine của mỗi người được mã hóa và lưu theo tài khoản; chỉ phân hệ Sentinel-2 cần khóa này.
- **Hàng đợi và tiến độ:** việc được xếp hàng trong PostgreSQL, worker chạy từng việc và cập nhật phần trăm tiến độ lên giao diện.
- **Lưu và xóa kết quả:** kết quả chưa lưu tự hết hạn sau 7 ngày kể từ lúc xong; bấm "Lưu" giữ 30 ngày; bấm "Xóa" ẩn khỏi danh sách và xóa hẳn sau 7 ngày. Khi ổ đĩa trống dưới 3 GB, hệ thống từ chối việc mới.
- **Xuất tệp:** mỗi phân hệ tải về các định dạng đã liệt kê ở mục 2.3, 3.3 và 4.3.
