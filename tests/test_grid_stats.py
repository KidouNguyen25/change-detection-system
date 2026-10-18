import numpy as np

from ndvi_change.classes import NODATA
from ndvi_change.grid import iter_tiles, snap_grid
from ndvi_change.stats import delta_area_table


def test_snap_grid():
    g = snap_grid(605003.0, 2240007.0, 615996.0, 2281994.0, 10)
    assert (g.x_min, g.y_max) == (605000, 2282000)
    assert (g.width, g.height) == (1100, 4200)
    assert g.geotransform() == (605000, 10, 0.0, 2282000, 0.0, -10)
    assert g.crs_transform() == [10, 0, 605000, 0, -10, 2282000]
    assert g.tile_origin(1024, 2048) == (615240, 2261520)


def test_tiles_cover_grid_once():
    covered = np.zeros((2500, 1100), dtype=int)
    for col, row, w, h in iter_tiles(1100, 2500, 1024):
        covered[row:row + h, col:col + w] += 1
    assert (covered == 1).all()


def test_delta_area_table():
    delta = np.array([[0, 0, 1, -4], [4, NODATA, NODATA, -1]], dtype=np.int16)
    rows = {r["delta"]: r for r in delta_area_table(delta, 100.0)}
    assert [r for r in rows] == [4, 3, 2, 1, 0, -1, -2, -3, -4]
    assert rows[0]["pixels"] == 2
    assert rows[0]["area_m2"] == 200.0
    assert rows[-4]["area_ha"] == 0.01
    assert sum(r["pixels"] for r in rows.values()) == 6
    assert abs(sum(r["percent"] for r in rows.values()) - 100.0) < 1e-9
