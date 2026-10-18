"""Area statistics counted from raster pixels."""

import numpy as np

from .classes import DELTA_LABELS, NODATA


def delta_area_table(delta, pixel_area_m2, nodata=NODATA):
    """One row per delta value (+4 down to -4) with pixel count, area and percent."""
    values = np.asarray(delta)
    valid = values[values != nodata]
    total = valid.size
    rows = []
    for d, label in DELTA_LABELS.items():
        pixels = int(np.count_nonzero(valid == d))
        area_m2 = pixels * pixel_area_m2
        rows.append(
            {
                "delta": d,
                "label": label,
                "pixels": pixels,
                "area_m2": area_m2,
                "area_ha": area_m2 / 10000.0,
                "percent": 100.0 * pixels / total if total else 0.0,
            }
        )
    return rows
