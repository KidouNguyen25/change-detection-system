# Danh mục sản phẩm bàn giao

Sản phẩm: Hệ thống phát hiện biến động rừng ngập mặn và tán cây. Phiên bản 1.0.0.

## 1. Chức năng

| Chức năng | Mô tả | Tài liệu |
|---|---|---|
| UAV | So sánh cặp ảnh UAV RGB có tọa độ, phân 4 lớp biến động, xuất bản đồ, vector, bảng diện tích | [dac-ta-uav-flycam.md](../dac-ta-uav-flycam.md) |
| Flycam | Nhận diện và đếm tán cây trên từng ảnh, xuất khung bao CSV, Shapefile | [flycam-nhan-dien.md](../flycam-nhan-dien.md) |
| Sentinel-2 | Chọn cặp cảnh theo mây, độ phủ, mẫu sạch và triều; phân loại bằng Earth Engine; xuất vector và thống kê | [thuat-toan-sentinel2.md](../thuat-toan-sentinel2.md) |
| Tài khoản, khóa API, khóa Earth Engine riêng từng người | Đăng nhập, khóa API cho máy khách dòng lệnh, khóa Earth Engine mã hóa theo người dùng | [huong-dan-quan-tri.md](../huong-dan-quan-tri.md) |
| Lưu giữ việc | Việc chưa lưu hết hạn sau 7 ngày, Lưu giữ 30 ngày, Xóa ẩn ngay rồi xóa hẳn sau 7 ngày | [huong-dan-nguoi-dung.md](../huong-dan-nguoi-dung.md) |
| Bảo vệ dung lượng | Từ chối việc mới khi ổ trống dưới 3 GB (HTTP 507) | [van-hanh.md](../van-hanh.md) |
| Vùng hành chính | 63 tỉnh và 696 huyện cho biểu mẫu UAV | [du-lieu-va-ban-quyen.md](../du-lieu-va-ban-quyen.md) |

## 2. Thành phần trong gói

| Thành phần | Thư mục hoặc tệp |
|---|---|
| Máy chủ, worker, giải thuật | `cds/` |
| Giao diện web (không cần bước dựng) | `web/` |
| Máy khách dòng lệnh chỉ dùng thư viện chuẩn | `client/cds_client.py` |
| Bộ kiểm thử (216 test) | `tests_cds/` |
| Dữ liệu mẫu giả để chạy thử | `du-lieu-mau/` |
| Dựng và chạy bằng Docker | `Dockerfile`, `docker-compose.yml`, `docker-compose.local.yml`, `docker/entrypoint.sh`, `.env.example` |
| Quy trình kiểm tra tự động | `.github/workflows/ci.yml` |
| Công cụ gán nhãn và huấn luyện Flycam | `tools/` |
| Tài liệu | `docs/`, `README.md` |
| Bản quyền | `NOTICE` |

## 3. Cách dùng nhanh

```bash
git clone <địa chỉ kho> && cd change-detection-system
cp .env.example .env        # điền tài khoản đầu và cổng nếu cần
docker compose up -d --build
```

Mở `http://127.0.0.1:8765/`. Chi tiết: [huong-dan-cai-dat.md](../huong-dan-cai-dat.md).

## 4. Chất lượng đã kiểm

Bằng chứng nằm ở [nhat-ky-kiem-nghiem.md](nhat-ky-kiem-nghiem.md): dựng sạch bằng Docker, việc mẫu UAV và Flycam chạy xong, 216 test qua, `ruff` sạch, CI xanh 6 job.
