"""Thuật toán phát hiện biến động tán cây từ cặp ảnh UAV RGB (không dùng QGIS/GDAL Python)."""

from .thuat_toan import DataError, tinh_bien_dong
from .xuat_ket_qua import xuat_tat_ca

__all__ = ["compute", "DataError"]


def compute(before_path: str, after_path: str, out_dir: str, min_area_m2: float = 50.0, progress=None) -> dict:
    """Tính biến động giữa hai ảnh và ghi kết quả vào out_dir. Trả về nội dung bao_cao.json."""
    kq = tinh_bien_dong(before_path, after_path, min_area_m2, progress)
    bc = xuat_tat_ca(kq, out_dir, min_area_m2)
    if progress:
        progress(100)
    return bc
