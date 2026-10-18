from qgis.core import Qgis, QgsApplication

from .alg_ndvi_change import EE_MISSING
from .provider import NdviChangeProvider


class NdviChange:
    def __init__(self, iface):
        self.iface = iface
        self.provider = None

    def initProcessing(self):
        self.provider = NdviChangeProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):
        self.initProcessing()
        try:
            import ee  # noqa: F401
        except ImportError:
            self.iface.messageBar().pushMessage("NDVI Change", EE_MISSING, Qgis.MessageLevel.Warning, 15)

    def unload(self):
        if self.provider is not None:
            QgsApplication.processingRegistry().removeProvider(self.provider)
            self.provider = None
