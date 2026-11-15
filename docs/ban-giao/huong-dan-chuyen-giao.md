# Hướng dẫn chuyển giao

Tài liệu này không chứa bí mật. Mọi giá trị bí mật do bên giao và bên nhận trao đổi trực tiếp, không qua kho mã, trò chuyện hay email.

## 1. Việc bên nhận phải làm sau khi nhận

| Việc | Cách làm |
|---|---|
| Nhận mã nguồn | Chuyển quyền kho mã hoặc dùng tệp zip `git archive` kèm tổng kiểm sha256 |
| Dựng hệ thống | Làm theo [huong-dan-cai-dat.md](../huong-dan-cai-dat.md) |
| Tạo tài khoản quản trị mới | `cds create-user <tên> --admin --password-env <BIẾN>` (xem [huong-dan-quan-tri.md](../huong-dan-quan-tri.md)) |
| Đổi hoặc thu hồi tài khoản, khóa API cũ | `cds key list`, `cds key revoke` |
| Đổi mọi mật khẩu cũ | Mật khẩu máy chủ, cơ sở dữ liệu và tài khoản quản trị của bên giao coi như đã biết, phải đổi |

## 2. Khóa mã hóa `CDS_SECRETS_KEY`

- Bản Docker tự sinh khóa lần đầu và lưu trong volume `cds-secrets`.
- Muốn chuyển sang máy khác mà giữ khóa Earth Engine đã lưu: chuyển cả cơ sở dữ liệu và `CDS_SECRETS_KEY` cũ sang máy mới.
- Triển khai mới hoàn toàn: tạo khóa mới và yêu cầu mỗi người dùng nạp lại khóa Earth Engine. Đây là cách khuyến nghị cho bên nhận.

## 3. Earth Engine

Mỗi người dùng Sentinel-2 nạp tệp JSON service account của chính mình trong trang Hồ sơ. Hệ thống không dùng khóa chung.

Bộ phân loại và ranh giới nghiên cứu là hai asset Earth Engine, không nằm trong kho mã (xem [du-lieu-va-ban-quyen.md](../du-lieu-va-ban-quyen.md)):

| Hằng số trong `cds/sentinel2/pipeline.py` | Vai trò |
|---|---|
| `CLASSIFIER_ASSET` | Bộ phân loại Random Forest 4 lớp |
| `BOUNDARY_ASSET` | Ranh giới nghiên cứu |

Hai đường dẫn này trỏ tới project Earth Engine của nhóm nghiên cứu (`mimetic-gravity-459606-a5`). Có hai lựa chọn:
1. Giữ nguyên: nhóm nghiên cứu cấp quyền đọc (**Reader**) trên thư mục asset `RNM_TB_UAV2026` cho service account của từng người dùng bên nhận (bắt buộc để truy cập được cả asset mô hình và asset ranh giới).
2. Dùng project riêng: sao chép hai asset sang project của bên nhận, rồi sửa hai hằng số trên và dựng lại. Hai đường dẫn hiện **chưa** cấu hình được bằng biến môi trường.

Chế độ phân loại mặc định sử dụng asset bộ phân loại chính thức của thầy (`CLASSIFIER_ASSET`):
- **Phân loại lớp và tính xác suất tin cậy:** Asset bộ phân loại trên Earth Engine chỉ hỗ trợ chế độ `CLASSIFICATION`. Do đó, hệ thống trích xuất bản đồ phân loại 4 lớp trực tiếp từ asset thầy mà không thay đổi output mode (tránh lỗi `Image.classify: Trainer only supports the mode 'CLASSIFICATION'`), đồng thời tính mặt nạ lọc tin cậy cao ($\ge 0.75$) bằng mô hình Random Forest huấn luyện lại (`MULTIPROBABILITY`) trên cùng ảnh vệ tinh. Kết quả ghi nhận `model_used: "teacher_asset_classes_with_retrained_probabilities"`.
- **Cơ chế Fallback an toàn:** Trước khi phân loại, hệ thống tự động kiểm tra quyền đọc qua `ee.data.getAsset()`. Nếu service account của người dùng chưa được cấp quyền Reader trên asset, hệ thống tự động chuyển sang chế độ huấn luyện lại từ tập mẫu đi kèm (`cds/sentinel2/data/mau_huanluyen_nguong70_v2.geojson`, 572 điểm) và ghi rõ cảnh báo trong kết quả. Cả hai chế độ đều cần quyền đọc asset ranh giới nghiên cứu `BOUNDARY_ASSET`.

## 4. Sao lưu

Sao lưu cơ sở dữ liệu bằng `pg_dump -Fc` và sao lưu `CDS_SECRETS_KEY`. Các lệnh cụ thể: [van-hanh.md](../van-hanh.md). Thư mục kết quả việc nằm trong volume `cds-data` (Docker) hoặc `CDS_DATA_DIR`.

## 5. Máy chủ chạy thật

Nếu bên nhận tiếp quản máy chủ Windows đang chạy: bên giao bàn giao quyền quản trị máy, đổi mật khẩu quản trị, rà tài khoản dịch vụ hạn chế và Scheduled Task, theo [trien-khai-vps.md](../trien-khai-vps.md). Địa chỉ và thông tin đăng nhập máy chủ trao riêng.

## 6. Kiểm tra sau khi nhận

1. `GET /api/health` trả `ok`.
2. Đăng nhập bằng tài khoản mới.
3. Chạy `du-lieu-mau/run_sample_jobs.py`: việc UAV và Flycam xong.
4. Nạp khóa Earth Engine của chính bên nhận và thử chọn cặp cảnh Sentinel-2.
