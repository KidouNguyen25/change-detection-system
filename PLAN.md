# Change Detection System (Hệ thống biến động) — Kế hoạch triển khai

Trạng thái: **chỉ có kế hoạch, chưa làm gì**. Tạo ngày 2026-11-08.

> Tên dự án: "Hệ thống biến động" (đã xác nhận). Tên thư mục tiếng Anh: `change-detection-system`.

## 1. Bối cảnh

Dự án gồm ba phần, theo yêu cầu thầy:

1. **Sentinel-2 (Thái Bình):** tra ngày có ảnh trong tháng. Thầy bảo phải điều chỉnh, sẽ kiểm tra làm lại.
2. **UAV:** so sánh 2 ảnh hai thời kỳ (`ThaiBinh-2-5_tang.tif` và `ThaiBinh-2-5_thaydoi.tif`) để tìm vùng tăng cây và mất cây.
3. **Hệ thống tự động:** nhập 2 ảnh vào là tính được biến động và ra bản đồ biến động. Phần "Ngầm" tạm chưa có gì.

Dữ liệu UAV nằm ở Google Drive: https://drive.google.com/drive/folders/1I6BPlUszumhCcMiEAzwUaj8TAt2UiN4o

Làm theo thứ tự thầy nói: **test phương pháp trước, làm hệ thống tự động sau**. Giao diện web chỉ cần đơn giản, vì có người khác thiết kế giao diện sau.

## 2. Yêu cầu (gom từ tin nhắn của thầy)

### 2.1 Kết quả tính toán
- Tính **tăng cây**, **mất cây** và **thay đổi trên tán cũ**; không đánh giá sinh trưởng tốt/xấu (cập nhật ở §11.6). Dạng polygon, kèm diện tích từng loại.
- Biến động ghi vào **1 file shp**, có chú thích: `0` = không thay đổi, `1` = thay đổi.
- Thay đổi nhỏ hơn **50 m²** thì bỏ qua, không xét.
- Không cần QGIS. Kết quả đổ về **một thư mục**.
- Không cần mô hình phức tạp. Chọn thuật toán tốt nhất để so sánh hai ảnh.
- Chạy kiểm tra, hiệu chỉnh nếu sai số vượt mục tiêu. Con số 8 % ban đầu chỉ là đề xuất khi thử nghiệm. Mức thầy mong muốn là nhầm lẫn **dưới 3–4 %**, lý tưởng 1–2 % (xem §11).

### 2.2 Hệ thống (hai pha)
- **Pha tính toán:** dựng thành API. Người dùng gửi yêu cầu qua mạng. Hệ thống quét thư mục dữ liệu; có dữ liệu mới thì tự tính.
- **Pha người dùng:** web giao diện đơn giản. Người dùng nhập 2 ảnh; hệ thống ghi nhận có 2 ảnh mới và tính ngay. Kết quả: bản đồ biến động nhiều màu có chú thích, kèm báo cáo diện tích từng loại.

### 2.3 Yêu cầu bổ sung (tin nhắn sau)
- Code hiện có vẫn đòi QGIS dù đã xóa. Phải **gỡ hẳn QGIS**, độc lập.
- Làm **file setup** để máy mới tự dò và cài thư viện Python. Phải chạy được cả **Windows và Linux**.
- **Kiểm tra tối ưu thuật toán** xem đã ổn chưa.
- Có **form nhập thông tin** như PostgreSQL để đưa dữ liệu vào (nếu người dùng muốn).
- Form người dùng có chức năng **xóa**, vì dữ liệu tăng mãi sẽ hết dung lượng. Chỉ cần lưu **kết quả khác biệt giữa 2 ảnh**.
- Đăng ký / đăng nhập: **chưa làm**. Hệ thống này sẽ nhúng vào hệ thống khác, thầy chưa nghĩ ra cách. Cập nhật 2026-11-08: hướng đăng nhập nhanh từ hệ thống lớn ở §10.
- Cách khởi động bằng `.bat` đã lạc hậu: tìm cách tốt hơn.

## 3. Câu hỏi cần làm rõ trước khi code

| # | Câu hỏi | Vì sao cần |
|---|---|---|
| 1 | Code "thầy làm xong rồi" nằm ở đâu? Có trong Drive không? | Cần gỡ QGIS khỏi code đó. Trong `D:\projects` chưa có code nào |
| 2 | Ảnh UAV là RGB hay có kênh NIR (đa phổ)? | RGB dùng chỉ số ExG/VARI; có NIR dùng NDVI. Ảnh hưởng độ chính xác |
| 3 | "Tốt / rất tốt / suy giảm / mất hoàn toàn" định nghĩa theo ngưỡng nào? | Cần ngưỡng cụ thể, hoặc cho phép ta tự chọn rồi thầy duyệt |
| 4 | "Sai số 8%" so với cái gì? | Cần dữ liệu chuẩn: điểm kiểm tra thật hoặc polygon vẽ tay |
| 5 | Hai ảnh có cùng hệ tọa độ, độ phân giải, vùng phủ không? | Quyết định bước căn chỉnh (co-registration) |
| 6 | Sentinel-2: tháng nào, cần thêm gì để "điều chỉnh"? | Hiện chạy mặc định tháng 10/2026 |

Cập nhật: trả lời của thầy cho các câu trên nằm ở §11.

## 4. Thuật toán đề xuất

Chỉ cần phép so sánh đơn giản, không dùng deep learning. Quy trình:

1. Đọc và kiểm tra 2 raster: CRS, độ phân giải, vùng phủ, nodata.
2. Đưa về cùng lưới (reproject/resample, `rasterio.warp`), CRS chiếu mét (VN: UTM 48N, EPSG:32648) để tính diện tích đúng.
3. Chuẩn hóa bức xạ giữa hai ảnh (histogram matching hoặc điểm bất biến), vì hai thời kỳ khác ánh sáng.
4. Tính chỉ số thực vật: ExG hoặc VARI (RGB) hoặc NDVI (nếu có NIR).
5. Mặt nạ thực vật mỗi thời kỳ (ngưỡng Otsu).
6. Tính `ΔVI = VI_sau − VI_trước`, phân lớp:
   - Mất cây: có cây trước, không có cây sau.
   - Tăng cây: không có cây trước, có cây sau.
   - Thay đổi trên tán cũ: có cây ở cả hai thời điểm, chỉ số đổi quá ngưỡng.
   - Không đổi: còn lại.
7. Lọc nhiễu (median filter, morphology), vector hóa (`rasterio.features.shapes`), tính diện tích bằng m².
8. Bỏ polygon dưới 50 m².
9. Ghi shp (trường `change` 0/1, `class`, `area_m2`), file chú thích legend, báo cáo diện tích CSV/JSON.

**Chọn thuật toán:** so 2–3 phương án (hiệu chỉ số, hiệu chỉ số + ngưỡng thích nghi, change vector analysis) trên cặp ảnh mẫu. Chọn phương án có sai số thấp nhất so với dữ liệu chuẩn. Mục tiêu nghiệm thu: nhầm lẫn dưới 3–4 %, lý tưởng 1–2 %; chỉ số cụ thể chưa chốt (§11). Vượt mục tiêu thì chỉnh ngưỡng và lặp lại.

## 5. Kiến trúc đề xuất

```
change-detection-system/
  PLAN.md
  docs/                  # chat gốc, tài liệu
  sentinel2/             # script GEE tra ngày ảnh
  core/                  # thuật toán, không phụ thuộc web/QGIS
  api/                   # FastAPI: nhận yêu cầu, quét thư mục, chạy job
  web/                   # trang tĩnh đơn giản: upload, bản đồ (Leaflet), báo cáo
  data/                  # inbox (ảnh mới), results (kết quả giữ lại)
  pyproject.toml         # khai báo thư viện, nguồn duy nhất cho setup
  Dockerfile, compose.yaml
```

- **Core:** `rasterio`, `numpy`, `scipy`, `scikit-image`, `shapely`, `pyproj`, `geopandas`/`pyogrio` (ghi shp). Không GDAL hệ thống: dùng wheel có sẵn. Không QGIS.
- **API:** `FastAPI` + `uvicorn`. Có endpoint tạo job (2 ảnh), xem trạng thái, tải kết quả, xóa.
- **Quét thư mục:** `watchfiles`; khi đủ cặp ảnh mới thì tự tạo job.
- **Web:** HTML + Leaflet, giao diện tối giản để người khác đổi sau.
- **Lưu trữ:** chỉ giữ kết quả khác biệt (shp, báo cáo). Ảnh gốc xóa sau khi xử lý hoặc theo yêu cầu người dùng.
- **PostgreSQL/PostGIS (tùy chọn):** form nhập thông tin để đưa dữ liệu vào. Chỉ làm khi người dùng muốn.
- **Đăng nhập:** tài khoản riêng do quản trị cấp, liên kết với tài khoản TBU, xem §12.4.

## 6. Setup và khởi động đa môi trường

Thay `.bat` bằng:
- `pyproject.toml` khai báo thư viện, dùng **`uv`**: `uv sync` rồi `uv run cds serve`. Chạy giống nhau trên Windows và Linux.
- Một lệnh CLI cùng tên (`cds serve`, `cds run a.tif b.tif`) thay mọi file `.bat`/`.sh`.
- **Docker Compose** cho triển khai server và máy mới không muốn cài Python.
- Script `scripts/setup.py` (Python thuần): kiểm tra phiên bản Python, tự cài `uv` nếu thiếu, tự dò và cài thư viện.

Đề xuất chọn: `uv` + `pyproject.toml` làm đường chính, Docker làm phương án phụ.

## 7. Các giai đoạn

| GĐ | Nội dung | Xong khi |
|---|---|---|
| 0 | Lấy ảnh UAV từ Drive, lấy code cũ, trả lời bảng câu hỏi §3 | Có đủ ảnh, ngưỡng, dữ liệu chuẩn |
| 1 | Thuật toán dạng CLI trên cặp ảnh mẫu, không QGIS | Ra shp + báo cáo diện tích, bỏ polygon < 50 m² |
| 2 | Kiểm chứng sai số, so 2–3 phương án, chỉnh ngưỡng | Đạt mục tiêu §11 trên dữ liệu chuẩn (dữ liệu chuẩn thật còn thiếu) |
| 3 | API tính toán + quét thư mục | Thả 2 ảnh vào inbox là tự ra kết quả |
| 4 | Web đơn giản: upload, bản đồ màu có chú thích, báo cáo | Người dùng nhập 2 ảnh, thấy bản đồ và diện tích |
| 5 | Quản lý dữ liệu: chức năng xóa, chính sách lưu chỉ kết quả; form PostgreSQL (nếu cần) | Không phình dung lượng |
| 6 | Đóng gói: `uv`, Docker, test trên Linux; xóa mọi phụ thuộc QGIS | Máy sạch chạy được bằng một lệnh |
| 7 | Đăng nhập nhanh từ hệ thống lớn TBU, theo §10 | Người đã đăng nhập hệ thống lớn vào thẳng hệ thống nhỏ; không có token nhận `401` |
| 8 | Phân tích ảnh flycam không tọa độ, theo §11.3 | Chờ ảnh mẫu và phạm vi cụ thể |

## 8. Phần Sentinel-2 (đã làm xong bước đầu)

- Script: `sentinel2/sentinel2_dates.js` (chạy trên Google Earth Engine).
- Kết quả thử tháng 10/2026 cho tỉnh Thái Bình: **33 ảnh, 14 ngày** (01, 04, 06, 09, 11, 13, 14, 16, 19, 21, 24, 26, 29, 31).
- Chưa lấy % mây. Chưa biết tháng thầy cần. Thầy sẽ kiểm tra rồi yêu cầu làm lại, nên chờ phản hồi.

## 9. Ngoài phạm vi (hiện tại)

- Mô hình học sâu hoặc thuật toán phức tạp.
- Người dùng tự đăng ký tài khoản.
- Phần "Ngầm".
- Thiết kế giao diện đẹp (người khác làm).

## 10. Tích hợp hệ thống lớn TBU

Khảo sát ngày 2026-11-08 trên hệ thống thật, bằng một tài khoản role `expert`. Base URL: `https://quanlytainguyen.tbu.edu.vn/quanlytainguyen/api/express`. Danh sách endpoint lấy từ JS bundle công khai; chỉ gọi thử các GET ghi trong bảng dưới. Không ghi tài khoản hay token vào tài liệu này.

### 10.1 Xác thực của hệ thống lớn

- `POST /auth/login` trả `{token, role}` và đặt cookie.
- JWT dùng `HS256`, sống 240 giờ. Claim: `id, name, username, email, role, account_type, province, district, iat, exp`. Hệ thống nhỏ không có secret nên không tự kiểm được chữ ký.
- Cookie: `auth_token`, `Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=864000`, không có `Domain`. Mọi path cùng host nhận cookie này, subdomain thì không.
- `GET /auth/me` với Bearer trả `200`, gồm `id, username, email, role, account_type, status, address, phone, province, district, login_name`. Không có token trả `401 {"error":"Unauthorized"}`.
- CSP của hệ thống lớn có `default-src 'self'`, `script-src 'self'`, `frame-ancestors 'self'`; kèm `X-Frame-Options: SAMEORIGIN`. Vì vậy iframe khác origin bị chặn.
- Gọi `auth/me` với `Origin: http://127.0.0.1:8765` nhận `500`; cùng origin thì CORS qua. Gọi từ server (không có `Origin`) không bị ảnh hưởng.

### 10.2 API dữ liệu đã kiểm tra

| Endpoint | Kết quả | Cách dùng |
|---|---|---|
| `areas/public/provinces` | Không cần token, 34 tỉnh, có `central_meridian` | Chọn kinh tuyến trục VN2000 |
| `areas/public/districts` | Không cần token, 292 huyện | Danh mục địa giới |
| `areas/public/all` | Không cần token, `{areas: [...]}` có `latitude`, `longitude`, `area_type`. Mỗi bản ghi có cả `province` và `Province` nên PowerShell 5.1 không parse được | Danh mục khu vực |
| `areas/provinces`, `areas/districts` | Có token: 1 tỉnh, 104 huyện | Server lọc theo tỉnh của user |
| `areas/stats/combined` | Thống kê khu vực theo loại và tỉnh | Tham khảo |
| `management/spatial-layers` | 49 MB, 7 lớp, 7661 feature, có `comparisons` theo năm, `failedLayers`, `stale`, `degraded` | Lớp nền và đối chiếu; thuộc tính có `owner`, `address` phải loại bỏ |
| `management/forest-area-statistics` | Diện tích rừng theo năm và theo lớp | Đối chiếu báo cáo |
| `nature-elements` | 57 yếu tố, 10 nhóm | Tham khảo |
| `reports/catalog` | 9 dataset, 5 dataset theo kỳ, 3 định dạng | Tham khảo |
| `jobs` | 62 MB, 19 job, không thấy phân trang | Không polling |
| `management/datasets/types`, `management/datasets/summary`, `management/yearly-summary`, `ml-models`, `swagger` | `403` với role `expert` | Cần quyền cao hơn |

Format response không thống nhất: mảng trần, `{success, data}`, `{count, data}`. Lỗi có dạng `{"error": "..."}`. Client TBU phải xử lý riêng từng endpoint.

### 10.3 Đăng nhập nhanh

Đã thay bằng §12.4, vì hệ thống đặt trên subdomain riêng. Giữ lại để tham khảo.

Hướng chọn: đặt hệ thống nhỏ cùng host với hệ thống lớn, qua một route nginx. TBU không phải sửa backend.

```nginx
location /quanlytainguyen/biendong/ {
    proxy_pass http://127.0.0.1:8765/;
    client_max_body_size 4g;
    proxy_request_buffering off;
}
```

Luồng xử lý:

1. Hệ thống lớn có link menu tới `/quanlytainguyen/biendong/`. Browser tự gửi cookie `auth_token`.
2. Backend nhỏ lấy token từ cookie, hoặc từ `Authorization: Bearer` với client API.
3. Backend nhỏ gọi `GET /auth/me`, timeout 5 giây:
   - `200`: tạo đối tượng user.
   - `401`: trả `401`, web chuyển về `/quanlytainguyen/login`.
   - `5xx` hoặc timeout: trả `503`, không coi là đăng xuất.
4. Cache kết quả 60 giây theo `sha256(token)`. Không ghi token vào log.
5. Chỉ giữ `id, username, role, account_type, province, district, status`. Không lưu `phone, address, email`.

Ràng buộc:

- Không truyền token qua URL, vì token sống 10 ngày và sẽ nằm trong log.
- Web nhỏ theo CSP của host: Leaflet tự host, không dùng CDN, không dùng script inline.
- Cùng origin nghĩa là lỗi XSS ở hệ thống nhỏ gọi được API hệ thống lớn dưới danh nghĩa người dùng. Web nhỏ phải được kiểm tra kỹ phần này.
- Nếu TBU không cho cùng host: TBU cấp mã dùng một lần, backend nhỏ đổi mã lấy thông tin người dùng. Phương án này cần sửa backend TBU.

### 10.4 Kế hoạch backend

Xuất phát từ code hiện có ở `tmp/he_thong_bien_dong/bien_dong/`.

| Bước | Việc | Xong khi |
|---|---|---|
| 1 | Chuyển `may_chu.py` sang FastAPI, đổi contract API sang tiếng Anh theo §10.7, thêm `root_path`; sửa `web/app.js` và `kiem_tra/thu_api.py` theo | Web và script kiểm thử chạy đúng với API mới |
| 2 | Thêm `DELETE /api/jobs/{id}` (yêu cầu §2.3, hiện chưa có) | Xóa được kết quả |
| 3 | Module xác thực theo §10.3, bảo vệ mọi `/api/*` trừ `/api/health` | Không có token nhận `401`, kể cả GET và tải tệp |
| 4 | Gắn `nguoi_tao` vào việc, lọc danh sách theo tỉnh, chỉ người tạo được xóa | User không thấy việc ngoài tỉnh, không xóa được việc của người khác |
| 5 | Client TBU dùng tài khoản dịch vụ từ biến môi trường: địa giới đồng bộ hằng ngày, `spatial-layers` cache đĩa, loại `owner` và `address` | Không gọi 49 MB theo từng request |
| 6 | Gỡ `osgeo.gdal`/QGIS, đóng gói `uv`, triển khai sau nginx | Máy Linux sạch chạy được |
| 7 | Đẩy kết quả biến động về hệ thống lớn, theo contract TBU cung cấp | Việc xong thì hệ thống lớn nhận được kết quả |

Lỗ hổng hiện tại cần sửa ở bước 3: `khoa_api` chỉ chặn POST/PUT, nên mọi GET và tệp kết quả đang mở.

### 10.5 Chưa xác minh

- Gọi `auth/me` bằng cookie: mới thử Bearer. Frontend dùng `withCredentials` nên khả năng cao chạy được.
- `500` với origin lạ: suy ra là do whitelist CORS, chưa thấy code.
- Danh sách role đầy đủ: mới thấy `expert`.
- Trang login có hỗ trợ quay lại URL cũ không.
- `spatial-layers` có dùng được làm dữ liệu chuẩn cho kiểm tra sai số không.

### 10.6 Giả định (TBU chưa xác nhận)

Đã chốt lại ở §12. Thứ tự làm mới ở §12.8 thay cho §10.4.

Kế hoạch được lập với các giả định dưới đây. TBU trả lời khác thì sửa bước tương ứng.

| # | Câu hỏi cho TBU | Giả định | Ảnh hưởng |
|---|---|---|---|
| 1 | Có cho thêm route nginx cùng host không? | Có | Dùng luồng §10.3 |
| 2 | Có cấp tài khoản dịch vụ cho đồng bộ nền không? | Có | Bước 5 đọc tài khoản dịch vụ từ biến môi trường. Không dùng tài khoản cá nhân |
| 3 | Kết quả biến động có cần đẩy ngược về hệ thống lớn không? | Có | Thêm bước 7. Hiện chưa thấy endpoint nhận, cần TBU cho contract |
| 4 | Role nào được dùng hệ thống nhỏ, phạm vi xem thế nào? | Mọi role có tài khoản còn hoạt động. Xem việc cùng tỉnh, chỉ xóa việc của mình | Bước 4 |
| 5 | Có cấp quyền xem `swagger` không? | Có | Đối chiếu §10.2 với swagger trước khi viết client ở bước 5 |
| 6 | Có client nào ngoài web và script kiểm thử đang gọi `/api/viec` không? | Không | Đổi tên API theo §10.7 không cần giữ đường dẫn cũ |

### 10.7 Contract API tiếng Anh

Hệ thống lớn dùng tiếng Anh cho đường dẫn, tên trường, enum và lỗi. Hệ thống nhỏ theo cùng hướng ở phần API. Tên nội bộ trong Python giữ tiếng Việt.

Quy ước:

- Đường dẫn tiếng Anh, chữ thường, kebab-case nếu có nhiều từ.
- Tên trường JSON dùng `snake_case`.
- Lỗi dạng `{"error": "..."}`. Nội dung lỗi tiếng Việt, vì web hiển thị thẳng cho người dùng.
- Phân trang bằng `limit`, `offset`; response có `total`.
- Thời gian theo ISO 8601 UTC.

| Hiện tại | Mới |
|---|---|
| `GET /api/suc-khoe` | `GET /api/health` |
| `GET /api/thu-vien` | `GET /api/library` |
| `GET, POST /api/viec` | `GET, POST /api/jobs` |
| `GET /api/viec/<ma>` | `GET /api/jobs/{id}` |
| `PUT /api/viec/<ma>/anh/truoc` | `PUT /api/jobs/{id}/images/before` |
| `PUT /api/viec/<ma>/anh/sau` | `PUT /api/jobs/{id}/images/after` |
| `POST /api/viec/<ma>/gui` | `POST /api/jobs/{id}/submit` |
| `GET /api/viec/<ma>/tep/<ten>?tai=1` | `GET /api/jobs/{id}/files/{name}?download=1` |
| Header `X-Ten-Tep` | Header `X-File-Name` |

| Trường hiện tại | Trường mới |
|---|---|
| `ma_viec` | `job_id` |
| `ten` | `name` |
| `nguon` | `source` |
| `trang_thai` | `status` |
| `ten_trang_thai` | `status_label` |
| `tien_do` | `progress` |
| `buoc` | `step` |
| `thong_diep` | `message` |
| `tham_so` | `params` |
| `anh_truoc`, `anh_sau` | `before_image`, `after_image` |
| `tao_luc`, `xep_hang_luc`, `bat_dau`, `ket_thuc` | `created_at`, `queued_at`, `started_at`, `finished_at` |
| `canh_bao` | `warnings` |
| `ket_qua`, `tep`, `dien_tich` | `result`, `files`, `areas` |
| `tai_len`, `gui` | `upload_urls`, `submit_url` |

| Trạng thái hiện tại | Trạng thái mới |
|---|---|
| `cho_anh` | `waiting_images` |
| `cho_quet` | `submitted` |
| `cho_xu_ly` | `queued` |
| `dang_tinh` | `running` |
| `xong` | `done` |
| `loi` | `failed` |

Các trường lồng trong `result` đặt tên theo cùng quy tắc khi làm bước 1. `status_label` giữ nội dung tiếng Việt để web hiển thị.

## 11. Trả lời của thầy trên form

Đọc ngày 2026-11-08. Form có 1 lượt trả lời, thầy mới trả lời 8/31 câu. 23 câu còn trống, trong đó có 9 câu đánh dấu `*`. Đặc tả đầy đủ: [docs/srs.md](docs/srs.md).

### 11.1 Các câu đã trả lời

Số câu theo form hiện tại.

| Câu | Nội dung trả lời | Ảnh hưởng |
|---|---|---|
| 1 | Chưa có cặp ảnh UAV thật. Ảnh đang dùng là một thời kỳ rồi làm sai ngẫu nhiên. Bên yêu cầu sẽ gửi ảnh flycam không có lat/lon | Kết quả kiểm tra hiện tại chỉ là trên dữ liệu giả lập; phát sinh §11.3 |
| 2 | Không có điểm RTK | Chưa có dữ liệu chuẩn thật |
| 3 | 8 % là con số đề xuất khi thử nghiệm; ảnh phân giải cao nên thầy dự đoán chỉ sai 1–2 % | Dự đoán này chưa được kiểm chứng |
| 4 | Nhầm lẫn nên dưới 3–4 %, lý tưởng 1–2 % | Mục tiêu mới, chỉ số cụ thể chưa rõ |
| 5 | Định nghĩa 4 loại trong code ổn; đã gửi chuyên gia Rừng tham khảo thêm | Đã được thay bằng §11.6 |
| 6 | Ảnh khoảng 25 cm; ảnh lớn hơn có thể chuẩn hóa về 25 cm, cần cân nhắc tốc độ | Chưa có dung lượng ảnh thật |
| 7 | Tránh thuật toán AI nặng vì khó cài trên server. Thầy chưa hiểu phần giới hạn ảnh, cần giải thích trên Zalo | Giới hạn ảnh đầu vào chưa chốt |
| 8 | Phần Sentinel-2 thầy sẽ trao đổi sau | Sentinel-2 tạm dừng |

Các câu 9–31 chưa có trả lời, vì vậy các giả định ở §10.6 vẫn giữ nguyên.

### 11.2 Mục tiêu sai số so với hiện trạng

Số liệu lấy giá trị lớn nhất trên mọi loại và kịch bản, từ `tmp/he_thong_bien_dong/kiem_tra/KET_QUA_KIEM_TRA.md`. Dữ liệu là giả lập.

| Chuẩn đối chiếu | Sai số diện tích | Bỏ sót | Nhầm |
|---|---:|---:|---:|
| Chuẩn nghiêm (bỏ qua vùng mơ hồ) | 4,4 % | 5,8 % | 3,5 % |
| Chuẩn theo luật (tính cả viền đổi nhẹ) | 8,7 % | 12,7 % | 14,4 % |

Chỉ tỉ lệ nhầm theo chuẩn nghiêm đạt mức dưới 4 %. Các số này tính theo 4 loại cũ, cần chạy lại sau khi đổi sang các lớp mới (§11.6).

### 11.3 Yêu cầu mới: ảnh flycam không tọa độ

Thầy cho biết với ảnh flycam chỉ cần xác định chỗ nào là đất trống và bao nhiêu pixel.

- Code hiện từ chối ảnh không có tọa độ (`Anh.__init__` trong `thuat_toan.py`).
- Không có kích thước pixel thì không tính được m², nên luật bỏ qua dưới 50 m² không áp dụng được.
- Chưa rõ: một ảnh hay hai ảnh, đầu ra gồm những gì, "đất trống" định nghĩa thế nào.

### 11.4 Rủi ro kỹ thuật phát sinh

- Ghi chú trong `thuat_toan.py` nói độ nhám tính từ chi tiết gốc 5 cm. Với ảnh 25 cm, mỗi ô phân tích chỉ còn một pixel, nên độ nhám có thể kém tin cậy khi phát hiện mất cây. Chưa thử.
- Code tự giảm độ phân giải khi vượt 16 triệu ô, tức 100 ha ở lưới 0,25 m. Điều này trái với yêu cầu giữ 25 cm nếu khu bay lớn hơn.

### 11.5 Việc tiếp theo

- [ ] Hỏi thầy đã điền xong form chưa; ưu tiên 9 câu `*` còn trống.
- [ ] Giải thích câu 7 cho thầy trên Zalo.
- [ ] Nhận ảnh flycam mẫu và chốt phạm vi §11.3.
- [ ] Chốt chỉ số nghiệm thu và nguồn dữ liệu chuẩn.
- [ ] Thử thuật toán trên ảnh 25 cm.
- [ ] Xác định dung lượng ảnh và diện tích khu bay thật.
- [ ] Chốt ngưỡng phân biệt mất cây với thay đổi trên tán cũ.

### 11.6 Thay đổi yêu cầu: không tính sinh trưởng tốt/xấu

Cập nhật ngày 2026-11-09, theo trao đổi trong nhóm kỹ thuật đề tài và tin nhắn của thầy.

Ý kiến trong nhóm: đánh giá sinh trưởng rừng còn phụ thuộc chiều cao, đường kính và các yếu tố khác. Ảnh hàng không và ảnh viễn thám chỉ phù hợp xác định độ tàn che và diện tích liền vùng. Thầy chốt không cần tính sinh trưởng tốt/xấu, chỉ tập trung mất cây và tăng cây.

Lớp mới như dưới đây. Lớp 3 là lớp triển khai thêm; nếu sau này thầy không cần thì bỏ.

| Mã mới | Lớp mới | Từ lớp cũ | `THAY_DOI` | Màu (đề xuất) |
|---|---|---|---|---|
| 0 | Không thay đổi | Không thay đổi | 0 | `#f0efec` |
| 1 | Tăng cây | Tăng trưởng rất tốt (tăng xanh trên nền trống, bùn, lỗ tán) | 1 | `#1c5cab` |
| 2 | Mất cây | Mất hoàn toàn | 1 | `#c62828` |
| 3 | Thay đổi trên tán cũ | Tăng trưởng tốt (tăng xanh trên tán sẵn có), Suy giảm (giảm xanh, còn kết cấu tán) | 1 | `#e6a817` |

Ảnh hưởng:

- Thuật toán bỏ phần phân biệt mức sinh trưởng; giữ phát hiện thay đổi, lọc 50 m² và SHP `THAY_DOI` 0/1.
- Bảng `LOAI`, trường `MA_LOAI`/`LOAI`, chú giải, báo cáo và web chuyển sang 4 lớp. Lớp 3 phải tắt được bằng cấu hình.
- Sai số lớn nhất hiện tại nằm đúng ở hai lớp tăng cây và mất cây. Theo chuẩn nghiêm: 4,4 % diện tích, 5,8 % bỏ sót, 3,5 % nhầm. Theo chuẩn tính cả viền đổi nhẹ: 7,8 % diện tích, 12,7 % bỏ sót, 14,4 % nhầm. Đổi lớp không tự làm giảm các sai số này.
- Ranh giới giữa mất cây và thay đổi trên tán cũ cần ngưỡng: tán thưa đi bao nhiêu thì tính là mất cây.
- Ảnh flycam cũng hướng tới tăng/mất cây. So sánh hai ảnh không có tọa độ cần cách căn chỉnh khác; xem §12.2.

## 12. Quyết định chốt ngày 2026-11-09

Mục này thay thế các nội dung khác trong tài liệu nếu mâu thuẫn. Hạn bản đầu: 3 ngày, tức 2026-11-12. Không cắt phần nào.

### 12.1 Phân tích UAV

| Nội dung | Quyết định |
|---|---|
| Lớp | Không thay đổi, Tăng cây, Mất cây, Thay đổi trên tán cũ (§11.6) |
| Ngưỡng mất cây | Giữ luật trong code: không còn tán xanh, mất kết cấu hoặc tối đi mới tính mất cây |
| Chỉ số nghiệm thu | Tỉ lệ nhầm dưới 3–4 %, lý tưởng 1–2 % |
| Dữ liệu chuẩn | Giải đoán mù theo mẫu ngẫu nhiên phân tầng |
| Ảnh đầu vào | Nhận tất cả loại ảnh; loại nào có điểm yếu thì thêm bước xử lý riêng (hệ độ, xoay lưới, thiếu tọa độ) |
| Diện tích | Giữ mốc 100 ha ở lưới 25 cm. Tăng sau được bằng `so_o_toi_da`, cần thêm RAM hoặc xử lý chia khối |

### 12.2 Flycam không tọa độ

- So 2 ảnh, báo tăng cây và mất cây theo pixel.
- Tự căn chỉnh bằng điểm đặc trưng của ảnh; báo lỗi nếu hai ảnh khớp kém.
- Ngưỡng bỏ vùng nhỏ tính theo pixel, đặt trong cấu hình.
- Đầu ra: bản đồ PNG và thống kê JSON, không có SHP.

### 12.3 Máy chủ, lưu trữ, cơ sở dữ liệu

| Nội dung | Quyết định |
|---|---|
| Triển khai | Trước tiên chạy trên máy riêng; nếu ổn, TBU tự pull code về triển khai trên subdomain riêng |
| Thư mục quét | Trên máy chủ |
| Kết quả giữ lại | Tất cả tệp kết quả, gồm ảnh xem trước. Ảnh gốc tải lên bị xóa sau khi tính |
| Tự xóa | Không |
| Cách xóa | Xóa hẳn tệp và bản ghi, có hỏi xác nhận |
| Cơ sở dữ liệu | PostgreSQL có PostGIS, chạy bằng Docker Compose. Thay cho SQLite |
| Form thông tin việc | Khu vực, ngày chụp, người và đơn vị, ghi chú |
| Repo | Repo này chuyển sang hệ thống. Gắn tag bản plugin cuối, rồi xóa `ndvi_change`, `installer` và test của plugin khỏi nhánh chính |
| Client cũ | Không có client ngoài, đổi thẳng sang API tiếng Anh |

### 12.4 Tài khoản và liên kết TBU

Thay cho luồng cookie ở §10.3, vì subdomain riêng không nhận được cookie của host chính.

- Hệ thống có tài khoản riêng, do quản trị cấp bằng lệnh CLI.
- Liên kết TBU theo kiểu "Login with Google": người dùng đã đăng nhập tài khoản riêng thì bấm liên kết, hệ thống lưu `id` TBU.
- Trước mắt dùng form hỏi tài khoản TBU rồi gọi `POST auth/login` từ server, không lưu mật khẩu TBU và không lưu token TBU. Khi TBU có trang ủy quyền kiểu OAuth thì chuyển sang.
- Mọi tài khoản xem được mọi việc. Người tạo và quản trị được xóa.

### 12.5 Tích hợp TBU

- Chỉ đồng bộ route công khai: tỉnh, huyện, khu vực. Chưa lấy `spatial-layers`.
- Không đẩy kết quả; TBU tự đọc API của hệ thống.

### 12.6 Sentinel-2 trong bản đầu

| Nội dung | Quyết định |
|---|---|
| Chức năng | Tra ngày có ảnh, tính biến động NDVI, hiện bản đồ web |
| Kỳ so sánh | Chọn 2 khoảng thời gian, lấy ảnh tổng hợp ít mây |
| Hiển thị | Theo lớp như UAV; giữ ngưỡng NDVI 0.2, 0.4, 0.6, 0.75 để xác định có cây |
| Chọn vùng | Tải SHP/GeoJSON, vẽ trên bản đồ, chọn tỉnh/huyện |
| Ranh giới | Nguồn công khai bản cũ, có cảnh báo vì có thể không khớp 34 tỉnh |
| Earth Engine | Service Account thuộc Google Cloud project của người phát triển, đọc từ biến môi trường |
| Nội dung "điều chỉnh" của thầy | Chưa biết, làm theo trên rồi sửa sau khi thầy trao đổi |

### 12.7 Quy ước bổ sung của hệ thống lớn

Từ JS bundle công khai: vai trò `admin`, `manager`, `expert`; `account_type` có `enterprise`, `aquaculture_department`; `area_type` có `oyster`, `cobia`, `mangrove`. Body JSON trộn `camelCase` và `snake_case`. Tệp tải lên dùng `multipart/form-data`. Chưa xem giá trị của các route cần token, vì bản đầu không dùng các route đó.

### 12.8 Thứ tự làm

1. Gắn tag và xóa plugin; dựng Docker Compose với PostGIS.
2. Chuyển sang FastAPI, API tiếng Anh, hàng đợi và tài khoản trong PostGIS.
3. Gỡ QGIS khỏi lõi; đổi sang 4 lớp; thêm xử lý các loại ảnh.
4. Xóa việc và form thông tin việc.
5. Liên kết tài khoản TBU; đồng bộ route công khai.
6. Flycam so 2 ảnh.
7. Sentinel-2.
8. Web cho các phần trên.
9. Chạy lại sai số; chuẩn bị bảng giải đoán mù.

### 12.9 Còn mở

- Cấu hình máy riêng và số việc chạy song song.
- Cách TBU xác thực khi đọc API.
- Thời điểm TBU có trang ủy quyền kiểu OAuth.
- Nội dung "phải điều chỉnh lại" của phần Sentinel-2.
- Nguồn ranh giới 34 tỉnh.
