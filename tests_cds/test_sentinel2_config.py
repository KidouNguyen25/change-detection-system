import queue
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException

from cds import worker
from cds.app import sentinel2_scenes
from cds.sentinel2 import pipeline
from cds.sentinel2.errors import EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, EarthEngineNotConfigured


def test_sentinel2_scenes_maps_missing_earth_engine_config_to_503(monkeypatch):
    def fail(*args):
        raise EarthEngineNotConfigured()

    monkeypatch.setattr(pipeline, "list_scenes", fail)

    with pytest.raises(HTTPException) as exc:
        sentinel2_scenes(date(2026, 1, 1), {"type": "Polygon"}, 20)

    assert exc.value.status_code == 503
    assert exc.value.detail == EARTH_ENGINE_NOT_CONFIGURED_MESSAGE


def test_sentinel2_worker_reports_missing_config_without_traceback(monkeypatch):
    def fail(*args):
        raise EarthEngineNotConfigured()

    monkeypatch.setattr(pipeline, "run_sentinel2", fail)
    messages = queue.Queue()

    worker._child_sentinel2({}, "out", messages)

    assert messages.get_nowait() == ("error", EARTH_ENGINE_NOT_CONFIGURED_MESSAGE)


def test_pipeline_rejects_missing_earth_engine_configuration(monkeypatch, tmp_path):
    cases = (
        ("", str(tmp_path / "service-account.json")),
        ("test-project", ""),
        ("test-project", str(tmp_path / "missing-service-account.json")),
        ("test-project", str(Path(pipeline.__file__).resolve().parents[2] / "service-account.json")),
    )
    for project, credentials in cases:
        monkeypatch.setenv("CDS_EE_PROJECT", project)
        monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", credentials)
        with pytest.raises(EarthEngineNotConfigured):
            pipeline._earth_engine()


def test_pipeline_uses_current_study_boundary_asset():
    assert pipeline.BOUNDARY_ASSET.endswith("/Ranh_RNM_TB")
