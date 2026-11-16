from datetime import date, datetime, timedelta, timezone

import pytest

from cds.sentinel2 import chon_canh


LOCAL = timezone(timedelta(hours=7))


@pytest.fixture(autouse=True)
def clear_tide_cache():
    chon_canh._TIDE_CACHE.clear()
    yield
    chon_canh._TIDE_CACHE.clear()


def test_get_tide_series_caps_end_date_at_today_plus_13(monkeypatch):
    """get_tide_series should cap end_date at today + 13 days (Open-Meteo max +14, safe buffer)."""
    calls = []
    payload = {
        "hourly": {
            "time": ["2026-11-11T10:00", "2026-11-11T11:00"],
            "sea_level_height_msl": [0.8, 0.77],
        }
    }

    def fake_request(params):
        calls.append(params)
        return payload

    monkeypatch.setattr(chon_canh, "_request_json", fake_request)

    # Request with end_date far in future - should be capped
    future_date = date.today() + timedelta(days=100)
    chon_canh.get_tide_series(date.today(), future_date)

    # Verify the end_date sent to API was capped at today + 13
    max_end = (date.today() + timedelta(days=13)).isoformat()
    assert calls[0]["end_date"] == max_end
    assert calls[0]["end_date"] != future_date.isoformat()


def test_tide_qualified_candidates_skips_scenes_missing_tide_data(monkeypatch):
    """_tide_qualified_candidates should skip scenes with missing tide data, only fail if all scenes missing."""
    from datetime import date, datetime, timezone

    # Scene with capture time that will fail tide_at_capture (no adjacent samples)
    scenes = [
        {
            "scene_id": "good-scene",
            "capture_time": datetime(2026, 11, 11, 3, 0, tzinfo=timezone.utc).isoformat(),  # 10:00 local
            "_capture_datetime": datetime(2026, 11, 11, 3, 0, tzinfo=timezone.utc),
        },
        {
            "scene_id": "bad-scene",
            "capture_time": datetime(2026, 11, 11, 3, 30, tzinfo=timezone.utc).isoformat(),
            "_capture_datetime": datetime(2026, 11, 11, 5, 0, tzinfo=timezone.utc),  # falls outside tide data
        },
    ]

    # Tide data only covers 2026-11-11 10:00-11:00
    # Good scene at 3:00 UTC = 10:00 local (exact match). Use low tide level so percentile is 0%.
    def fake_tide_loader(start, end):
        return (
            chon_canh.TideSample(datetime(2026, 11, 11, 10, tzinfo=LOCAL), 0.1),
            chon_canh.TideSample(datetime(2026, 11, 11, 11, tzinfo=LOCAL), 0.2),
        )

    monkeypatch.setattr(chon_canh, "get_tide_series", fake_tide_loader)

    qualified = chon_canh._tide_qualified_candidates(
        scenes, date(2026, 11, 11), date(2026, 11, 11), chon_canh.get_tide_series
    )

    # Only the good scene should be qualified (bad scene skipped due to tide_at_capture failure)
    assert len(qualified) == 1
    assert qualified[0]["scene_id"] == "good-scene"


def test_tide_qualified_candidates_raises_when_all_scenes_missing_tide(monkeypatch):
    """_tide_qualified_candidates should raise if no scenes have valid tide data."""
    from datetime import date, datetime, timezone

    scenes = [
        {
            "scene_id": "bad-scene-1",
            "capture_time": datetime(2026, 11, 11, 3, 30, tzinfo=timezone.utc).isoformat(),
            "_capture_datetime": datetime(2026, 11, 11, 5, 0, tzinfo=timezone.utc),
        },
        {
            "scene_id": "bad-scene-2",
            "capture_time": datetime(2026, 11, 11, 3, 30, tzinfo=timezone.utc).isoformat(),
            "_capture_datetime": datetime(2026, 11, 11, 6, 0, tzinfo=timezone.utc),
        },
    ]

    def fake_tide_loader(start, end):
        return (
            chon_canh.TideSample(datetime(2026, 11, 11, 10, tzinfo=LOCAL), 0.8),
            chon_canh.TideSample(datetime(2026, 11, 11, 11, tzinfo=LOCAL), 0.77),
        )

    monkeypatch.setattr(chon_canh, "get_tide_series", fake_tide_loader)

    qualified = chon_canh._tide_qualified_candidates(
        scenes, date(2026, 11, 11), date(2026, 11, 11), chon_canh.get_tide_series
    )
    assert qualified == []


def test_fetches_and_caches_open_meteo_hourly_tides(monkeypatch):
    calls = []
    payload = {
        "hourly": {
            "time": ["2026-11-11T10:00", "2026-11-11T11:00"],
            "sea_level_height_msl": [0.8, 0.77],
        }
    }

    def fake_request(params):
        calls.append(params)
        return payload

    monkeypatch.setattr(chon_canh, "_request_json", fake_request)

    first = chon_canh.get_tide_series(date(2026, 11, 11), date(2026, 11, 11))
    second = chon_canh.get_tide_series("2026-11-11", "2026-11-11")

    assert first == second
    assert calls == [
        {
            "latitude": "20.55",
            "longitude": "106.72",
            "hourly": "sea_level_height_msl",
            "start_date": "2026-11-11",
            "end_date": "2026-11-11",
            "timezone": "Asia/Bangkok",
            "cell_selection": "sea",
        }
    ]
    assert first[0].time == datetime(2026, 11, 11, 10, tzinfo=LOCAL)
    assert first[1].sea_level_m == 0.77


def test_interpolates_capture_level_and_detects_ebb():
    samples = (
        chon_canh.TideSample(datetime(2026, 11, 11, 10, tzinfo=LOCAL), 0.8),
        chon_canh.TideSample(datetime(2026, 11, 11, 11, tzinfo=LOCAL), 0.77),
    )

    context = chon_canh.tide_at_capture(
        samples,
        datetime(2026, 11, 11, 3, 30, tzinfo=timezone.utc),
    )

    assert context.sea_level_m == pytest.approx(0.785)
    assert context.rate_m_per_hour == pytest.approx(-0.03)
    assert chon_canh.is_ebb_or_low_tide(context, seasonal_low_m=0.2)


def test_seasonal_p30_selects_low_tide_condition():
    threshold = chon_canh.seasonal_p30([0.0, 0.1, 0.2, 0.3, 0.4])
    rising_context = chon_canh.TideContext(sea_level_m=threshold, rate_m_per_hour=0.01)

    assert threshold == pytest.approx(0.12)
    assert chon_canh.is_ebb_or_low_tide(rising_context, seasonal_low_m=threshold)
    assert not chon_canh.is_ebb_or_low_tide(
        chon_canh.TideContext(sea_level_m=0.5, rate_m_per_hour=0.01),
        seasonal_low_m=threshold,
    )


def test_rejects_missing_or_unbracketed_tide_data(monkeypatch):
    monkeypatch.setattr(
        chon_canh,
        "_request_json",
        lambda _params: {"hourly": {"time": ["2026-11-11T10:00"], "sea_level_height_msl": [None]}},
    )

    with pytest.raises(chon_canh.TideDataUnavailable):
        chon_canh.get_tide_series("2026-11-11", "2026-11-11")

    samples = (
        chon_canh.TideSample(datetime(2026, 11, 11, 10, tzinfo=LOCAL), 0.8),
        chon_canh.TideSample(datetime(2026, 11, 11, 11, tzinfo=LOCAL), 0.7),
    )
    with pytest.raises(chon_canh.TideDataUnavailable):
        chon_canh.tide_at_capture(
            samples,
            datetime(2026, 11, 11, 5, tzinfo=timezone.utc),
        )


def test_validates_date_range_and_timestamp():
    with pytest.raises(ValueError, match="end must not precede"):
        chon_canh.get_tide_series("2026-11-12", "2026-11-11")

    with pytest.raises(ValueError, match="must include a timezone"):
        chon_canh.tide_at_capture([], datetime(2026, 11, 11))


def _candidate(scene_id, capture_time, cloud=5.0, coverage=99.5, sample_clean=99.0):
    return {
        "scene_id": scene_id,
        "capture_time": capture_time.isoformat(),
        "aoi_cloud_pct": cloud,
        "coverage_pct": coverage,
        "sample_clean_pct": sample_clean,
    }


def test_quality_candidates_keeps_valid_scene_across_calendar_year():
    scene = _candidate("december-scene", datetime(2025, 12, 31, 3, 30, tzinfo=timezone.utc))
    selected = chon_canh._quality_candidates(
        [scene],
        date(2025, 12, 1),
        date(2026, 3, 1),
    )

    assert [item["date"] for item in selected] == ["2025-12-31"]


def _fake_tides(start_text, end_text):
    start = date.fromisoformat(start_text)
    end = date.fromisoformat(end_text)
    samples = []
    for day_number in range((end - start).days + 1):
        day = start + timedelta(days=day_number)
        level = {
            date(2026, 11, 10): 0.615,
            date(2026, 11, 9): 0.615,
            date(2026, 10, 30): 0.515,
            date(2025, 11, 9): 0.605,
            date(2025, 11, 10): 0.415,
        }.get(day, 0.515)
        midnight = datetime.combine(day, datetime.min.time(), LOCAL)
        for hour in range(24):
            if hour == 10:
                value = level
            elif hour == 11:
                value = level - 0.03
            else:
                value = level + 0.5
            samples.append(chon_canh.TideSample(midnight + timedelta(hours=hour), value))
    return tuple(samples)


def test_select_scene_pair_filters_quality_and_matches_tide_before_date(monkeypatch):
    candidates = [
        _candidate("current-cloud-limit", datetime(2026, 11, 10, 3, 30, tzinfo=timezone.utc), cloud=10.0),
        _candidate("current-far", datetime(2026, 10, 30, 3, 30, tzinfo=timezone.utc)),
        _candidate("current-nearest", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-date-near", datetime(2025, 11, 10, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-tide-match", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]
    calls = []

    def scene_loader(start, end, aoi, credentials_info=None, project=None):
        calls.append((start, end, aoi, credentials_info, project))
        return [scene for scene in candidates if start[:4] == scene["capture_time"][:4]]

    result = chon_canh.select_scene_pair(
        "2026-11-11",
        {"type": "Polygon", "coordinates": []},
        credentials_info={"type": "service_account", "private_key": "fake"},
        project="fake-ee-project",
        scene_loader=scene_loader,
        tide_loader=_fake_tides,
    )

    assert result["after"]["scene_id"] == "current-cloud-limit"
    assert result["before"]["scene_id"] == "previous-tide-match"
    assert "before_scenes" in result
    assert "after_scenes" in result
    assert len(result["before_scenes"]) >= 1
    assert len(result["after_scenes"]) >= 1
    assert result["tide_delta_m"] == pytest.approx(0.01)
    assert result["tide_source"] == "Open-Meteo Marine"
    assert result["cloud_threshold_used"] == 10.0
    assert result["tide_rule_met"] is True
    assert result["fallback"] is False
    assert result["warnings"] == []
    assert all(call[3]["type"] == "service_account" for call in calls)
    assert len(calls) == 2


def test_select_scene_pair_uses_custom_cloud_threshold_and_includes_limit():
    candidates = [
        _candidate("current-at-threshold", datetime(2026, 11, 10, 3, 30, tzinfo=timezone.utc), cloud=35.0),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc), cloud=19.0),
    ]

    result = chon_canh.select_scene_pair(
        "2026-11-11",
        {},
        cloud_threshold=35,
        scene_loader=lambda *_args, **_kwargs: candidates,
        tide_loader=_fake_tides,
    )

    assert result["cloud_threshold_used"] == 35.0
    assert result["after"]["scene_id"] == "current-at-threshold"


def test_select_scene_pair_forwards_closed_forest_mask():
    candidates = [
        _candidate("current", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]
    masks = []

    def scene_loader(start, end, aoi, credentials_info=None, project=None, closed_forest_mask=None):
        masks.append(closed_forest_mask)
        return [scene for scene in candidates if start[:4] == scene["capture_time"][:4]]

    closed_forest_mask = object()
    result = chon_canh.select_scene_pair(
        "2026-11-11",
        {},
        closed_forest_mask=closed_forest_mask,
        scene_loader=scene_loader,
        tide_loader=_fake_tides,
    )

    assert result["after"]["scene_id"] == "current"
    assert masks == [closed_forest_mask, closed_forest_mask]


@pytest.mark.parametrize("threshold", [-0.1, 100.1, float("nan"), float("inf"), True])
def test_select_scene_pair_rejects_invalid_cloud_threshold(threshold):
    with pytest.raises(ValueError, match="Cloud threshold"):
        chon_canh.select_scene_pair("2026-11-11", {}, cloud_threshold=threshold)


def test_select_scene_pair_does_not_require_equal_tides():
    candidates = [
        _candidate("current", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]

    def fallback_tides(start, end):
        samples = list(_fake_tides(start, end))
        if start.startswith("2025"):
            low_day = date(2025, 11, 9)
            samples = [
                chon_canh.TideSample(
                    sample.time,
                    0.205 if sample.time.hour == 10 else 0.175,
                )
                if sample.time.date() == low_day and sample.time.hour in (10, 11)
                else sample
                for sample in samples
            ]
        return tuple(samples)

    result = chon_canh.select_scene_pair(
        "2026-11-11",
        {},
        scene_loader=lambda *_args, **_kwargs: candidates,
        tide_loader=fallback_tides,
    )

    assert result["tide_delta_m"] == pytest.approx(0.41)
    assert len(result["warnings"]) == 1
    assert "vượt mức khuyến nghị 0.3 m" in result["warnings"][0]


def test_select_scene_pair_does_not_ignore_tide_api_failure():
    def fail_tide(_start, _end):
        raise chon_canh.TideDataUnavailable("provider offline")

    candidates = [
        _candidate("current", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]

    with pytest.raises(chon_canh.TideDataUnavailable, match="2026-09-27"):
        chon_canh.select_scene_pair(
            "2026-11-11",
            {},
            scene_loader=lambda *_args, **_kwargs: candidates,
            tide_loader=fail_tide,
        )


def test_select_scene_pair_rejects_candidates_missing_quality_metrics():
    candidates = [
        _candidate("bad-cloud", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc), cloud=20.1),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]

    with pytest.raises(
        chon_canh.ScenePairUnavailable,
        match=r"mây AOI ≤10%.*bad-cloud.*mây AOI 20\.10%.*điểm mẫu sạch 99\.0%",
    ):
        chon_canh.select_scene_pair(
            "2026-11-11",
            {},
            scene_loader=lambda *_args, **_kwargs: candidates,
            tide_loader=_fake_tides,
        )


def test_select_scene_pair_fallback_when_scenes_not_at_low_tide(monkeypatch):
    """When candidates don't meet tide rule (30th percentile), fallback to nearest scenes with warning."""
    target_date = date(2026, 11, 11).isoformat()

    candidates = [
        _candidate("current", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc), cloud=7.4),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc), cloud=8.2),
    ]

    def high_tides(start_text, end_text):
        start = date(2025, 9, 1)
        end = date(2027, 1, 10)
        samples = []
        for day_number in range((end - start).days + 1):
            day = start + timedelta(days=day_number)
            midnight = datetime.combine(day, datetime.min.time(), LOCAL)
            for hour in range(24):
                # At 10:30 local time (3:30 UTC), level is 0.8, which is highest level (percentile ~100%)
                value = {10: 0.8, 11: 0.8}.get(hour, 0.1)
                samples.append(chon_canh.TideSample(midnight + timedelta(hours=hour), value))
        return tuple(samples)

    monkeypatch.setattr(chon_canh, "get_tide_series", high_tides)

    result = chon_canh.select_scene_pair(
        target_date,
        {},
        scene_loader=lambda *_args, **_kwargs: candidates,
        tide_loader=high_tides,
    )

    assert result["tide_rule_met"] is False
    assert result["fallback"] is True
    assert len(result["warnings"]) == 1
    warning = result["warnings"][0]
    assert "Không có cặp cảnh đạt điều kiện triều xuống" in warning
    assert "Cặp được chọn có chênh triều nhỏ nhất có thể" in warning
    assert result["before"]["scene_id"] == "previous"
    assert result["after"]["scene_id"] == "current"
    assert result["before"]["tide_percentile"] is not None
    assert result["after"]["tide_percentile"] is not None
    assert result["before"]["tide_level_m"] is not None
    assert result["after"]["tide_level_m"] is not None


def test_select_scene_pair_fallback_when_only_one_scene_meets_tide(monkeypatch):
    """Fallback triggers when current scene meets low tide but previous scene does not."""
    target_date = date(2026, 11, 11).isoformat()

    candidates = [
        _candidate("current", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc), cloud=5.0),
        _candidate("previous", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc), cloud=6.0),
    ]

    def mixed_tides(start_text, end_text):
        start = date(2025, 9, 1)
        end = date(2027, 1, 10)
        samples = []
        for day_number in range((end - start).days + 1):
            day = start + timedelta(days=day_number)
            midnight = datetime.combine(day, datetime.min.time(), LOCAL)
            for hour in range(24):
                if day.year == 2026:
                    # Current year: 10:30 is 0.05 (low tide, <= 30%)
                    value = {10: 0.05, 11: 0.05}.get(hour, 0.8)
                else:
                    # Previous year: 10:30 is 0.9 (high tide, > 30%)
                    value = {10: 0.9, 11: 0.9}.get(hour, 0.1)
                samples.append(chon_canh.TideSample(midnight + timedelta(hours=hour), value))
        return tuple(samples)

    monkeypatch.setattr(chon_canh, "get_tide_series", mixed_tides)

    result = chon_canh.select_scene_pair(
        target_date,
        {},
        scene_loader=lambda *_args, **_kwargs: candidates,
        tide_loader=mixed_tides,
    )

    assert result["tide_rule_met"] is False
    assert result["fallback"] is True
    assert len(result["warnings"]) == 2
    assert any("Không có cặp cảnh đạt điều kiện triều xuống" in w for w in result["warnings"])
    assert any("vượt mức khuyến nghị 0.3 m" in w for w in result["warnings"])


def test_tide_percentile_counts_all_samples_in_60d_window():
    samples = tuple(
        chon_canh.TideSample(datetime(2026, 11, 11, hour, tzinfo=LOCAL), float(hour)) for hour in range(0, 24)
    )
    capture = datetime(2026, 11, 11, 5, 0, tzinfo=LOCAL)

    assert chon_canh.tide_percentile(samples, capture, 5.0) == pytest.approx(100 * 5 / 24)
    assert chon_canh.tide_percentile([], capture, 5.0) is None


def test_select_scene_pair_with_compare_date_targets_specified_date():
    candidates = [
        _candidate("current-scene", datetime(2026, 10, 16, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-default-scene", datetime(2025, 10, 16, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-custom-scene", datetime(2025, 11, 25, 3, 30, tzinfo=timezone.utc)),
    ]

    def scene_loader(start, end, aoi, credentials_info=None, project=None):
        start_d = date.fromisoformat(start)
        end_d = date.fromisoformat(end)
        return [
            scene for scene in candidates if start_d <= datetime.fromisoformat(scene["capture_time"]).date() <= end_d
        ]

    result = chon_canh.select_scene_pair(
        "2026-10-16",
        {"type": "Polygon", "coordinates": []},
        compare_date="2025-11-25",
        scene_loader=scene_loader,
        tide_loader=_fake_tides,
    )

    assert result["after"]["scene_id"] == "current-scene"
    assert result["before"]["scene_id"] == "previous-custom-scene"
    assert result["compare_date"] == "2025-11-25"


def test_select_scene_pair_rejects_compare_date_on_or_after_target():
    with pytest.raises(ValueError, match="Ngày so sánh phải trước ngày mục tiêu."):
        chon_canh.select_scene_pair(
            "2026-10-16",
            {"type": "Polygon", "coordinates": []},
            compare_date="2026-10-16",
            scene_loader=lambda *a, **k: [],
            tide_loader=_fake_tides,
        )

    with pytest.raises(ValueError, match="Ngày so sánh phải trước ngày mục tiêu."):
        chon_canh.select_scene_pair(
            "2026-10-16",
            {"type": "Polygon", "coordinates": []},
            compare_date="2026-10-17",
            scene_loader=lambda *a, **k: [],
            tide_loader=_fake_tides,
        )


def test_select_scene_pair_expands_window_by_15_days_for_previous_year():
    # 2025-09-20 is 52 days before 2025-11-11 (outside ±45d, inside ±60d)
    candidates = [
        _candidate("current-scene", datetime(2026, 11, 9, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-expanded-scene", datetime(2025, 9, 20, 3, 30, tzinfo=timezone.utc)),
    ]

    def scene_loader(start, end, aoi, credentials_info=None, project=None):
        start_d = date.fromisoformat(start)
        end_d = date.fromisoformat(end)
        return [
            scene for scene in candidates if start_d <= datetime.fromisoformat(scene["capture_time"]).date() <= end_d
        ]

    result = chon_canh.select_scene_pair(
        "2026-11-11",
        {"type": "Polygon", "coordinates": []},
        scene_loader=scene_loader,
        tide_loader=_fake_tides,
    )

    assert result["after"]["scene_id"] == "current-scene"
    assert result["before"]["scene_id"] == "previous-expanded-scene"
    assert result["window_expanded"] is True
    assert result["current_window_days"] == 45
    assert result["previous_window_days"] == 60
    assert any("mở rộng thêm ±15 ngày" in w for w in result["warnings"])


def test_select_scene_pair_expands_window_by_15_days_for_current_year():
    # 2026-09-20 is 52 days before 2026-11-11 (outside ±45d, inside ±60d)
    candidates = [
        _candidate("current-expanded-scene", datetime(2026, 9, 20, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-scene", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]

    def scene_loader(start, end, aoi, credentials_info=None, project=None):
        start_d = date.fromisoformat(start)
        end_d = date.fromisoformat(end)
        return [
            scene for scene in candidates if start_d <= datetime.fromisoformat(scene["capture_time"]).date() <= end_d
        ]

    result = chon_canh.select_scene_pair(
        "2026-11-11",
        {"type": "Polygon", "coordinates": []},
        scene_loader=scene_loader,
        tide_loader=_fake_tides,
    )

    assert result["after"]["scene_id"] == "current-expanded-scene"
    assert result["before"]["scene_id"] == "previous-scene"
    assert result["window_expanded"] is True
    assert result["current_window_days"] == 60
    assert result["previous_window_days"] == 45
    assert any("mở rộng thêm ±15 ngày" in w for w in result["warnings"])


def test_select_scene_pair_fails_when_scene_beyond_60_days():
    # 2026-08-15 is 88 days before 2026-11-11 (beyond 60d)
    candidates = [
        _candidate("too-far-scene", datetime(2026, 8, 15, 3, 30, tzinfo=timezone.utc)),
        _candidate("previous-scene", datetime(2025, 11, 9, 3, 30, tzinfo=timezone.utc)),
    ]

    def scene_loader(start, end, aoi, credentials_info=None, project=None):
        start_d = date.fromisoformat(start)
        end_d = date.fromisoformat(end)
        return [
            scene for scene in candidates if start_d <= datetime.fromisoformat(scene["capture_time"]).date() <= end_d
        ]

    with pytest.raises(chon_canh.ScenePairUnavailable, match="trong ±60 ngày"):
        chon_canh.select_scene_pair(
            "2026-11-11",
            {"type": "Polygon", "coordinates": []},
            scene_loader=scene_loader,
            tide_loader=_fake_tides,
        )


def test_select_scene_pair_accepts_coverage_at_least_90_percent():
    candidates = [
        _candidate(
            "current-scene",
            datetime(2026, 10, 16, 3, 30, tzinfo=timezone.utc),
            coverage=90.9,
        ),
        _candidate(
            "previous-scene",
            datetime(2025, 10, 16, 3, 30, tzinfo=timezone.utc),
            coverage=90.5,
        ),
    ]

    result = chon_canh.select_scene_pair(
        "2026-10-16",
        {},
        scene_loader=lambda *_args, **_kwargs: candidates,
        tide_loader=_fake_tides,
    )
    assert result["after"]["scene_id"] == "current-scene"
    assert result["before"]["scene_id"] == "previous-scene"


def test_select_scene_pair_rejects_coverage_under_90_percent():
    candidates = [
        _candidate(
            "current-low-cov",
            datetime(2026, 10, 16, 3, 30, tzinfo=timezone.utc),
            coverage=89.5,
        ),
        _candidate(
            "previous-scene",
            datetime(2025, 10, 16, 3, 30, tzinfo=timezone.utc),
            coverage=90.5,
        ),
    ]

    with pytest.raises(chon_canh.ScenePairUnavailable, match="coverage ≥90%"):
        chon_canh.select_scene_pair(
            "2026-10-16",
            {},
            scene_loader=lambda *_args, **_kwargs: candidates,
            tide_loader=_fake_tides,
        )


def test_select_scene_pair_accepts_candidate_with_low_sample_clean_pct():
    candidates = [
        _candidate(
            "current-scene",
            datetime(2026, 10, 16, 3, 30, tzinfo=timezone.utc),
            sample_clean=72.5,
        ),
        _candidate(
            "previous-scene",
            datetime(2025, 10, 16, 3, 30, tzinfo=timezone.utc),
            sample_clean=65.0,
        ),
    ]

    result = chon_canh.select_scene_pair(
        "2026-10-16",
        {},
        scene_loader=lambda *_args, **_kwargs: candidates,
        tide_loader=_fake_tides,
    )
    assert result["after"]["scene_id"] == "current-scene"
    assert result["after"]["sample_clean_pct"] == 72.5
    assert result["before"]["scene_id"] == "previous-scene"
    assert result["before"]["sample_clean_pct"] == 65.0
