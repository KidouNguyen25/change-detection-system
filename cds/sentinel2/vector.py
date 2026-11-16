"""Export filtered Sentinel-2 change polygons and area tables."""

from __future__ import annotations

import csv
import json
import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import shapefile
from shapely.geometry import shape
from shapely.geometry.polygon import orient

MIN_PATCH_AREA_M2 = 3_000
KML_NS = "http://www.opengis.net/kml/2.2"


def _feature_collection(payload: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        raise ValueError("Earth Engine returned invalid change vectors.")
    features = payload.get("features")
    if not isinstance(features, list):
        raise ValueError("Earth Engine returned invalid change vectors.")

    result = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry")
        change_class = properties.get("class")
        try:
            change_class = int(change_class)
            area_m2 = float(properties.get("area_m2"))
        except (TypeError, ValueError):
            continue
        if change_class not in (1, 2) or not math.isfinite(area_m2) or area_m2 < MIN_PATCH_AREA_M2:
            continue
        if not isinstance(geometry, dict) or geometry.get("type") not in ("Polygon", "MultiPolygon"):
            raise ValueError("Earth Engine returned invalid change polygon geometry.")

        result.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "id": len(result) + 1,
                    "change": "gain" if change_class == 1 else "loss",
                    "area_m2": round(area_m2, 1),
                    "area_ha": round(area_m2 / 10_000, 4),
                },
            }
        )
    return result


def _polygon_parts(geometry: dict[str, Any]) -> list[list[tuple[float, float]]]:
    polygonal = shape(geometry)
    polygons = list(polygonal.geoms) if polygonal.geom_type == "MultiPolygon" else [polygonal]
    parts = []
    for polygon in polygons:
        polygon = orient(polygon, sign=-1.0)
        parts.append(list(polygon.exterior.coords))
        parts.extend(list(ring.coords) for ring in polygon.interiors)
    return parts


def _write_shapefile(features: list[dict[str, Any]], output_dir: Path) -> None:
    path = output_dir / "s2_vung_bien_dong"
    with shapefile.Writer(str(path), shapeType=shapefile.POLYGON, encoding="utf-8") as writer:
        writer.autoBalance = 1
        writer.field("id", "N", 8, 0)
        writer.field("change", "C", 8)
        writer.field("area_m2", "N", 14, 1)
        writer.field("area_ha", "N", 10, 4)
        for feature in features:
            properties = feature["properties"]
            writer.poly(_polygon_parts(feature["geometry"]))
            writer.record(properties["id"], properties["change"], properties["area_m2"], properties["area_ha"])

    (output_dir / "s2_vung_bien_dong.prj").write_text(
        'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["Degree",0.0174532925199433]]\n',
        encoding="ascii",
    )
    (output_dir / "s2_vung_bien_dong.cpg").write_text("UTF-8\n", encoding="ascii")


def _kml_polygon(parent: ET.Element, coordinates: list[list[list[float]]]) -> None:
    polygon = ET.SubElement(parent, f"{{{KML_NS}}}Polygon")
    outer = ET.SubElement(polygon, f"{{{KML_NS}}}outerBoundaryIs")
    ring = ET.SubElement(outer, f"{{{KML_NS}}}LinearRing")
    ET.SubElement(ring, f"{{{KML_NS}}}coordinates").text = " ".join(
        f"{point[0]:.8f},{point[1]:.8f},0" for point in coordinates[0]
    )
    for inner_coordinates in coordinates[1:]:
        inner = ET.SubElement(polygon, f"{{{KML_NS}}}innerBoundaryIs")
        inner_ring = ET.SubElement(inner, f"{{{KML_NS}}}LinearRing")
        ET.SubElement(inner_ring, f"{{{KML_NS}}}coordinates").text = " ".join(
            f"{point[0]:.8f},{point[1]:.8f},0" for point in inner_coordinates
        )


def _write_kml(features: list[dict[str, Any]], output_dir: Path) -> None:
    root = ET.Element(f"{{{KML_NS}}}kml")
    document = ET.SubElement(root, f"{{{KML_NS}}}Document")
    ET.SubElement(document, f"{{{KML_NS}}}name").text = "Sentinel-2 forest change"
    for change, color in (("gain", "7f00a000"), ("loss", "7f0000ff")):
        style = ET.SubElement(document, f"{{{KML_NS}}}Style", id=change)
        line_style = ET.SubElement(style, f"{{{KML_NS}}}LineStyle")
        ET.SubElement(line_style, f"{{{KML_NS}}}color").text = color
        poly_style = ET.SubElement(style, f"{{{KML_NS}}}PolyStyle")
        ET.SubElement(poly_style, f"{{{KML_NS}}}color").text = color

    for feature in features:
        properties = feature["properties"]
        placemark = ET.SubElement(document, f"{{{KML_NS}}}Placemark")
        ET.SubElement(
            placemark, f"{{{KML_NS}}}name"
        ).text = f"{properties['change']} {properties['id']} ({properties['area_ha']} ha)"
        ET.SubElement(placemark, f"{{{KML_NS}}}styleUrl").text = f"#{properties['change']}"
        geometry = feature["geometry"]
        if geometry["type"] == "Polygon":
            _kml_polygon(placemark, geometry["coordinates"])
        else:
            multi = ET.SubElement(placemark, f"{{{KML_NS}}}MultiGeometry")
            for coordinates in geometry["coordinates"]:
                _kml_polygon(multi, coordinates)

    kml_path = output_dir / "s2_vung_bien_dong.kml"
    ET.ElementTree(root).write(kml_path, encoding="utf-8", xml_declaration=True)
    with zipfile.ZipFile(output_dir / "s2_vung_bien_dong.kmz", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(kml_path, "doc.kml")


def _gpkg_geometry_blob(geometry: dict[str, Any], srs_id: int = 4326) -> bytes:
    import struct
    import shapely.wkb

    poly = shape(geometry)
    minx, miny, maxx, maxy = poly.bounds
    header = struct.pack("<2sBBIdddd", b"GP", 0, 3, srs_id, minx, maxx, miny, maxy)
    wkb = shapely.wkb.dumps(poly)
    return header + wkb


def _write_gpkg(features: list[dict[str, Any]], output_dir: Path) -> None:
    import sqlite3

    gpkg_path = output_dir / "s2_vung_bien_dong.gpkg"
    if gpkg_path.is_file():
        gpkg_path.unlink()

    conn = sqlite3.connect(str(gpkg_path))
    try:
        conn.execute("PRAGMA application_id = 1196444487")
        conn.execute("PRAGMA user_version = 10300")
        conn.execute("""
            CREATE TABLE gpkg_spatial_ref_sys (
                srs_name TEXT NOT NULL,
                srs_id INTEGER NOT NULL PRIMARY KEY,
                organization TEXT NOT NULL,
                organization_coordsys_id INTEGER NOT NULL,
                definition TEXT NOT NULL,
                description TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE gpkg_contents (
                table_name TEXT NOT NULL PRIMARY KEY,
                data_type TEXT NOT NULL,
                identifier TEXT UNIQUE,
                description TEXT DEFAULT '',
                last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                min_x DOUBLE,
                min_y DOUBLE,
                max_x DOUBLE,
                max_y DOUBLE,
                srs_id INTEGER
            )
        """)
        conn.execute("""
            CREATE TABLE gpkg_geometry_columns (
                table_name TEXT NOT NULL,
                column_name TEXT NOT NULL,
                geometry_type_name TEXT NOT NULL,
                srs_id INTEGER NOT NULL,
                z TINYINT NOT NULL,
                m TINYINT NOT NULL,
                PRIMARY KEY (table_name, column_name)
            )
        """)
        conn.execute("""
            INSERT INTO gpkg_spatial_ref_sys VALUES
            ('Undefined Cartesian', -1, 'NONE', -1, 'undefined', 'undefined cartesian coordinate reference system'),
            ('Undefined Geographic', 0, 'NONE', 0, 'undefined', 'undefined geographic coordinate reference system'),
            ('WGS 84', 4326, 'EPSG', 4326, 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AXIS["Latitude",NORTH],AXIS["Longitude",EAST],AUTHORITY["EPSG","4326"]]', 'WGS 84 geographic coordinate reference system')
        """)
        conn.execute("""
            CREATE TABLE s2_vung_bien_dong (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                geom BLOB,
                change TEXT,
                area_m2 REAL,
                area_ha REAL
            )
        """)

        min_x = min_y = max_x = max_y = None
        for f in features:
            props = f["properties"]
            geom_blob = _gpkg_geometry_blob(f["geometry"], 4326)
            s_geom = shape(f["geometry"])
            bx0, by0, bx1, by1 = s_geom.bounds
            min_x = bx0 if min_x is None else min(min_x, bx0)
            min_y = by0 if min_y is None else min(min_y, by0)
            max_x = bx1 if max_x is None else max(max_x, bx1)
            max_y = by1 if max_y is None else max(max_y, by1)
            conn.execute(
                "INSERT INTO s2_vung_bien_dong (id, geom, change, area_m2, area_ha) VALUES (?, ?, ?, ?, ?)",
                (props["id"], geom_blob, props["change"], props["area_m2"], props["area_ha"]),
            )

        if not features:
            min_x = min_y = max_x = max_y = 0.0

        conn.execute(
            """
            INSERT INTO gpkg_contents (table_name, data_type, identifier, description, min_x, min_y, max_x, max_y, srs_id)
            VALUES ('s2_vung_bien_dong', 'features', 's2_vung_bien_dong', 'Sentinel-2 forest change patches', ?, ?, ?, ?, 4326)
            """,
            (min_x, min_y, max_x, max_y),
        )
        conn.execute(
            """
            INSERT INTO gpkg_geometry_columns (table_name, column_name, geometry_type_name, srs_id, z, m)
            VALUES ('s2_vung_bien_dong', 'geom', 'MULTIPOLYGON', 4326, 0, 0)
            """
        )
        conn.commit()
    finally:
        conn.close()


def write_change_exports(
    payload: dict[str, Any],
    output_dir: str | Path,
    display_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Filter sub-0.1 ha polygons and write GeoJSON, CSV, TXT, SHP, KML, KMZ, and GPKG."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    features = _feature_collection(payload)
    display_features = _feature_collection(display_payload) if display_payload is not None else features
    collection = {"type": "FeatureCollection", "features": display_features}
    (output_path / "s2_bien_dong.geojson").write_text(
        json.dumps(collection, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    totals = {"gain": 0.0, "loss": 0.0}
    counts = {"gain": 0, "loss": 0}
    with (output_path / "s2_vung_bien_dong.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("id", "change", "area_m2", "area_ha"))
        for feature in features:
            properties = feature["properties"]
            change = properties["change"]
            totals[change] += properties["area_m2"]
            counts[change] += 1
            writer.writerow((properties["id"], change, properties["area_m2"], properties["area_ha"]))

    summary_lines = [
        "Sentinel-2 change patches",
        f"Gain: {counts['gain']} patches, {totals['gain']:.1f} m2, {totals['gain'] / 10_000:.4f} ha",
        f"Loss: {counts['loss']} patches, {totals['loss']:.1f} m2, {totals['loss'] / 10_000:.4f} ha",
        f"Minimum patch area: {MIN_PATCH_AREA_M2} m2 ({MIN_PATCH_AREA_M2 / 10000:g} ha)",
    ]
    (output_path / "s2_vung_bien_dong.txt").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    _write_shapefile(features, output_path)
    _write_kml(features, output_path)
    _write_gpkg(features, output_path)
    return {
        "feature_count": len(features),
        "gain_count": counts["gain"],
        "loss_count": counts["loss"],
        "gain_m2": round(totals["gain"], 1),
        "loss_m2": round(totals["loss"], 1),
        "gain_ha": round(totals["gain"] / 10_000, 4),
        "loss_ha": round(totals["loss"] / 10_000, 4),
    }
