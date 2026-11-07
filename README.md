# NDVI Change — plugin QGIS

Công cụ Processing cho QGIS: tính biến động lớp NDVI Sentinel-2 giữa hai kỳ 12 tháng liên tiếp bằng Google Earth Engine.

## Phương pháp

1. Người dùng nhập ngày **D**.
   - Kỳ mới là 12 tháng kết thúc ngày D.
   - Kỳ cũ là 12 tháng liền trước kỳ mới.
   - Ví dụ D = 17/10/2026: kỳ mới từ 18/10/2025 đến 17/10/2026, kỳ cũ từ 18/10/2024 đến 17/10/2025.
2. Mỗi kỳ dùng ảnh `COPERNICUS/S2_SR_HARMONIZED` có `CLOUDY_PIXEL_PERCENTAGE` dưới ngưỡng (mặc định 10%).
   - Mây được mask từng pixel bằng Cloud Score+ (`cs_cdf ≥ 0.6`).
   - NDVI = (B8 − B4) / (B8 + B4) tính cho từng ảnh, rồi lấy **median** theo pixel.
   - Pixel có ít hơn 3 ảnh sạch trong một kỳ bị bỏ (nodata).
3. NDVI chia 5 lớp theo 4 ngưỡng (mặc định `0.2,0.4,0.6,0.75`). Giá trị bằng ngưỡng thuộc lớp trên.

   | Lớp | NDVI |
   |---|---|
   | 0 | < 0.2 |
   | 1 | 0.2 – 0.4 |
   | 2 | 0.4 – 0.6 |
   | 3 | 0.6 – 0.75 |
   | 4 | ≥ 0.75 |

4. Lớp mỗi kỳ được làm mượt bằng `focal_mode` (bán kính mặc định 1 pixel, 0 = tắt).
5. **Delta = lớp kỳ mới − lớp kỳ cũ**, giá trị từ −4 đến +4.
   - 0: ổn định.
   - +1 … +4: tăng trưởng nhẹ, trung bình, mạnh, rất mạnh.
   - −1 … −4: suy giảm nhẹ, trung bình, mạnh, rất mạnh.

Toàn bộ tính toán trên chạy trên Earth Engine, trên một lưới cố định (mặc định EPSG:32648, 10 m). Vì vậy hai kỳ luôn trùng pixel. Plugin tải kết quả về theo tile 1024 × 1024 pixel.

## Kết quả

Tất cả nằm trong thư mục kết quả. Ở tên file, `<kỳ>` có dạng `YYYYMMDD_YYYYMMDD`, `<D>` có dạng `YYYYMMDD`.

| File | Nội dung |
|---|---|
| `ndvi_<kỳ>.tif` | NDVI median của từng kỳ (float32) |
| `class_<kỳ>.tif` | Lớp NDVI 0–4 của từng kỳ |
| `delta_<D>.tif` | Delta −4 … +4 |
| `delta_<D>.gpkg` | Polygon delta, đã lọc diện tích nhỏ và cắt theo ranh. Trường: `delta`, `label`, `area_m2` |
| `delta_<D>_thongke.xlsx` | Diện tích (m², ha, %) của từng mức delta, đếm theo pixel raster |
| `*.qml` | Style màu, QGIS tự áp khi mở file |

Nodata = −99.

## Cài đặt

### Windows: dùng bộ cài

1. Giải nén `ndvi_change-<version>-windows.zip`.
2. Chạy `install.bat`. Không cần quyền admin. Bộ cài làm lần lượt:
   1. Tìm mọi bản QGIS / OSGeo4W trên máy, qua registry, `Program Files` và thư mục gốc của từng ổ đĩa.
   2. Kiểm tra `earthengine-api` trong Python của từng bản QGIS. Bản nào thiếu thì cài bằng pip của chính Python đó.
      - Nếu ghi được vào `site-packages` của QGIS thì cài vào đó.
      - Nếu không, pip cài vào thư mục user (`%APPDATA%\Python\PythonXY`), nơi Python của QGIS và OSGeo4W Shell vẫn đọc được.
   3. Nếu máy chưa đăng nhập Earth Engine, mở trình duyệt để đăng nhập tài khoản Google.
   4. Giải nén plugin vào mọi profile QGIS và bật plugin trong `QGIS3.ini` của từng profile.
3. Mở lại QGIS.

Tuỳ chọn khi chạy:
- `install.bat -CheckOnly`: chỉ kiểm tra, không cài gì.
- `install.bat -SkipLogin`: bỏ bước đăng nhập, ví dụ khi dùng Service Account key.
- `install.bat -QgisProfile <tên>`: chỉ cài vào một profile. Mặc định cài vào mọi profile QGIS có trên máy.

### Cài tay, mọi hệ điều hành

1. Trong QGIS: Plugins → Manage and Install Plugins → Install from ZIP → chọn `ndvi_change-<version>.zip`.
2. Cài earthengine-api cho Python của QGIS.
   - Windows: chạy trong **OSGeo4W Shell**.
   - Linux/macOS: chạy bằng Python mà QGIS dùng.

   ```bash
   python -m pip install earthengine-api
   ```

3. Đăng nhập Earth Engine, chỉ làm một lần:

   ```bash
   earthengine authenticate
   ```

### Đăng nhập Earth Engine

Earth Engine **không dùng API key** cho kiểu tính toán này. Plugin hỗ trợ 2 cách đăng nhập:

1. **Tài khoản Google.** Đăng nhập một lần bằng `earthengine authenticate` (bộ cài làm sẵn bước này). Sau đó nhập *Google Cloud project* đã đăng ký Earth Engine vào plugin.
2. **Service Account key (JSON).** Tạo service account trong Google Cloud Console, cấp quyền Earth Engine, rồi tải file key về. Chọn file này ở tham số *File Service Account key*. Project id được lấy từ file key nếu ô project để trống.

Plugin nhớ project và đường dẫn file key cho lần chạy sau.

Hướng dẫn từng bước, cách lấy Project ID và bảng lỗi thường gặp: [docs/huong-dan-dang-nhap-gee.md](docs/huong-dan-dang-nhap-gee.md).

## Sử dụng

Processing Toolbox → **NDVI Change** → *Biến động NDVI Sentinel-2 (2 kỳ 12 tháng)*.

1. Chọn lớp ranh giới (polygon), ngày D và thư mục kết quả.
2. Bấm Run.

Log hiển thị:
- khoảng ngày của hai kỳ,
- số cảnh dùng mỗi kỳ,
- bảng diện tích theo delta.

## Xử lý lỗi token / hạn mức

Khi chạy, plugin gửi một request thử đến Earth Engine trước khi tải dữ liệu, rồi báo lỗi rõ ràng bằng tiếng Việt nếu gặp:
- **Token hết hạn / không hợp lệ**: chạy lại `earthengine authenticate`.
- **Hết hạn mức (quota) / quá nhiều request**: đợi rồi chạy lại, hoặc giảm vùng/tăng độ phân giải.
- **Hết bộ nhớ Earth Engine**, **thiếu quyền** project.

Lỗi tạm thời (mạng, 429, 5xx) được tự thử lại tối đa 4 lần với thời gian chờ tăng dần (2s, 4s, 8s). Lỗi đăng nhập không thử lại. Vùng lớn hơn 50 tile sẽ có cảnh báo trong log.

## Lưu ý phương pháp

So sánh theo lớp rất nhạy với pixel nằm gần ngưỡng. Ví dụ NDVI giảm từ 0.61 xuống 0.59 cho delta −1 dù gần như không đổi. Nên đối chiếu với hai raster `ndvi_<kỳ>.tif` khi diễn giải kết quả.

## Kiểm thử

Test không cần QGIS:

```bash
python -m pytest tests -q
```

Test cần QGIS. Chạy bằng Python của QGIS (đổi đường dẫn theo bản QGIS đã cài):

```bash
"C:/Program Files/QGIS 3.44.15/bin/python-qgis-ltr.bat" tests/qgis_test_postprocess.py
```

```bash
"C:/Program Files/QGIS 3.44.15/bin/python-qgis-ltr.bat" tests/qgis_test_plugin_load.py
```

## Đóng gói và kiểm thử bản release bằng Docker

Đóng gói. Lệnh tạo `dist/ndvi_change-<version>.zip` và `dist/ndvi_change-<version>-windows.zip`:

```bash
python scripts/package.py
```

Kiểm thử trên một container QGIS sạch. Script `docker/run_release_test.sh` chạy trong container và làm lần lượt:
1. Cài plugin từ file zip release.
2. Cài earthengine-api.
3. Chạy unit test, test hậu xử lý QGIS và test nạp plugin. Các test chạy trên bản đã cài, không chạy trên mã nguồn.

```bash
docker run --rm -v "$PWD/dist:/dist:ro" -v "$PWD/tests:/tests:ro" -v "$PWD/docker:/docker:ro" qgis/qgis:3.44 bash /docker/run_release_test.sh
```
