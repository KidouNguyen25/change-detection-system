import json
from datetime import date

from cds import app as cds_app
from cds.sentinel2 import chon_canh

AOI = {"type": "Polygon", "coordinates": [[[106.5, 20.5], [106.6, 20.5], [106.6, 20.6], [106.5, 20.5]]]}


def test_pair_api_uses_environment_credentials_when_user_has_none(monkeypatch):
    expected = {"before": {"scene_id": "old"}, "after": {"scene_id": "new"}}
    calls = []
    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", lambda _user_id: None)
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)

    def select(target_date, aoi, **kwargs):
        calls.append((target_date, aoi, kwargs))
        return expected

    monkeypatch.setattr(chon_canh, "select_scene_pair", select)
    result = cds_app.read_sentinel2_pair(date(2026, 11, 11), json.dumps(AOI), 15, user={"id": "user-1"})

    assert result == expected
    assert calls == [(date(2026, 11, 11), AOI, {"cloud_threshold": 15})]


def test_pair_api_passes_user_credentials_in_memory(monkeypatch):
    credentials = {"type": "service_account", "private_key": "fake-key"}
    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", lambda _user_id: (credentials, "fake-project"))
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)
    calls = []

    def select(target_date, aoi, **kwargs):
        calls.append((target_date, aoi, kwargs))
        return {"tide_source": "Open-Meteo Marine"}

    monkeypatch.setattr(chon_canh, "select_scene_pair", select)
    result = cds_app.read_sentinel2_pair(date(2026, 11, 11), json.dumps(AOI), 25, user={"id": "user-2"})

    assert result["tide_source"] == "Open-Meteo Marine"
    assert calls == [
        (
            date(2026, 11, 11),
            AOI,
            {"credentials_info": credentials, "project": "fake-project", "cloud_threshold": 25},
        )
    ]


def test_pair_api_rejects_aoi_outside_study_boundary(monkeypatch):
    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", lambda _user_id: None)
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)

    def select(*_args, **_kwargs):
        raise ValueError("AOI must stay inside the approved Thai Thuy study boundary.")

    monkeypatch.setattr(chon_canh, "select_scene_pair", select)
    try:
        cds_app.read_sentinel2_pair(date(2026, 11, 11), json.dumps(AOI), 10, user={"id": "user-3"})
    except cds_app.HTTPException as exc:
        assert exc.status_code == 400
    else:
        raise AssertionError("expected HTTP 400")
