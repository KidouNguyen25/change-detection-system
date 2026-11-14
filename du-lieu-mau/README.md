# Dữ liệu mẫu cho CDS (Change Detection System)

Thư mục này chứa dữ liệu mẫu giả (synthetic) để chạy thử hệ thống CDS mà không cần khóa Earth Engine hay dữ liệu thật.

## Cấu trúc thư mục

```
du-lieu-mau/
├── uav/                    # Ảnh UAV mẫu (GeoTIFF)
│   ├── before.tif          # Ảnh trước (100x100 px, 3 bands, UTM 48N)
│   └── after.tif           # Ảnh sau (có biến động thực tế)
├── flycam/                 # Ảnh Flycam mẫu (JPEG)
│   ├── image1.jpg          # Vùng thực vật
│   ├── image2.jpg          # Vùng có đất trống
│   └── image3.jpg          # Vùng nước
├── sentinel2/              # Tham số Sentinel-2 mẫu (JSON)
│   ├── sample_params_target_date.json    # Chế độ chọn cặp theo ngày mục tiêu
│   ├── sample_params_explicit_pair.json  # Chế độ chọn cặp cảnh cụ thể
│   └── sample_aoi.geojson                # AOI mẫu vùng Thái Thủy
├── run_sample_jobs.py      # Script chạy việc thử UAV/Flycam qua API
└── results/                # Thư mục kết quả (tự tạo khi chạy script)
```

## Mô tả dữ liệu

### UAV (uav/)
- **before.tif** / **after.tif**: Hai ảnh GeoTIFF 100x100 pixel, 3 bands (RGB), EPSG:32648 (UTM 48N), độ phân giải 0.25m/pixel.
- Vị trí: Vị trí giả lập ở khu vực Thái Thụy, Thái Bình (106.5° E, 20.5° N).
- `after.tif` chứa 2 vùng biến động giả: mất cây (vùng 20x20 pixel) và tăng cây (vùng 15x15 pixel).
- Kích thước: ~32-33 KB/file.
- CRS: EPSG:32648 (UTM Zone 48N), độ phân giải 0.25m/pixel.

### Flycam (flycam/)
- 3 ảnh JPEG 800x600 pixel (RGB), mô phỏng ảnh drone chụp xiên:
  - `image1.jpg`: Vùng thực vật dày đặc
  - `image2.jpg`: Vùng có mảng đất trống/bùn
  - `image3.jpg`: Vùng nước
- Kích thước: ~160-175 KB/file.

### Sentinel-2 (sentinel2/)
Các tệp JSON mẫu để test API Sentinel-2 **không cần khóa Earth Engine** (sử dụng adapter giả trong test):

- `sample_params_target_date.json`: Chế độ chọn cặp tự động theo ngày mục tiêu.
- `sample_params_explicit_pair.json`: Chế độ chỉ định cặp cảnh cụ thể.
- `sample_aoi.geojson`: AOI đa giác bao quanh khu vực Thái Thủy (EPSG:4326).

## Script chạy thử: `run_sample_jobs.py`

Script này chạy tự động 2 việc mẫu (UAV và Flycam) qua API CDS.

### Yêu cầu
- Server CDS đang chạy tại `http://127.0.0.1:8765` (hoặc URL trong `CDS_BASE_URL`).
- Database PostgreSQL đang chạy (cổng mặc định 5432).
- Python 3.12+ với các gói: `requests`, `rasterio`, `Pillow`, `pytest`.

### Cách chạy

```bash
# 1. Khởi động server CDS (nếu chưa chạy)
cd /path/to/change-detection-system
uv run cds serve --role all

# 2. Chạy script mẫu
cd du-lieu-mau
python run_sample_jobs.py
```

Script sẽ:
1. Tự tạo user test nếu chưa có.
2. Đăng nhập.
3. Tạo và chạy job UAV (upload before/after.tif, submit, chờ xong, tải kết quả).
4. Tạo và chạy job Flycam (upload 3 ảnh, submit, chờ xong, tải kết quả).
5. Lưu kết quả vào thư mục `results/`.

### Biến môi trường tùy chọn
```bash
export CDS_BASE_URL=http://127.0.0.1:8765  # Mặc định
export CDS_TEST_USER=my_test_user          # Tùy chọn
export CDS_TEST_PASS=my_password           # Tùy chọn
```

## Kết quả mong đợi

Sau khi chạy xong, thư mục `results/` sẽ chứa:
- `uav_<job_id>/`: PNG bản đồ biến động, SHP, CSV, JSON thống kê.
- `flycam_<job_id>/`: PNG phủ xanh, JSON thống kê, khung bao.

## Chạy test tự động

```bash
# Từ thư mục gốc repo
uv run pytest tests_cds/test_du_lieu_mau.py -v
```

Test kiểm tra:
- Tất cả tệp mẫu tồn tại và đúng định dạng.
- GeoTIFF UAV đúng CRS, kích thước, số band.
- JPEG Flycam đúng kích thước, định dạng.
- JSON Sentinel-2 đúng cấu trúc, AOI hợp lệ.
- Tổng dung lượng < 5 MB.
- Script `run_sample_jobs.py` và `README.md` tồn tại.

## Lưu ý
- Dữ liệu hoàn toàn **giả (synthetic)**, không dùng dữ liệu thật của thầy.
- Không cần khóa Earth Engine để chạy UAV/Flycam.
- Dữ liệu Sentinel-2 chỉ dùng cho test API (adapter giả).
- Tổng dung lượng < 1 MB (nhỏ hơn giới hạn 5 MB).