# Đặc tả thuật toán phân tích ảnh vệ tinh Sentinel-2 (Google Earth Engine)

Tài liệu đặc tả chi tiết thuật toán lựa chọn cảnh ảnh, xử lý mây, mô hình triều, phân loại rừng ngập mặn và tính toán biến động bề mặt đất từ dữ liệu ảnh vệ tinh Sentinel-2 trong hệ thống Change Detection System (CDS) phiên bản **1.0.0**.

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

## 2. Tiêu chuẩn lọc mây và chất lượng điểm ảnh (Cloud Score+)

Để đảm bảo không bị ảnh hưởng bởi mây, bóng mây và màng mây mỏng (cirrus), thuật toán sử dụng dải băng chất lượng `cs_cdf` từ **Cloud Score+**:
- **Ngưỡng điểm ảnh sạch mây:** `cs_cdf >= 0.60`. Các điểm ảnh có chỉ số nhỏ hơn 0.60 được coi là bị che phủ bởi mây hoặc bóng mây và bị che chắn (masking).
- **Tiêu chuẩn chất lượng cho một cảnh ảnh hợp lệ:**
  - Tỷ lệ mây trên vùng nghiên cứu (AOI): `MAX_AOI_CLOUD_PCT <= 20.0%`.
  - Tỷ lệ che phủ không gian của cảnh trên AOI: `MIN_AOI_COVERAGE_PCT >= 99.0%`.
  - Tỷ lệ điểm ảnh sạch đạt chuẩn trên các điểm mẫu đại diện: `MIN_SAMPLE_CLEAN_PCT >= 95.0%`.

---

## 3. Lựa chọn cặp cảnh theo cửa sổ mùa và mô hình thủy triều

Do đặc thù rừng ngập mặn ven biển chịu ảnh hưởng mạnh của chu kỳ thủy triều (khi triều dâng cao, nước biển nhấn chìm tán cây thấp và che lấp bãi bùn, gây sai lệch lớn cho thuật toán phân loại quang học), hệ thống tích hợp mô hình triều để chọn thời điểm quan sát tối ưu.

```mermaid
flowchart TD
    Start["Yêu cầu chọn cặp cảnh: Ngày mục tiêu T1 & T2, AOI"] --> Search["Tìm kiếm cảnh Sentinel-2 trong cửa sổ mùa ±45 ngày"]
    Search --> CloudFilter["Lọc Cloud Score+ >= 0.60, Mây AOI <= 20%, Độ phủ >= 99%"]
    CloudFilter --> TideQuery["Truy vấn mực nước triều từ Open-Meteo Marine API"]
    TideQuery --> TideFilter{"Kiểm tra tiêu chuẩn triều:<br/>- Phân vị triều <= 30%<br/>- Đang triều rút hoặc chân triều<br/>- Chênh lệch triều giữa 2 cảnh <= 0.3 m"}
    TideFilter -- Đạt chuẩn --> OptimalPair["Trả về cặp cảnh tối ưu (HTTP 200)"]
    TideFilter -- Không có cặp hoàn hảo --> ClosestPair["Tìm cặp gần nhất trong tập ứng viên<br/>và cảnh báo lý do (HTTP 422)"]
```

### 3.1. Truy vấn số liệu thủy triều
- **Nguồn dữ liệu:** API mô hình hải văn **Open-Meteo Marine** (`https://marine-api.open-meteo.com/v1/marine`).
- **Tọa độ trắc địa tham chiếu:** Vùng biển Thái Thụy (Vĩ độ $20.55^\circ \text{N}$, Kinh độ $106.72^\circ \text{E}$).
- **Thông số trích xuất:** Mực nước biển so với mực nước biển trung bình (`sea_level_height_msl`), bước thời gian theo giờ, múi giờ Việt Nam (`Asia/Bangkok`).
- **Bộ nhớ đệm (Caching):** Dữ liệu triều được lưu đệm trong bộ nhớ 6 giờ (`TIDE_CACHE_TTL_SECONDS = 21600`) để giảm tải truy vấn mạng.

### 3.2. Tiêu chí chọn cảnh triều thấp
1. **Cửa sổ thời gian mùa:** Cảnh ảnh ban đầu được tìm kiếm trong khoảng $\pm 45$ ngày so với ngày mục tiêu (`SEASON_WINDOW_DAYS = 45`) để đảm bảo tính tương đồng về góc chiếu sáng và chu kỳ sinh trưởng. Nếu một bên không tìm thấy cảnh đạt tiêu chí quang học (mây AOI $\le 20\%$, độ phủ $\ge 99\%$, mẫu sạch $\ge 95\%$), hệ thống tự động mở rộng thêm $\pm 15$ ngày (tổng $\pm 60$ ngày, `EXPANDED_WINDOW_DAYS = 60`) và ghi rõ trong danh sách cảnh báo `warnings` trước khi trả về lỗi HTTP 422 nếu vẫn không có cảnh.
2. **Ngưỡng phân vị triều rút:** Phân vị mực nước tại thời điểm vệ tinh chụp phải đạt mức triều thấp: $\text{Percentile} \le 30.0\%$ (`MAX_TIDE_PERCENTILE = 30.0`).
3. **Pha triều:** Ưu tiên thời điểm triều đang rút (`rate_m_per_hour <= -0.02 m/h`) hoặc đạt chân triều.
4. **Độ tương đồng mực nước:** Chênh lệch mực nước biển giữa hai thời điểm chụp của cặp cảnh không vượt quá 0.3 mét (`MAX_TIDE_DELTA_M = 0.3`).

### 3.3. Xử lý trường hợp ngoại lệ (Closest Pair Recommendation)
Nếu trong cửa sổ thời gian không tồn tại cặp cảnh nào thỏa mãn đồng thời 100% các tiêu chí khắt khe trên:
- API không trả về lỗi trống mà trả về mã **HTTP 422 Unprocessable Entity** kèm thông tin phân tích chi tiết.
- Hệ thống tự động tính điểm phạt tổng hợp (dựa trên độ lệch ngày, tỷ lệ mây và độ chênh triều) để tìm và đề xuất **cặp cảnh gần đạt nhất (Closest Pair)**, nêu rõ nguyên nhân vì sao chưa đạt điều kiện lý tưởng để người dùng chủ động đánh giá.

---

## 4. Phân loại rừng ngập mặn với mô hình Random Forest

Hệ thống mặc định sử dụng asset mô hình Random Forest chính thức của đề tài (`teacher`) lưu trên Google Earth Engine:
- **Đường dẫn asset mô hình:** `projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/rf_rnm_S2_20260114_trieuthap_v2`.
- **Yêu cầu phân quyền truy cập:** Tài khoản Google Cloud / Service Account của người dùng cần được cấp quyền **Reader** trên thư mục asset `RNM_TB_UAV2026` của dự án `mimetic-gravity-459606-a5`.
- **Kiến trúc mô hình kết hợp (Dual-model) khi dùng asset:**
  - Asset bộ phân loại lưu trên Earth Engine ở chế độ cố định `CLASSIFICATION`. Earth Engine không cho phép gọi `.setOutputMode("MULTIPROBABILITY")` trên asset đã lưu (sẽ phát sinh lỗi `Image.classify: Trainer only supports the mode 'CLASSIFICATION'`).
  - Do đó, hệ thống trích xuất bản đồ phân loại 4 lớp trực tiếp từ asset của thầy qua `classifier` ở chế độ `CLASSIFICATION` gốc mà không thay đổi cấu hình output mode.
  - Đồng thời, để lọc mặt nạ tin cậy cao ($\ge 0.75$), hệ thống chạy mô hình Random Forest huấn luyện lại (`_retrained_classifier` từ 572 mẫu chuẩn, đã kiểm chứng khớp 100% với mô hình của thầy tại 715 điểm chuẩn) ở chế độ `MULTIPROBABILITY` trên cùng ảnh vệ tinh.
  - Trường dữ liệu kết quả ghi nhận minh bạch: `model_used: "teacher_asset_classes_with_retrained_probabilities"`, `classification: "teacher_model"`.
- **Cơ chế tự động chuyển đổi an toàn (Fallback):** Trước khi phân loại, hệ thống tự động kiểm tra quyền đọc asset qua `ee.data.getAsset(...)`. Nếu khóa của người dùng chưa có quyền Reader, hệ thống tự động quay về chế độ `retrained` (huấn luyện lại từ tập mẫu chuẩn `mau_huanluyen_nguong70_v2.geojson` với 500 cây quyết định, seed 42) và ghi rõ thông báo trong danh sách cảnh báo `warnings`.
- **4 lớp phân loại bề mặt:**
  1. **`forest` (Rừng ngập mặn):** Mã màu hex `#26734d`.
  2. **`water` (Mặt nước / Cửa sông):** Mã màu hex `#3478a8`.
  3. **`mud` (Bãi bồi bùn lầy ven biển):** Mã màu hex `#b08a55`.
  4. **`other_vegetation` (Thực vật khác / Đất phi lâm nghiệp):** Mã màu hex `#a3a841`.

---

## 5. Phát hiện biến động và đo đạc diện tích không gian

### 5.1. Ma trận chuyển đổi lớp biến động
Biến động giữa thời kỳ 1 ($T_1$) và thời kỳ 2 ($T_2$) được tổng hợp thành 2 trạng thái dự báo chính:
- **Tăng diện tích rừng (Gain):** Vùng ở $T_1$ là mặt nước/bãi bùn/khác chuyển sang $T_2$ là rừng ngập mặn (Mã màu `#38a66a`).
- **Mất diện tích rừng (Loss):** Vùng ở $T_1$ là rừng ngập mặn chuyển sang $T_2$ mất rừng (thành nước, bãi bùn hoặc công trình) (Mã màu `#cf5148`).
- **Lưu ý:** Hệ thống chỉ thống kê 2 lớp tăng và giảm, không thống kê lớp rừng ổn định. Dữ liệu biến động được xác định là dữ liệu dự báo từ ảnh vệ tinh viễn thám, chưa kiểm chứng thực địa.

### 5.2. Chuyển đổi hệ tọa độ và đo đạc diện tích
- Dữ liệu raster biến động được vector hóa thành các đa giác không gian.
- **Hệ tọa độ tính toán:** Chuyển đổi từ hệ tọa độ địa lý WGS84 (`EPSG:4326`) sang hệ tọa độ phẳng mét chuẩn của khu vực: **UTM Zone 48N (`EPSG:32648`)**.
- **Lọc nhiễu diện tích tối thiểu:** Các đa giác manh mún có diện tích nhỏ hơn **0.1 hecta** ($1.000\text{ m}^2$) được tự động lọc bỏ để loại bỏ sai số biên điểm ảnh viễn thám.
- **Định dạng xuất:** Hệ thống tự động tạo các tệp kết quả:
  - Bản đồ chuyên đề định dạng PNG xem trước (`s2_bien_dong.png`).
  - Lớp vector biến động định dạng GeoJSON (`s2_bien_dong.geojson`), GeoPackage (`s2_vung_bien_dong.gpkg`), Shapefile (`s2_vung_bien_dong.shp`), KML/KMZ cho Google Earth.
  - Tệp bảng số liệu tổng hợp diện tích theo hecta và tỷ lệ phần trăm (`s2_thong_ke.json`, `s2_thong_ke.csv`).

### 5.3. Lọc độ tin cậy hiển thị và xuất dữ liệu thô
- **Ngưỡng tin cậy dự báo ($\ge 0.75$):** Khi phân loại với Random Forest, hệ thống trích xuất xác suất dự báo lớp rừng của mô hình (`MULTIPROBABILITY`).
- **Tầng hiển thị web (`s2_thong_ke.json`, `s2_bien_dong.geojson`, `s2_bien_dong.png`):** Chỉ hiển thị và trực quan hóa các vùng biến động có độ tin cậy cao:
  - Tăng diện tích rừng tin cậy cao: $P_{\text{sau}}(\text{forest}) \ge 0.75$ và $P_{\text{trước}}(\text{forest}) \le 0.25$.
  - Mất diện tích rừng tin cậy cao: $P_{\text{trước}}(\text{forest}) \ge 0.75$ và $P_{\text{sau}}(\text{forest}) \le 0.25$.
- **Tệp xuất dữ liệu phục vụ GIS chuyên sâu (`s2_thong_ke.csv`, `s2_vung_bien_dong.*`):** Giữ nguyên toàn bộ vùng biến động thô đã phát hiện, không đính kèm cột độ tin cậy để tinh gọn dữ liệu xuất.
