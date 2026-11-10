"""Nhiễu 'ngày bay khác' không được thành biến động: lệch ghép ảnh cục bộ, bóng mây, nền trống đổi tông."""

import cv2
import numpy as np
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage as ndi

from cds.algorithm import compute

SIZE = 600  # pixel 0,25 m -> 150 m x 150 m, lưới phân tích 600 x 600 ô
CANOPY = np.array([90.0, 140.0, 80.0])[:, None, None]
BARE = np.array([170.0, 150.0, 125.0])[:, None, None]


def _scene(tron=False, seed=3):
    """Ảnh trước: tán xanh kèm một dải nền trống (bùn). tron=True: kết cấu trơn (chịu được nắn lệch nửa ô)."""
    rng = np.random.default_rng(seed)
    tex = (
        ndi.gaussian_filter(rng.normal(size=(3, SIZE, SIZE)), (0, 1.5, 1.5)) * 14.0
        if tron
        else rng.normal(0, 8.0, (3, SIZE, SIZE))
    )
    base = CANOPY + tex
    bare = np.zeros((SIZE, SIZE), bool)
    bare[260:340, :] = True
    base = np.where(bare[None], BARE + 0.5 * tex, base)
    return base.astype(np.float32), bare


def _write(path, rgb):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=SIZE,
        height=SIZE,
        count=3,
        dtype="uint8",
        crs="EPSG:32648",
        transform=from_origin(500000.0, 1200000.0, 0.25, 0.25),
    ) as ds:
        ds.write(np.clip(np.round(rgb), 0, 255).astype(np.uint8))


def _run(tmp_path, before, after):
    b, a = str(tmp_path / "truoc.tif"), str(tmp_path / "sau.tif")
    noise = np.random.default_rng(9)
    _write(b, before + noise.normal(0, 2.0, before.shape))  # nhiễu cảm biến khác nhau ở hai ảnh
    _write(a, after + noise.normal(0, 2.0, after.shape))
    return compute(b, a, str(tmp_path / "out"))


def _doi(kq):
    return sum(kq["areas"][k]["area_m2"] for k in (1, 2, 3))


def test_lech_ghep_cuc_bo(tmp_path):
    before, _ = _scene(tron=True)
    rng = np.random.default_rng(5)
    # lệch trơn đến khoảng 0,3 m (1,2 ô) đổi dấu theo vùng; một lệch chung ~0,15 m
    fx = ndi.gaussian_filter(rng.normal(size=(SIZE, SIZE)), 70)
    fy = ndi.gaussian_filter(rng.normal(size=(SIZE, SIZE)), 70)
    fx = 1.2 * fx / np.abs(fx).max() + 0.6
    fy = 1.2 * fy / np.abs(fy).max() - 0.4
    mx = (np.arange(SIZE, dtype=np.float32)[None, :] + fx).astype(np.float32)
    my = (np.arange(SIZE, dtype=np.float32)[:, None] + fy).astype(np.float32)
    after = np.stack([cv2.remap(c, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) for c in before])
    kq = _run(tmp_path, before, after)
    assert _doi(kq) < 30, kq["areas"]


def test_bong_may_mem(tmp_path):
    before, _ = _scene()
    y, x = np.mgrid[:SIZE, :SIZE]
    bong = 1 - 0.3 * np.exp(-((y - 150) ** 2 + (x - 380) ** 2) / (2 * 80.0**2))  # tối đến 30 %, bán kính ~20 m
    after = before * bong[None]
    after[:, 420:500, 60:140] = BARE + 0 * after[:, 420:500, 60:140]  # mất cây thật, 20 m x 20 m
    kq = _run(tmp_path, before, after)
    assert kq["areas"][2]["area_m2"] > 300  # mất cây thật vẫn bắt được
    assert kq["areas"][1]["area_m2"] + kq["areas"][3]["area_m2"] < 30
    assert kq["areas"][2]["area_m2"] < 520  # và không lan ra vùng bóng


def test_nen_trong_dau_hon(tmp_path):
    before, bare = _scene()
    after = before.copy()
    after[:, bare] = before[:, bare] * 0.7 * np.array([0.9, 1.0, 1.1])[:, None]  # bùn ướt: tối, ngả xanh lam
    kq = _run(tmp_path, before, after)
    assert _doi(kq) < 30, kq["areas"]
