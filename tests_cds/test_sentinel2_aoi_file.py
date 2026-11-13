import io
import json
import zipfile

import pytest
import shapefile
from rasterio.warp import transform

from cds.sentinel2.aoi_file import AoiFileError, parse_aoi_file
from tests_cds.test_sentinel2_security import login, loopback_client, make_user  # noqa: F401

LON0, LAT0, SIZE = 106.60, 20.40, 0.02
SQUARE = [(LON0, LAT0), (LON0, LAT0 + SIZE), (LON0 + SIZE, LAT0 + SIZE), (LON0 + SIZE, LAT0), (LON0, LAT0)]
WGS84_PRJ = (
    'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],'
    'PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]'
)
UTM48_PRJ = (
    'PROJCS["WGS_1984_UTM_Zone_48N",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,'
    '298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],'
    'PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",0.0],PARAMETER["Central_Meridian",105.0],'
    'PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]'
)


def _zip_shapefile(points, prj=None):
    shp, shx, dbf = io.BytesIO(), io.BytesIO(), io.BytesIO()
    with shapefile.Writer(shp=shp, shx=shx, dbf=dbf, shapeType=shapefile.POLYGON) as writer:
        writer.field("id", "N")
        writer.poly([points])
        writer.record(1)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("vung.shp", shp.getvalue())
        archive.writestr("vung.shx", shx.getvalue())
        archive.writestr("vung.dbf", dbf.getvalue())
        if prj:
            archive.writestr("vung.prj", prj)
    return out.getvalue()


def _bounds(geometry):
    xs = [c[0] for ring in geometry["coordinates"] for c in ring]
    ys = [c[1] for ring in geometry["coordinates"] for c in ring]
    return min(xs), min(ys), max(xs), max(ys)


def test_shapefile_zip_in_wgs84():
    geometry = parse_aoi_file("vung.zip", _zip_shapefile(SQUARE, WGS84_PRJ))
    assert geometry["type"] == "Polygon"
    assert _bounds(geometry) == pytest.approx((LON0, LAT0, LON0 + SIZE, LAT0 + SIZE))


def test_shapefile_zip_without_prj_in_degrees_is_accepted():
    geometry = parse_aoi_file("vung.zip", _zip_shapefile(SQUARE))
    assert _bounds(geometry) == pytest.approx((LON0, LAT0, LON0 + SIZE, LAT0 + SIZE))


def test_shapefile_zip_in_utm_is_reprojected_to_wgs84():
    xs, ys = transform("EPSG:4326", "EPSG:32648", [p[0] for p in SQUARE], [p[1] for p in SQUARE])
    geometry = parse_aoi_file("vung.zip", _zip_shapefile(list(zip(xs, ys, strict=True)), UTM48_PRJ))
    assert _bounds(geometry) == pytest.approx((LON0, LAT0, LON0 + SIZE, LAT0 + SIZE), abs=1e-4)


def test_shapefile_zip_in_meters_without_prj_is_rejected():
    xs, ys = transform("EPSG:4326", "EPSG:32648", [p[0] for p in SQUARE], [p[1] for p in SQUARE])
    with pytest.raises(AoiFileError):
        parse_aoi_file("vung.zip", _zip_shapefile(list(zip(xs, ys, strict=True))))


KML = (
    '<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><Polygon>'
    "<outerBoundaryIs><LinearRing><coordinates>"
    + " ".join(f"{x},{y},0" for x, y in SQUARE)
    + "</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></Document></kml>"
)


def test_kml_and_kmz():
    assert _bounds(parse_aoi_file("vung.kml", KML.encode()))[0] == pytest.approx(LON0)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("doc.kml", KML)
    assert _bounds(parse_aoi_file("vung.kmz", out.getvalue()))[3] == pytest.approx(LAT0 + SIZE)


def test_geojson_feature_collection_merges_polygons():
    other = [(x + 0.05, y) for x, y in SQUARE]
    data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {"type": "Polygon", "coordinates": [[list(p) for p in ring]]},
            }
            for ring in (SQUARE, other)
        ],
    }
    geometry = parse_aoi_file("vung.geojson", json.dumps(data).encode())
    assert geometry["type"] == "MultiPolygon"


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("vung.txt", b"x"),
        ("vung.zip", b"not a zip"),
        ("vung.zip", b"PK"),
        ("vung.kml", b'<!DOCTYPE x [<!ENTITY a "b">]><kml/>'),
        ("vung.geojson", b'{"type": "Point", "coordinates": [106.6, 20.4]}'),
        ("vung.geojson", b""),
    ],
)
def test_bad_files_are_rejected(name, data):
    with pytest.raises(AoiFileError):
        parse_aoi_file(name, data)


def test_oversized_file_is_rejected():
    with pytest.raises(AoiFileError):
        parse_aoi_file("vung.geojson", b" " * (10 * 1024 * 1024 + 1))


def test_upload_endpoint_returns_wgs84_geojson(loopback_client):  # noqa: F811
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    response = loopback_client.post(
        "/api/sentinel2/aoi",
        content=_zip_shapefile(SQUARE, WGS84_PRJ),
        headers={"x-file-name": "vung.zip", "content-type": "application/zip"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["aoi"]["type"] == "Polygon"
    assert _bounds(body["aoi"])[0] == pytest.approx(LON0)


def test_upload_endpoint_rejects_bad_file_and_requires_login(loopback_client):  # noqa: F811
    anonymous = loopback_client.post("/api/sentinel2/aoi", content=b"{}", headers={"x-file-name": "a.geojson"})
    assert anonymous.status_code == 401
    name = make_user()
    assert login(loopback_client, name).status_code == 200
    bad = loopback_client.post("/api/sentinel2/aoi", content=b"not json", headers={"x-file-name": "a.geojson"})
    assert bad.status_code == 400
