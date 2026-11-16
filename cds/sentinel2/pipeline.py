"""Earth Engine Sentinel-2 pipeline for scene selection and forest change previews."""

from __future__ import annotations

import csv
import json
import math
import os
import re
import threading
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from PIL import Image

from cds.sentinel2.errors import EarthEngineNotConfigured

S2_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"
CLOUD_SCORE_COLLECTION = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
CLASSIFIER_ASSET = "projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/rf_rnm_S2_20260114_trieuthap_v2"
BOUNDARY_ASSET = "projects/mimetic-gravity-459606-a5/assets/RNM_TB_UAV2026/Ranh_RNM_TB"

REFLECTANCE_BANDS = (
    "B2",
    "B3",
    "B4",
    "B5",
    "B6",
    "B7",
    "B8",
    "B8A",
    "B11",
    "B12",
)
# Feature bands follow mau_S2 Sentinel-2 v2 asset contract; no source model file is loaded.
FEATURE_BANDS = (*REFLECTANCE_BANDS, "MSAVI2", "MNDWI", "NDRE", "EVI2")
CLASS_PALETTE = ["26734d", "3478a8", "b08a55", "a3a841"]
CHANGE_PALETTE = ["38a66a", "cf5148"]

CLOUD_SCORE_THRESHOLD = 0.60
PROVISIONAL_EVI2_THRESHOLD = 0.40
PROVISIONAL_CLOSED_FOREST_MASK = object()
TEACHER_CLOSED_FOREST_SAMPLES = object()
CLASSIFIER_MODE_ENV = "CDS_S2_CLASSIFIER_MODE"
CLASSIFIER_MODE_TEACHER = "teacher"
CLASSIFIER_MODE_RETRAINED = "retrained"
CLASSIFIER_MODE_PROVISIONAL = "provisional"
CLASS_ORDER = ["forest", "water", "mud", "other_vegetation"]
PROVISIONAL_CLASS_ORDER = CLASS_ORDER
RETRAINED_TREE_COUNT = 500
RETRAINED_SEED = 42
PROVISIONAL_WATER_EVI2_MAX = 0.15
PROVISIONAL_MUD_EVI2_MAX = 0.20
PROVISIONAL_MUD_NDRE_MAX = 0.10
TRAINING_SAMPLES_PATH = Path(__file__).with_name("data") / "mau_huanluyen_nguong70_v2.geojson"
EE_DEADLINE_MS = 180_000
DOWNLOAD_TIMEOUT_SECONDS = 90
MAX_PREVIEW_BYTES = 8 * 1024 * 1024
MAX_SCENES = 100
CANDIDATE_BATCH_SIZE = 4
MAX_PIXELS = 1_000_000_000
SCALE_METERS = 10
CRS = "EPSG:32648"
AREA_TOLERANCE_M2 = 100
SCENE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,200}$")

_initialized_project: str | None = None
_initialization_lock = threading.RLock()
_training_samples_payload: dict[str, Any] | None = None


def _earth_engine(
    credentials_info: dict[str, Any] | None = None,
    project: str | None = None,
):
    global _initialized_project

    using_user_credentials = credentials_info is not None or project is not None
    credential_file = None
    if using_user_credentials:
        if not isinstance(credentials_info, dict) or not isinstance(project, str) or not project.strip():
            raise EarthEngineNotConfigured()
        selected_project = project.strip()
    else:
        selected_project = os.environ.get("CDS_EE_PROJECT", "").strip()
        credential_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        if not selected_project or not credential_path:
            raise EarthEngineNotConfigured()

        credential_file = Path(credential_path).expanduser().resolve()
        repository = Path(__file__).resolve().parents[2]
        if credential_file.is_relative_to(repository) or not credential_file.is_file():
            raise EarthEngineNotConfigured()

    try:
        import ee
        from google.oauth2 import service_account
    except ImportError:
        raise EarthEngineNotConfigured() from None

    with _initialization_lock:
        if using_user_credentials or _initialized_project != selected_project:
            if using_user_credentials:
                ee_credentials = service_account.Credentials.from_service_account_info(
                    credentials_info,
                    scopes=["https://www.googleapis.com/auth/earthengine"],
                )
            else:
                ee_credentials = service_account.Credentials.from_service_account_file(
                    str(credential_file),
                    scopes=["https://www.googleapis.com/auth/earthengine"],
                )
            ee.Initialize(ee_credentials, project=selected_project)
            _initialized_project = None if using_user_credentials else selected_project
        ee.data.setDeadline(EE_DEADLINE_MS)
        ee.data.setMaxRetries(1)
    return ee


def _date_window(day: str) -> tuple[str, str]:
    parsed = date.fromisoformat(day)
    if parsed.isoformat() != day:
        raise ValueError("Date must use YYYY-MM-DD.")
    return day, (parsed + timedelta(days=1)).isoformat()


def _geometry(ee, aoi: dict[str, Any] | None = None):
    boundary = ee.FeatureCollection(BOUNDARY_ASSET).geometry(maxError=10)
    if not aoi:
        return boundary
    if not isinstance(aoi, dict) or aoi.get("type") not in ("Polygon", "MultiPolygon"):
        raise ValueError("AOI must be a GeoJSON Polygon or MultiPolygon.")

    geometry = ee.Geometry(aoi)
    inside = geometry.intersection(boundary, maxError=10)
    inside_area = inside.area(maxError=10).getInfo()
    if float(inside_area or 0) <= AREA_TOLERANCE_M2:
        raise ValueError("AOI must overlap the approved Thai Thuy study boundary.")
    return inside


def _collections(ee, day: str, geometry):
    start, end = _date_window(day)
    scenes = ee.ImageCollection(S2_COLLECTION).filterDate(start, end).filterBounds(geometry)
    cloud_scores = ee.ImageCollection(CLOUD_SCORE_COLLECTION).filterDate(start, end).filterBounds(geometry)
    return scenes, cloud_scores


def list_scenes(
    day: str,
    aoi: dict[str, Any] | None = None,
    limit: int = 100,
    credentials_info: dict[str, Any] | None = None,
    project: str | None = None,
) -> list[dict[str, Any]]:
    """List exact Sentinel-2 acquisitions with scene cloud and AOI clear-pixel percentages."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_SCENES:
        raise ValueError(f"Scene limit must be between 1 and {MAX_SCENES}.")

    with _initialization_lock:
        ee = _earth_engine(credentials_info, project)
        geometry = _geometry(ee, aoi)
        scenes, cloud_scores = _collections(ee, day, geometry)

        def encode_scene(value):
            image = ee.Image(value).linkCollection(cloud_scores, ["cs"])
            clear_fraction = (
                image.select("cs")
                .gte(CLOUD_SCORE_THRESHOLD)
                .reduceRegion(
                    reducer=ee.Reducer.mean(),
                    geometry=geometry,
                    scale=SCALE_METERS,
                    crs=CRS,
                    maxPixels=MAX_PIXELS,
                    tileScale=4,
                )
            )
            clear = ee.Number(
                ee.Algorithms.If(
                    clear_fraction.contains("cs"),
                    clear_fraction.get("cs"),
                    0,
                )
            )
            return ee.Feature(
                None,
                {
                    "scene_id": image.get("system:index"),
                    "date": ee.Date(image.get("system:time_start")).format("YYYY-MM-dd"),
                    "tile": image.get("MGRS_TILE"),
                    "cloud_pct": image.get("CLOUDY_PIXEL_PERCENTAGE"),
                    "clear_aoi_pct": clear.multiply(100),
                },
            )

        encoded = scenes.sort("CLOUDY_PIXEL_PERCENTAGE").limit(limit).toList(limit).map(encode_scene).getInfo() or []
        result = []
        for feature in encoded:
            properties = feature.get("properties") or {}
            scene_id = properties.get("scene_id")
            if not scene_id:
                continue
            result.append(
                {
                    "scene_id": str(scene_id),
                    "date": str(properties.get("date") or day),
                    "tile": str(properties.get("tile") or ""),
                    "cloud_pct": round(float(properties.get("cloud_pct") or 0), 1),
                    "clear_aoi_pct": round(float(properties.get("clear_aoi_pct") or 0), 1),
                }
            )
        result.sort(
            key=lambda item: (
                -item["clear_aoi_pct"],
                item["cloud_pct"],
                item["scene_id"],
            )
        )
        return result


def _provisional_closed_forest_mask(linked_image):
    reflectance = linked_image.select(["B3", "B4", "B8", "B11"]).divide(10_000)
    red = reflectance.select("B4")
    green = reflectance.select("B3")
    nir = reflectance.select("B8")
    swir1 = reflectance.select("B11")
    mndwi = _normalized_difference(green, swir1)
    evi2 = nir.subtract(red).multiply(2.5).divide(nir.add(red.multiply(2.4)).add(1))
    clear = linked_image.select("cs").gte(CLOUD_SCORE_THRESHOLD)
    return clear.And(mndwi.lt(0)).And(evi2.gte(PROVISIONAL_EVI2_THRESHOLD))


def list_scene_candidates(
    start_day: str,
    end_day: str,
    aoi: dict[str, Any] | None = None,
    credentials_info: dict[str, Any] | None = None,
    project: str | None = None,
    closed_forest_mask: Any | None = None,
) -> list[dict[str, Any]]:
    """List acquisition metadata and quality metrics over an inclusive date range."""
    start = date.fromisoformat(start_day)
    end = date.fromisoformat(end_day)
    if start.isoformat() != start_day or end.isoformat() != end_day or end < start:
        raise ValueError("Scene range must use valid YYYY-MM-DD dates in ascending order.")

    end_exclusive = (end + timedelta(days=1)).isoformat()
    with _initialization_lock:
        ee = _earth_engine(credentials_info, project)
        geometry = _geometry(ee, aoi)
        scenes = ee.ImageCollection(S2_COLLECTION).filterDate(start_day, end_exclusive).filterBounds(geometry)
        cloud_scores = (
            ee.ImageCollection(CLOUD_SCORE_COLLECTION).filterDate(start_day, end_exclusive).filterBounds(geometry)
        )

        reducer = ee.Reducer.mean().combine(ee.Reducer.median(), sharedInputs=True)
        training_samples = _training_samples(ee) if closed_forest_mask is TEACHER_CLOSED_FOREST_SAMPLES else None

        def encode_scene(value):
            image = ee.Image(value)
            linked = image.linkCollection(cloud_scores, ["cs"])
            clear_mask = linked.select("cs").gte(CLOUD_SCORE_THRESHOLD)
            coverage = image.select("B4").mask().unmask(0, False).rename("coverage")
            clear = clear_mask.unmask(0, False).rename("clear")
            b4 = image.select("B4").divide(10_000).updateMask(clear_mask).rename("b4")
            if closed_forest_mask is None or closed_forest_mask in (
                PROVISIONAL_CLOSED_FOREST_MASK,
                TEACHER_CLOSED_FOREST_SAMPLES,
            ):
                b4 = b4.updateMask(_provisional_closed_forest_mask(linked))
            elif closed_forest_mask is not None:
                b4 = b4.updateMask(closed_forest_mask)

            metrics = (
                coverage.addBands(clear)
                .addBands(b4)
                .reduceRegion(
                    reducer=reducer,
                    geometry=geometry,
                    scale=SCALE_METERS,
                    crs=CRS,
                    maxPixels=MAX_PIXELS,
                    tileScale=4,
                )
            )
            properties = {
                "scene_id": image.get("system:index"),
                "date": ee.Date(image.get("system:time_start")).format("YYYY-MM-dd"),
                "capture_time_ms": image.get("system:time_start"),
                "tile": image.get("MGRS_TILE"),
                "cloud_pct": image.get("CLOUDY_PIXEL_PERCENTAGE"),
                "coverage_mean": metrics.get("coverage_mean"),
                "clear_mean": metrics.get("clear_mean"),
                "b4_median": metrics.get("b4_median"),
            }
            if training_samples is not None:
                properties["sample_clean_mean"] = clear.reduceRegions(
                    collection=training_samples,
                    reducer=ee.Reducer.first(),
                    scale=SCALE_METERS,
                    crs=CRS,
                ).aggregate_mean("first")
            return ee.Feature(None, properties)

        scene_list = scenes.sort("system:time_start").limit(MAX_SCENES).toList(MAX_SCENES)
        total_scenes = int(scene_list.size().getInfo() or 0)
        encoded = []
        for offset in range(0, total_scenes, CANDIDATE_BATCH_SIZE):
            batch = scene_list.slice(offset, offset + CANDIDATE_BATCH_SIZE)
            batch_encoded = batch.map(encode_scene).getInfo() or []
            encoded.extend(batch_encoded)

        result = []
        for feature in encoded:
            properties = feature.get("properties") or {}
            scene_id = properties.get("scene_id")
            capture_time_ms = properties.get("capture_time_ms")
            if not scene_id or capture_time_ms is None:
                continue

            clear_fraction = _number(properties.get("clear_mean")) or 0
            coverage_fraction = _number(properties.get("coverage_mean")) or 0
            b4_median = None if properties.get("b4_median") is None else _number(properties.get("b4_median"))
            sample_clean_mean = properties.get("sample_clean_mean")
            sample_clean_pct = None if sample_clean_mean is None else _number(sample_clean_mean) * 100
            result.append(
                {
                    "scene_id": str(scene_id),
                    "date": str(properties.get("date") or ""),
                    "capture_time_ms": int(capture_time_ms),
                    "tile": str(properties.get("tile") or ""),
                    "cloud_pct": _number(properties.get("cloud_pct")),
                    "aoi_cloud_pct": (1 - clear_fraction) * 100,
                    "coverage_pct": coverage_fraction * 100,
                    "b4_median": b4_median,
                    "sample_clean_pct": sample_clean_pct,
                }
            )
    result.sort(key=lambda item: (item["capture_time_ms"], item["scene_id"]))
    return result


def _select_scene(ee, collection, scene_id: str, expected_date: str, geometry):
    if not isinstance(scene_id, str) or not SCENE_ID_PATTERN.fullmatch(scene_id):
        raise ValueError("Invalid Sentinel-2 scene ID.")

    image_collection = collection.filter(ee.Filter.eq("system:index", scene_id)).filterBounds(geometry)
    if int(image_collection.size().getInfo()) != 1:
        raise ValueError("Selected Sentinel-2 scene does not match date and AOI.")

    image = ee.Image(image_collection.first())
    properties = image.toDictionary(
        ["system:index", "system:time_start", "MGRS_TILE", "CLOUDY_PIXEL_PERCENTAGE"]
    ).getInfo()
    actual_date = (
        datetime.fromtimestamp(
            int(properties["system:time_start"]) / 1000,
            tz=timezone.utc,
        )
        .date()
        .isoformat()
    )
    if properties.get("system:index") != scene_id or actual_date != expected_date:
        raise ValueError("Selected Sentinel-2 scene does not match date and AOI.")

    return image, {
        "scene_id": scene_id,
        "date": actual_date,
        "tile": str(properties.get("MGRS_TILE") or ""),
        "cloud_pct": round(float(properties.get("CLOUDY_PIXEL_PERCENTAGE") or 0), 1),
    }


def _normalized_difference(left, right):
    denominator = left.add(right)
    denominator = denominator.where(denominator.eq(0), 1)
    return left.subtract(right).divide(denominator)


def _check_asset_readable(ee, asset_id: str) -> bool:
    try:
        data_module = getattr(ee, "data", None)
        if data_module is not None and hasattr(data_module, "getAsset"):
            data_module.getAsset(asset_id)
            return True
        return False
    except Exception:
        return False


def _classifier_mode(mode_param: str | None = None) -> str:
    raw_mode = mode_param or os.environ.get(CLASSIFIER_MODE_ENV)
    mode = CLASSIFIER_MODE_TEACHER if raw_mode is None else raw_mode.strip().lower()
    if mode not in {CLASSIFIER_MODE_TEACHER, CLASSIFIER_MODE_RETRAINED, CLASSIFIER_MODE_PROVISIONAL}:
        raise ValueError(f"{CLASSIFIER_MODE_ENV} must be 'teacher', 'retrained', or 'provisional'.")
    return mode


def _training_samples_payload_from_disk() -> dict[str, Any]:
    global _training_samples_payload

    if _training_samples_payload is None:
        try:
            with TRAINING_SAMPLES_PATH.open(encoding="utf-8") as file:
                payload = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError("Sentinel-2 training samples are unavailable.") from exc
        if (
            not isinstance(payload, dict)
            or payload.get("type") != "FeatureCollection"
            or not isinstance(payload.get("features"), list)
        ):
            raise RuntimeError("Sentinel-2 training samples are invalid.")
        _training_samples_payload = payload
    return _training_samples_payload


def _training_samples(ee):
    return ee.FeatureCollection(_training_samples_payload_from_disk())


def _sample_clean_pct(ee, clear, samples):
    """Percent of teacher sample points whose pixel is clear (Cloud Score+ cs >= threshold)."""
    mean = (
        clear.reduceRegions(
            collection=samples,
            reducer=ee.Reducer.first(),
            scale=SCALE_METERS,
            crs=CRS,
        )
        .aggregate_mean("first")
        .getInfo()
    )
    return None if mean is None else _number(mean) * 100


def _feature_image(ee, image, cloud_scores, geometry):
    linked = image.linkCollection(cloud_scores, ["cs"])
    reflectance = linked.select(list(REFLECTANCE_BANDS)).divide(10_000)
    red = reflectance.select("B4")
    green = reflectance.select("B3")
    nir = reflectance.select("B8")
    red_edge = reflectance.select("B5")
    nir_red_edge = reflectance.select("B8A")
    swir1 = reflectance.select("B11")

    msavi_term = nir.multiply(2).add(1)
    msavi_discriminant = msavi_term.pow(2).subtract(nir.subtract(red).multiply(8)).max(0).sqrt()
    msavi2 = msavi_term.subtract(msavi_discriminant).divide(2).rename("MSAVI2")
    mndwi = _normalized_difference(green, swir1).rename("MNDWI")
    ndre = _normalized_difference(nir_red_edge, red_edge).rename("NDRE")
    evi2 = nir.subtract(red).multiply(2.5).divide(nir.add(red.multiply(2.4)).add(1)).rename("EVI2")

    features = reflectance
    for index in (msavi2, mndwi, ndre, evi2):
        features = features.addBands(index)

    cloud_mask = linked.select("cs").gte(CLOUD_SCORE_THRESHOLD)
    features = features.select(list(FEATURE_BANDS)).updateMask(cloud_mask)
    return features if geometry is None else features.clip(geometry)


def _classify(ee, image, cloud_scores, geometry, classifier):
    features = _feature_image(ee, image, cloud_scores, geometry)
    return features.classify(classifier).rename("class").toInt16()


def _retrained_classifier(ee, before_image, before_cloud, after_image, after_cloud, geometry):
    samples = _training_samples(ee)
    before_features = _feature_image(ee, before_image, before_cloud, None)
    after_features = _feature_image(ee, after_image, after_cloud, None)
    training = before_features.sampleRegions(
        collection=samples,
        properties=["class"],
        scale=SCALE_METERS,
        projection=CRS,
    ).merge(
        after_features.sampleRegions(
            collection=samples,
            properties=["class"],
            scale=SCALE_METERS,
            projection=CRS,
        )
    )
    return ee.Classifier.smileRandomForest(
        numberOfTrees=RETRAINED_TREE_COUNT,
        variablesPerSplit=None,
        minLeafPopulation=1,
        bagFraction=0.5,
        maxNodes=None,
        seed=RETRAINED_SEED,
    ).train(
        features=training,
        classProperty="class",
        inputProperties=list(FEATURE_BANDS),
    )


def _classify_provisional(ee, image, cloud_scores, geometry):
    linked = image.linkCollection(cloud_scores, ["cs"])
    reflectance = linked.select(list(REFLECTANCE_BANDS)).divide(10_000)
    red = reflectance.select("B4")
    green = reflectance.select("B3")
    nir = reflectance.select("B8")
    red_edge = reflectance.select("B5")
    nir_red_edge = reflectance.select("B8A")
    swir1 = reflectance.select("B11")
    mndwi = _normalized_difference(green, swir1)
    ndre = _normalized_difference(nir_red_edge, red_edge)
    evi2 = nir.subtract(red).multiply(2.5).divide(nir.add(red.multiply(2.4)).add(1))
    cloud_mask = linked.select("cs").gte(CLOUD_SCORE_THRESHOLD)

    forest = cloud_mask.And(mndwi.lt(0)).And(evi2.gte(PROVISIONAL_EVI2_THRESHOLD))
    water = cloud_mask.And(mndwi.gte(0)).And(evi2.lt(PROVISIONAL_WATER_EVI2_MAX))
    mud = cloud_mask.And(mndwi.lt(0)).And(evi2.lt(PROVISIONAL_MUD_EVI2_MAX)).And(ndre.lt(PROVISIONAL_MUD_NDRE_MAX))
    classes = ee.Image.constant(3).updateMask(cloud_mask).rename("class")
    classes = classes.where(forest, 0)
    classes = classes.where(water.And(classes.eq(3)), 1)
    classes = classes.where(mud.And(classes.eq(3)), 2)
    return classes.clip(geometry).toInt16()


def _download_preview(image, palette: list[str], minimum: int, maximum: int, geometry, output: Path) -> None:
    url = image.visualize(min=minimum, max=maximum, palette=palette).getThumbURL(
        {"region": geometry, "dimensions": 1024, "format": "png"}
    )
    try:
        request = Request(url, headers={"User-Agent": "CDS Sentinel-2"})
        with urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
            data = response.read(MAX_PREVIEW_BYTES + 1)
    except Exception as exc:
        raise RuntimeError(f"Earth Engine preview download failed ({type(exc).__name__}).") from None

    if not data or len(data) > MAX_PREVIEW_BYTES:
        raise RuntimeError("Earth Engine preview has invalid size.")
    try:
        with Image.open(BytesIO(data)) as preview:
            if preview.format != "PNG":
                raise RuntimeError("Earth Engine preview is not a PNG.")
            preview.verify()
    except Exception as exc:
        raise RuntimeError(f"Earth Engine preview is invalid ({type(exc).__name__}).") from None
    output.write_bytes(data)


SCENE_DOWNLOAD_MAX_BYTES = 30 * 1024 * 1024
SCENE_GEOTIFF_BANDS = ("B2", "B3", "B4", "B8")
SCENE_TRUE_COLOR_BANDS = ("B4", "B3", "B2")
SCENE_SCALES_METERS = (10, 20, 30, 60)


def _download_bytes(url: str, limit: int) -> bytes:
    try:
        request = Request(url, headers={"User-Agent": "CDS Sentinel-2"})
        with urlopen(request, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
            data = response.read(limit + 1)
    except Exception as exc:
        raise RuntimeError(f"Earth Engine download failed ({type(exc).__name__}).") from None
    if not data or len(data) > limit:
        raise RuntimeError("Earth Engine download has invalid size.")
    return data


def scene_image(
    scene_id: str,
    scene_date: str,
    aoi: dict[str, Any] | None = None,
    kind: str = "preview",
    credentials_info: dict[str, Any] | None = None,
    project: str | None = None,
) -> tuple[bytes, str, str]:
    """Return (data, media_type, extension) of a selected scene clipped to the AOI.

    kind "preview" is a true-colour PNG; kind "geotiff" is an Int16 GeoTIFF of B2, B3, B4 and B8.
    """
    if kind not in ("preview", "geotiff"):
        raise ValueError("Unsupported scene image kind.")

    with _initialization_lock:
        ee = _earth_engine(credentials_info, project)
        geometry = _geometry(ee, aoi)
        image, _info = _select_scene(ee, ee.ImageCollection(S2_COLLECTION), scene_id, scene_date, geometry)
        if kind == "preview":
            visual = image.select(list(SCENE_TRUE_COLOR_BANDS)).clip(geometry).visualize(min=0, max=3000, gamma=1.2)
            url = visual.getThumbURL({"region": geometry, "dimensions": 1024, "format": "png"})
            data = _download_bytes(url, MAX_PREVIEW_BYTES)
            try:
                with Image.open(BytesIO(data)) as preview:
                    if preview.format != "PNG":
                        raise RuntimeError("Earth Engine preview is not a PNG.")
                    preview.verify()
            except Exception as exc:
                raise RuntimeError(f"Earth Engine preview is invalid ({type(exc).__name__}).") from None
            return data, "image/png", "png"

        west, south, east, north = _bounds_degrees(geometry.bounds().getInfo())
        width_m = (east - west) * 111_320 * math.cos(math.radians((north + south) / 2))
        height_m = (north - south) * 110_540
        bytes_per_pixel = 2 * len(SCENE_GEOTIFF_BANDS)
        scale = next(
            (
                candidate
                for candidate in SCENE_SCALES_METERS
                if (width_m / candidate) * (height_m / candidate) * bytes_per_pixel <= SCENE_DOWNLOAD_MAX_BYTES * 0.8
            ),
            None,
        )
        if scale is None:
            raise ValueError("AOI is too large to download as GeoTIFF; choose a smaller area.")
        bands = image.select(list(SCENE_GEOTIFF_BANDS)).clip(geometry).toInt16()
        url = bands.getDownloadURL({"region": geometry, "scale": scale, "crs": CRS, "format": "GEO_TIFF"})
        return _download_bytes(url, SCENE_DOWNLOAD_MAX_BYTES), "image/tiff", f"{scale}m.tif"


def _bounds_degrees(bounds: dict[str, Any]) -> tuple[float, float, float, float]:
    ring = bounds["coordinates"][0]
    lons = [float(point[0]) for point in ring]
    lats = [float(point[1]) for point in ring]
    return min(lons), min(lats), max(lons), max(lats)


def _number(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _write_statistics(out_dir: Path, stats: dict[str, Any]) -> None:
    with (out_dir / "s2_thong_ke.json").open("w", encoding="utf-8") as file:
        json.dump(stats, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")

    rows = [
        ("gain_m2", stats["gain_m2"], "m2"),
        ("loss_m2", stats["loss_m2"], "m2"),
        ("gain_ha", stats.get("gain_ha", round(stats["gain_m2"] / 10_000, 4)), "ha"),
        ("loss_ha", stats.get("loss_ha", round(stats["loss_m2"] / 10_000, 4)), "ha"),
        ("gain_count", stats.get("gain_count", 0), "count"),
        ("loss_count", stats.get("loss_count", 0), "count"),
        ("feature_count", stats.get("feature_count", 0), "count"),
        ("total_m2", stats["total_m2"], "m2"),
        ("total_ha", stats.get("total_ha", round(stats["total_m2"] / 10_000, 4)), "ha"),
        ("aoi_area_ha", stats.get("aoi_area_ha", stats.get("total_ha", round(stats["total_m2"] / 10_000, 4))), "ha"),
        ("valid_m2", stats["valid_m2"], "m2"),
        ("valid_ha", stats.get("valid_ha", round(stats["valid_m2"] / 10_000, 4)), "ha"),
        ("invalid_m2", stats["invalid_m2"], "m2"),
        ("invalid_ha", stats.get("invalid_ha", round(stats["invalid_m2"] / 10_000, 4)), "ha"),
        ("valid_pct", stats["valid_pct"], "percent"),
        ("invalid_pct", stats["invalid_pct"], "percent"),
    ]

    optional_metrics = [
        ("before_valid_ha", "ha"),
        ("before_cloud_ha", "ha"),
        ("before_forest_raw_ha", "ha"),
        ("before_forest_filtered_ha", "ha"),
        ("after_valid_ha", "ha"),
        ("after_cloud_ha", "ha"),
        ("after_forest_raw_ha", "ha"),
        ("after_forest_filtered_ha", "ha"),
        ("common_valid_ha", "ha"),
        ("before_forest_common_ha", "ha"),
        ("after_forest_common_ha", "ha"),
        ("forest_both_ha", "ha"),
        ("loss_raw_ha", "ha"),
        ("gain_raw_ha", "ha"),
    ]
    for key, unit in optional_metrics:
        if stats.get(key) is not None:
            rows.append((key, stats[key], unit))

    for i, sc in enumerate(stats.get("before_scenes_stats", []), 1):
        if sc.get("used_ha") is not None:
            rows.append((f"before_scene_{i}_used_ha", sc["used_ha"], "ha"))
        if sc.get("forest_ha") is not None:
            rows.append((f"before_scene_{i}_forest_ha", sc["forest_ha"], "ha"))

    for i, sc in enumerate(stats.get("after_scenes_stats", []), 1):
        if sc.get("used_ha") is not None:
            rows.append((f"after_scene_{i}_used_ha", sc["used_ha"], "ha"))
        if sc.get("forest_ha") is not None:
            rows.append((f"after_scene_{i}_forest_ha", sc["forest_ha"], "ha"))

    if stats.get("tide_delta_m") is not None:
        rows.append(("tide_delta_m", stats["tide_delta_m"], "m"))
    with (out_dir / "s2_thong_ke.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("metric", "value", "unit"))
        writer.writerows(rows)


def _write_query_file(
    out_dir: Path,
    params: dict[str, Any],
    before_info: dict[str, Any],
    after_info: dict[str, Any],
) -> None:
    scene_pair = params.get("scene_pair") or {}
    cloud_threshold = params.get("cloud_threshold") or scene_pair.get("cloud_threshold_used", 10.0)
    query_info = {
        "target_date": str(params.get("target_date") or params.get("after_date")),
        "aoi": params.get("aoi"),
        "cloud_threshold": cloud_threshold,
        "cloud_threshold_used": cloud_threshold,
        "before_date": before_info.get("date"),
        "after_date": after_info.get("date"),
        "before_scene_id": before_info.get("scene_id"),
        "after_scene_id": after_info.get("scene_id"),
        "before_scenes": before_info.get("scenes", [before_info.get("scene_id")]),
        "after_scenes": after_info.get("scenes", [after_info.get("scene_id")]),
        "before_cloud_pct": before_info.get("cloud_pct", before_info.get("cloud_percent")),
        "after_cloud_pct": after_info.get("cloud_pct", after_info.get("cloud_percent")),
        "before_clean_sample_points_pct": before_info.get("clean_sample_points_pct"),
        "after_clean_sample_points_pct": after_info.get("clean_sample_points_pct"),
        "before_tide": before_info.get("tide_m"),
        "after_tide": after_info.get("tide_m"),
        "before_tide_percentile": before_info.get("tide_percentile"),
        "after_tide_percentile": after_info.get("tide_percentile"),
        "before_scene": before_info,
        "after_scene": after_info,
        "scene_pair": scene_pair,
    }
    with (out_dir / "s2_truy_van.json").open("w", encoding="utf-8") as file:
        json.dump(query_info, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")


def _vectorize_change_layer(ee, forest_change, geometry):
    from cds.sentinel2.vector import MIN_PATCH_AREA_M2

    min_pixels = int(math.ceil(MIN_PATCH_AREA_M2 / (SCALE_METERS * SCALE_METERS)))
    patch_size = forest_change.connectedPixelCount(maxSize=min_pixels, eightConnected=False)
    change_mask = forest_change.gt(0).And(forest_change.lte(2)).And(patch_size.gte(min_pixels))
    classes = forest_change.updateMask(change_mask).rename("class")
    area = ee.Image.pixelArea().rename("area_m2").updateMask(change_mask)
    vectors = classes.addBands(area).reduceToVectors(
        reducer=ee.Reducer.sum().setOutputs(["area_m2"]),
        geometry=geometry,
        scale=SCALE_METERS,
        crs=CRS,
        geometryType="polygon",
        eightConnected=False,
        labelProperty="class",
        maxPixels=MAX_PIXELS,
        tileScale=8,
    )
    payload = vectors.filter(ee.Filter.gte("area_m2", MIN_PATCH_AREA_M2)).getInfo()
    if not payload:
        payload = {"type": "FeatureCollection", "features": []}
    return payload


def _write_change_vectors(
    ee,
    forest_change,
    geometry,
    output_dir: Path,
) -> dict[str, Any]:
    from cds.sentinel2.vector import write_change_exports

    raw_payload = _vectorize_change_layer(ee, forest_change, geometry)
    return write_change_exports(raw_payload, output_dir)


def run_sentinel2(
    params: dict[str, Any],
    out_dir: str,
    progress,
    credentials_info: dict[str, Any] | None = None,
    project: str | None = None,
) -> dict[str, Any]:
    """Classify two selected dates, write preview PNGs and area statistics."""
    classifier_mode = _classifier_mode(params.get("classifier_mode"))
    ee = _earth_engine(credentials_info, project)
    before_date, _ = _date_window(params["before_date"])
    after_date, _ = _date_window(params["after_date"])
    if after_date <= before_date:
        raise ValueError("After date must be later than before date.")

    geometry = _geometry(ee, params.get("aoi"))
    before_collection, before_cloud = _collections(ee, before_date, geometry)
    after_collection, after_cloud = _collections(ee, after_date, geometry)
    before_image, before_info = _select_scene(ee, before_collection, params["before_scene_id"], before_date, geometry)
    after_image, after_info = _select_scene(ee, after_collection, params["after_scene_id"], after_date, geometry)

    raw_before_scenes = params.get("before_scenes")
    if raw_before_scenes and isinstance(raw_before_scenes, list):
        before_scene_specs = [s if isinstance(s, dict) else {"scene_id": s} for s in raw_before_scenes[:3]]
    else:
        before_scene_specs = [{"scene_id": params["before_scene_id"], "date": before_date}]

    raw_after_scenes = params.get("after_scenes")
    if raw_after_scenes and isinstance(raw_after_scenes, list):
        after_scene_specs = [s if isinstance(s, dict) else {"scene_id": s} for s in raw_after_scenes[:3]]
    else:
        after_scene_specs = [{"scene_id": params["after_scene_id"], "date": after_date}]

    before_info["scenes"] = [s.get("scene_id", s) if isinstance(s, dict) else s for s in before_scene_specs]
    after_info["scenes"] = [s.get("scene_id", s) if isinstance(s, dict) else s for s in after_scene_specs]

    if before_info["scene_id"] == after_info["scene_id"]:
        raise ValueError("Before and after scenes must be different.")

    progress(0, "Connecting to Earth Engine")
    used_teacher_asset = False
    asset_fallback_warning = None

    if classifier_mode == CLASSIFIER_MODE_TEACHER:
        if _check_asset_readable(ee, CLASSIFIER_ASSET):
            try:
                classifier = ee.Classifier.load(CLASSIFIER_ASSET)
                used_teacher_asset = True
            except Exception:
                used_teacher_asset = False
        if not used_teacher_asset:
            asset_fallback_warning = (
                f"Khóa Earth Engine chưa có quyền đọc (Reader) trên asset của thầy ({CLASSIFIER_ASSET}). "
                "Hệ thống tự động chuyển sang mô hình Random Forest huấn luyện lại từ tập mẫu chuẩn."
            )
            classifier_mode = CLASSIFIER_MODE_RETRAINED

    if used_teacher_asset:
        classify = lambda image, cloud: _classify(ee, image, cloud, geometry, classifier)
    elif classifier_mode == CLASSIFIER_MODE_RETRAINED:
        classifier = _retrained_classifier(
            ee,
            before_image,
            before_cloud,
            after_image,
            after_cloud,
            geometry,
        )
        classify = lambda image, cloud: _classify(ee, image, cloud, geometry, classifier)
    else:
        classify = lambda image, cloud: _classify_provisional(ee, image, cloud, geometry)

    before_class_list = []
    before_used_list = []
    accum_valid = None
    all_before_specs = [{"scene_id": before_info["scene_id"]}]
    for extra_spec in before_scene_specs[1:]:
        extra_id = extra_spec.get("scene_id")
        if extra_id and extra_id != before_info["scene_id"]:
            all_before_specs.append(extra_spec)

    for i, spec in enumerate(all_before_specs):
        sid = spec.get("scene_id")
        if i == 0:
            c = classify(before_image, before_cloud)
        else:
            extra_img = ee.Image(f"{S2_COLLECTION}/{sid}")
            extra_cloud = ee.ImageCollection(CLOUD_SCORE_COLLECTION).filter(ee.Filter.eq("system:index", sid))
            c = classify(extra_img, extra_cloud)
        v = c.mask().reduce(ee.Reducer.min())
        u = v if accum_valid is None else v.And(accum_valid.Not())
        accum_valid = v if accum_valid is None else accum_valid.Or(v)
        before_class_list.append(c)
        before_used_list.append(u)

    before_class = before_class_list[0]
    for c in before_class_list[1:]:
        before_class = before_class.unmask(c)
    before_valid = accum_valid

    progress(20, "Classifying before scene")

    after_class_list = []
    after_used_list = []
    accum_valid = None
    all_after_specs = [{"scene_id": after_info["scene_id"]}]
    for extra_spec in after_scene_specs[1:]:
        extra_id = extra_spec.get("scene_id")
        if extra_id and extra_id != after_info["scene_id"]:
            all_after_specs.append(extra_spec)

    for i, spec in enumerate(all_after_specs):
        sid = spec.get("scene_id")
        if i == 0:
            c = classify(after_image, after_cloud)
        else:
            extra_img = ee.Image(f"{S2_COLLECTION}/{sid}")
            extra_cloud = ee.ImageCollection(CLOUD_SCORE_COLLECTION).filter(ee.Filter.eq("system:index", sid))
            c = classify(extra_img, extra_cloud)
        v = c.mask().reduce(ee.Reducer.min())
        u = v if accum_valid is None else v.And(accum_valid.Not())
        accum_valid = v if accum_valid is None else accum_valid.Or(v)
        after_class_list.append(c)
        after_used_list.append(u)

    after_class = after_class_list[0]
    for c in after_class_list[1:]:
        after_class = after_class.unmask(c)
    after_valid = accum_valid

    progress(45, "Classifying after scene")

    valid = before_valid.And(after_valid)
    before_forest = before_class.eq(0).And(valid)
    after_forest = after_class.eq(0).And(valid)
    forest_both = before_forest.And(after_forest)
    gain = before_class.neq(0).And(after_forest)
    loss = before_forest.And(after_class.neq(0))

    before_forest_raw = before_class.eq(0).And(before_valid)
    after_forest_raw = after_class.eq(0).And(after_valid)
    if hasattr(before_forest_raw, "connectedPixelCount"):
        before_forest_filtered = before_forest_raw.updateMask(before_forest_raw.connectedPixelCount(10, False).gte(10))
        after_forest_filtered = after_forest_raw.updateMask(after_forest_raw.connectedPixelCount(10, False).gte(10))
    else:
        before_forest_filtered = before_forest_raw
        after_forest_filtered = after_forest_raw

    forest_change = ee.Image.constant(0).where(gain, 1).where(loss, 2).rename("change").updateMask(gain.Or(loss))

    pixel_area = ee.Image.pixelArea()
    area_bands = (
        pixel_area.rename("total_m2")
        .addBands(pixel_area.updateMask(valid).rename("valid_m2"))
        .addBands(pixel_area.updateMask(before_valid).rename("before_valid_m2"))
        .addBands(pixel_area.updateMask(after_valid).rename("after_valid_m2"))
        .addBands(pixel_area.updateMask(before_forest_raw).rename("before_forest_raw_m2"))
        .addBands(pixel_area.updateMask(after_forest_raw).rename("after_forest_raw_m2"))
        .addBands(pixel_area.updateMask(before_forest_filtered).rename("before_forest_filtered_m2"))
        .addBands(pixel_area.updateMask(after_forest_filtered).rename("after_forest_filtered_m2"))
        .addBands(pixel_area.updateMask(before_forest).rename("before_forest_common_m2"))
        .addBands(pixel_area.updateMask(after_forest).rename("after_forest_common_m2"))
        .addBands(pixel_area.updateMask(forest_both).rename("forest_both_m2"))
        .addBands(pixel_area.updateMask(loss).rename("loss_raw_m2"))
        .addBands(pixel_area.updateMask(gain).rename("gain_raw_m2"))
        .addBands(pixel_area.updateMask(gain).rename("gain_m2"))
        .addBands(pixel_area.updateMask(loss).rename("loss_m2"))
    )

    for i, u in enumerate(before_used_list):
        area_bands = area_bands.addBands(pixel_area.updateMask(u).rename(f"before_s{i + 1}_used_m2"))
        area_bands = area_bands.addBands(
            pixel_area.updateMask(before_class_list[i].eq(0).And(u)).rename(f"before_s{i + 1}_forest_m2")
        )

    for i, u in enumerate(after_used_list):
        area_bands = area_bands.addBands(pixel_area.updateMask(u).rename(f"after_s{i + 1}_used_m2"))
        area_bands = area_bands.addBands(
            pixel_area.updateMask(after_class_list[i].eq(0).And(u)).rename(f"after_s{i + 1}_forest_m2")
        )

    area_values = area_bands.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=geometry,
        scale=SCALE_METERS,
        crs=CRS,
        maxPixels=MAX_PIXELS,
        tileScale=4,
    ).getInfo()
    total_m2 = _number(area_values.get("total_m2"))
    valid_m2 = _number(area_values.get("valid_m2"))
    if total_m2 <= 0 or valid_m2 <= 0:
        raise ValueError("No valid Sentinel-2 pixels remain after cloud masking.")

    gain_m2 = round(_number(area_values.get("gain_m2")), 1)
    loss_m2 = round(_number(area_values.get("loss_m2")), 1)
    total_m2 = round(total_m2, 1)
    valid_m2 = round(valid_m2, 1)
    invalid_m2 = round(max(0, total_m2 - valid_m2), 1)
    valid_pct = round(100 * valid_m2 / total_m2, 2)
    invalid_pct = round(max(0, 100 - valid_pct), 2)

    gain_raw_m2 = round(_number(area_values.get("gain_raw_m2", gain_m2)), 1)
    loss_raw_m2 = round(_number(area_values.get("loss_raw_m2", loss_m2)), 1)
    before_valid_m2 = round(_number(area_values.get("before_valid_m2", valid_m2)), 1)
    after_valid_m2 = round(_number(area_values.get("after_valid_m2", valid_m2)), 1)
    before_cloud_m2 = round(max(0, total_m2 - before_valid_m2), 1)
    after_cloud_m2 = round(max(0, total_m2 - after_valid_m2), 1)

    before_forest_raw_m2 = round(_number(area_values.get("before_forest_raw_m2", 0)), 1)
    after_forest_raw_m2 = round(_number(area_values.get("after_forest_raw_m2", 0)), 1)
    before_forest_filtered_m2 = round(_number(area_values.get("before_forest_filtered_m2", before_forest_raw_m2)), 1)
    after_forest_filtered_m2 = round(_number(area_values.get("after_forest_filtered_m2", after_forest_raw_m2)), 1)
    before_forest_common_m2 = round(_number(area_values.get("before_forest_common_m2", 0)), 1)
    after_forest_common_m2 = round(_number(area_values.get("after_forest_common_m2", 0)), 1)
    forest_both_m2 = round(_number(area_values.get("forest_both_m2", 0)), 1)

    before_scenes_stats = []
    for i, spec in enumerate(all_before_specs):
        sid = spec.get("scene_id")
        u_m2 = round(_number(area_values.get(f"before_s{i + 1}_used_m2", 0)), 1)
        f_m2 = round(_number(area_values.get(f"before_s{i + 1}_forest_m2", 0)), 1)
        before_scenes_stats.append(
            {
                "scene_id": sid,
                "used_m2": u_m2,
                "used_ha": round(u_m2 / 10000.0, 2),
                "forest_m2": f_m2,
                "forest_ha": round(f_m2 / 10000.0, 2),
            }
        )

    after_scenes_stats = []
    for i, spec in enumerate(all_after_specs):
        sid = spec.get("scene_id")
        u_m2 = round(_number(area_values.get(f"after_s{i + 1}_used_m2", 0)), 1)
        f_m2 = round(_number(area_values.get(f"after_s{i + 1}_forest_m2", 0)), 1)
        after_scenes_stats.append(
            {
                "scene_id": sid,
                "used_m2": u_m2,
                "used_ha": round(u_m2 / 10000.0, 2),
                "forest_m2": f_m2,
                "forest_ha": round(f_m2 / 10000.0, 2),
            }
        )

    progress(65, "Rendering preview maps")
    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _download_preview(before_class, CLASS_PALETTE, 0, 3, geometry, output_dir / "s2_truoc.png")
    _download_preview(after_class, CLASS_PALETTE, 0, 3, geometry, output_dir / "s2_sau.png")
    _download_preview(forest_change, CHANGE_PALETTE, 1, 2, geometry, output_dir / "s2_bien_dong.png")
    progress(80, "Vectorizing forest change patches")
    patch_areas = _write_change_vectors(ee, forest_change, geometry, output_dir)

    if used_teacher_asset:
        classification_notice = "Teacher Random Forest model loaded from Earth Engine asset."
        classification_thresholds = None
        warnings = [
            "Classifier OA 97.9% (143 points) and 97.6% (123 UAV points) do not represent change-map accuracy. "
            "UAV validation covers about 5 km2; water labels use B11 from input imagery, and class 3 has one validation point."
        ]
    elif classifier_mode == CLASSIFIER_MODE_RETRAINED:
        classification_notice = (
            "Random Forest retrained in Earth Engine from teacher training samples; "
            "output is a class label, not a probability."
        )
        classification_thresholds = {
            "order": CLASS_ORDER,
            "cloud_score_min": CLOUD_SCORE_THRESHOLD,
            "trees": RETRAINED_TREE_COUNT,
            "seed": RETRAINED_SEED,
            "bag_fraction": 0.5,
            "features": list(FEATURE_BANDS),
        }
        warnings = [
            "Sử dụng mô hình Random Forest huấn luyện lại từ tập mẫu chuẩn của thầy (500 cây quyết định, hạt giống 42)."
        ]
        if asset_fallback_warning:
            warnings.insert(0, asset_fallback_warning)
    else:
        classification_notice = "Provisional EVI2/MNDWI/NDRE rules; awaiting teacher classifier confirmation."
        classification_thresholds = {
            "order": PROVISIONAL_CLASS_ORDER,
            "cloud_score_min": CLOUD_SCORE_THRESHOLD,
            "forest": {"mndwi_lt": 0, "evi2_gte": PROVISIONAL_EVI2_THRESHOLD},
            "water": {"mndwi_gte": 0, "evi2_lt": PROVISIONAL_WATER_EVI2_MAX},
            "mud": {
                "mndwi_lt": 0,
                "evi2_lt": PROVISIONAL_MUD_EVI2_MAX,
                "ndre_lt": PROVISIONAL_MUD_NDRE_MAX,
            },
        }
        warnings = [classification_notice]

    scene_pair = params.get("scene_pair") or {}
    tide_delta_m = scene_pair.get("tide_delta_m")
    if tide_delta_m is None and before_info.get("tide_m") is not None and after_info.get("tide_m") is not None:
        tide_delta_m = round(abs(before_info["tide_m"] - after_info["tide_m"]), 3)

    final_gain_m2 = round(_number(patch_areas.get("gain_m2", gain_m2)), 1)
    final_loss_m2 = round(_number(patch_areas.get("loss_m2", loss_m2)), 1)
    gain_ha = round(_number(patch_areas.get("gain_ha", final_gain_m2 / 10_000)), 4)
    loss_ha = round(_number(patch_areas.get("loss_ha", final_loss_m2 / 10_000)), 4)
    gain_count = int(patch_areas.get("gain_count", 0))
    loss_count = int(patch_areas.get("loss_count", 0))
    feature_count = int(patch_areas.get("feature_count", 0))

    stats = {
        "before_scene": before_info,
        "after_scene": after_info,
        "model_asset": CLASSIFIER_ASSET if used_teacher_asset else None,
        "model_used": (
            "teacher_asset"
            if used_teacher_asset
            else "retrained_from_teacher_samples"
            if classifier_mode == CLASSIFIER_MODE_RETRAINED
            else "provisional"
        ),
        "classification": (
            "teacher_model"
            if used_teacher_asset
            else "retrained_from_teacher_samples"
            if classifier_mode == CLASSIFIER_MODE_RETRAINED
            else "provisional"
        ),
        "classification_notice": classification_notice,
        "classification_thresholds": classification_thresholds,
        "crs": CRS,
        "scale_m": SCALE_METERS,
        "cloud_score_threshold": CLOUD_SCORE_THRESHOLD,
        "target_date": params.get("target_date"),
        "scene_pair": params.get("scene_pair"),
        "before_scenes": before_info.get("scenes", [before_info.get("scene_id")]),
        "after_scenes": after_info.get("scenes", [after_info.get("scene_id")]),
        "tide_delta_m": tide_delta_m,
        "gain_m2": final_gain_m2,
        "loss_m2": final_loss_m2,
        "gain_ha": gain_ha,
        "loss_ha": loss_ha,
        "gain_count": gain_count,
        "loss_count": loss_count,
        "feature_count": feature_count,
        "total_m2": total_m2,
        "total_ha": round(total_m2 / 10000.0, 2),
        "aoi_area_ha": round(total_m2 / 10000.0, 2),
        "valid_m2": valid_m2,
        "valid_ha": round(valid_m2 / 10000.0, 2),
        "invalid_m2": invalid_m2,
        "invalid_ha": round(invalid_m2 / 10000.0, 2),
        "valid_pct": valid_pct,
        "invalid_pct": invalid_pct,
        "before_valid_ha": round(before_valid_m2 / 10000.0, 2),
        "after_valid_ha": round(after_valid_m2 / 10000.0, 2),
        "before_cloud_ha": round(before_cloud_m2 / 10000.0, 2),
        "after_cloud_ha": round(after_cloud_m2 / 10000.0, 2),
        "before_forest_raw_ha": round(before_forest_raw_m2 / 10000.0, 2),
        "after_forest_raw_ha": round(after_forest_raw_m2 / 10000.0, 2),
        "before_forest_filtered_ha": round(before_forest_filtered_m2 / 10000.0, 2),
        "after_forest_filtered_ha": round(after_forest_filtered_m2 / 10000.0, 2),
        "common_valid_ha": round(valid_m2 / 10000.0, 2),
        "before_forest_common_ha": round(before_forest_common_m2 / 10000.0, 2),
        "after_forest_common_ha": round(after_forest_common_m2 / 10000.0, 2),
        "forest_both_ha": round(forest_both_m2 / 10000.0, 2),
        "loss_raw_ha": round(loss_raw_m2 / 10000.0, 2),
        "gain_raw_ha": round(gain_raw_m2 / 10000.0, 2),
        "before_scenes_stats": before_scenes_stats,
        "after_scenes_stats": after_scenes_stats,
        "areas": {"gain": final_gain_m2, "loss": final_loss_m2},
        "change_patches": patch_areas,
        "warnings": warnings,
    }
    _write_statistics(output_dir, stats)
    _write_query_file(output_dir, params, before_info, after_info)
    progress(100, "Sentinel-2 analysis complete")
    return stats
