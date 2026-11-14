# ADR-0008: Gỡ QGIS, dùng wheel Python

- **Trạng thái:** Đã chấp nhận
- **Ngày:** 2026-11-09

## Bối cảnh

Lõi bản mẫu dùng `osgeo.gdal` từ Python của QGIS. Người hướng dẫn yêu cầu chạy độc lập, cài được trên Windows và Linux.

## Quyết định

Thay `osgeo` bằng `rasterio`, `pyproj`, `shapely`, `pyogrio`. Quản lý môi trường bằng `uv`, khai báo trong `pyproject.toml`. Giữ `numpy`, `scipy`, `opencv-python-headless`, `scikit-image`.

## Hệ quả

- Không cần GDAL hệ thống; wheel đã kèm thư viện.
- Tệp `.qml` vẫn được xuất để người dùng mở bằng QGIS nếu muốn.
- Sau khi đổi, phải chạy lại kiểm tra sai số để chắc kết quả không lệch.

## Phương án đã loại

- **Giữ GDAL cài theo hệ thống:** khó cài trên Windows, phiên bản khác nhau giữa các máy.
