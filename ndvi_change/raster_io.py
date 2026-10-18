"""Write downloaded tiles into single-band GeoTIFFs with GDAL."""

from osgeo import gdal

CREATE_OPTIONS = ["COMPRESS=DEFLATE", "TILED=YES"]


def create_raster(path, grid, crs_wkt, data_type, nodata):
    ds = gdal.GetDriverByName("GTiff").Create(
        path, grid.width, grid.height, 1, data_type, options=CREATE_OPTIONS
    )
    if ds is None:
        raise IOError("Không tạo được file {}".format(path))
    ds.SetGeoTransform(grid.geotransform())
    ds.SetProjection(crs_wkt)
    ds.GetRasterBand(1).SetNoDataValue(nodata)
    return ds


def write_tile(ds, array, col, row):
    ds.GetRasterBand(1).WriteArray(array, col, row)


def read_band(path):
    ds = gdal.Open(path)
    try:
        return ds.GetRasterBand(1).ReadAsArray()
    finally:
        ds = None
