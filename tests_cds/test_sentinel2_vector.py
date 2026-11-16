import csv
import json
import zipfile
import xml.etree.ElementTree as ET

import shapefile

from cds.sentinel2.vector import KML_NS, write_change_exports


def _feature(change_class, area_m2, coordinates):
    return {
        "type": "Feature",
        "properties": {"class": change_class, "area_m2": area_m2},
        "geometry": {"type": "Polygon", "coordinates": [coordinates]},
    }


def test_write_change_exports_filters_small_patches_and_writes_all_formats(tmp_path):
    ring = [[106.5, 20.4], [106.6, 20.4], [106.6, 20.5], [106.5, 20.5], [106.5, 20.4]]
    payload = {
        "type": "FeatureCollection",
        "features": [
            _feature(1, 2_999, ring),
            _feature(1, 3_500, ring),
            _feature(2, 4_500, ring),
            _feature(3, 5_000, ring),
        ],
    }

    stats = write_change_exports(payload, tmp_path)

    assert stats == {
        "feature_count": 2,
        "gain_count": 1,
        "loss_count": 1,
        "gain_m2": 3_500,
        "loss_m2": 4_500,
        "gain_ha": 0.35,
        "loss_ha": 0.45,
    }
    expected = {
        "s2_bien_dong.geojson",
        "s2_vung_bien_dong.csv",
        "s2_vung_bien_dong.txt",
        "s2_vung_bien_dong.shp",
        "s2_vung_bien_dong.shx",
        "s2_vung_bien_dong.dbf",
        "s2_vung_bien_dong.prj",
        "s2_vung_bien_dong.cpg",
        "s2_vung_bien_dong.kml",
        "s2_vung_bien_dong.kmz",
        "s2_vung_bien_dong.gpkg",
    }
    assert expected <= {path.name for path in tmp_path.iterdir()}

    import sqlite3

    with sqlite3.connect(str(tmp_path / "s2_vung_bien_dong.gpkg")) as conn:
        gpkg_rows = conn.execute("SELECT id, change, area_m2, area_ha FROM s2_vung_bien_dong ORDER BY id").fetchall()
        assert len(gpkg_rows) == 2
        assert gpkg_rows[0][1] == "gain"
        assert gpkg_rows[1][1] == "loss"
        assert gpkg_rows[1][2] == 4_500.0

    features = json.loads((tmp_path / "s2_bien_dong.geojson").read_text(encoding="utf-8"))["features"]
    assert [feature["properties"]["change"] for feature in features] == ["gain", "loss"]
    assert [feature["properties"]["area_ha"] for feature in features] == [0.35, 0.45]

    with (tmp_path / "s2_vung_bien_dong.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert [row["change"] for row in rows] == ["gain", "loss"]

    with shapefile.Reader(str(tmp_path / "s2_vung_bien_dong.shp")) as reader:
        assert len(reader) == 2
        assert reader.record(0)["change"] == "gain"
        assert reader.record(1)["area_m2"] == 4_500

    root = ET.parse(tmp_path / "s2_vung_bien_dong.kml").getroot()
    assert len(root.findall(f".//{{{KML_NS}}}Placemark")) == 2
    with zipfile.ZipFile(tmp_path / "s2_vung_bien_dong.kmz") as archive:
        assert "doc.kml" in archive.namelist()
        assert archive.read("doc.kml").startswith(b"<?xml")
