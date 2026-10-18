# Hướng dẫn đăng nhập Google Earth Engine cho plugin NDVI Change

## Trước hết: Earth Engine không có "API key"

Plugin không đòi một chuỗi key dán vào ô. Earth Engine cần **hai thứ**:

1. **Tài khoản Google đã đăng nhập** trên máy (bước 2 bên dưới), hoặc một file khoá **Service Account** (cách B).
2. **Project ID**: tên định danh của một Google Cloud project đã đăng ký Earth Engine (bước 1 và bước 3).

Project ID không phải thông tin bí mật. File Service Account key thì **là bí mật**: không gửi công khai, không đưa lên GitHub.

![Các ô trong plugin](images/o-nhap-gee.jpg)

---

## Cách A: dùng tài khoản Google (khuyên dùng, dễ nhất)

### Bước 1. Có một Cloud project đã đăng ký Earth Engine

Bỏ qua bước này nếu đã có project dùng được cho Earth Engine (ví dụ đã từng chạy Earth Engine code editor hoặc `geemap` bằng project đó).

1. Mở https://console.cloud.google.com/earth-engine rồi đăng nhập bằng tài khoản Google.
2. Tạo project mới hoặc chọn project có sẵn, rồi làm theo form đăng ký.
3. Chọn mục đích **Noncommercial** (phi thương mại: học tập, nghiên cứu) nếu đúng. Loại này không cần thanh toán, nhưng có form xác nhận đủ điều kiện, và Google yêu cầu xác nhận lại định kỳ.
4. Đăng ký xong thì dùng được ngay.

Nếu làm thủ công thì có 3 trang:
- Tạo project: https://console.cloud.google.com/projectcreate
- Bật Earth Engine API: https://console.cloud.google.com/apis/library/earthengine.googleapis.com
- Đăng ký: https://code.earthengine.google.com/register?project=TEN_PROJECT_ID (thay `TEN_PROJECT_ID`)

### Bước 2. Đăng nhập tài khoản Google trên máy

Chỉ cần làm **một lần** trên mỗi máy.

- **Nếu cài bằng `install.bat`**: bộ cài tự làm bước này. Nó mở trình duyệt, anh chọn tài khoản Google đã đăng ký Earth Engine, bấm cho phép, rồi quay lại cửa sổ cài đặt.
- **Nếu cài bằng zip**, hoặc muốn đăng nhập lại: mở **OSGeo4W Shell** (Start → gõ `OSGeo4W Shell`) rồi chạy:

  ```bash
  earthengine authenticate
  ```

  Trình duyệt mở ra, đăng nhập và bấm cho phép. Xong, máy có file `C:\Users\<tên bạn>\.config\earthengine\credentials`.

### Bước 3. Lấy Project ID

Project ID là chuỗi chữ thường, số và dấu gạch ngang, ví dụ `gis-projects-508707`. Nó **khác** tên hiển thị của project và **khác** số project (project number).

1. Mở https://console.cloud.google.com.
2. Bấm vào tên project ở thanh trên cùng bên trái. Hộp chọn project hiện ra, cột **ID** là Project ID.
3. Hoặc xem ngay trên trang Dashboard của project, mục *Project info*.

Nếu đã cài Google Cloud SDK, có thể chạy lệnh sau để xem project đang chọn:

```bash
gcloud config get-value project
```

### Bước 4. Nhập vào plugin

1. Mở QGIS. Vào **Processing Toolbox** (Ctrl+Alt+T). Gõ `NDVI` vào ô tìm kiếm.
2. Bấm đúp **Biến động NDVI Sentinel-2 (2 kỳ 12 tháng)**.
3. Kéo xuống dưới, điền **Google Cloud project của GEE** bằng Project ID.
4. **Để trống** ô *File Service Account key*.
5. Điền các ô còn lại, bấm **Run**.

Plugin nhớ Project ID cho các lần chạy sau.

---

## Cách B: dùng file Service Account key

Dùng khi máy không đăng nhập tài khoản cá nhân được, hoặc cần chạy cho nhiều người dùng chung một tài khoản máy móc.

1. Mở https://console.cloud.google.com, chọn project đã đăng ký Earth Engine (bước 1 ở trên).
2. Vào **IAM & Admin → Service accounts → Create service account**. Đặt tên rồi tạo.
3. Cấp quyền cho service account ở cấp project: vào **IAM & Admin → IAM**, bấm **Grant access**, dán email của service account (dạng `ten@project-id.iam.gserviceaccount.com`), gán vai trò:
   - **Earth Engine Resource Viewer**
   - **Service Usage Consumer** (một số project cần vai trò này)
4. Quay lại trang Service accounts, mở menu của tài khoản vừa tạo, chọn **Manage keys → Add key → Create new key → JSON**. File `.json` được tải về.
5. Trong plugin, ở ô **File Service Account key (JSON)**, bấm `...` và chọn file đó. Ô *Google Cloud project của GEE* có thể để trống (plugin lấy project từ file key) hoặc điền Project ID.

Lưu ý:
- File này cho phép dùng Earth Engine **thay mặt service account**. Giữ riêng tư, không gửi qua chat công khai, không commit lên Git.
- Plugin lưu **đường dẫn** tới file chứ không sao chép file.
- Nếu hết dùng, xoá key tại trang **Manage keys** của service account.

---

## Lỗi thường gặp

| Thông báo | Nguyên nhân | Cách xử lý |
|---|---|---|
| `Cần nhập Google Cloud project đã bật Earth Engine, hoặc chọn file Service Account key.` | Để trống cả ô project và ô key. | Điền Project ID (cách A) hoặc chọn file key (cách B). |
| `Không đăng nhập được Earth Engine: ... Please authorize access` | Máy chưa chạy `earthengine authenticate`, hoặc đã hết hạn. | Chạy lại `earthengine authenticate` trong OSGeo4W Shell. |
| `Google Earth Engine API has not been used in project ... before or it is disabled` | Project chưa bật Earth Engine API. | Bật tại https://console.cloud.google.com/apis/library/earthengine.googleapis.com rồi đợi vài phút. |
| `Caller does not have required permission to use project ...` | Tài khoản không có quyền với project đó (thường do nhập nhầm project của người khác). | Dùng project của chính mình, hoặc nhờ chủ project cấp vai trò *Service Usage Consumer* và *Earth Engine Resource Viewer*. |
| `Not signed up for Earth Engine or project is not registered` | Project chưa đăng ký Earth Engine. | Đăng ký ở bước 1. |
| `File key không phải Service Account key của Google Cloud` | Chọn nhầm file JSON khác. | Chọn đúng file tải ở bước 4 của cách B (có trường `"type": "service_account"`). |
| `Chưa cài earthengine-api cho Python của QGIS` | Python của QGIS thiếu thư viện. | Chạy lại `install.bat`, hoặc xem README mục *Cài tay*. |

## Kiểm tra nhanh đăng nhập đã đúng chưa

Mở **OSGeo4W Shell** rồi chạy (thay `TEN_PROJECT_ID`):

```bash
python -c "import ee; ee.Initialize(project='TEN_PROJECT_ID'); print('OK', ee.Number(1).getInfo())"
```

In ra `OK 1` là đăng nhập và project dùng được. Nếu báo lỗi, xem bảng trên.
