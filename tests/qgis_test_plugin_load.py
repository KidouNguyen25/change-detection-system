"""Load the plugin like QGIS does (classFactory -> initGui -> unload) and check earthengine-api.

Run with the QGIS Python. NDVI_PLUGIN_PATH may point at the folder that contains ndvi_change/.
"""

import os
import sys
import unittest

sys.path.insert(0, os.environ.get("NDVI_PLUGIN_PATH")
                or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qgis.testing import start_app  # noqa: E402

QGIS_APP = start_app()

from qgis.core import QgsApplication  # noqa: E402
from qgis.testing.mocked import get_iface  # noqa: E402

ALG_ID = "ndvichange:ndvichange"


class PluginLoadTest(unittest.TestCase):
    def test_earthengine_api_importable(self):
        import ee
        self.assertTrue(hasattr(ee.data, "computePixels"))
        self.assertTrue(hasattr(ee.ImageCollection, "linkCollection"))

    def test_init_and_unload(self):
        import ndvi_change
        print("plugin loaded from", os.path.dirname(ndvi_change.__file__))
        plugin = ndvi_change.classFactory(get_iface())
        plugin.initGui()
        registry = QgsApplication.processingRegistry()
        self.assertIsNotNone(registry.algorithmById(ALG_ID))
        alg = registry.algorithmById(ALG_ID)
        self.assertIsNotNone(alg.parameterDefinition("KEY_FILE"))
        self.assertIsNotNone(alg.parameterDefinition("GEE_PROJECT"))
        plugin.unload()
        self.assertIsNone(registry.algorithmById(ALG_ID))


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
