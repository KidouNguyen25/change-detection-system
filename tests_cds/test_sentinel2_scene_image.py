import io
from types import SimpleNamespace

import pytest
from PIL import Image

from cds.sentinel2 import pipeline

SCENE = "20260109T032019_20260109T033148_T48QXH"
AOI = {"type": "Polygon", "coordinates": [[[106.6, 20.4], [106.62, 20.4], [106.62, 20.42], [106.6, 20.4]]]}


def _png():
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), (10, 120, 30)).save(buffer, format="PNG")
    return buffer.getvalue()


class _FakeImage:
    def __init__(self, urls):
        self.urls = urls

    def select(self, _bands):
        return self

    def clip(self, _geometry):
        return self

    def visualize(self, **_kwargs):
        return self

    def toInt16(self):
        return self

    def getThumbURL(self, params):
        self.urls.append(("thumb", params))
        return "https://earthengine.invalid/thumb"

    def getDownloadURL(self, params):
        self.urls.append(("download", params))
        return "https://earthengine.invalid/download"


def _patch(monkeypatch, bounds, payload):
    urls = []
    geometry = SimpleNamespace(bounds=lambda: SimpleNamespace(getInfo=lambda: bounds))
    ee = SimpleNamespace(ImageCollection=lambda _name: object())
    monkeypatch.setattr(pipeline, "_earth_engine", lambda *_a, **_k: ee)
    monkeypatch.setattr(pipeline, "_geometry", lambda _ee, _aoi: geometry)
    monkeypatch.setattr(pipeline, "_select_scene", lambda *_a: (_FakeImage(urls), {}))
    monkeypatch.setattr(pipeline, "_download_bytes", lambda _url, _limit: payload)
    return urls


def _bounds(west, south, east, north):
    return {"coordinates": [[[west, south], [east, south], [east, north], [west, north], [west, south]]]}


def test_preview_returns_png(monkeypatch):
    urls = _patch(monkeypatch, _bounds(106.6, 20.4, 106.62, 20.42), _png())
    data, media_type, extension = pipeline.scene_image(SCENE, "2026-01-09", AOI, "preview")
    assert media_type == "image/png" and extension == "png" and data.startswith(b"\x89PNG")
    assert urls[0][0] == "thumb"


def test_geotiff_uses_finest_scale_that_fits(monkeypatch):
    urls = _patch(monkeypatch, _bounds(106.6, 20.4, 106.62, 20.42), b"II*\x00fake")
    data, media_type, extension = pipeline.scene_image(SCENE, "2026-01-09", AOI, "geotiff")
    assert media_type == "image/tiff" and extension == "10m.tif"
    assert urls[0][1]["scale"] == 10 and urls[0][1]["format"] == "GEO_TIFF"


def test_geotiff_coarsens_scale_for_large_aoi(monkeypatch):
    urls = _patch(monkeypatch, _bounds(106.54, 20.24, 106.7, 20.63), b"II*\x00fake")
    _data, _media, extension = pipeline.scene_image(SCENE, "2026-01-09", AOI, "geotiff")
    assert extension != "10m.tif"
    assert urls[0][1]["scale"] > 10


def test_unknown_kind_is_rejected():
    with pytest.raises(ValueError):
        pipeline.scene_image(SCENE, "2026-01-09", AOI, "raw")
