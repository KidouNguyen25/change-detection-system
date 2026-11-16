# Đặc tả thuật toán phân tích ảnh vệ tinh Sentinel-2 (Google Earth Engine)

Tài liệu đặc tả chi tiết thuật toán lựa chọn cảnh ảnh, xử lý mây, mô hình triều, phân loại rừng ngập mặn và tính toán biến động bề mặt đất từ dữ liệu ảnh vệ tinh Sentinel-2 trong hệ thống Change Detection System (CDS) phiên bản **1.0.6**.

Toàn bộ thuật toán được hiện thực tại gói `cds/sentinel2/` và tương tác với nền tảng **Google Earth Engine (GEE)**.

---

## 1. Nguồn dữ liệu viễn thám và chỉ số quang phổ

### 1.1. Bộ sưu tập ảnh viễn thám
- **Bộ sưu tập ảnh bề mặt Sentinel-2:** `COPERNICUS/S2_SR_HARMONIZED` (Sentinel-2 Level-2A Surface Reflectance, đã hiệu chỉnh khí quyển).
- **Bộ dữ liệu đánh giá chất lượng mây:** `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` (Mô hình học máy Cloud Score+ đánh giá chất lượng quang học của Google).

### 1.2. Các băng phổ và chỉ số thực vật tính toán
Thuật toán sử dụng 10 băng phản xạ bề mặt cơ sở và 4 chỉ số quang phổ phái sinh:
- **Băng phổ cơ sở:**
  - Băng ánh sáng khả kiến: `B2` (Blue, 490 nm), `B3` (Green, 560 nm), `B4` (Red, 665 nm).
  - Băng rìa đỏ (Red Edge): `B5` (705 nm), `B6` (740 nm), `B7` (783 nm).
  - Băng cận hồng ngoại: `B8` (NIR, 842 nm), `B8A` (Narrow NIR, 865 nm).
  - Băng hồng ngoại sóng ngắn: `B11` (SWIR-1, 1610 nm), `B12` (SWIR-2, 2190 nm).
- **Các chỉ số quang phổ tính toán bổ sung:**
  - **MSAVI2** (Modified Soil Adjusted Vegetation Index 2): Tối ưu hóa phản xạ thực vật trên nền bùn lầy/đất ngập nước.
  - **MNDWI** (Modified Normalized Difference Water Index): Tách biệt rõ nét ranh giới mặt nước và bãi triều: $\frac{B3 - B11}{B3 + B11}$.
  - **NDRE** (Normalized Difference Red Edge Index): Đánh giá hàm lượng diệp lục và độ khép tán của rừng ngập mặn: $\frac{B8 - B5}{B8 + B5}$.
  - **EVI2** (Enhanced Vegetation Index 2): Chỉ số thực vật nâng cao kháng nhiễu khí quyển: $2.5 \times \frac{B8 - B4}{B8 + 2.4 \times B4 + 1.0}$.

---

## 2. Tiêu chuẩn lọc mây, độ mù và chất lượng điểm ảnh

Để đảm bảo không bị ảnh hưởng bởi mây, bóng mây và màng mây mỏng (cirrus), thuật toán sử dụng dải băng chất lượng `cs_cdf` từ **Cloud Score+**:
- **Ngưỡng điểm ảnh sạch mây:** `cs_cdf >= 0.60`. Các điểm ảnh có chỉ số nhỏ hơn 0.60 được coi là bị che phủ bởi mây hoặc bóng mây và bị che chắn (masking).
- **Ranh nghiên cứu mặc định:** Asset `projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/Ranh_RNM_TB` (33.742 ha). Người dùng không cần vẽ hay nạp AOI ngoài phạm vi này.
- **Tiêu chuẩn chất lượng cho một cảnh ảnh hợp lệ:**
  - Tỷ lệ mây tính trong ranh nghiên cứu: `MAX_AOI_CLOUD_PCT <= 10.0%`.
  - Tỷ lệ che phủ không gian của cảnh trên ranh nghiên cứu: `MIN_AOI_COVERAGE_PCT >= 90.0%` (tile 48QXH bao phủ 90,9% diện tích ranh nghiên cứu 30.678 ha / 33.742 ha).
  - Tỷ lệ điểm ảnh sạch trên tập điểm mẫu đại diện: Được tính toán và hiển thị cho người dùng tham khảo chất lượng, không dùng làm điều kiện cứng loại cảnh (theo mục 3.2 tài liệu thiết kế của thầy).
  - Ngưỡng độ mù quang học B4: Trung vị phản xạ kênh đỏ B4 trên lõi rừng kín `B4_RUNG_MAX <= 0.025`.

---

## 3. Lựa chọn cặp cảnh theo cửa sổ mùa và mô hình thủy triều

Do đặc thù rừng ngập mặn ven biển chịu ảnh hưởng mạnh của chu kỳ thủy triều (khi triều dâng cao, nước biển nhấn chìm tán cây thấp và che lấp bãi bùn, gây sai lệch lớn cho thuật toán phân loại quang học), hệ thống tích hợp mô hình triều để chọn thời điểm quan sát tối ưu.

```mermaid
flowchart TD
    Start["Yêu cầu chọn cặp cảnh: Ngày mục tiêu, Ranh nghiên cứu"] --> Search["Tìm kiếm cảnh Sentinel-2 trong cửa sổ mùa ±45 ngày"]
    Search --> CloudFilter["Lọc Cloud Score+ >= 0.60, Mây trong ranh <= 10%, Phủ ranh >= 90%, B4 lõi rừng <= 0.025"]
    CloudFilter --> TideQuery["Truy vấn mực nước triều từ Open-Meteo Marine API"]
    TideQuery --> TideFilter{"Kiểm tra tiêu chuẩn triều:<br/>- Triều xuống: đang rút <= -0.02 m/h hoặc phân vị <= 30%<br/>- Cảnh năm nay: gần ngày mục tiêu nhất<br/>- Cảnh năm trước: ưu tiên mực triều gần cảnh năm nay"}
    TideFilter -- Đạt chuẩn --> OptimalPair["Trả về cặp cảnh tối ưu (HTTP 200)"]
    TideFilter -- Không có cặp hoàn hảo --> ClosestPair["Tìm cặp gần nhất trong tập ứng viên<br/>và cảnh báo lý do (HTTP 422)"]
```

### 3.1. Truy vấn số liệu thủy triều
- **Nguồn dữ liệu:** API mô hình hải văn **Open-Meteo Marine** (`https://marine-api.open-meteo.com/v1/marine`).
- **Tọa độ trắc địa tham chiếu:** Vùng biển Thái Thụy (Vĩ độ $20.55^\circ \text{N}$, Kinh độ $106.72^\circ \text{E}$).
- **Thông số trích xuất:** Mực nước biển so với mực nước biển trung bình (`sea_level_height_msl`), bước thời gian theo giờ, múi giờ Việt Nam (`Asia/Bangkok`).
- **Bộ nhớ đệm (Caching):** Dữ liệu triều được lưu đệm trong bộ nhớ 6 giờ (`TIDE_CACHE_TTL_SECONDS = 21600`) để giảm tải truy vấn mạng.

### 3.2. Tiêu chí chọn cảnh triều thấp
1. **Cửa sổ thời gian mùa:** Cảnh ảnh ban đầu được tìm kiếm trong khoảng $\pm 45$ ngày so với ngày mục tiêu (`SEASON_WINDOW_DAYS = 45`) để đảm bảo tính tương đồng về góc chiếu sáng và chu kỳ sinh trưởng. Nếu một bên không tìm thấy cảnh đạt tiêu chí quang học (mây $\le 10\%$, độ phủ $\ge 90\%$, B4 lõi rừng $\le 0.025$), hệ thống tự động mở rộng thêm $\pm 15$ ngày (tổng $\pm 60$ ngày, `EXPANDED_WINDOW_DAYS = 60`) và ghi rõ trong danh sách cảnh báo `warnings` trước khi trả về lỗi HTTP 422 nếu vẫn không có cảnh.
2. **Tiêu chuẩn triều xuống:** Cảnh được chụp lúc triều xuống: mực nước đang rút (`rate_m_per_hour <= -0.02 m/h`) hoặc thuộc mức triều thấp (`Percentile <= 30.0%`).
3. **Cảnh năm nay:** Lấy cảnh đạt điều kiện có ngày chụp gần ngày nhập nhất. Nếu hai cảnh lệch bằng nhau thì lấy cảnh ít mây hơn.
4. **Cảnh năm trước:** Cùng mùa quanh ngày nhập lùi một năm, đạt điều kiện triều xuống, ưu tiên mực triều gần cảnh năm nay nhất, rồi đến gần ngày mục tiêu. Nếu độ chênh triều giữa hai cảnh vượt quá 0.3 m (`MAX_TIDE_DELTA_M = 0.3`), hệ thống chọn cảnh có chênh triều nhỏ nhất kèm cảnh báo trong `warnings`.

### 3.3. Xử lý trường hợp ngoại lệ (Closest Pair Recommendation)
Nếu trong cửa sổ thời gian không tồn tại cặp cảnh nào thỏa mãn đồng thời 100% các tiêu chí khắt khe trên:
- API trả về mã **HTTP 422 Unprocessable Entity** kèm thông tin phân tích chi tiết.
- Hệ thống tự động liệt kê chi tiết từng cảnh bị loại (do mây, độ phủ hay điều kiện triều) để người dùng chủ động đánh giá.

---

## 4. Phân loại rừng ngập mặn với mô hình Random Forest

Hệ thống mặc định sử dụng asset mô hình Random Forest chính thức của đề tài (`teacher`) lưu trên Google Earth Engine:
- **Đường dẫn asset mô hình:** `projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/rf_rnm_S2_20260114_trieuthap_v2`.
- **Yêu cầu phân quyền truy cập:** Tài khoản Google Cloud / Service Account của người dùng cần được cấp quyền **Reader** trên thư mục asset `RNM_TB_UAV2026` của dự án `mimetic-gravity-459606-a5`.
- **Cơ chế phân loại trực tiếp:**
  - Asset bộ phân loại chạy ở chế độ `CLASSIFICATION` thuần túy.
  - Phân loại trực tiếp 4 lớp bề mặt:
    1. **`forest` (Lớp 0 - Rừng ngập mặn):** Mã màu hex `#26734d`.
    2. **`water` (Lớp 1 - Mặt nước / Cửa sông):** Mã màu hex `#3478a8`.
    3. **`mud` (Lớp 2 - Bãi bồi bùn lầy ven biển):** Mã màu hex `#b08a55`.
    4. **`other_vegetation` (Lớp 3 - Thực vật khác / Đất phi lâm nghiệp):** Mã màu hex `#a3a841`.
  - Phân loại nhị phân rừng / không rừng: Điểm ảnh có giá trị phân loại `0` là rừng ngập mặn, các giá trị khác (`1, 2, 3`) là không rừng.
  - Không sử dụng lọc xác suất hoặc độ tin cậy để tránh loại bỏ biến động thực tế.
- **Cơ chế tự động chuyển đổi an toàn (Fallback):** Trước khi phân loại, hệ thống tự động kiểm tra quyền đọc asset qua `ee.data.getAsset(...)`. Nếu khóa của người dùng chưa có quyền Reader, hệ thống tự động quay về chế độ `retrained` (huấn luyện lại từ tập mẫu chuẩn `mau_huanluyen_nguong70_v2.geojson` với 500 cây quyết định, seed 42) ở chế độ `CLASSIFICATION` thuần túy và ghi rõ thông báo trong danh sách cảnh báo `warnings`.

---

## 5. Phát hiện biến động và đo đạc diện tích không gian

### 5.1. Ma trận chuyển đổi lớp biến động
Biến động giữa thời kỳ 1 ($T_1$) và thời kỳ 2 ($T_2$) được tổng hợp thành 2 trạng thái dự báo chính:
- **Tăng diện tích rừng (Gain):** Vùng ở $T_1$ không phải rừng chuyển sang $T_2$ là rừng ngập mặn (Mã màu `#38a66a`).
- **Mất diện tích rừng (Loss):** Vùng ở $T_1$ là rừng ngập mặn chuyển sang $T_2$ không còn là rừng (Mã màu `#cf5148`).
- **Lưu ý:** Hệ thống chỉ thống kê 2 lớp tăng và giảm, không thống kê lớp rừng ổn định. Dữ liệu biến động được xác định là dữ liệu dự báo từ ảnh vệ tinh viễn thám, chưa kiểm chứng thực địa.

### 5.2. Chuyển đổi hệ tọa độ và đo đạc diện tích
- Dữ liệu raster biến động được vector hóa thành các đa giác không gian.
- **Hệ tọa độ tính toán:** Chuyển đổi từ hệ tọa độ địa lý WGS84 (`EPSG:4326`) sang hệ tọa độ phẳng mét chuẩn của khu vực: **UTM Zone 48N (`EPSG:32648`)**.
- **Lọc nhiễu diện tích tối thiểu:** Các đa giác manh mún có diện tích nhỏ hơn **0.1 hecta** ($1.000\text{ m}^2$) được tự động lọc bỏ để loại bỏ sai số biên điểm ảnh viễn thám.
- **Định dạng xuất:** Hệ thống tự động tạo các tệp kết quả đồng nhất một bộ số liệu diện tích và số lượng mảng biến động (`s2_thong_ke.json`, `s2_thong_ke.csv`, `s2_bien_dong.geojson`, `s2_vung_bien_dong.*`). Số liệu thống kê diện tích tăng/giảm (`gain_ha`, `loss_ha`) và số lượng mảng (`gain_count`, `loss_count`, `feature_count`) được tính trực tiếp từ các mảng vector đã lọc nhiễu diện tích tối thiểu (≥ 0.3 ha), đảm bảo khớp hoàn toàn giữa bảng hiển thị trên web và các tệp GIS tải về. Hệ thống hỗ trợ chế độ ghép cảnh đa thời điểm (tối đa 3 cảnh mỗi kỳ xếp theo thứ tự ưu tiên lấp mây) để tối đa hóa vùng dữ liệu chung theo đúng phương pháp của Thầy. Không áp dụng bộ lọc độ tin cậy riêng giữa hiển thị và tệp tải về.
