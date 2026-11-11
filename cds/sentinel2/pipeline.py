"""Google Earth Engine Sentinel-2 pipeline interface."""

from typing import Any


def list_scenes(day: str, aoi: dict[str, Any], limit: int = 100) -> list[dict[str, Any]]:
    raise NotImplementedError


def run_sentinel2(params: dict[str, Any], out_dir: str, progress: Any) -> dict[str, Any]:
    raise NotImplementedError
