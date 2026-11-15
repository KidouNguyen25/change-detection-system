from types import SimpleNamespace

from cds.sentinel2 import pipeline, vector


class _Image:
    def __init__(self, calls):
        self.calls = calls

    def gt(self, value):
        self.calls["change_values"] = ("gt", value)
        return self

    def lte(self, value):
        self.calls["class_limit"] = value
        return self

    def connectedPixelCount(self, maxSize=10, eightConnected=False):
        self.calls["connected_pixel_count"] = (maxSize, eightConnected)
        return self

    def gte(self, value):
        self.calls["gte_value"] = value
        return self

    def And(self, _other):
        return self

    def updateMask(self, _mask):
        return self

    def rename(self, name):
        self.calls.setdefault("bands", []).append(name)
        return self

    def addBands(self, _other):
        return self

    def reduceToVectors(self, **kwargs):
        self.calls["reduce"] = kwargs
        return self.calls["collection"]


class _Collection:
    def __init__(self, calls, payload):
        self.calls = calls
        self.payload = payload

    def filter(self, condition):
        self.calls["filter"] = condition
        return self

    def getInfo(self):
        return self.payload


def test_pipeline_vectorizes_gain_loss_and_applies_minimum_patch_filter(monkeypatch, tmp_path):
    payload = {"type": "FeatureCollection", "features": []}
    calls = {}
    collection = _Collection(calls, payload)
    calls["collection"] = collection
    image = _Image(calls)
    ee = SimpleNamespace(
        Image=SimpleNamespace(pixelArea=lambda: _Image(calls)),
        Reducer=SimpleNamespace(sum=lambda: SimpleNamespace(setOutputs=lambda names: tuple(names))),
        Filter=SimpleNamespace(gte=lambda key, value: (key, value)),
    )
    written = {}

    def write_exports(features, output_dir):
        written["payload"] = features
        written["output_dir"] = output_dir
        return {"feature_count": 0}

    monkeypatch.setattr(vector, "write_change_exports", write_exports)

    result = pipeline._write_change_vectors(ee, image, "aoi", tmp_path)

    assert result == {"feature_count": 0}
    assert calls["change_values"] == ("gt", 0)
    assert calls["class_limit"] == 2
    assert calls["connected_pixel_count"] == (10, False)
    assert calls["gte_value"] == 10
    assert calls["filter"] == ("area_m2", vector.MIN_PATCH_AREA_M2)
    assert calls["reduce"]["geometry"] == "aoi"
    assert calls["reduce"]["crs"] == pipeline.CRS
    assert calls["reduce"]["scale"] == pipeline.SCALE_METERS
    assert calls["reduce"]["tileScale"] == 8
    assert calls["reduce"]["geometryType"] == "polygon"
    assert written == {"payload": payload, "output_dir": tmp_path}


def test_pipeline_vectorizes_change_vectors(monkeypatch, tmp_path):
    raw_payload = {"type": "FeatureCollection", "features": [{"properties": {"class": 1}}]}
    calls = {}
    collection = _Collection(calls, raw_payload)
    calls["collection"] = collection
    raw_image = _Image(calls)
    ee = SimpleNamespace(
        Image=SimpleNamespace(pixelArea=lambda: _Image(calls)),
        Reducer=SimpleNamespace(sum=lambda: SimpleNamespace(setOutputs=lambda names: tuple(names))),
        Filter=SimpleNamespace(gte=lambda key, value: (key, value)),
    )
    written = {}

    def write_exports(features, output_dir, display_payload=None):
        written["payload"] = features
        written["display_payload"] = display_payload
        written["output_dir"] = output_dir
        return {"feature_count": 0}

    monkeypatch.setattr(vector, "write_change_exports", write_exports)

    result = pipeline._write_change_vectors(ee, raw_image, "aoi", tmp_path)

    assert result == {"feature_count": 0}
    assert written["payload"] == raw_payload
    assert written["display_payload"] is None
    assert written["output_dir"] == tmp_path
