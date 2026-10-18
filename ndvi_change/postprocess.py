"""Local QGIS steps after download: polygons, statistics table, styles."""

import os

import processing
from qgis.PyQt.QtGui import QColor
from qgis.core import (
    QgsCategorizedSymbolRenderer,
    QgsFeature,
    QgsFillSymbol,
    QgsPalettedRasterRenderer,
    QgsRasterLayer,
    QgsRendererCategory,
    QgsVectorFileWriter,
    QgsVectorLayer,
)

from .classes import DELTA_COLORS, DELTA_LABELS, delta_label_expression

STATS_FIELDS = (
    "delta:integer",
    "label:string(40)",
    "pixels:integer",
    "area_m2:double",
    "area_ha:double",
    "percent:double",
)


def polygonize_delta(delta_path, boundary, min_area_m2, output_path, context, feedback):
    """Vectorise the delta raster, drop small polygons, clip to boundary, add label and area."""
    def run(alg_id, params):
        params["OUTPUT"] = params.get("OUTPUT", "TEMPORARY_OUTPUT")
        return processing.run(alg_id, params, context=context, feedback=feedback,
                              is_child_algorithm=True)["OUTPUT"]

    layer = run("gdal:polygonize", {
        "INPUT": delta_path,
        "BAND": 1,
        "FIELD": "delta",
        "EIGHT_CONNECTEDNESS": False,
    })
    if min_area_m2 > 0:
        layer = run("native:extractbyexpression", {
            "INPUT": layer,
            "EXPRESSION": "area($geometry) >= {}".format(float(min_area_m2)),
        })
    layer = run("native:clip", {"INPUT": layer, "OVERLAY": boundary})
    layer = run("native:fieldcalculator", {
        "INPUT": layer,
        "FIELD_NAME": "label",
        "FIELD_TYPE": 2,
        "FIELD_LENGTH": 40,
        "FORMULA": delta_label_expression(),
    })
    return run("native:fieldcalculator", {
        "INPUT": layer,
        "FIELD_NAME": "area_m2",
        "FIELD_TYPE": 0,
        "FIELD_LENGTH": 20,
        "FIELD_PRECISION": 1,
        "FORMULA": "round(area($geometry), 1)",
        "OUTPUT": output_path,
    })


def write_stats_xlsx(rows, path, transform_context):
    uri = "None?" + "&".join("field=" + f for f in STATS_FIELDS)
    layer = QgsVectorLayer(uri, "thong_ke", "memory")
    features = []
    for r in rows:
        f = QgsFeature(layer.fields())
        f.setAttributes([r["delta"], r["label"], r["pixels"], round(r["area_m2"], 1),
                         round(r["area_ha"], 4), round(r["percent"], 2)])
        features.append(f)
    layer.dataProvider().addFeatures(features)

    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "XLSX"
    options.layerName = "thong_ke"
    error, message, _, _ = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, path, transform_context, options
    )
    if error != QgsVectorFileWriter.WriterError.NoError:
        raise IOError("Không ghi được {}: {}".format(path, message))


def _sidecar_qml(path):
    return os.path.splitext(path)[0] + ".qml"


def save_paletted_style(raster_path, colors, labels):
    """Save a paletted style next to the raster so QGIS applies it on load."""
    layer = QgsRasterLayer(raster_path, "style", "gdal")
    classes = [
        QgsPalettedRasterRenderer.Class(value, QColor(*colors[value]), labels[value])
        for value in sorted(colors)
    ]
    layer.setRenderer(QgsPalettedRasterRenderer(layer.dataProvider(), 1, classes))
    layer.saveNamedStyle(_sidecar_qml(raster_path))


def save_delta_vector_style(gpkg_path):
    layer = QgsVectorLayer(gpkg_path, "style", "ogr")
    categories = []
    for d in sorted(DELTA_COLORS):
        r, g, b = DELTA_COLORS[d]
        symbol = QgsFillSymbol.createSimple({"color": "{},{},{},255".format(r, g, b),
                                             "outline_style": "no"})
        prefix = "{:+d}".format(d) if d else "0"
        categories.append(QgsRendererCategory(d, symbol, "{} {}".format(prefix, DELTA_LABELS[d])))
    layer.setRenderer(QgsCategorizedSymbolRenderer("delta", categories))
    layer.saveNamedStyle(_sidecar_qml(gpkg_path))
