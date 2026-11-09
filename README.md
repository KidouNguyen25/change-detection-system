# Hệ thống biến động

Dịch vụ tính vùng biến động cây từ ảnh UAV, ảnh flycam và Sentinel-2. Kết quả gồm bản đồ, SHP và báo cáo diện tích. Hệ thống chạy độc lập với QGIS, trên Windows và Linux.

> **Trạng thái:** đang thiết kế, chưa có code của hệ thống. Bản 1.0.0 dự kiến ngày 2026-11-12.
>
> Repo vẫn còn plugin QGIS `ndvi_change` cho đến khi được gỡ theo [ADR-0012](docs/adr/0012-go-plugin-qgis.md). Tài liệu của plugin nằm trong tag `v0.1.2`.

## Chức năng

| Nguồn | Đầu vào | Kết quả |
|---|---|---|
| UAV | 2 ảnh có tọa độ của 2 thời kỳ | SHP, raster, bản đồ, báo cáo diện tích |
| Flycam | Nhiều ảnh không tọa độ, xử lý từng ảnh | Phủ xanh, mật độ tương đối, khung bao tán gần ống kính (PNG, JSON). Xem `docs/flycam-nhan-dien.md` |
| Sentinel-2 | Vùng tính và 2 khoảng thời gian | SHP, raster, bản đồ, báo cáo diện tích |

Các lớp biến động:

| Mã | Lớp | `THAY_DOI` |
|---|---|---|
| 0 | Không thay đổi | 0 |
| 1 | Tăng cây | 1 |
| 2 | Mất cây | 1 |
| 3 | Thay đổi trên tán cũ | 1 |

Thay đổi nhỏ hơn 50 m² không được xét. Hệ thống không đánh giá sinh trưởng tốt hay xấu.

## Bắt đầu nhanh

Các lệnh dưới đây có hiệu lực khi bản 1.0.0 hoàn thành. Cần Python 3.12, [`uv`](https://docs.astral.sh/uv/) và Docker Compose.

```bash
uv sync
```

```bash
docker compose up -d db
```

```bash
uv run cds db upgrade
```

```bash
uv run cds user create --username quantri --admin
```

```bash
uv run cds serve --role all
```

Mở `http://127.0.0.1:8765/`. Cấu hình và vận hành: [Runbook](docs/runbook.md).

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [SRS](docs/srs.md) | Đặc tả yêu cầu phần mềm |
| [SAD](docs/sad.md) | Kiến trúc phần mềm |
| [ERD](docs/erd.md) | Mô hình dữ liệu |
| [ADR](docs/adr/README.md) | Các quyết định kiến trúc |
| [API Specification](docs/api-specification.md) | Đặc tả API |
| [Runbook](docs/runbook.md) | Cài đặt, vận hành, xử lý sự cố |
| [Security](docs/security.md) | Mối đe dọa, biện pháp bảo mật, xử lý sự cố |
| [Test Plan](docs/test-plan.md) | Kế hoạch kiểm thử |
| [Test Cases](docs/test-cases.md) | Các ca kiểm thử |
| [CI](docs/ci.md) | Đặc tả pipeline |
| [Release Note 1.0.0](docs/release-notes/1.0.0.md) | Nội dung phiên bản, bản dự thảo |
| [PLAN](PLAN.md) | Kế hoạch và các quyết định |

## Cấu trúc dự kiến

```text
bien_dong/    mã nguồn backend
web/          giao diện web
migrations/   migration cơ sở dữ liệu
tests/        kiểm thử
docs/         tài liệu
compose.yaml  PostGIS
```

## Giới hạn hiện tại

Độ chính xác chưa được nghiệm thu trên dữ liệu thật. Các số liệu sai số hiện có đến từ dữ liệu giả lập.
