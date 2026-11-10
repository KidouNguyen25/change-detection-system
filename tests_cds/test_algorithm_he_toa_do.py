"""REQ-UAV-6: ảnh hệ toạ độ địa lý (độ) và ảnh lưới xoay vẫn tính được, kết quả khớp bản hệ phẳng mét."""

import numpy as np
import pytest
import rasterio
from rasterio.transform import Affine, from_origin
from rasterio.warp import Resampling, calculate_default_transform, reproject
from scipy import ndimage as ndi

from cds.algorithm import compute

SIZE = 400  # pixel, 0,25 m -> 100 m x 100 m
X0, Y0 = 500000.0, 1200000.0


def _scene():
    """Hai ảnh (kênh, hàng, cột): mất cây 20 m x 20 m ở góc tây bắc, tăng cây 20 m x 20 m ở góc đông nam."""
    rng = np.random.default_rng(1)
    tex = ndi.gaussian_filter(rng.normal(size=(3, SIZE, SIZE)), (0, 1.0, 1.0)) * 12.0
    before = np.array([90.0, 140.0, 80.0])[:, None, None] + tex
    after = before.copy()
    bare = np.array([150.0, 130.0, 110.0])[:, None, None]
    before[:, 240:320, 240:320] = bare
    after[:, 40:120, 40:120] = bare
    return [np.clip(np.round(a), 0, 255).astype(np.uint8) for a in (before, after)]


def _write(path, rgb, transform, crs="EPSG:32648"):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=rgb.shape[2],
        height=rgb.shape[1],
        count=3,
        dtype="uint8",
        crs=crs,
        transform=transform,
    ) as ds:
        ds.write(rgb)


def _run(tmp_path, ten, before, after):
    b, a = str(tmp_path / f"{ten}_truoc.tif"), str(tmp_path / f"{ten}_sau.tif")
    _write(b, *before)
    _write(a, *after)
    return compute(b, a, str(tmp_path / f"out_{ten}"))


def _khop(kq):
    for k in (1, 2):  # mỗi mảng cấy 80 x 80 pixel = 400 m²
        assert kq["areas"][k]["area_m2"] == pytest.approx(400, rel=0.3), (k, kq["areas"])
    assert kq["areas"][3]["area_m2"] < 200  # viền mảng có thể thành lớp 3


def test_he_toa_do_dia_ly(tmp_path):
    before, after = _scene()
    t = from_origin(X0, Y0, 0.25, 0.25)
    _khop(_run(tmp_path, "utm", (before, t), (after, t)))

    ra = []
    for rgb in (before, after):
        dt, w, h = calculate_default_transform(
            "EPSG:32648", "EPSG:4326", SIZE, SIZE, X0, Y0 - SIZE * 0.25, X0 + SIZE * 0.25, Y0
        )
        out = np.zeros((3, h, w), np.uint8)
        for i in range(3):
            reproject(
                rgb[i],
                out[i],
                src_transform=t,
                src_crs="EPSG:32648",
                dst_transform=dt,
                dst_crs="EPSG:4326",
                resampling=Resampling.bilinear,
            )
        ra.append((out, dt))
    kq = _run(tmp_path, "do", (ra[0][0], ra[0][1], "EPSG:4326"), (ra[1][0], ra[1][1], "EPSG:4326"))
    _khop(kq)
    with rasterio.open(tmp_path / "out_do" / "lop_bien_dong.tif") as ds:
        assert ds.crs.to_epsg() == 32648  # kết quả ở UTM, không phải độ


def test_luoi_xoay(tmp_path):
    before, after = _scene()
    t = from_origin(X0, Y0, 0.25, 0.25)
    xoay = t @ Affine.rotation(25.0)
    assert abs(xoay.b) > 0.01
    kq = _run(tmp_path, "xoay", (before, xoay), (after, xoay))
    _khop(kq)
