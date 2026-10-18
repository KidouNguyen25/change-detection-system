from qgis.core import QgsProcessingProvider

from .alg_ndvi_change import NdviChangeAlgorithm


class NdviChangeProvider(QgsProcessingProvider):
    def id(self):
        return "ndvichange"

    def name(self):
        return "NDVI Change"

    def loadAlgorithms(self):
        self.addAlgorithm(NdviChangeAlgorithm())
