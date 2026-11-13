"""Đọc vùng nghiên cứu (AOI) từ tệp người dùng tải lên: shapefile (.zip), KML, KMZ, GeoJSON."""

from __future__ import annotations

import io
import json
import struct
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

import shapefile
from rasterio.crs import CRS
from rasterio.warp import transform_geom
from shapely import get_num_coordinates
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.ops import unary_union

MAX_BYTES = 10 * 1024 * 1024
MAX_UNZIPPED_BYTES = 50 * 1024 * 1024
MAX_VERTICES = 1900  # app.py từ chối AOI trên 2000 đỉnh
POLYGON_SHAPE_TYPES = {5, 15, 25, 31}


class AoiFileError(ValueError):
    """Tệp không đọc được hoặc không chứa vùng (polygon) hợp lệ."""


def _zip_members(data: bytes) -> tuple[zipfile.ZipFile, dict[str, zipfile.ZipInfo]]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise AoiFileError("Tệp zip không hợp lệ.") from None
    total = sum(info.file_size for info in archive.infolist())
    if total > MAX_UNZIPPED_BYTES:
        raise AoiFileError("Tệp zip giải nén quá lớn.")
    return archive, {info.filename.lower(): info for info in archive.infolist() if not info.is_dir()}


def _read_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    return archive.read(info)


def _from_shapefile_zip(data: bytes) -> list[Any]:
    archive, members = _zip_members(data)
    shp_names = [n for n in members if n.endswith(".shp") and not n.startswith("__macosx")]
    if not shp_names:
        raise AoiFileError("Tệp zip không chứa shapefile (.shp).")
    stem = shp_names[0][:-4]
    shp = io.BytesIO(_read_member(archive, members[shp_names[0]]))
    shx = io.BytesIO(_read_member(archive, members[stem + ".shx"])) if stem + ".shx" in members else None
    dbf = io.BytesIO(_read_member(archive, members[stem + ".dbf"])) if stem + ".dbf" in members else None
    prj = _read_member(archive, members[stem + ".prj"]).decode("utf-8", "replace") if stem + ".prj" in members else None

    try:
        reader = shapefile.Reader(shp=shp, shx=shx, dbf=dbf)
        shapes = [s for s in reader.iterShapes() if s.shapeType in POLYGON_SHAPE_TYPES]
    except (shapefile.ShapefileException, struct.error, ValueError, IndexError):
        raise AoiFileError("Không đọc được shapefile.") from None
    if not shapes:
        raise AoiFileError("Shapefile không có đối tượng vùng (polygon).")

    source_crs = None
    if prj:
        try:
            source_crs = CRS.from_wkt(prj)
        except Exception:
            raise AoiFileError("Không đọc được hệ tọa độ trong tệp .prj.") from None

    geometries = []
    for item in shapes:
        geojson = item.__geo_interface__
        if source_crs is not None and source_crs.to_epsg() != 4326:
            try:
                geojson = transform_geom(source_crs, "EPSG:4326", geojson)
            except Exception:
                raise AoiFileError("Không đổi được hệ tọa độ sang WGS84.") from None
        geometries.append(shape(geojson))
    if source_crs is None:
        min_x, min_y, max_x, max_y = unary_union(geometries).bounds
        if not (-180 <= min_x <= 180 and -180 <= max_x <= 180 and -90 <= min_y <= 90 and -90 <= max_y <= 90):
            raise AoiFileError("Thiếu tệp .prj và tọa độ không phải độ kinh/vĩ; hãy kèm .prj hoặc dùng WGS84.")
    return geometries


def _no_dtd(data: bytes) -> None:
    head = data.lower()
    if b"<!doctype" in head or b"<!entity" in head:
        raise AoiFileError("Tệp KML chứa khai báo không được phép.")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _ring(coordinates: str) -> list[tuple[float, float]]:
    points = []
    for token in coordinates.split():
        parts = token.split(",")
        if len(parts) < 2:
            continue
        try:
            points.append((float(parts[0]), float(parts[1])))
        except ValueError:
            raise AoiFileError("Tọa độ trong KML không hợp lệ.") from None
    return points


def _from_kml(data: bytes) -> list[Any]:
    _no_dtd(data)
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        raise AoiFileError("Tệp KML không hợp lệ.") from None
    geometries = []
    for element in root.iter():
        if _local(element.tag) != "Polygon":
            continue
        shell, holes = None, []
        for child in element:
            kind = _local(child.tag)
            if kind not in ("outerBoundaryIs", "innerBoundaryIs"):
                continue
            for ring in child.iter():
                if _local(ring.tag) == "coordinates" and ring.text:
                    points = _ring(ring.text)
                    if len(points) >= 4:
                        if kind == "outerBoundaryIs":
                            shell = points
                        else:
                            holes.append(points)
        if shell:
            geometries.append(Polygon(shell, holes))
    if not geometries:
        raise AoiFileError("KML không có đối tượng vùng (Polygon).")
    return geometries


def _from_kmz(data: bytes) -> list[Any]:
    archive, members = _zip_members(data)
    names = [n for n in members if n.endswith(".kml")]
    if not names:
        raise AoiFileError("KMZ không chứa tệp .kml.")
    chosen = "doc.kml" if "doc.kml" in names else names[0]
    return _from_kml(_read_member(archive, members[chosen]))


def _geojson_geometries(obj: Any) -> list[Any]:
    kind = obj.get("type") if isinstance(obj, dict) else None
    if kind == "FeatureCollection":
        return [g for feature in obj.get("features") or [] for g in _geojson_geometries(feature)]
    if kind == "Feature":
        return _geojson_geometries(obj.get("geometry"))
    if kind == "GeometryCollection":
        return [g for geometry in obj.get("geometries") or [] for g in _geojson_geometries(geometry)]
    if kind in ("Polygon", "MultiPolygon"):
        return [shape(obj)]
    return []


def _from_geojson(data: bytes) -> list[Any]:
    try:
        obj = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AoiFileError("Tệp GeoJSON không hợp lệ.") from None
    try:
        geometries = _geojson_geometries(obj)
    except (ValueError, TypeError, KeyError, AttributeError):
        raise AoiFileError("GeoJSON có hình học không hợp lệ.") from None
    if not geometries:
        raise AoiFileError("GeoJSON không có đối tượng vùng (Polygon hoặc MultiPolygon).")
    return geometries


def _rounded(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 7)
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_rounded(item) for item in value]
    return value


def parse_aoi_file(name: str, data: bytes) -> dict[str, Any]:
    """Trả về GeoJSON Polygon/MultiPolygon (WGS84) hợp nhất từ tệp tải lên."""
    if not data:
        raise AoiFileError("Tệp rỗng.")
    if len(data) > MAX_BYTES:
        raise AoiFileError("Tệp vượt quá 10 MB.")
    lower = name.lower()
    if lower.endswith(".zip"):
        geometries = _from_shapefile_zip(data)
    elif lower.endswith(".kmz"):
        geometries = _from_kmz(data)
    elif lower.endswith(".kml"):
        geometries = _from_kml(data)
    elif lower.endswith((".geojson", ".json")):
        geometries = _from_geojson(data)
    else:
        raise AoiFileError("Chỉ nhận shapefile (.zip), .kml, .kmz, .geojson hoặc .json.")

    polygons = []
    for geometry in geometries:
        if geometry.is_empty or not isinstance(geometry, (Polygon, MultiPolygon)):
            continue
        polygons.append(geometry if geometry.is_valid else geometry.buffer(0))
    if not polygons:
        raise AoiFileError("Không có đối tượng vùng hợp lệ trong tệp.")

    merged = unary_union(polygons)
    if merged.is_empty:
        raise AoiFileError("Vùng sau khi hợp nhất bị rỗng.")
    for tolerance in (0, 1e-5, 5e-5, 2e-4, 1e-3):
        candidate = merged if tolerance == 0 else merged.simplify(tolerance, preserve_topology=True)
        if get_num_coordinates(candidate) <= MAX_VERTICES and not candidate.is_empty and candidate.is_valid:
            return _rounded(mapping(candidate))
    raise AoiFileError("Vùng có quá nhiều đỉnh; hãy đơn giản hóa trước khi tải lên.")
