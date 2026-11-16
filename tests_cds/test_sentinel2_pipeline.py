import json
import sys
from datetime import datetime, timezone
from types import ModuleType, SimpleNamespace

import pytest

from cds.sentinel2 import pipeline


AOI = {
    "type": "Polygon",
    "coordinates": [[[106.5, 20.4], [106.6, 20.4], [106.6, 20.5], [106.5, 20.5], [106.5, 20.4]]],
}


class _Reducer:
    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        return self.name == other

    def combine(self, other, sharedInputs=False):
        assert other == "median"
        assert sharedInputs
        return _Reducer("combined")


class _Number:
    def __init__(self, value):
        self.value = value.value if isinstance(value, _Number) else value

    def getInfo(self):
        return self.value

    def subtract(self, other):
        return _Number(self.value - (other.value if isinstance(other, _Number) else other))

    def multiply(self, other):
        return _Number(self.value * other)


class _Dictionary:
    def __init__(self, values):
        self.values = values

    def contains(self, key):
        return key in self.values

    def get(self, key):
        return self.values.get(key)

    def getInfo(self):
        return {key: value.value if isinstance(value, _Number) else value for key, value in self.values.items()}


class _Feature:
    def __init__(self, properties):
        self.properties = properties

    def getInfo(self):
        return {"properties": _Dictionary(self.properties).getInfo()}


class _List:
    def __init__(self, items):
        self.items = items

    def map(self, function):
        return _List([function(item) for item in self.items])

    def size(self):
        return _Number(len(self.items))

    def slice(self, start, end=None):
        return _List(self.items[start:end])

    def getInfo(self):
        return [item.getInfo() for item in self.items]


class _FakeSmileRF:
    def train(self, **_kwargs):
        return _FakeClassifier()


class _FakeClassifier:
    def setOutputMode(self, _mode):
        return self

    def __eq__(self, other):
        return other == "classifier-v2" or self is other


class _Image:
    def __init__(self, ee, scene_id="scene", day="2026-01-01"):
        self.ee = ee
        self.scene_id = scene_id
        self.day = day

    def linkCollection(self, *_args):
        return self

    def sampleRegions(self, **_kwargs):
        class _SampleRegions:
            def merge(self, _other):
                return self

        return _SampleRegions()

    def select(self, bands):
        self.ee.selected_bands.append(bands)
        return self

    def divide(self, *_args):
        return self

    def multiply(self, *_args):
        return self

    def add(self, *_args):
        return self

    def subtract(self, *_args):
        return self

    def pow(self, *_args):
        return self

    def max(self, *_args):
        return self

    def sqrt(self):
        return self

    def rename(self, *_args):
        return self

    def addBands(self, *_args):
        return self

    def updateMask(self, *_args):
        self.ee.mask_updates.extend(_args)
        return self

    def unmask(self, *args):
        self.ee.unmask_calls.append(args)
        return self

    def clip(self, *_args):
        return self

    def classify(self, classifier):
        self.ee.used_classifiers.append(classifier)
        return self

    def toInt16(self):
        return self

    def arrayGet(self, *_args):
        return self

    def lte(self, value):
        self.ee.thresholds.append(value)
        return self

    def gte(self, value):
        self.ee.thresholds.append(value)
        return self

    def reduceRegion(self, reducer, **_kwargs):
        if reducer == "mean":
            return _Dictionary({"cs": 0.75})
        if reducer == "combined":
            return _Dictionary({"coverage_mean": 0.995, "clear_mean": 0.95, "b4_median": 0.02})
        return _Dictionary(
            {
                "gain_m2": 1200,
                "loss_m2": 3400,
                "valid_m2": 9000,
                "total_m2": 10000,
            }
        )

    def reduceRegions(self, **_kwargs):
        class _ReducedRegions:
            def aggregate_mean(self, _field):
                return _Number(0.99)

        return _ReducedRegions()

    def get(self, key):
        values = {
            "system:index": self.scene_id,
            "system:time_start": int(datetime.fromisoformat(self.day).replace(tzinfo=timezone.utc).timestamp() * 1000),
            "MGRS_TILE": "48NWJ",
            "CLOUDY_PIXEL_PERCENTAGE": 12.34,
        }
        return values[key]

    def toDictionary(self, keys):
        return _Dictionary({key: self.get(key) for key in keys})

    def mask(self):
        return self

    def reduce(self, *_args):
        return self

    def eq(self, *_args):
        return self

    def neq(self, *_args):
        return self

    def lt(self, *_args):
        self.ee.thresholds.append(_args[0])
        return self

    def And(self, *_args):
        return self

    def Or(self, *_args):
        return self

    def where(self, *_args):
        return self


class _ImageFactory:
    def __init__(self, ee):
        self.ee = ee

    def __call__(self, value):
        if isinstance(value, _Image):
            return value
        return _Image(self.ee)

    def constant(self, _value):
        return _Image(self.ee)

    def pixelArea(self):
        return _Image(self.ee)


class _Collection:
    def __init__(self, ee, _asset):
        self.ee = ee
        self.day = "2026-01-01"
        self.scene_id = None

    def filterDate(self, start, _end):
        self.day = start
        return self

    def filterBounds(self, _geometry):
        return self

    def sort(self, _property):
        return self

    def limit(self, _limit):
        return self

    def toList(self, _limit):
        return _List([_Image(self.ee, f"scene-{self.day}", self.day)])

    def filter(self, condition):
        self.scene_id = condition[1]
        return self

    def size(self):
        return _Number(1)

    def first(self):
        return _Image(self.ee, self.scene_id, self.day)


class _Date:
    def __init__(self, milliseconds):
        self.milliseconds = milliseconds

    def format(self, _pattern):
        return datetime.fromtimestamp(self.milliseconds / 1000, timezone.utc).strftime("%Y-%m-%d")


class _FakeEE:
    def __init__(self):
        self.selected_bands = []
        self.thresholds = []
        self.used_classifiers = []
        self.unmask_calls = []
        self.mask_updates = []
        self.Image = _ImageFactory(self)
        self.ImageCollection = lambda asset: _Collection(self, asset)
        self.Number = _Number
        self.Date = _Date
        self.Feature = lambda _geometry, properties: _Feature(properties)
        self.Filter = type("Filter", (), {"eq": staticmethod(lambda key, value: (key, value))})
        self.Reducer = type(
            "Reducer",
            (),
            {
                "mean": staticmethod(lambda: _Reducer("mean")),
                "median": staticmethod(lambda: _Reducer("median")),
                "min": staticmethod(lambda: _Reducer("min")),
                "sum": staticmethod(lambda: _Reducer("sum")),
                "first": staticmethod(lambda: _Reducer("first")),
            },
        )
        self.Algorithms = type(
            "Algorithms", (), {"If": staticmethod(lambda condition, yes, no: yes if condition else no)}
        )
        self.Classifier = type(
            "Classifier",
            (),
            {
                "load": staticmethod(lambda _asset: _FakeClassifier()),
                "smileRandomForest": staticmethod(lambda **_kwargs: _FakeSmileRF()),
            },
        )
        self.data = type("Data", (), {"getAsset": staticmethod(lambda _asset: {"type": "CLASSIFIER"})})
        self.FeatureCollection = lambda payload: payload


def _use_fake(monkeypatch, ee):
    monkeypatch.setattr(pipeline, "_earth_engine", lambda credentials_info=None, project=None: ee)
    monkeypatch.setattr(pipeline, "_geometry", lambda _ee, _aoi: "aoi")


def test_earth_engine_initializes_with_service_account_file(monkeypatch, tmp_path):
    credential_file = tmp_path / "service-account.json"
    credential_file.touch()
    project = "fake-ee-project"
    credentials = object()
    calls = {}

    class FakeCredentials:
        @staticmethod
        def from_service_account_file(filename, scopes):
            calls["credentials"] = (filename, scopes)
            return credentials

    service_account = ModuleType("google.oauth2.service_account")
    service_account.Credentials = FakeCredentials
    oauth2 = ModuleType("google.oauth2")
    oauth2.service_account = service_account
    google = ModuleType("google")
    google.__path__ = []
    ee = ModuleType("ee")
    ee.Initialize = lambda supplied_credentials, project: calls.update(initialize=(supplied_credentials, project))
    ee.data = SimpleNamespace(setDeadline=lambda _value: None, setMaxRetries=lambda _value: None)

    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.oauth2", oauth2)
    monkeypatch.setitem(sys.modules, "google.oauth2.service_account", service_account)
    monkeypatch.setitem(sys.modules, "ee", ee)
    monkeypatch.setenv("CDS_EE_PROJECT", project)
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(credential_file))
    monkeypatch.setattr(pipeline, "_initialized_project", None)

    pipeline._earth_engine()

    assert calls["credentials"] == (
        str(credential_file.resolve()),
        ["https://www.googleapis.com/auth/earthengine"],
    )
    assert calls["initialize"] == (credentials, project)


def test_earth_engine_initializes_with_in_memory_service_account(monkeypatch):
    credentials_info = {
        "type": "service_account",
        "client_email": "fake@example.invalid",
        "private_key": "fake-private-key",
    }
    project = "fake-user-ee-project"
    credentials = object()
    calls = {}

    class FakeCredentials:
        @staticmethod
        def from_service_account_info(info, scopes):
            calls["credentials"] = (info, scopes)
            return credentials

    service_account = ModuleType("google.oauth2.service_account")
    service_account.Credentials = FakeCredentials
    oauth2 = ModuleType("google.oauth2")
    oauth2.service_account = service_account
    google = ModuleType("google")
    google.__path__ = []
    ee = ModuleType("ee")
    ee.Initialize = lambda supplied_credentials, project: calls.update(initialize=(supplied_credentials, project))
    ee.data = SimpleNamespace(setDeadline=lambda _value: None, setMaxRetries=lambda _value: None)

    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.oauth2", oauth2)
    monkeypatch.setitem(sys.modules, "google.oauth2.service_account", service_account)
    monkeypatch.setitem(sys.modules, "ee", ee)
    monkeypatch.setattr(pipeline, "_initialized_project", "cached-env-project")

    result = pipeline._earth_engine(credentials_info=credentials_info, project=project)

    assert result is ee
    assert calls["credentials"][0] is credentials_info
    assert calls["credentials"][1] == ["https://www.googleapis.com/auth/earthengine"]
    assert calls["initialize"] == (credentials, project)
    assert pipeline._initialized_project is None


def test_list_scenes_returns_contract_fields_from_fake_adapter(monkeypatch):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)

    scenes = pipeline.list_scenes("2026-01-01", AOI, 20)

    assert scenes == [
        {
            "scene_id": "scene-2026-01-01",
            "date": "2026-01-01",
            "tile": "48NWJ",
            "cloud_pct": 12.3,
            "clear_aoi_pct": 75.0,
        }
    ]
    assert ee.thresholds == [pipeline.CLOUD_SCORE_THRESHOLD]


def test_list_scene_candidates_returns_quality_metrics_from_one_reduction(monkeypatch):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)

    scenes = pipeline.list_scene_candidates("2026-01-01", "2026-01-10", AOI)

    assert len(scenes) == 1
    assert abs(scenes[0]["aoi_cloud_pct"] - 5.0) < 1e-9
    assert scenes[0]["coverage_pct"] == 99.5
    assert scenes[0]["b4_median"] == 0.02
    assert ee.unmask_calls == [(0, False), (0, False)]


def test_list_scene_candidates_applies_closed_forest_mask_to_b4_only(monkeypatch):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    closed_forest_mask = object()

    scenes = pipeline.list_scene_candidates("2026-01-01", "2026-01-10", AOI, closed_forest_mask=closed_forest_mask)

    assert len(scenes) == 1
    assert ee.mask_updates.count(closed_forest_mask) == 1
    assert ee.unmask_calls == [(0, False), (0, False)]


def test_list_scene_candidates_builds_provisional_closed_forest_mask(monkeypatch):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    scenes = pipeline.list_scene_candidates(
        "2026-01-01",
        "2026-01-10",
        AOI,
        closed_forest_mask=pipeline.PROVISIONAL_CLOSED_FOREST_MASK,
    )
    assert len(scenes) == 1
    assert pipeline.PROVISIONAL_EVI2_THRESHOLD in ee.thresholds
    assert len(ee.mask_updates) == 2


def test_list_scene_candidates_computes_sample_clean_pct_for_teacher_samples(monkeypatch):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.setattr(pipeline, "_training_samples", lambda _ee: "samples")
    scenes = pipeline.list_scene_candidates(
        "2026-01-01",
        "2026-01-10",
        AOI,
        closed_forest_mask=pipeline.TEACHER_CLOSED_FOREST_SAMPLES,
    )
    assert len(scenes) == 1
    assert scenes[0]["sample_clean_pct"] == 99.0


def test_list_scene_candidates_batches_reduction_queries(monkeypatch):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    images = [_Image(ee, f"scene-{i}", "2026-01-01") for i in range(9)]
    collection = _Collection(ee, pipeline.S2_COLLECTION)
    collection.toList = lambda _limit: _List(images)
    ee.ImageCollection = lambda _asset: collection

    scenes = pipeline.list_scene_candidates("2026-01-01", "2026-01-10", AOI)

    assert len(scenes) == 9


def test_classify_uses_fourteen_feature_bands_and_cloud_score_mask(monkeypatch):
    ee = _FakeEE()
    image = _Image(ee, "scene", "2026-01-01")
    cloud_scores = _Collection(ee, pipeline.CLOUD_SCORE_COLLECTION)
    classifier = ee.Classifier.load(pipeline.CLASSIFIER_ASSET)

    result = pipeline._classify(ee, image, cloud_scores, "aoi", classifier)

    assert result is image
    assert list(pipeline.REFLECTANCE_BANDS) in ee.selected_bands
    assert list(pipeline.FEATURE_BANDS) in ee.selected_bands
    assert len(pipeline.FEATURE_BANDS) == 14
    assert ee.thresholds == [pipeline.CLOUD_SCORE_THRESHOLD]
    assert ee.used_classifiers == ["classifier-v2"]


def test_classifier_mode_rejects_unknown_value(monkeypatch):
    monkeypatch.delenv(pipeline.CLASSIFIER_MODE_ENV, raising=False)
    assert pipeline._classifier_mode() == pipeline.CLASSIFIER_MODE_TEACHER
    monkeypatch.setenv(pipeline.CLASSIFIER_MODE_ENV, "unknown")
    with pytest.raises(ValueError, match="CDS_S2_CLASSIFIER_MODE must be 'teacher', 'retrained', or 'provisional'"):
        pipeline._classifier_mode()


def test_training_samples_payload_matches_teacher_classes():
    payload = pipeline._training_samples_payload_from_disk()
    classes = [feature["properties"]["class"] for feature in payload["features"]]
    assert len(classes) == 572
    assert {value: classes.count(value) for value in set(classes)} == {0: 400, 1: 91, 2: 80, 3: 1}


def test_classify_provisional_uses_rules_without_classifier():
    ee = _FakeEE()
    image = _Image(ee, "scene", "2026-01-01")
    cloud_scores = _Collection(ee, pipeline.CLOUD_SCORE_COLLECTION)

    result = pipeline._classify_provisional(ee, image, cloud_scores, "aoi")

    assert isinstance(result, _Image)
    assert ee.used_classifiers == []
    assert list(pipeline.REFLECTANCE_BANDS) in ee.selected_bands
    assert pipeline.PROVISIONAL_EVI2_THRESHOLD in ee.thresholds
    assert pipeline.PROVISIONAL_WATER_EVI2_MAX in ee.thresholds
    assert pipeline.PROVISIONAL_MUD_EVI2_MAX in ee.thresholds
    assert pipeline.PROVISIONAL_MUD_NDRE_MAX in ee.thresholds


def test_run_sentinel2_uses_provisional_classifier_rules(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.setenv(pipeline.CLASSIFIER_MODE_ENV, pipeline.CLASSIFIER_MODE_PROVISIONAL)
    monkeypatch.setattr(
        pipeline,
        "_classify_provisional",
        lambda _ee, image, _cloud, _geometry: _Image(_ee, image.scene_id, image.day),
    )
    monkeypatch.setattr(pipeline, "_download_preview", lambda *_args: None)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})
    monkeypatch.setattr(
        ee.Classifier,
        "load",
        lambda _asset: (_ for _ in ()).throw(AssertionError("teacher model loaded")),
    )

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda *_args: None,
    )

    assert result["classification"] == "provisional"
    assert result["model_asset"] is None
    assert result["classification_thresholds"]["order"] == pipeline.PROVISIONAL_CLASS_ORDER
    assert "awaiting teacher classifier confirmation" in result["classification_notice"]


def test_run_sentinel2_uses_retrained_classifier(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.setenv(pipeline.CLASSIFIER_MODE_ENV, pipeline.CLASSIFIER_MODE_RETRAINED)
    retrained = _FakeClassifier()
    calls = []
    monkeypatch.setattr(
        pipeline,
        "_retrained_classifier",
        lambda *_args: calls.append(_args) or retrained,
    )
    monkeypatch.setattr(
        pipeline,
        "_classify",
        lambda _ee, image, _cloud, _geometry, _classifier: _Image(_ee, image.scene_id, image.day),
    )
    monkeypatch.setattr(pipeline, "_download_preview", lambda *_args: None)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda *_args: None,
    )

    assert len(calls) == 1
    assert result["classification"] == "retrained_from_teacher_samples"
    assert result["classification_thresholds"]["trees"] == 500
    assert result["classification_thresholds"]["seed"] == 42
    assert "retrained" in result["classification_notice"]


def test_run_sentinel2_writes_previews_and_statistics(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.setenv(pipeline.CLASSIFIER_MODE_ENV, pipeline.CLASSIFIER_MODE_TEACHER)
    monkeypatch.setattr(
        pipeline,
        "_classify",
        lambda _ee, image, _cloud, _geometry, _classifier: _Image(_ee, image.scene_id, image.day),
    )

    def write_preview(_image, _palette, _minimum, _maximum, _geometry, output):
        output.write_bytes(b"fake-preview")

    monkeypatch.setattr(pipeline, "_download_preview", write_preview)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})
    progress = []

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda percent, _step: progress.append(percent),
    )

    assert result["gain_m2"] == 1200
    assert result["loss_m2"] == 3400
    assert "gain_raw_m2" not in result
    assert "loss_raw_m2" not in result
    assert "stable_m2" not in result
    assert "confidence_threshold" not in result
    assert "confidence_level" not in result
    assert result["areas"] == {"gain": 1200, "loss": 3400}
    assert "raw_areas" not in result
    assert result["valid_pct"] == 90
    assert result["invalid_pct"] == 10
    assert result["before_scene"]["date"] == "2026-01-01"
    assert result["after_scene"]["date"] == "2026-02-01"
    assert progress[-1] == 100
    assert (tmp_path / "s2_truoc.png").is_file()
    assert (tmp_path / "s2_sau.png").is_file()
    assert (tmp_path / "s2_bien_dong.png").is_file()
    assert (tmp_path / "s2_thong_ke.json").is_file()
    assert (tmp_path / "s2_thong_ke.csv").is_file()
    stats_json = json.loads((tmp_path / "s2_thong_ke.json").read_text(encoding="utf-8"))
    assert "stable_m2" not in stats_json
    assert stats_json["areas"] == {"gain": 1200, "loss": 3400}
    assert "confidence_threshold" not in stats_json
    assert "confidence_level" not in stats_json
    stats_csv = (tmp_path / "s2_thong_ke.csv").read_text(encoding="utf-8")
    assert "stable_m2" not in stats_csv
    assert "gain_m2,1200.0,m2" in stats_csv
    assert "loss_m2,3400.0,m2" in stats_csv
    assert "gain_count,0,count" in stats_csv
    assert "loss_count,0,count" in stats_csv
    assert "feature_count,0,count" in stats_csv
    assert (tmp_path / "s2_truy_van.json").is_file()
    query_payload = json.loads((tmp_path / "s2_truy_van.json").read_text(encoding="utf-8"))
    assert query_payload["before_scene_id"] == "before-scene"
    assert query_payload["after_scene_id"] == "after-scene"
    assert query_payload["before_scenes"] == ["before-scene"]
    assert query_payload["after_scenes"] == ["after-scene"]
    assert query_payload["cloud_threshold"] == 10.0


class _PixelRaster:
    def __init__(self, values, valid=None, name=None):
        self.values = list(values)
        self.valid = list(valid) if valid is not None else [True] * len(self.values)
        self.name = name

    def mask(self):
        return _PixelRaster(self.valid)

    def reduce(self, _reducer):
        return self

    def _combine(self, other, operation):
        return _PixelRaster(
            [operation(left, right) for left, right in zip(self.values, other.values)],
            [left and right for left, right in zip(self.valid, other.valid)],
        )

    def And(self, other):
        return self._combine(other, lambda left, right: bool(left and right))

    def Or(self, other):
        return self._combine(other, lambda left, right: bool(left or right))

    def eq(self, value):
        return _PixelRaster([item == value for item in self.values], self.valid)

    def neq(self, value):
        return _PixelRaster([item != value for item in self.values], self.valid)

    def where(self, condition, value):
        values = [
            value if matches and is_valid else item
            for item, matches, is_valid in zip(self.values, condition.values, condition.valid)
        ]
        return _PixelRaster(values, self.valid)

    def updateMask(self, mask):
        return _PixelRaster(
            self.values,
            [left and right and bool(masked) for left, right, masked in zip(self.valid, mask.valid, mask.values)],
            self.name,
        )

    def rename(self, name):
        return _PixelRaster(self.values, self.valid, name)

    def arrayGet(self, *_args):
        return self

    def lte(self, value):
        return _PixelRaster([item <= value for item in self.values], self.valid)

    def gte(self, value):
        return _PixelRaster([item >= value for item in self.values], self.valid)

    def addBands(self, other):
        return _PixelBands([self, other])


class _PixelBands:
    def __init__(self, images):
        self.images = images

    def addBands(self, other):
        return _PixelBands([*self.images, other])

    def reduceRegion(self, **_kwargs):
        return _Dictionary(
            {
                image.name: sum(value for value, valid in zip(image.values, image.valid) if valid)
                for image in self.images
            }
        )


def test_run_sentinel2_counts_change_matrix_and_excludes_masked_pixels(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.setenv(pipeline.CLASSIFIER_MODE_ENV, pipeline.CLASSIFIER_MODE_TEACHER)
    before = _PixelRaster([1, 0, 1, 0, 0], [True, True, True, True, False])
    after = _PixelRaster([0, 1, 0, 0, 1], [True, True, False, True, True])
    previews = []

    def classify(_ee, image, _cloud, _geometry, _classifier):
        return before if image.scene_id == "before-scene" else after

    def write_preview(image, _palette, _minimum, _maximum, _geometry, output):
        previews.append(image)
        output.write_bytes(b"fake-preview")

    monkeypatch.setattr(pipeline, "_classify", classify)
    monkeypatch.setattr(pipeline, "_download_preview", write_preview)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})
    ee.Image.constant = lambda _value: _PixelRaster([0] * 5)
    ee.Image.pixelArea = lambda: _PixelRaster([100] * 5)

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda *_args: None,
    )

    assert result["gain_m2"] == 100
    assert result["loss_m2"] == 100
    assert "stable_m2" not in result
    assert result["valid_m2"] == 300
    assert result["invalid_m2"] == 200
    assert previews[2].values == [1, 2, 0, 0, 0]
    assert previews[2].valid == [True, True, False, False, False]


class _FakeGeometry:
    def __init__(self, area_m2, inside_m2=0):
        self.area_m2 = area_m2
        self.inside_m2 = inside_m2

    def intersection(self, _other, maxError=None):
        return _FakeGeometry(self.inside_m2)

    def area(self, maxError=None):
        return self

    def getInfo(self):
        return self.area_m2


def _fake_earth_engine(inside_m2):
    return SimpleNamespace(
        Geometry=lambda _aoi: _FakeGeometry(1_000_000, inside_m2),
        FeatureCollection=lambda _asset: SimpleNamespace(geometry=lambda maxError=None: object()),
    )


AOI_POLYGON = {"type": "Polygon", "coordinates": [[[106.6, 20.4], [106.61, 20.4], [106.61, 20.41], [106.6, 20.4]]]}


def test_geometry_is_clipped_to_study_boundary():
    clipped = pipeline._geometry(_fake_earth_engine(250_000), AOI_POLYGON)
    assert clipped.area_m2 == 250_000


def test_geometry_without_overlap_is_rejected():
    with pytest.raises(ValueError, match="overlap"):
        pipeline._geometry(_fake_earth_engine(50), AOI_POLYGON)


def test_run_sentinel2_uses_teacher_asset_when_accessible(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.delenv(pipeline.CLASSIFIER_MODE_ENV, raising=False)
    monkeypatch.setattr(
        pipeline,
        "_classify",
        lambda _ee, image, _cloud, _geometry, _classifier: _Image(_ee, image.scene_id, image.day),
    )
    monkeypatch.setattr(pipeline, "_download_preview", lambda *_args: None)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda *_args: None,
    )

    assert result["model_asset"] == pipeline.CLASSIFIER_ASSET
    assert result["model_used"] == "teacher_asset"
    assert result["classification"] == "teacher_model"
    assert "Teacher Random Forest model" in result["classification_notice"]


class _StrictClassifierAsset:
    """Mock an Earth Engine saved asset that only supports CLASSIFICATION mode."""

    def setOutputMode(self, mode):
        if mode != "CLASSIFICATION":
            raise RuntimeError("Image.classify: Trainer only supports the mode 'CLASSIFICATION'")
        return self

    def __eq__(self, other):
        return other == "classifier-v2" or self is other


def test_run_sentinel2_teacher_asset_does_not_call_set_output_mode_on_asset(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.delenv(pipeline.CLASSIFIER_MODE_ENV, raising=False)

    strict_asset = _StrictClassifierAsset()
    ee.Classifier.load = lambda _asset: strict_asset

    retrained = _FakeClassifier()
    retrained_calls = []
    monkeypatch.setattr(
        pipeline,
        "_retrained_classifier",
        lambda *_args: retrained_calls.append(_args) or retrained,
    )
    monkeypatch.setattr(
        pipeline,
        "_classify",
        lambda _ee, image, _cloud, _geometry, _classifier: _Image(_ee, image.scene_id, image.day),
    )
    monkeypatch.setattr(pipeline, "_download_preview", lambda *_args: None)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda *_args: None,
    )

    assert result["model_asset"] == pipeline.CLASSIFIER_ASSET
    assert result["model_used"] == "teacher_asset"
    assert result["classification"] == "teacher_model"
    assert len(retrained_calls) == 0


def test_run_sentinel2_falls_back_to_retrained_when_teacher_asset_unreadable(monkeypatch, tmp_path):
    ee = _FakeEE()
    _use_fake(monkeypatch, ee)
    monkeypatch.delenv(pipeline.CLASSIFIER_MODE_ENV, raising=False)

    def fail_get_asset(_asset_id):
        raise RuntimeError("Asset does not exist or permission denied.")

    ee.data.getAsset = fail_get_asset

    retrained = _FakeClassifier()
    retrained_calls = []
    monkeypatch.setattr(
        pipeline,
        "_retrained_classifier",
        lambda *_args: retrained_calls.append(_args) or retrained,
    )
    monkeypatch.setattr(
        pipeline,
        "_classify",
        lambda _ee, image, _cloud, _geometry, _classifier: _Image(_ee, image.scene_id, image.day),
    )
    monkeypatch.setattr(pipeline, "_download_preview", lambda *_args: None)
    monkeypatch.setattr(pipeline, "_write_change_vectors", lambda *_args: {"feature_count": 0})

    result = pipeline.run_sentinel2(
        {
            "before_date": "2026-01-01",
            "after_date": "2026-02-01",
            "before_scene_id": "before-scene",
            "after_scene_id": "after-scene",
            "aoi": AOI,
        },
        str(tmp_path),
        lambda *_args: None,
    )

    assert len(retrained_calls) == 1
    assert result["model_asset"] is None
    assert result["model_used"] == "retrained_from_teacher_samples"
    assert result["classification"] == "retrained_from_teacher_samples"
    assert any("chưa có quyền đọc (Reader)" in w for w in result["warnings"])


def test_write_statistics_includes_teacher_matching_metrics(tmp_path):
    stats = {
        "gain_m2": 3190000.0,
        "loss_m2": 220000.0,
        "gain_ha": 319.0,
        "loss_ha": 22.0,
        "gain_count": 658,
        "loss_count": 88,
        "feature_count": 746,
        "total_m2": 337440000.0,
        "valid_m2": 302190000.0,
        "invalid_m2": 35250000.0,
        "valid_pct": 89.55,
        "invalid_pct": 10.45,
        "before_valid_ha": 30334.33,
        "before_cloud_ha": 3410.18,
        "before_forest_raw_ha": 3090.21,
        "before_forest_filtered_ha": 3048.67,
        "after_valid_ha": 33630.01,
        "after_cloud_ha": 114.5,
        "after_forest_raw_ha": 3512.53,
        "after_forest_filtered_ha": 3464.26,
        "common_valid_ha": 30219.83,
        "before_forest_common_ha": 3070.27,
        "after_forest_common_ha": 3512.44,
        "forest_both_ha": 3010.44,
        "loss_raw_ha": 59.82,
        "gain_raw_ha": 502.0,
        "before_scenes_stats": [
            {"scene_id": "s1", "used_ha": 15062.92, "forest_ha": 1618.92},
            {"scene_id": "s2", "used_ha": 15271.41, "forest_ha": 1471.29},
        ],
        "after_scenes_stats": [
            {"scene_id": "s3", "used_ha": 30680.45, "forest_ha": 3265.43},
            {"scene_id": "s4", "used_ha": 2811.42, "forest_ha": 232.54},
            {"scene_id": "s5", "used_ha": 138.14, "forest_ha": 14.56},
        ],
    }
    pipeline._write_statistics(tmp_path, stats)

    json_file = tmp_path / "s2_thong_ke.json"
    assert json_file.is_file()
    loaded_json = json.loads(json_file.read_text(encoding="utf-8"))
    assert loaded_json["gain_raw_ha"] == 502.0
    assert loaded_json["loss_raw_ha"] == 59.82
    assert loaded_json["before_forest_filtered_ha"] == 3048.67
    assert len(loaded_json["after_scenes_stats"]) == 3

    csv_file = tmp_path / "s2_thong_ke.csv"
    assert csv_file.is_file()
    csv_content = csv_file.read_text(encoding="utf-8")
    assert "gain_raw_ha,502.0,ha" in csv_content
    assert "loss_raw_ha,59.82,ha" in csv_content
    assert "before_forest_filtered_ha,3048.67,ha" in csv_content
    assert "before_scene_1_used_ha,15062.92,ha" in csv_content
    assert "after_scene_3_forest_ha,14.56,ha" in csv_content
