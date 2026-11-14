#!/usr/bin/env python3
"""Sinh cặp ảnh UAV mẫu giả (GeoTIFF RGB, EPSG:32648, 0,25 m/pixel) vào thư mục uav/.

Ảnh sau có một mảng mất cây và một mảng thêm cây. Chạy: uv run python du-lieu-mau/tao_anh_uav_mau.py
"""

from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

SIZE = 400
OUT = Path(__file__).parent / "uav"
rng = np.random.default_rng(2026)


def nen():
    img = np.zeros((SIZE, SIZE, 3), np.uint8)
    img[:] = (150, 125, 95)  # đất
    return img


def tan_cay(img, y, x, r):
    yy, xx = np.ogrid[:SIZE, :SIZE]
    m = (yy - y) ** 2 + (xx - x) ** 2 < r * r
    img[m] = (40, 120, 40)


def luu(name, img):
    img = np.clip(img.astype(int) + rng.integers(-6, 7, img.shape), 0, 255).astype(np.uint8)
    transform = from_origin(656000.0, 2267100.0, 0.25, 0.25)
    with rasterio.open(
        OUT / name,
        "w",
        driver="GTiff",
        height=SIZE,
        width=SIZE,
        count=3,
        dtype="uint8",
        crs="EPSG:32648",
        transform=transform,
        compress="deflate",
    ) as dst:
        dst.write(img.transpose(2, 0, 1))


truoc = nen()
for y in range(30, SIZE, 60):
    for x in range(30, SIZE, 60):
        tan_cay(truoc, y, x, 18)
sau = truoc.copy()
sau[60:150, 60:150] = (150, 125, 95)  # mảng mất cây
for y, x in ((300, 300), (320, 340), (350, 310)):
    tan_cay(sau, y, x, 22)  # cây mới

OUT.mkdir(exist_ok=True)
luu("before.tif", truoc)
luu("after.tif", sau)
print("Đã sinh before.tif và after.tif trong", OUT)
