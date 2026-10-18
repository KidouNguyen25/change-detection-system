"""Fixed output grid and tiling for Earth Engine pixel requests."""

import math
from dataclasses import dataclass

# 5 float32 bands x 1024 x 1024 = 20 MB, below the 48 MB computePixels limit.
DEFAULT_TILE_SIZE = 1024


@dataclass(frozen=True)
class Grid:
    x_min: float
    y_max: float
    scale: float
    width: int
    height: int

    def geotransform(self):
        """GDAL geotransform of the whole grid."""
        return (self.x_min, self.scale, 0.0, self.y_max, 0.0, -self.scale)

    def crs_transform(self):
        """Earth Engine crsTransform [xScale, xShear, xOrigin, yShear, yScale, yOrigin]."""
        return [self.scale, 0, self.x_min, 0, -self.scale, self.y_max]

    def tile_origin(self, col, row):
        """Top-left map coordinate of the pixel at (col, row)."""
        return self.x_min + col * self.scale, self.y_max - row * self.scale


def snap_grid(x_min, y_min, x_max, y_max, scale):
    """Grid that covers the extent, with edges on multiples of scale."""
    if scale <= 0:
        raise ValueError("scale must be positive")
    x0 = math.floor(x_min / scale) * scale
    y0 = math.floor(y_min / scale) * scale
    x1 = math.ceil(x_max / scale) * scale
    y1 = math.ceil(y_max / scale) * scale
    width = max(1, int(round((x1 - x0) / scale)))
    height = max(1, int(round((y1 - y0) / scale)))
    return Grid(x0, y1, scale, width, height)


def iter_tiles(width, height, tile_size=DEFAULT_TILE_SIZE):
    """Yield (col, row, tile_width, tile_height) covering width x height."""
    for row in range(0, height, tile_size):
        for col in range(0, width, tile_size):
            yield col, row, min(tile_size, width - col), min(tile_size, height - row)
