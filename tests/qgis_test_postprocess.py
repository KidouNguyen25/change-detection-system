"""Headless QGIS test of the local steps (no Earth Engine).

Run with the QGIS Python, e.g.:
    "C:/Program Files/QGIS 3.44.15/bin/python-qgis-ltr.bat" tests/qgis_test_postprocess.py
"""

import os
import sys
import tempfile
import unittest

# NDVI_PLUGIN_PATH points at an installed release (Docker test); default is the repo checkout.
sys.path.insert(0, os.environ.get("NDVI_PLUGIN_PATH")
                or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qgis.testing import start_app  # noqa: E402

QGIS_APP = start_app()

from qgis.core import QgsApplication  # noqa: E402

# Core Processing plugin is not on sys.path in a standalone interpreter.
sys.path.append(os.path.join(QgsApplication.pkgDataPath(), "python", "plugins"))

import numpy as np  # noqa: E402
from osgeo import gdal  # noqa: E402
from qgis.analysis import QgsNativeAlgorithms  # noqa: E402
from qgis.core import (  # noqa: E402
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsFeature,
    QgsGeometry,
    QgsProcessingContext,
    QgsProcessingFeedback,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
)
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()
QgsApplication.processingRegistry().addProvider(QgsNativeAlgorithms())

from ndvi_change import postprocess, raster_io  # noqa: E402
from ndvi_change.classes import CLASS_COLORS, DELTA_COLORS, DELTA_LABELS, NODATA, class_labels  # noqa: E402
from ndvi_change.grid import snap_grid  # noqa: E402
from ndvi_change.provider import NdviChangeProvider  # noqa: E402
from ndvi_change.stats import delta_area_table  # noqa: E402

CRS = QgsCoordinateReferenceSystem("EPSG:32648")


class PostprocessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.grid = snap_grid(600000, 2250000, 600200, 2250100, 10)  # 20 x 10 pixels
        delta = np.zeros((10, 20), dtype=np.int16)
        delta[:, 10:] = -2          # right half: 100 px, 99 after the +4 pixel
        delta[0:2, 0:2] = 3         # 4 px = 400 m2
        delta[9, 19] = 4            # single pixel = 100 m2, dropped by min area 150
        delta[:, 0] = NODATA        # left column nodata
        self.delta_path = os.path.join(self.tmp, "delta.tif")
        ds = raster_io.create_raster(self.delta_path, self.grid, CRS.toWkt(), gdal.GDT_Int16, NODATA)
        raster_io.write_tile(ds, delta, 0, 0)
        ds = None
        self.delta = delta

        self.boundary = QgsVectorLayer("Polygon?crs=EPSG:32648", "ranh", "memory")
        f = QgsFeature()
        f.setGeometry(QgsGeometry.fromWkt(
            "POLYGON((600000 2250000, 600190 2250000, 600190 2250100, 600000 2250100, 600000 2250000))"))
        self.boundary.dataProvider().addFeatures([f])
        self.context = QgsProcessingContext()
        self.context.setProject(QgsProject.instance())
        self.feedback = QgsProcessingFeedback()

    def tearDown(self):
        QgsProject.instance().clear()

    def test_polygonize(self):
        out = os.path.join(self.tmp, "delta.gpkg")
        postprocess.polygonize_delta(self.delta_path, self.boundary, 150, out, self.context, self.feedback)
        layer = QgsVectorLayer(out, "p", "ogr")
        self.assertTrue(layer.isValid())
        self.assertEqual([f.name() for f in layer.fields()][-3:], ["delta", "label", "area_m2"])
        feats = {f["delta"]: f for f in layer.getFeatures()}
        self.assertNotIn(4, feats)                      # below min area
        self.assertNotIn(NODATA, feats)
        self.assertEqual(feats[-2]["label"], DELTA_LABELS[-2])
        self.assertAlmostEqual(feats[-2]["area_m2"], 9000.0)   # clipped at x = 600190
        self.assertAlmostEqual(feats[3]["area_m2"], 200.0)     # column 0 is nodata

        postprocess.save_delta_vector_style(out)
        reloaded = QgsVectorLayer(out, "p", "ogr")
        self.assertEqual(reloaded.renderer().type(), "categorizedSymbol")

    def test_stats_xlsx(self):
        rows = delta_area_table(raster_io.read_band(self.delta_path), 100.0)
        by_delta = {r["delta"]: r for r in rows}
        self.assertEqual(by_delta[-2]["area_m2"], 9900.0)
        self.assertEqual(by_delta[3]["pixels"], 2)
        out = os.path.join(self.tmp, "stats.xlsx")
        postprocess.write_stats_xlsx(rows, out, self.context.transformContext())
        table = QgsVectorLayer(out, "t", "ogr")
        self.assertTrue(table.isValid())
        self.assertEqual(table.featureCount(), len(DELTA_LABELS))
        first = next(table.getFeatures())
        self.assertEqual(first["label"], DELTA_LABELS[4])

    def test_raster_styles(self):
        postprocess.save_paletted_style(self.delta_path, DELTA_COLORS, DELTA_LABELS)
        layer = QgsRasterLayer(self.delta_path, "d", "gdal")
        self.assertEqual(layer.renderer().type(), "paletted")
        self.assertEqual(len(layer.renderer().classes()), 9)
        self.assertEqual(layer.dataProvider().sourceNoDataValue(1), NODATA)

        labels = class_labels((0.2, 0.4, 0.6, 0.75))
        postprocess.save_paletted_style(self.delta_path, CLASS_COLORS, labels)
        layer = QgsRasterLayer(self.delta_path, "c", "gdal")
        self.assertEqual(layer.renderer().classes()[4].label, "NDVI ≥ 0.75")

    def test_algorithm_registers(self):
        provider = NdviChangeProvider()
        QgsApplication.processingRegistry().addProvider(provider)
        try:
            alg = QgsApplication.processingRegistry().algorithmById("ndvichange:ndvichange")
            self.assertIsNotNone(alg)
            names = [p.name() for p in alg.parameterDefinitions()]
            self.assertIn("THRESHOLDS", names)
            self.assertEqual(alg.parameterDefinition("THRESHOLDS").defaultValue(), "0.2,0.4,0.6,0.75")
            ok, msg = alg.checkParameterValues(
                {"BOUNDARY": self.boundary, "THRESHOLDS": "0.2,0.6,0.4,0.75", "GEE_PROJECT": "p",
                 "CRS": "EPSG:32648", "OUTPUT_FOLDER": self.tmp}, self.context)
            self.assertFalse(ok)
            ok, msg = alg.checkParameterValues(
                {"BOUNDARY": self.boundary, "THRESHOLDS": "0.2,0.4,0.6,0.75", "GEE_PROJECT": "p",
                 "CRS": "EPSG:4326", "OUTPUT_FOLDER": self.tmp}, self.context)
            self.assertFalse(ok)
        finally:
            QgsApplication.processingRegistry().removeProvider(provider)

    def test_algorithm_reads_parameters_until_gee_login(self):
        """Run the real algorithm up to Earth Engine login, with login forced to fail."""
        try:
            import ee  # noqa: F401
        except ImportError:
            self.skipTest("earthengine-api not installed")
        import processing
        from unittest import mock
        from qgis.core import QgsProcessingException
        from ndvi_change import gee_core

        provider = NdviChangeProvider()
        QgsApplication.processingRegistry().addProvider(provider)
        try:
            with mock.patch.object(gee_core, "initialize", side_effect=RuntimeError("no login")):
                with self.assertRaises(QgsProcessingException) as raised:
                    processing.run("ndvichange:ndvichange", {
                        "BOUNDARY": self.boundary, "END_DATE": "2026-10-17", "GEE_PROJECT": "p",
                        "OUTPUT_FOLDER": self.tmp}, context=self.context, feedback=self.feedback)
            self.assertIn("Không đăng nhập được Earth Engine: no login", str(raised.exception))
        finally:
            QgsApplication.processingRegistry().removeProvider(provider)

    def test_algorithm_reports_expired_token(self):
        try:
            import ee  # noqa: F401
        except ImportError:
            self.skipTest("earthengine-api not installed")
        import processing
        from unittest import mock
        from qgis.core import QgsProcessingException
        from ndvi_change import gee_core

        provider = NdviChangeProvider()
        QgsApplication.processingRegistry().addProvider(provider)
        try:
            with mock.patch.object(gee_core, "initialize"), \
                    mock.patch.object(gee_core, "check_access",
                                      side_effect=Exception("invalid_grant: Token has been expired or revoked")):
                with self.assertRaises(QgsProcessingException) as raised:
                    processing.run("ndvichange:ndvichange", {
                        "BOUNDARY": self.boundary, "END_DATE": "2026-10-17", "GEE_PROJECT": "p",
                        "OUTPUT_FOLDER": self.tmp}, context=self.context, feedback=self.feedback)
            self.assertIn("hết hạn", str(raised.exception))
            self.assertIn("earthengine authenticate", str(raised.exception))
        finally:
            QgsApplication.processingRegistry().removeProvider(provider)

    def test_algorithm_full_run_with_fake_gee(self):
        """Whole algorithm with Earth Engine replaced by fixed tiles: files, polygons and stats."""
        try:
            import ee  # noqa: F401
        except ImportError:
            self.skipTest("earthengine-api not installed")
        import processing
        from unittest import mock
        from ndvi_change import gee_core

        def fake_tile(image, crs_code, scale, x_min, y_max, width, height):
            arr = np.zeros((height, width), dtype=[(b, "f4") for b in gee_core.BANDS])
            arr["class_old"], arr["class_new"], arr["delta"] = 1, 3, 2
            arr["ndvi_old"], arr["ndvi_new"] = 0.3, 0.65
            for band in gee_core.BANDS:
                arr[band][:, 0] = NODATA
            return arr

        counts = mock.Mock()
        counts.getInfo.return_value = {"old": 10, "new": 14}
        out = os.path.join(self.tmp, "run")
        provider = NdviChangeProvider()
        QgsApplication.processingRegistry().addProvider(provider)
        try:
            with mock.patch.object(gee_core, "initialize"), \
                    mock.patch.object(gee_core, "check_access"), \
                    mock.patch("ee.Geometry"), \
                    mock.patch.object(gee_core, "build_change_image", return_value=(object(), counts)), \
                    mock.patch.object(gee_core, "compute_tile", side_effect=fake_tile):
                result = processing.run("ndvichange:ndvichange", {
                    "BOUNDARY": self.boundary, "END_DATE": "2026-10-17", "GEE_PROJECT": "p",
                    "MIN_AREA": 0, "OUTPUT_FOLDER": out}, context=self.context, feedback=self.feedback)
        finally:
            QgsApplication.processingRegistry().removeProvider(provider)

        delta = raster_io.read_band(result["DELTA"])
        self.assertEqual(delta.shape, (10, 19))           # boundary 190 m x 100 m at 10 m
        self.assertEqual(int((delta == 2).sum()), 18 * 10)  # first column is nodata
        polygons = QgsVectorLayer(result["POLYGONS"], "p", "ogr")
        self.assertEqual({f["delta"] for f in polygons.getFeatures()}, {2})
        stats = {f["delta"]: f for f in QgsVectorLayer(result["STATS"], "s", "ogr").getFeatures()}
        self.assertAlmostEqual(stats[2]["area_m2"], 18000.0)
        self.assertAlmostEqual(stats[2]["percent"], 100.0)
        self.assertTrue(os.path.exists(os.path.splitext(result["DELTA"])[0] + ".qml"))


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
