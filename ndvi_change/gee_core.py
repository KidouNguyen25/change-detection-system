"""Earth Engine side: Sentinel-2 NDVI composites, classes and delta.

Pure earthengine-api code, no QGIS imports.
"""

import json

import ee

from .classes import NODATA

S2_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"
CS_PLUS_COLLECTION = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
CS_BAND = "cs_cdf"

BANDS = ("class_old", "class_new", "delta", "ndvi_old", "ndvi_new")


def read_service_account(key_file):
    """Return (client_email, project_id) from a service account JSON key."""
    with open(key_file, encoding="utf-8") as f:
        try:
            info = json.load(f)
        except ValueError:
            raise ValueError("File key không phải JSON: {}".format(key_file))
    if info.get("type") != "service_account" or not info.get("client_email"):
        raise ValueError("File key không phải Service Account key của Google Cloud: {}".format(key_file))
    return info["client_email"], info.get("project_id", "")


def initialize(project, key_file=None):
    """Initialize with a service account key if given, else with the user's saved login."""
    if key_file:
        email, key_project = read_service_account(key_file)
        credentials = ee.ServiceAccountCredentials(email, key_file)
        ee.Initialize(credentials, project=project or key_project)
    else:
        ee.Initialize(project=project)


def check_access():
    """Mot request nho de bat loi token het han / het quota / thieu quyen som."""
    return ee.Number(1).getInfo()


def ndvi_collection(roi, period, max_cloud, clear_threshold):
    """Per-image NDVI with Cloud Score+ pixel mask, for scenes below max_cloud %."""
    start, end = period
    s2 = (
        ee.ImageCollection(S2_COLLECTION)
        .filterBounds(roi)
        .filterDate(start.isoformat(), end.isoformat())
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", max_cloud))
        .linkCollection(ee.ImageCollection(CS_PLUS_COLLECTION), [CS_BAND])
        .filter(ee.Filter.listContains("system:band_names", CS_BAND))
    )

    def to_ndvi(img):
        clear = img.select(CS_BAND).gte(clear_threshold)
        return img.normalizedDifference(["B8", "B4"]).rename("ndvi").updateMask(clear)

    return s2.map(to_ndvi)


def classify(ndvi, thresholds):
    """Class 0..len(thresholds). A value equal to a threshold goes to the upper class."""
    cls = ee.Image.constant(0)
    for t in thresholds:
        cls = cls.add(ndvi.gte(t))
    return cls.toInt16()


def build_change_image(roi, periods, thresholds, max_cloud, clear_threshold,
                       min_count, smooth_radius, crs_code, crs_transform):
    """Return (image, counts).

    image has float32 bands BANDS on the fixed grid, NODATA outside roi or
    where a period has fewer than min_count clear observations.
    counts is an ee.Dictionary {"old": n, "new": n} of scenes used.
    """
    classes = []
    ndvis = []
    counts = {}
    for key, period in zip(("old", "new"), periods):
        col = ndvi_collection(roi, period, max_cloud, clear_threshold)
        counts[key] = col.size()
        ndvi = col.median().updateMask(col.count().gte(min_count))
        ndvi = ndvi.reproject(crs=crs_code, crsTransform=crs_transform)
        cls = classify(ndvi, thresholds)
        if smooth_radius > 0:
            cls = cls.focal_mode(smooth_radius, "square", "pixels").updateMask(cls.mask()).toInt16()
        classes.append(cls)
        ndvis.append(ndvi)

    delta = classes[1].subtract(classes[0])
    image = (
        ee.Image.cat([classes[0], classes[1], delta, ndvis[0], ndvis[1]])
        .rename(list(BANDS))
        .toFloat()
        .clip(roi)
        .unmask(NODATA, False)
    )
    return image, ee.Dictionary(counts)


def compute_tile(image, crs_code, scale, x_min, y_max, width, height):
    """Download one tile as a numpy structured array with one field per band."""
    return ee.data.computePixels(
        {
            "expression": image,
            "fileFormat": "NUMPY_NDARRAY",
            "grid": {
                "dimensions": {"width": width, "height": height},
                "affineTransform": {
                    "scaleX": scale,
                    "shearX": 0,
                    "translateX": x_min,
                    "shearY": 0,
                    "scaleY": -scale,
                    "translateY": y_max,
                },
                "crsCode": crs_code,
            },
        }
    )
