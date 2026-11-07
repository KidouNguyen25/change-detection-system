"""Processing algorithm: Sentinel-2 NDVI class change between two 12-month periods."""

import json
import os
from datetime import date

from qgis.PyQt.QtCore import QDate
from qgis.core import (
    Qgis,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsGeometry,
    QgsProcessingAlgorithm,
    QgsProcessingContext,
    QgsProcessingException,
    QgsProcessingOutputFile,
    QgsProcessingOutputRasterLayer,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterCrs,
    QgsProcessingParameterDateTime,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterString,
    QgsSettings,
)

from .classes import CLASS_COLORS, DEFAULT_THRESHOLDS, DELTA_COLORS, DELTA_LABELS, NODATA, \
    class_labels, parse_thresholds
from . import errors
from .grid import DEFAULT_TILE_SIZE, iter_tiles, snap_grid
from .periods import compute_periods, period_label
from .stats import delta_area_table

SETTINGS_PROJECT_KEY = "ndvi_change/gee_project"
SETTINGS_KEY_FILE = "ndvi_change/key_file"

EE_MISSING = (
    "Chưa cài earthengine-api cho Python của QGIS. Mở OSGeo4W Shell, chạy "
    "'python -m pip install earthengine-api' rồi 'earthengine authenticate', sau đó khởi động lại QGIS. "
    "Hoặc chạy install.bat trong bộ cài."
)

NOT_AUTHENTICATED = (
    "Không đăng nhập được Earth Engine: {}\n"
    "Cách 1: đăng nhập tài khoản Google bằng lệnh 'earthengine authenticate' (install.bat làm sẵn bước này).\n"
    "Cách 2: chọn file Service Account key (JSON) ở tham số 'File Service Account key'."
)


class NdviChangeAlgorithm(QgsProcessingAlgorithm):
    BOUNDARY = "BOUNDARY"
    END_DATE = "END_DATE"
    MAX_CLOUD = "MAX_CLOUD"
    THRESHOLDS = "THRESHOLDS"
    SCALE = "SCALE"
    CRS = "CRS"
    SMOOTH_RADIUS = "SMOOTH_RADIUS"
    MIN_AREA = "MIN_AREA"
    CLEAR_THRESHOLD = "CLEAR_THRESHOLD"
    MIN_COUNT = "MIN_COUNT"
    GEE_PROJECT = "GEE_PROJECT"
    KEY_FILE = "KEY_FILE"
    OUTPUT_FOLDER = "OUTPUT_FOLDER"

    OUT_DELTA = "DELTA"
    OUT_POLYGONS = "POLYGONS"
    OUT_STATS = "STATS"

    def name(self):
        return "ndvichange"

    def displayName(self):
        return "Biến động NDVI Sentinel-2 (2 kỳ 12 tháng)"

    def group(self):
        return "Biến động thực vật"

    def groupId(self):
        return "vegetationchange"

    def createInstance(self):
        return NdviChangeAlgorithm()

    def shortHelpString(self):
        return (
            "Nhập ngày D. Kỳ mới là 12 tháng kết thúc ngày D, kỳ cũ là 12 tháng liền trước.\n"
            "Mỗi kỳ: lấy Sentinel-2 SR (harmonized) có mây cảnh dưới ngưỡng, mask mây từng pixel bằng "
            "Cloud Score+, tính NDVI rồi lấy median.\n"
            "NDVI chia 5 lớp (0–4) theo 4 ngưỡng. Delta = lớp mới − lớp cũ, từ −4 (suy giảm rất mạnh) "
            "đến +4 (tăng trưởng rất mạnh), 0 là ổn định.\n"
            "Kết quả: GeoTIFF NDVI và lớp từng kỳ, GeoTIFF delta, GPKG polygon delta đã cắt theo ranh, "
            "bảng diện tích XLSX (đếm theo pixel).\n"
            "Đăng nhập GEE: dùng tài khoản Google đã đăng nhập (earthengine authenticate) kèm project id, "
            "hoặc chọn file Service Account key (JSON). Earth Engine không dùng API key."
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            self.BOUNDARY, "Ranh giới vùng nghiên cứu", [Qgis.ProcessingSourceType.VectorPolygon]))
        self.addParameter(QgsProcessingParameterDateTime(
            self.END_DATE, "Ngày D (kết thúc kỳ mới)",
            type=Qgis.ProcessingDateTimeParameterDataType.Date, defaultValue=QDate.currentDate()))
        self.addParameter(QgsProcessingParameterNumber(
            self.MAX_CLOUD, "Mây tối đa của cảnh (%)", Qgis.ProcessingNumberParameterType.Double,
            defaultValue=10, minValue=0, maxValue=100))
        self.addParameter(QgsProcessingParameterString(
            self.THRESHOLDS, "4 ngưỡng NDVI chia 5 lớp",
            defaultValue=",".join("{:g}".format(t) for t in DEFAULT_THRESHOLDS)))
        self.addParameter(QgsProcessingParameterNumber(
            self.SCALE, "Độ phân giải (m)", Qgis.ProcessingNumberParameterType.Double,
            defaultValue=10, minValue=10))
        self.addParameter(QgsProcessingParameterCrs(
            self.CRS, "Hệ toạ độ đầu ra (đơn vị mét)", defaultValue="EPSG:32648"))
        self.addParameter(QgsProcessingParameterNumber(
            self.SMOOTH_RADIUS, "Bán kính làm mượt lớp (pixel, 0 = tắt)",
            Qgis.ProcessingNumberParameterType.Integer, defaultValue=1, minValue=0, maxValue=5))
        self.addParameter(QgsProcessingParameterNumber(
            self.MIN_AREA, "Diện tích polygon tối thiểu (m²)", Qgis.ProcessingNumberParameterType.Double,
            defaultValue=100, minValue=0))
        self.addParameter(QgsProcessingParameterString(
            self.GEE_PROJECT, "Google Cloud project của GEE (để trống nếu lấy từ file key)",
            defaultValue=QgsSettings().value(SETTINGS_PROJECT_KEY, ""), optional=True))
        self.addParameter(QgsProcessingParameterFile(
            self.KEY_FILE, "File Service Account key (JSON, tuỳ chọn; trống = dùng tài khoản đã đăng nhập)",
            extension="json", defaultValue=QgsSettings().value(SETTINGS_KEY_FILE, "") or None, optional=True))

        advanced = [
            QgsProcessingParameterNumber(
                self.CLEAR_THRESHOLD, "Ngưỡng Cloud Score+ cs_cdf (pixel sạch khi ≥)",
                Qgis.ProcessingNumberParameterType.Double, defaultValue=0.6, minValue=0, maxValue=1),
            QgsProcessingParameterNumber(
                self.MIN_COUNT, "Số ảnh sạch tối thiểu mỗi pixel mỗi kỳ",
                Qgis.ProcessingNumberParameterType.Integer, defaultValue=3, minValue=1),
        ]
        for param in advanced:
            param.setFlags(param.flags() | Qgis.ProcessingParameterFlag.Advanced)
            self.addParameter(param)

        self.addParameter(QgsProcessingParameterFolderDestination(self.OUTPUT_FOLDER, "Thư mục kết quả"))
        self.addOutput(QgsProcessingOutputRasterLayer(self.OUT_DELTA, "Raster delta"))
        self.addOutput(QgsProcessingOutputVectorLayer(self.OUT_POLYGONS, "Polygon delta"))
        self.addOutput(QgsProcessingOutputFile(self.OUT_STATS, "Bảng thống kê XLSX"))

    def checkParameterValues(self, parameters, context):
        try:
            parse_thresholds(self.parameterAsString(parameters, self.THRESHOLDS, context))
        except ValueError as e:
            return False, str(e)
        key_file = self.parameterAsFile(parameters, self.KEY_FILE, context)
        if key_file:
            try:
                from .gee_core import read_service_account
                read_service_account(key_file)
            except ImportError:
                return False, EE_MISSING
            except (OSError, ValueError) as e:
                return False, str(e)
        elif not self.parameterAsString(parameters, self.GEE_PROJECT, context).strip():
            return False, "Cần nhập Google Cloud project đã bật Earth Engine, hoặc chọn file Service Account key."
        crs = self.parameterAsCrs(parameters, self.CRS, context)
        if not crs.isValid() or crs.isGeographic() or not crs.authid():
            return False, "Hệ toạ độ đầu ra phải là hệ phẳng có mã EPSG (ví dụ EPSG:32648)."
        return super().checkParameterValues(parameters, context)

    def processAlgorithm(self, parameters, context, feedback):
        try:
            import ee
        except ImportError:
            raise QgsProcessingException(EE_MISSING)
        from . import gee_core, postprocess, raster_io
        from osgeo import gdal

        thresholds = parse_thresholds(self.parameterAsString(parameters, self.THRESHOLDS, context))
        qdate = self.parameterAsDateTime(parameters, self.END_DATE, context).date()
        end_date = date(qdate.year(), qdate.month(), qdate.day())
        try:
            periods = compute_periods(end_date)
        except ValueError as e:
            raise QgsProcessingException(str(e))
        max_cloud = self.parameterAsDouble(parameters, self.MAX_CLOUD, context)
        scale = self.parameterAsDouble(parameters, self.SCALE, context)
        crs = self.parameterAsCrs(parameters, self.CRS, context)
        smooth_radius = self.parameterAsInt(parameters, self.SMOOTH_RADIUS, context)
        min_area = self.parameterAsDouble(parameters, self.MIN_AREA, context)
        clear_threshold = self.parameterAsDouble(parameters, self.CLEAR_THRESHOLD, context)
        min_count = self.parameterAsInt(parameters, self.MIN_COUNT, context)
        project = self.parameterAsString(parameters, self.GEE_PROJECT, context).strip()
        key_file = self.parameterAsFile(parameters, self.KEY_FILE, context)
        out_dir = self.parameterAsString(parameters, self.OUTPUT_FOLDER, context)
        os.makedirs(out_dir, exist_ok=True)

        roi_geom = self._boundary_geometry(parameters, context, crs, scale)
        box = roi_geom.boundingBox()
        grid = snap_grid(box.xMinimum(), box.yMinimum(), box.xMaximum(), box.yMaximum(), scale)
        roi_wgs = QgsGeometry(roi_geom)
        roi_wgs.transform(QgsCoordinateTransform(
            crs, QgsCoordinateReferenceSystem("EPSG:4326"), context.transformContext()))

        labels = [period_label(p) for p in periods]
        feedback.pushInfo("Kỳ cũ: {} → {}".format(periods[0][0], periods[0][1]))
        feedback.pushInfo("Kỳ mới: {} → {}".format(periods[1][0], periods[1][1]))
        feedback.pushInfo("Lưới: {} x {} pixel, {:g} m, {}".format(
            grid.width, grid.height, scale, crs.authid()))

        try:
            gee_core.initialize(project, key_file)
            # Goi thu 1 request nho de phat hien token het han / het quota ngay tu dau.
            gee_core.check_access()
        except Exception as e:
            if errors.classify(e) in (errors.AUTH, errors.QUOTA, errors.PERMISSION):
                raise QgsProcessingException(errors.friendly_message(e, "Không thể kết nối Earth Engine"))
            raise QgsProcessingException(NOT_AUTHENTICATED.format(e))
        try:
            roi = ee.Geometry(json.loads(roi_wgs.asJson(8)), None, False)
            image, counts = gee_core.build_change_image(
                roi, periods, thresholds, max_cloud, clear_threshold, min_count,
                smooth_radius, crs.authid(), grid.crs_transform())
            counts = errors.retry_call(
                counts.getInfo, is_canceled=feedback.isCanceled,
                on_retry=lambda n, d, e: feedback.pushWarning(
                    "Earth Engine lỗi tạm thời ({}), thử lại lần {} sau {:g}s...".format(
                        errors.classify(e), n, d)))
        except Exception as e:
            raise QgsProcessingException(errors.friendly_message(e, "Lỗi Earth Engine"))
        feedback.pushInfo("Số cảnh dùng: kỳ cũ {old}, kỳ mới {new}".format(**counts))
        if not counts["old"] or not counts["new"]:
            raise QgsProcessingException("Một kỳ không có cảnh Sentinel-2 nào thoả điều kiện mây.")

        tag = "{:%Y%m%d}".format(end_date)
        paths = {
            "ndvi_old": os.path.join(out_dir, "ndvi_{}.tif".format(labels[0])),
            "ndvi_new": os.path.join(out_dir, "ndvi_{}.tif".format(labels[1])),
            "class_old": os.path.join(out_dir, "class_{}.tif".format(labels[0])),
            "class_new": os.path.join(out_dir, "class_{}.tif".format(labels[1])),
            "delta": os.path.join(out_dir, "delta_{}.tif".format(tag)),
        }
        polygons_path = os.path.join(out_dir, "delta_{}.gpkg".format(tag))
        stats_path = os.path.join(out_dir, "delta_{}_thongke.xlsx".format(tag))

        crs_wkt = crs.toWkt(Qgis.CrsWktVariant.Preferred)
        datasets = {}
        try:
            for band, path in paths.items():
                data_type = gdal.GDT_Float32 if band.startswith("ndvi") else gdal.GDT_Int16
                datasets[band] = raster_io.create_raster(path, grid, crs_wkt, data_type, NODATA)

            tiles = list(iter_tiles(grid.width, grid.height, DEFAULT_TILE_SIZE))
            feedback.pushInfo("Sẽ tải {} tile (mỗi tile tối đa {} px).".format(len(tiles), DEFAULT_TILE_SIZE))
            if len(tiles) > 50:
                feedback.pushWarning(
                    "Vùng lớn ({} tile): dễ chạm hạn mức Earth Engine. Cân nhắc chia nhỏ vùng hoặc tăng độ phân giải."
                    .format(len(tiles)))
            for i, (col, row, w, h) in enumerate(tiles):
                if feedback.isCanceled():
                    return {}
                x_min, y_max = grid.tile_origin(col, row)
                try:
                    arr = errors.retry_call(
                        lambda: gee_core.compute_tile(image, crs.authid(), scale, x_min, y_max, w, h),
                        is_canceled=feedback.isCanceled,
                        on_retry=lambda n, d, e, i=i: feedback.pushWarning(
                            "Tile {}/{} lỗi tạm thời ({}), thử lại lần {} sau {:g}s...".format(
                                i + 1, len(tiles), errors.classify(e), n, d)))
                except Exception as e:
                    kind = errors.classify(e)
                    if kind in (errors.AUTH, errors.QUOTA):
                        feedback.reportError(
                            "Dừng ở tile {}/{} vì {}. Các tile trước đó đã ghi vào thư mục kết quả "
                            "nhưng chưa hoàn chỉnh.".format(
                                i + 1, len(tiles), "hết token/đăng nhập" if kind == errors.AUTH
                                else "hết hạn mức Earth Engine"))
                    raise QgsProcessingException(
                        errors.friendly_message(e, "Lỗi tải tile {}/{}".format(i + 1, len(tiles))))
                for band in datasets:
                    values = arr[band]
                    if not band.startswith("ndvi"):
                        values = values.astype("int16")
                    raster_io.write_tile(datasets[band], values, col, row)
                feedback.setProgress(80.0 * (i + 1) / len(tiles))
        finally:
            # Dropping the last reference closes and flushes each GeoTIFF; keep no other
            # reference (e.g. a loop variable) or later steps read an empty file.
            datasets.clear()

        feedback.pushInfo("Vector hoá delta...")
        postprocess.polygonize_delta(paths["delta"], parameters[self.BOUNDARY], min_area,
                                     polygons_path, context, feedback)
        feedback.setProgress(95)

        rows = delta_area_table(raster_io.read_band(paths["delta"]), scale * scale)
        postprocess.write_stats_xlsx(rows, stats_path, context.transformContext())
        for r in rows:
            feedback.pushInfo("{:>2} {:<24} {:>12,.2f} ha {:>6.2f}%".format(
                "{:+d}".format(r["delta"]) if r["delta"] else "0", r["label"], r["area_ha"], r["percent"]))

        cls_labels = class_labels(thresholds)
        postprocess.save_paletted_style(paths["delta"], DELTA_COLORS, DELTA_LABELS)
        postprocess.save_paletted_style(paths["class_old"], CLASS_COLORS, cls_labels)
        postprocess.save_paletted_style(paths["class_new"], CLASS_COLORS, cls_labels)
        postprocess.save_delta_vector_style(polygons_path)

        for path in (paths["ndvi_old"], paths["ndvi_new"], paths["class_old"], paths["class_new"],
                     paths["delta"], polygons_path):
            name = os.path.splitext(os.path.basename(path))[0]
            context.addLayerToLoadOnCompletion(
                path, QgsProcessingContext.LayerDetails(name, context.project(), name))

        QgsSettings().setValue(SETTINGS_PROJECT_KEY, project)
        QgsSettings().setValue(SETTINGS_KEY_FILE, key_file)
        feedback.setProgress(100)
        return {
            self.OUTPUT_FOLDER: out_dir,
            self.OUT_DELTA: paths["delta"],
            self.OUT_POLYGONS: polygons_path,
            self.OUT_STATS: stats_path,
        }

    def _boundary_geometry(self, parameters, context, crs, scale):
        """Union of boundary features in the output CRS, simplified to scale/4."""
        source = self.parameterAsSource(parameters, self.BOUNDARY, context)
        if source is None:
            raise QgsProcessingException("Không đọc được lớp ranh giới.")
        transform = QgsCoordinateTransform(source.sourceCrs(), crs, context.transformContext())
        geoms = []
        for feature in source.getFeatures():
            geom = feature.geometry()
            if geom.isNull() or geom.isEmpty():
                continue
            geom = QgsGeometry(geom)
            geom.transform(transform)
            geoms.append(geom)
        if not geoms:
            raise QgsProcessingException("Lớp ranh giới không có polygon nào.")
        roi = QgsGeometry.unaryUnion(geoms)
        simple = roi.simplify(scale / 4.0)
        return roi if simple.isNull() or simple.isEmpty() else simple
