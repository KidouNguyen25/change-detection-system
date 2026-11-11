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
TIDE_CACHE_TTL_SECONDS = 6 * 60 * 60
TIDE_REQUEST_TIMEOUT_SECONDS = 20
TIDE_MAX_BRACKET_HOURS = 2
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
    samples = _parse_series(_request_json(params))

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
