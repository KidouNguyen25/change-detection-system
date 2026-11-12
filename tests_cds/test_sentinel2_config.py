import queue
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException

from cds import app as cds_app
from cds import worker
from cds.app import sentinel2_scenes
from cds.sentinel2 import pipeline
from cds.sentinel2.errors import EARTH_ENGINE_NOT_CONFIGURED_MESSAGE, EarthEngineNotConfigured


def test_sentinel2_scenes_falls_back_when_user_has_no_credentials(monkeypatch):
    aoi = {"type": "Polygon"}
    calls = []
    credential_lookups = []
    scenes = [{"scene_id": "environment-scene"}]

    def list_scenes(*args, **kwargs):
        calls.append((args, kwargs))
        return scenes

    def get_user_credentials(user_id):
        credential_lookups.append(user_id)
        return None

    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", get_user_credentials)
    monkeypatch.setattr(pipeline, "list_scenes", list_scenes)

    result = sentinel2_scenes(date(2026, 1, 1), aoi, 20, user_id="user-1")

    assert result == scenes
    assert credential_lookups == ["user-1"]
    assert calls == [(("2026-01-01", aoi, 20), {})]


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
