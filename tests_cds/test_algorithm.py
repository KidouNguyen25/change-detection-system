import json
import os
import zipfile

import numpy as np
import pytest
import rasterio
import shapefile
from rasterio.transform import from_origin

from cds.algorithm import DataError, compute

SIZE = 400  # pixel, 0,25 m -> 100 m x 100 m
FILES = [
    "lop_bien_dong.tif",
    "bien_dong.shp",
    "bien_dong.shx",
    "bien_dong.dbf",
    "bien_dong.prj",
    "bien_dong.cpg",
    "dien_tich.csv",
    "danh_sach_vung.csv",
    "bao_cao.json",
    "ban_do_bien_dong.png",
    "xem_anh_truoc.jpg",
    "xem_anh_sau.jpg",
    "xem_lop_phu.png",
    "ket_qua.zip",
]


def _write(path, rgb, x0=500000.0, crs="EPSG:32648"):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=SIZE,
        height=SIZE,
        count=3,
        dtype="uint8",
        crs=crs,
        transform=from_origin(x0, 1200000.0, 0.25, 0.25),
    ) as ds:
        ds.write(rgb)


def _pair(tmp_path):
    rng = np.random.default_rng(1)
    base = np.empty((3, SIZE, SIZE), np.float32)
    base[0], base[1], base[2] = 90, 140, 80  # tán xanh
    base += rng.normal(0, 8, base.shape)
    before, after = base.copy(), base.copy()
    # mất cây: 20 m x 20 m trở thành đất trống
    before_loss = (slice(40, 120), slice(40, 120))
    after[0][before_loss], after[1][before_loss], after[2][before_loss] = 150, 130, 110
    # tăng cây: 20 m x 20 m đất trống trở thành tán xanh
    gain = (slice(240, 320), slice(240, 320))
    before[0][gain], before[1][gain], before[2][gain] = 150, 130, 110
    out = []
    for name, arr in (("truoc.tif", before), ("sau.tif", after)):
        p = str(tmp_path / name)
        _write(p, np.clip(arr, 0, 255).astype(np.uint8))
        out.append(p)
    return out


def test_compute_synthetic(tmp_path, monkeypatch):
    monkeypatch.delenv("CDS_CLASS3_ENABLED", raising=False)
    before, after = _pair(tmp_path)
    out = str(tmp_path / "out")
    calls = []
    kq = compute(before, after, out, progress=calls.append)

    for f in FILES:
        assert os.path.isfile(os.path.join(out, f)), f
    assert calls[0] == 0 and calls[-1] == 100 and calls == sorted(calls)

    assert kq["pixel_m"] == pytest.approx(0.25)
    assert [a["class"] for a in kq["areas"]] == [0, 1, 2, 3]
    assert sum(a["area_m2"] for a in kq["areas"]) == pytest.approx(kq["total_area_m2"], rel=1e-3)
    assert kq["areas"][2]["area_m2"] > 100  # mất cây phát hiện được
    assert kq["areas"][1]["area_m2"] > 100  # tăng cây phát hiện được
    west, south, east, north = kq["bounds"]
    assert west < east and south < north
    with open(os.path.join(out, "bao_cao.json"), encoding="utf-8") as f:
        assert json.load(f) == kq

    with rasterio.open(os.path.join(out, "lop_bien_dong.tif")) as ds:
        lop = ds.read(1)
        assert ds.crs.to_epsg() == 32648 and ds.dtypes[0] == "uint8"
    assert set(np.unique(lop[lop != 255])) <= {0, 1, 2, 3}

    r = shapefile.Reader(os.path.join(out, "bien_dong"))
    assert [f[0] for f in r.fields[1:]] == ["CLASS", "CLASS_NAME", "AREA_M2"]
    assert len(r) == kq["polygon_count"] > 0
    shp_area = {c: 0.0 for c in (1, 2, 3)}
    for rec in r.records():
        shp_area[rec["CLASS"]] += rec["AREA_M2"]
    for c in (1, 2, 3):
        assert shp_area[c] == pytest.approx(kq["areas"][c]["area_m2"], rel=1e-3, abs=1.0)

    with zipfile.ZipFile(os.path.join(out, "ket_qua.zip")) as z:
        assert {"bien_dong.shp", "lop_bien_dong.tif", "bao_cao.json"} <= set(z.namelist())


def test_class3_off(tmp_path, monkeypatch):
    before, after = _pair(tmp_path)
    monkeypatch.setenv("CDS_CLASS3_ENABLED", "0")
    kq = compute(before, after, str(tmp_path / "out"))
    assert kq["areas"][3]["area_m2"] == 0


def test_errors(tmp_path):
    before, _ = _pair(tmp_path)
    far = str(tmp_path / "xa.tif")
    _write(far, np.zeros((3, SIZE, SIZE), np.uint8), x0=900000.0)
    with pytest.raises(DataError):
        compute(before, far, str(tmp_path / "o1"))
    bad = tmp_path / "hong.tif"
    bad.write_bytes(b"khong phai anh")
    with pytest.raises(DataError):
        compute(str(bad), before, str(tmp_path / "o2"))
