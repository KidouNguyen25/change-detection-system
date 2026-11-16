"""Open-Meteo Marine tide data helpers for Sentinel-2 scene selection."""

from __future__ import annotations

import json
import math
import threading
import time
from bisect import bisect_left
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

MARINE_API_URL = "https://marine-api.open-meteo.com/v1/marine"
TIDE_LATITUDE = 20.55
TIDE_LONGITUDE = 106.72
TIDE_VARIABLE = "sea_level_height_msl"
TIDE_TIMEZONE = "Asia/Bangkok"
TIDE_CELL_SELECTION = "sea"
TIDE_RATE_EBB_THRESHOLD_M_PER_HOUR = -0.02
MAX_TIDE_DELTA_M = 0.3
SEASON_WINDOW_DAYS = 45
EXPANDED_WINDOW_DAYS = 60
EXTENSION_DAYS = 15
MAX_AOI_CLOUD_PCT = 10.0
B4_RUNG_MAX = 0.025
MIN_AOI_COVERAGE_PCT = 90.0
MIN_SAMPLE_CLEAN_PCT = 95.0
MAX_TIDE_PERCENTILE = 30.0
TIDE_SOURCE = "Open-Meteo Marine"
TIDE_MODEL_NOTICE = "Số liệu triều là ước tính mô hình; độ chính xác khu vực ven bờ bị hạn chế."
TIDE_CACHE_TTL_SECONDS = 6 * 60 * 60
TIDE_REQUEST_TIMEOUT_SECONDS = 20
TIDE_MAX_BRACKET_HOURS = 2
TIDE_MAX_RETRIES = 2
VIETNAM_TIMEZONE = timezone(timedelta(hours=7), "Asia/Ho_Chi_Minh")

_CACHE_LOCK = threading.Lock()
_TIDE_CACHE: dict[tuple[str, str], tuple[float, tuple[TideSample, ...]]] = {}
_MAX_CACHE_ENTRIES = 128


class TideDataUnavailable(RuntimeError):
    """Raised when Open-Meteo cannot provide valid tide data."""


@dataclass(frozen=True, slots=True)
class TideSample:
    time: datetime
    sea_level_m: float | None


@dataclass(frozen=True, slots=True)
class TideContext:
    sea_level_m: float
    rate_m_per_hour: float


def _date_string(value: date | str) -> str:
    if isinstance(value, datetime):
        raise ValueError("Tide range needs dates, not datetimes.")
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        raise ValueError("Tide range dates must use YYYY-MM-DD.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Tide range dates must use YYYY-MM-DD.") from exc
    if parsed.isoformat() != value:
        raise ValueError("Tide range dates must use YYYY-MM-DD.")
    return value


def _request_json(params: dict[str, str]) -> dict[str, Any]:
    query = urlencode(params)
    request = Request(
        f"{MARINE_API_URL}?{query}",
        headers={"Accept": "application/json", "User-Agent": "CDS/0.2.0"},
    )
    try:
        with urlopen(request, timeout=TIDE_REQUEST_TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except (OSError, TimeoutError, URLError, json.JSONDecodeError) as exc:
        raise TideDataUnavailable("Open-Meteo Marine request failed.") from exc
    if not isinstance(payload, dict):
        raise TideDataUnavailable("Open-Meteo Marine returned invalid data.")
    if payload.get("error"):
        raise TideDataUnavailable("Open-Meteo Marine rejected tide query.")
    return payload


def _parse_datetime(value: Any) -> datetime:
    if not isinstance(value, str):
        raise TideDataUnavailable("Open-Meteo Marine returned invalid timestamps.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TideDataUnavailable("Open-Meteo Marine returned invalid timestamps.") from exc
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=VIETNAM_TIMEZONE)
    return parsed.astimezone(VIETNAM_TIMEZONE)


def _parse_series(payload: dict[str, Any]) -> tuple[TideSample, ...]:
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise TideDataUnavailable("Open-Meteo Marine returned no hourly data.")
    times = hourly.get("time")
    levels = hourly.get(TIDE_VARIABLE)
    if not isinstance(times, list) or not isinstance(levels, list) or len(times) != len(levels):
        raise TideDataUnavailable("Open-Meteo Marine returned incomplete tide data.")

    samples = []
    for timestamp, level in zip(times, levels, strict=True):
        parsed_time = _parse_datetime(timestamp)
        if level is None or isinstance(level, bool) or not isinstance(level, (int, float)):
            parsed_level = None
        elif math.isfinite(float(level)):
            parsed_level = float(level)
        else:
            parsed_level = None
        samples.append(TideSample(parsed_time, parsed_level))

    samples.sort(key=lambda sample: sample.time)
    if any(left.time >= right.time for left, right in zip(samples, samples[1:])):
        raise TideDataUnavailable("Open-Meteo Marine returned duplicate timestamps.")
    if not samples or not any(sample.sea_level_m is not None for sample in samples):
        raise TideDataUnavailable("Open-Meteo Marine returned no valid tide samples.")
    return tuple(samples)


def get_tide_series(start_date: date | str, end_date: date | str) -> tuple[TideSample, ...]:
    """Return cached hourly sea-level estimates for an inclusive local-date range.

    Open-Meteo warns that tide accuracy is limited near coasts; do not use these
    estimates for navigation.
    """
    start = _date_string(start_date)
    end = _date_string(end_date)
    if end < start:
        raise ValueError("Tide range end must not precede start.")

    # Cap end date at today + 13 days to avoid Open-Meteo 503 for future dates
    # Open-Meteo allows max today + 14 days; use +13 for timezone safety
    today = date.today()
    max_end = today + timedelta(days=13)
    if end > max_end.isoformat():
        end = max_end.isoformat()

    key = (start, end)
    now = time.monotonic()
    with _CACHE_LOCK:
        cached = _TIDE_CACHE.get(key)
        if cached is not None and now - cached[0] < TIDE_CACHE_TTL_SECONDS:
            return cached[1]

    params = {
        "latitude": str(TIDE_LATITUDE),
        "longitude": str(TIDE_LONGITUDE),
        "hourly": TIDE_VARIABLE,
        "start_date": start,
        "end_date": end,
        "timezone": TIDE_TIMEZONE,
        "cell_selection": TIDE_CELL_SELECTION,
    }
    last_error = None
    for attempt in range(TIDE_MAX_RETRIES + 1):
        try:
            samples = _parse_series(_request_json(params))
            break
        except TideDataUnavailable as exc:
            last_error = exc
            if attempt < TIDE_MAX_RETRIES:
                time.sleep(1)
                continue
            raise TideDataUnavailable(
                f"Open-Meteo Marine tide data unavailable for {start} through {end}: {last_error}"
            ) from last_error

    with _CACHE_LOCK:
        _TIDE_CACHE[key] = (time.monotonic(), samples)
        while len(_TIDE_CACHE) > _MAX_CACHE_ENTRIES:
            _TIDE_CACHE.pop(next(iter(_TIDE_CACHE)))
    return samples


def tide_at_capture(samples: tuple[TideSample, ...] | list[TideSample], capture_time: datetime) -> TideContext:
    """Interpolate tide level and estimate local hourly rate at an image timestamp."""
    if capture_time.tzinfo is None or capture_time.utcoffset() is None:
        raise ValueError("Capture timestamp must include a timezone.")
    target = capture_time.astimezone(VIETNAM_TIMEZONE)
    valid = [sample for sample in samples if sample.sea_level_m is not None]
    times = [sample.time for sample in valid]
    right_index = bisect_left(times, target)

    if right_index < len(valid) and times[right_index] == target:
        if right_index + 1 < len(valid):
            left, right = valid[right_index], valid[right_index + 1]
        elif right_index > 0:
            left, right = valid[right_index - 1], valid[right_index]
        else:
            raise TideDataUnavailable("Need adjacent tide samples for rate estimate.")
        level = float(valid[right_index].sea_level_m)
    else:
        if right_index == 0 or right_index == len(valid):
            raise TideDataUnavailable("Capture timestamp falls outside tide data.")
        left, right = valid[right_index - 1], valid[right_index]
        gap = right.time - left.time
        if gap.total_seconds() <= 0:
            raise TideDataUnavailable("Tide samples are not ordered.")
        fraction = (target - left.time).total_seconds() / gap.total_seconds()
        level = float(left.sea_level_m) + fraction * (float(right.sea_level_m) - float(left.sea_level_m))

    gap_hours = (right.time - left.time).total_seconds() / 3600
    if gap_hours <= 0 or gap_hours > TIDE_MAX_BRACKET_HOURS:
        raise TideDataUnavailable("Tide samples are too far apart for interpolation.")
    rate = (float(right.sea_level_m) - float(left.sea_level_m)) / gap_hours
    return TideContext(sea_level_m=level, rate_m_per_hour=rate)


def tide_percentile(
    samples: tuple[TideSample, ...] | list[TideSample], capture_time: datetime, level_m: float
) -> float | None:
    """Percent of all hourly samples in the ±45-day tide series whose level is below level_m."""
    valid = [float(s.sea_level_m) for s in samples if s.sea_level_m is not None]
    if not valid:
        return None
    return 100.0 * sum(1 for value in valid if value < level_m) / len(valid)


def seasonal_p30(values: list[float] | tuple[float, ...]) -> float:
    """Return linearly interpolated 30th percentile for supplied seasonal samples."""
    finite_values = sorted(
        float(value) for value in values if not isinstance(value, bool) and math.isfinite(float(value))
    )
    if not finite_values:
        raise ValueError("Seasonal tide samples must contain finite values.")
    position = (len(finite_values) - 1) * 0.30
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return finite_values[lower]
    weight = position - lower
    return finite_values[lower] + weight * (finite_values[upper] - finite_values[lower])


def is_ebb_or_low_tide(context: TideContext, seasonal_low_m: float | None) -> bool:
    """Return true for falling tide or tide at/below supplied seasonal P30."""
    return context.rate_m_per_hour <= TIDE_RATE_EBB_THRESHOLD_M_PER_HOUR or (
        seasonal_low_m is not None and context.sea_level_m <= seasonal_low_m
    )


class ScenePairUnavailable(RuntimeError):
    """Raised when no scene pair satisfies required quality and tide rules."""


def _validated_day(value: date | str) -> date:
    if isinstance(value, datetime):
        raise ValueError("Target date must be a date, not a datetime.")
    if isinstance(value, date):
        return value
    return date.fromisoformat(_date_string(value))


def _previous_year_day(value: date) -> date:
    try:
        return value.replace(year=value.year - 1)
    except ValueError:
        return value.replace(year=value.year - 1, day=28)


def _capture_datetime(scene: dict[str, Any]) -> datetime | None:
    timestamp_ms = scene.get("capture_time_ms")
    if isinstance(timestamp_ms, (int, float)) and not isinstance(timestamp_ms, bool):
        try:
            return datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None

    timestamp = scene.get("capture_time")
    if isinstance(timestamp, datetime):
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            return None
        return timestamp
    if isinstance(timestamp, str):
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed
    return None


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _cloud_pct(scene: dict[str, Any]) -> float | None:
    cloud_pct = _finite_number(scene.get("aoi_cloud_pct"))
    if cloud_pct is None and scene.get("clear_aoi_pct") is not None:
        clear_pct = _finite_number(scene.get("clear_aoi_pct"))
        cloud_pct = 100.0 - clear_pct if clear_pct is not None else None
    return cloud_pct


def _validate_cloud_threshold(value: int | float) -> float:
    threshold = _finite_number(value)
    if threshold is None or not 0 <= threshold <= 100:
        raise ValueError("Cloud threshold must be a finite percentage from 0 to 100.")
    return threshold


def _nearest_scene_details(
    scenes: list[dict[str, Any]],
    anchor: date,
    start: date,
    end: date,
    cloud_threshold: float,
    *,
    limit: int = 3,
    window_days: int = SEASON_WINDOW_DAYS,
) -> str:
    nearest = []
    for scene in scenes:
        if not isinstance(scene, dict) or not scene.get("scene_id"):
            continue
        capture_time = _capture_datetime(scene)
        if capture_time is None:
            continue
        local_date = capture_time.astimezone(VIETNAM_TIMEZONE).date()
        if not start <= local_date <= end:
            continue

        cloud_pct = _cloud_pct(scene)
        coverage_pct = _finite_number(scene.get("coverage_pct"))
        sample_clean = _finite_number(scene.get("sample_clean_pct"))
        b4_median = _finite_number(scene.get("b4_median"))
        failures = []
        if cloud_pct is None:
            failures.append("thiếu mây AOI")
        elif cloud_pct > cloud_threshold:
            failures.append(f"mây AOI {cloud_pct:.2f}%")
        if coverage_pct is None or coverage_pct < MIN_AOI_COVERAGE_PCT:
            failures.append(f"coverage thiếu hoặc dưới {int(MIN_AOI_COVERAGE_PCT)}%")
        if b4_median is not None and b4_median > B4_RUNG_MAX:
            failures.append(f"độ mù B4 {b4_median:.4f} > {B4_RUNG_MAX}")
        nearest.append(
            (
                abs((local_date - anchor).days),
                str(scene["scene_id"]),
                local_date,
                cloud_pct,
                coverage_pct,
                sample_clean,
                failures,
            )
        )

    nearest.sort(key=lambda item: (item[0], item[1]))
    if not nearest:
        return f"Không có cảnh Sentinel-2 trong cửa sổ ±{window_days} ngày."

    details = []
    for _, scene_id, local_date, cloud_pct, coverage_pct, sample_clean, failures in nearest[:limit]:
        metrics = [
            f"mây AOI {cloud_pct:.2f}%" if cloud_pct is not None else "mây AOI không có dữ liệu",
            f"coverage {coverage_pct:.2f}%" if coverage_pct is not None else "coverage không có dữ liệu",
            f"điểm mẫu sạch {sample_clean:.1f}%" if sample_clean is not None else "điểm mẫu sạch không có dữ liệu",
        ]
        if failures:
            metrics.append("không đạt: " + ", ".join(failures))
        details.append(f"{scene_id} ngày {local_date.isoformat()} ({'; '.join(metrics)})")
    return "Cảnh gần nhất: " + "; ".join(details) + "."


def _quality_candidates(
    scenes: list[dict[str, Any]],
    start: date,
    end: date,
    cloud_threshold: float = MAX_AOI_CLOUD_PCT,
) -> list[dict[str, Any]]:
    eligible = []
    for scene in scenes:
        if not isinstance(scene, dict) or not scene.get("scene_id"):
            continue

        capture_time = _capture_datetime(scene)
        if capture_time is None:
            continue
        local_date = capture_time.astimezone(VIETNAM_TIMEZONE).date()
        if not start <= local_date <= end:
            continue

        cloud_pct = _cloud_pct(scene)
        coverage_pct = _finite_number(scene.get("coverage_pct"))
        sample_clean = _finite_number(scene.get("sample_clean_pct"))
        b4_median = _finite_number(scene.get("b4_median"))
        if (
            cloud_pct is None
            or cloud_pct > cloud_threshold
            or coverage_pct is None
            or coverage_pct < MIN_AOI_COVERAGE_PCT
            or (b4_median is not None and b4_median > B4_RUNG_MAX)
        ):
            continue

        eligible.append(
            {
                **scene,
                "date": local_date.isoformat(),
                "capture_time": capture_time.isoformat(),
                "aoi_cloud_pct": round(cloud_pct, 2),
                "coverage_pct": round(coverage_pct, 2),
                "sample_clean_pct": round(sample_clean, 1) if sample_clean is not None else None,
                "b4_median": round(b4_median, 4) if b4_median is not None else None,
                "_capture_datetime": capture_time,
            }
        )
    return eligible


def _annotate_candidates_with_tide(
    scenes: list[dict[str, Any]],
    start: date,
    end: date,
    tide_loader,
) -> list[dict[str, Any]]:
    try:
        samples = tide_loader(start.isoformat(), end.isoformat())
    except TideDataUnavailable as exc:
        raise TideDataUnavailable(f"Open-Meteo Marine tide data unavailable for {start} through {end}: {exc}") from exc
    if not any(sample.sea_level_m is not None for sample in samples):
        raise TideDataUnavailable(f"Open-Meteo Marine returned no valid tide levels for {start} through {end}.")

    annotated = []
    for scene in scenes:
        try:
            context = tide_at_capture(samples, scene["_capture_datetime"])
        except TideDataUnavailable:
            continue
        percentile = tide_percentile(samples, scene["_capture_datetime"], context.sea_level_m)
        is_ebb = context.rate_m_per_hour <= TIDE_RATE_EBB_THRESHOLD_M_PER_HOUR
        is_low_tide = percentile is not None and percentile <= MAX_TIDE_PERCENTILE
        is_qualified_tide = is_ebb or is_low_tide
        annotated.append(
            {
                **scene,
                "tide_level_m": round(context.sea_level_m, 3),
                "tide_rate_m_per_hour": round(context.rate_m_per_hour, 4),
                "tide_percentile": round(percentile, 1) if percentile is not None else None,
                "tide_rule": "tide_ebb_or_low" if is_qualified_tide else "none",
            }
        )
    return annotated


def _tide_qualified_candidates(
    scenes: list[dict[str, Any]],
    start: date,
    end: date,
    tide_loader,
) -> list[dict[str, Any]]:
    annotated = _annotate_candidates_with_tide(scenes, start, end, tide_loader)
    return [scene for scene in annotated if scene.get("tide_rule") == "tide_ebb_or_low"]


def select_scene_pair(
    target_date: date | str,
    aoi: dict[str, Any] | None = None,
    credentials_info: dict[str, Any] | None = None,
    project: str | None = None,
    cloud_threshold: float = MAX_AOI_CLOUD_PCT,
    closed_forest_mask: Any | None = None,
    *,
    compare_date: date | str | None = None,
    scene_loader=None,
    tide_loader=None,
) -> dict[str, Any]:
    """Select nearest qualified current-year scene and tide-matched prior-year scene."""
    target = _validated_day(target_date)
    cloud_threshold = _validate_cloud_threshold(cloud_threshold)
    if compare_date is not None:
        previous_target = _validated_day(compare_date)
        if previous_target >= target:
            raise ValueError("Ngày so sánh phải trước ngày mục tiêu.")
    else:
        previous_target = _previous_year_day(target)
    current_start = target - timedelta(days=SEASON_WINDOW_DAYS)
    current_end = target + timedelta(days=SEASON_WINDOW_DAYS)
    previous_start = previous_target - timedelta(days=SEASON_WINDOW_DAYS)
    previous_end = previous_target + timedelta(days=SEASON_WINDOW_DAYS)

    if scene_loader is None:
        from cds.sentinel2.pipeline import TEACHER_CLOSED_FOREST_SAMPLES, list_scene_candidates

        scene_loader = list_scene_candidates
        if closed_forest_mask is None:
            closed_forest_mask = TEACHER_CLOSED_FOREST_SAMPLES
    if tide_loader is None:
        tide_loader = get_tide_series

    def load_year(start: date, end: date) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        loader_kwargs = {
            "credentials_info": credentials_info,
            "project": project,
        }
        if closed_forest_mask is not None:
            loader_kwargs["closed_forest_mask"] = closed_forest_mask
        scenes = scene_loader(start.isoformat(), end.isoformat(), aoi, **loader_kwargs)
        if not isinstance(scenes, list):
            raise ScenePairUnavailable("Earth Engine returned invalid scene candidates.")
        return scenes, _quality_candidates(scenes, start, end, cloud_threshold)

    current_window = SEASON_WINDOW_DAYS
    previous_window = SEASON_WINDOW_DAYS
    current_expanded = False
    previous_expanded = False

    _, current_candidates = load_year(current_start, current_end)
    if not current_candidates:
        expanded_start = target - timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_end = target + timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_scenes, expanded_candidates = load_year(expanded_start, expanded_end)
        if expanded_candidates:
            current_candidates = expanded_candidates
            current_start = expanded_start
            current_end = expanded_end
            current_window = EXPANDED_WINDOW_DAYS
            current_expanded = True
        else:
            details = _nearest_scene_details(
                expanded_scenes, target, expanded_start, expanded_end, cloud_threshold, window_days=EXPANDED_WINDOW_DAYS
            )
            raise ScenePairUnavailable(
                f"Không có cảnh năm hiện tại đạt đồng thời mây AOI ≤{cloud_threshold:g}% và coverage ≥{int(MIN_AOI_COVERAGE_PCT)}% "
                f"trong ±60 ngày (đã mở rộng thêm ±15 ngày). {details}"
            )

    _, previous_candidates = load_year(previous_start, previous_end)
    if not previous_candidates:
        expanded_start = previous_target - timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_end = previous_target + timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_scenes, expanded_candidates = load_year(expanded_start, expanded_end)
        if expanded_candidates:
            previous_candidates = expanded_candidates
            previous_start = expanded_start
            previous_end = expanded_end
            previous_window = EXPANDED_WINDOW_DAYS
            previous_expanded = True
        else:
            details = _nearest_scene_details(
                expanded_scenes,
                previous_target,
                expanded_start,
                expanded_end,
                cloud_threshold,
                window_days=EXPANDED_WINDOW_DAYS,
            )
            raise ScenePairUnavailable(
                f"Không có cảnh năm trước đạt đồng thời mây AOI ≤{cloud_threshold:g}% và coverage ≥{int(MIN_AOI_COVERAGE_PCT)}% "
                f"trong ±60 ngày (đã mở rộng thêm ±15 ngày). {details}"
            )

    current_annotated = _annotate_candidates_with_tide(current_candidates, current_start, current_end, tide_loader)
    if not current_annotated and not current_expanded:
        expanded_start = target - timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_end = target + timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_scenes, expanded_candidates = load_year(expanded_start, expanded_end)
        if expanded_candidates:
            expanded_annotated = _annotate_candidates_with_tide(
                expanded_candidates, expanded_start, expanded_end, tide_loader
            )
            if expanded_annotated:
                current_candidates = expanded_candidates
                current_annotated = expanded_annotated
                current_start = expanded_start
                current_end = expanded_end
                current_window = EXPANDED_WINDOW_DAYS
                current_expanded = True

    if not current_annotated:
        details = _nearest_scene_details(
            current_candidates, target, current_start, current_end, cloud_threshold, window_days=current_window
        )
        raise ScenePairUnavailable(
            f"Không có cảnh năm hiện tại có dữ liệu triều hợp lệ trong ±{current_window} ngày (ngưỡng mây AOI đã dùng ≤{cloud_threshold:g}%). {details}"
        )

    previous_annotated = _annotate_candidates_with_tide(previous_candidates, previous_start, previous_end, tide_loader)
    if not previous_annotated and not previous_expanded:
        expanded_start = previous_target - timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_end = previous_target + timedelta(days=EXPANDED_WINDOW_DAYS)
        expanded_scenes, expanded_candidates = load_year(expanded_start, expanded_end)
        if expanded_candidates:
            expanded_annotated = _annotate_candidates_with_tide(
                expanded_candidates, expanded_start, expanded_end, tide_loader
            )
            if expanded_annotated:
                previous_candidates = expanded_candidates
                previous_annotated = expanded_annotated
                previous_start = expanded_start
                previous_end = expanded_end
                previous_window = EXPANDED_WINDOW_DAYS
                previous_expanded = True

    if not previous_annotated:
        details = _nearest_scene_details(
            previous_candidates,
            previous_target,
            previous_start,
            previous_end,
            cloud_threshold,
            window_days=previous_window,
        )
        raise ScenePairUnavailable(
            f"Không có cảnh năm trước có dữ liệu triều hợp lệ trong ±{previous_window} ngày (ngưỡng mây AOI đã dùng ≤{cloud_threshold:g}%). {details}"
        )

    current_with_tide = [s for s in current_annotated if s.get("tide_rule") == "tide_ebb_or_low"]
    previous_with_tide = [s for s in previous_annotated if s.get("tide_rule") == "tide_ebb_or_low"]

    if current_with_tide and previous_with_tide:
        tide_rule_met = True
        fallback = False
        current_pool = current_with_tide
        previous_pool = previous_with_tide
    else:
        tide_rule_met = False
        fallback = True
        current_pool = current_annotated
        previous_pool = previous_annotated

    warnings = []
    if current_expanded and previous_expanded:
        warnings.append(
            "Cửa sổ tìm kiếm đã được mở rộng thêm ±15 ngày (tổng ±60 ngày) cho cả cảnh trước và cảnh sau do không tìm thấy cảnh đạt chuẩn trong ±45 ngày ban đầu."
        )
    elif previous_expanded:
        warnings.append(
            "Cửa sổ tìm kiếm đã được mở rộng thêm ±15 ngày (tổng ±60 ngày) cho cảnh trước do không tìm thấy cảnh đạt chuẩn trong ±45 ngày ban đầu."
        )
    elif current_expanded:
        warnings.append(
            "Cửa sổ tìm kiếm đã được mở rộng thêm ±15 ngày (tổng ±60 ngày) cho cảnh sau do không tìm thấy cảnh đạt chuẩn trong ±45 ngày ban đầu."
        )

    ranked_current = sorted(
        current_pool,
        key=lambda scene: (
            abs((date.fromisoformat(scene["date"]) - target).days),
            scene["aoi_cloud_pct"],
            scene["scene_id"],
        ),
    )
    current = ranked_current[0]

    ranked_previous = sorted(
        previous_pool,
        key=lambda scene: (
            abs(scene["tide_level_m"] - current["tide_level_m"])
            if (scene.get("tide_level_m") is not None and current.get("tide_level_m") is not None)
            else float("inf"),
            abs((date.fromisoformat(scene["date"]) - previous_target).days),
            scene["aoi_cloud_pct"],
            scene["scene_id"],
        ),
    )
    previous = ranked_previous[0]

    tide_delta_warning = None
    if previous.get("tide_level_m") is not None and current.get("tide_level_m") is not None:
        delta = round(abs(previous["tide_level_m"] - current["tide_level_m"]), 3)
        if delta > MAX_TIDE_DELTA_M:
            tide_delta_warning = (
                f"Độ chênh mực triều giữa hai cảnh là {delta} m (vượt mức khuyến nghị {MAX_TIDE_DELTA_M} m). "
                f"Cảnh trước {previous['tide_level_m']} m, cảnh sau {current['tide_level_m']} m."
            )

    if previous.get("tide_level_m") is not None and current.get("tide_level_m") is not None:
        tide_delta = round(abs(previous["tide_level_m"] - current["tide_level_m"]), 3)
    else:
        tide_delta = None

    if tide_delta_warning:
        warnings.append(tide_delta_warning)

    if fallback:
        warnings.append(
            "Không có cặp cảnh đạt điều kiện triều xuống (đang rút hoặc phân vị ≤30%). "
            "Cặp được chọn có chênh triều nhỏ nhất có thể."
        )

    current_scenes = []
    for sc in ranked_current[:3]:
        item = dict(sc)
        item.pop("_capture_datetime", None)
        current_scenes.append(item)

    previous_scenes = []
    for sc in ranked_previous[:3]:
        item = dict(sc)
        item.pop("_capture_datetime", None)
        previous_scenes.append(item)

    for scene in (current, previous):
        scene.pop("_capture_datetime", None)

    return {
        "target_date": target.isoformat(),
        "compare_date": previous_target.isoformat() if compare_date is not None else None,
        "cloud_threshold_used": cloud_threshold,
        "window_days": max(current_window, previous_window),
        "current_window_days": current_window,
        "previous_window_days": previous_window,
        "window_expanded": current_expanded or previous_expanded,
        "before": previous,
        "after": current,
        "before_scenes": previous_scenes,
        "after_scenes": current_scenes,
        "tide_delta_m": tide_delta,
        "tide_source": TIDE_SOURCE,
        "tide_notice": TIDE_MODEL_NOTICE,
        "tide_rule_met": tide_rule_met,
        "fallback": fallback,
        "warnings": warnings,
    }
