# Dữ liệu mẫu cho CDS (Change Detection System)

Thư mục này chứa dữ liệu mẫu giả (synthetic) để chạy thử hệ thống CDS mà không cần khóa Earth Engine hay dữ liệu thật.

## Cấu trúc thư mục

```
du-lieu-mau/
├── uav/                    # Ảnh UAV mẫu (GeoTIFF)
│   ├── before.tif          # Ảnh trước (400x400 px, 3 bands, UTM 48N)
│   └── after.tif           # Ảnh sau (có biến động thực tế)
├── flycam/                 # Ảnh Flycam mẫu (JPEG)
│   ├── image1.jpg          # Vùng thực vật
│   ├── image2.jpg          # Vùng có đất trống
│   └── image3.jpg          # Vùng nước
├── sentinel2/              # Tham số Sentinel-2 mẫu (JSON)
│   ├── sample_params_target_date.json    # Chế độ chọn cặp theo ngày mục tiêu
│   ├── sample_params_explicit_pair.json  # Chế độ chọn cặp cảnh cụ thể
│   └── sample_aoi.geojson                # AOI mẫu vùng Thái Thụy
├── tao_anh_uav_mau.py      # Sinh lại cặp ảnh UAV mẫu
├── run_sample_jobs.py      # Script chạy việc thử UAV/Flycam qua API
```

## Mô tả dữ liệu

### UAV (uav/)
- **before.tif** / **after.tif**: Hai ảnh GeoTIFF 400x400 pixel, 3 bands (RGB), EPSG:32648 (UTM 48N), độ phân giải 0.25m/pixel.
- Vị trí giả lập gần Thái Thụy, Thái Bình, tọa độ UTM 48N (x=656000, y=2267100 là góc trên trái).
- `after.tif` có một mảng mất cây (90x90 pixel) và ba tán cây mới.
- Kích thước: khoảng 330 KB mỗi tệp. Sinh lại bằng `uv run python du-lieu-mau/tao_anh_uav_mau.py`.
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
- `sample_aoi.geojson`: AOI đa giác bao quanh khu vực Thái Thụy (EPSG:4326).

## Script chạy thử: `run_sample_jobs.py`

Script này chạy tự động 2 việc mẫu (UAV và Flycam) qua API CDS.

### Yêu cầu
- Server CDS đang chạy tại `http://127.0.0.1:8765` (hoặc địa chỉ trong `CDS_URL`).
- Database PostgreSQL đang chạy (cổng mặc định 5432).
- Python 3.12+ với các gói: `requests`, `rasterio`, `Pillow`, `pytest`.

### Cách chạy

Cần hệ thống đang chạy và một tài khoản (xem hướng dẫn cài đặt). Script chỉ dùng thư viện chuẩn của Python.

```bash
export CDS_URL=http://127.0.0.1:8765   # mặc định
export CDS_USERNAME=<tên đăng nhập>
export CDS_PASSWORD=<mật khẩu>
python du-lieu-mau/run_sample_jobs.py
```

Script đăng nhập, tạo việc UAV (hai ảnh trước/sau) và việc Flycam (ba ảnh), chờ xong và in trạng thái cùng danh sách tệp kết quả. Thoát với mã 0 khi cả hai việc xong. Tải kết quả bằng giao diện web hoặc `client/cds_client.py`.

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
- Dữ liệu hoàn toàn **giả (synthetic)**, không dùng dữ liệu thật của người hướng dẫn.
- Không cần khóa Earth Engine để chạy UAV/Flycam.
- Dữ liệu Sentinel-2 chỉ dùng cho test API (adapter giả).
- Tổng dung lượng < 1 MB (nhỏ hơn giới hạn 5 MB).