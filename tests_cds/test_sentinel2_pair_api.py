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


def test_pair_api_raises_409_when_stored_credentials_unreadable(monkeypatch):
    def raise_unreadable(_user_id):
        raise cds_app.cds_secrets.UnreadableSecretError(cds_app.cds_secrets.UNREADABLE_EE_KEY_MESSAGE)

    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", raise_unreadable)
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)

    try:
        cds_app.read_sentinel2_pair(date(2026, 11, 11), json.dumps(AOI), 15, user={"id": "user-unreadable"})
    except cds_app.HTTPException as exc:
        assert exc.status_code == 409
        assert exc.detail == "Khóa Earth Engine đã lưu không còn đọc được. Vào Hồ sơ và tải lại tệp JSON khóa."
        assert "ngưỡng mây" not in exc.detail
    else:
        raise AssertionError("expected HTTP 409")


def test_sentinel2_scenes_raises_409_when_unreadable(monkeypatch):
    def raise_unreadable(_user_id):
        raise cds_app.cds_secrets.UnreadableSecretError(cds_app.cds_secrets.UNREADABLE_EE_KEY_MESSAGE)

    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", raise_unreadable)
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)

    try:
        cds_app.sentinel2_scenes(date(2026, 11, 11), AOI, user_id="user-unreadable")
    except cds_app.HTTPException as exc:
        assert exc.status_code == 409
        assert exc.detail == "Khóa Earth Engine đã lưu không còn đọc được. Vào Hồ sơ và tải lại tệp JSON khóa."
    else:
        raise AssertionError("expected HTTP 409")


def test_pair_api_returns_fallback_fields_when_tide_rule_not_met(monkeypatch):
    fallback_result = {
        "target_date": "2026-11-11",
        "cloud_threshold_used": 15.0,
        "before": {"scene_id": "old", "tide_percentile": 45.0, "tide_level_m": 0.8},
        "after": {"scene_id": "new", "tide_percentile": 55.0, "tide_level_m": 0.9},
        "tide_delta_m": 0.1,
        "tide_source": "Open-Meteo Marine",
        "tide_notice": "Notice",
        "tide_rule_met": False,
        "fallback": True,
        "warnings": [
            "Không có cặp cảnh đạt điều kiện triều thấp (30% thấp nhất trong ±45 ngày). "
            "Đây là cặp gần nhất, triều không thấp: cảnh trước ở phân vị 45%, cảnh sau ở phân vị 55%. "
            "Diện tích nước và bùn có thể bị ảnh hưởng."
        ],
    }
    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", lambda _user_id: None)
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)
    monkeypatch.setattr(chon_canh, "select_scene_pair", lambda *a, **k: fallback_result)

    result = cds_app.read_sentinel2_pair(date(2026, 11, 11), json.dumps(AOI), 15, user={"id": "user-fallback"})
    assert result["tide_rule_met"] is False
    assert result["fallback"] is True
    assert len(result["warnings"]) == 1
    assert "Không có cặp cảnh đạt điều kiện triều thấp" in result["warnings"][0]


def test_pair_api_forwards_compare_date(monkeypatch):
    expected = {"before": {"scene_id": "old"}, "after": {"scene_id": "new"}, "compare_date": "2025-11-25"}
    calls = []
    monkeypatch.setattr(cds_app.cds_secrets, "get_user_ee_credentials", lambda _user_id: None)
    monkeypatch.setattr(cds_app, "validate_sentinel2_aoi", lambda value: value)

    def select(target_date, aoi, **kwargs):
        calls.append((target_date, aoi, kwargs))
        return expected

    monkeypatch.setattr(chon_canh, "select_scene_pair", select)
    result = cds_app.read_sentinel2_pair(
        date(2026, 10, 16),
        json.dumps(AOI),
        15,
        compare_date=date(2025, 11, 25),
        user={"id": "user-1"},
    )

    assert result == expected
    assert calls == [(date(2026, 10, 16), AOI, {"cloud_threshold": 15, "compare_date": date(2025, 11, 25)})]


def test_pair_api_rejects_compare_date_on_or_after_target():
    try:
        cds_app.read_sentinel2_pair(
            date(2026, 10, 16),
            json.dumps(AOI),
            15,
            compare_date=date(2026, 10, 16),
            user={"id": "user-1"},
        )
    except cds_app.HTTPException as exc:
        assert exc.status_code == 400
        assert exc.detail == "Ngày so sánh phải trước ngày mục tiêu."
    else:
        raise AssertionError("expected HTTP 400")

    try:
        cds_app.read_sentinel2_pair(
            date(2026, 10, 16),
            json.dumps(AOI),
            15,
            compare_date=date(2026, 10, 17),
            user={"id": "user-1"},
        )
    except cds_app.HTTPException as exc:
        assert exc.status_code == 400
        assert exc.detail == "Ngày so sánh phải trước ngày mục tiêu."
    else:
        raise AssertionError("expected HTTP 400")


def test_sentinel2_params_accepts_string_scenes_and_classifier_mode():
    params = cds_app.Sentinel2Params(
        before_date=date(2025, 11, 20),
        after_date=date(2026, 10, 13),
        before_scene_id="before_1",
        after_scene_id="after_1",
        before_scenes=["before_1", "before_2"],
        after_scenes=["after_1", "after_2", "after_3"],
        classifier_mode="teacher",
        reproduce=True,
    )
    assert params.classifier_mode == "teacher"
    assert params.before_scenes == ["before_1", "before_2"]
    assert params.after_scenes == ["after_1", "after_2", "after_3"]
    assert params.reproduce is True
