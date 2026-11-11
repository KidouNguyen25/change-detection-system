from datetime import date, datetime, timedelta, timezone

import pytest

from cds.sentinel2 import chon_canh


LOCAL = timezone(timedelta(hours=7))


@pytest.fixture(autouse=True)
def clear_tide_cache():
    chon_canh._TIDE_CACHE.clear()
    yield
    chon_canh._TIDE_CACHE.clear()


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
