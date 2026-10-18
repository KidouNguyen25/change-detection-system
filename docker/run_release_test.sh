#!/usr/bin/env bash
# Install the release zip into a clean QGIS container and run all tests against it.
# Mounts expected: /dist (release zips), /tests (test files), read-only.
set -euo pipefail

ZIP=$(ls /dist/ndvi_change-*.zip | grep -v -- -windows | sort -V | tail -n 1)
PLUGINS="$HOME/.local/share/QGIS/QGIS3/profiles/default/python/plugins"
echo "== QGIS: $(python3 -c 'from qgis.core import Qgis; print(Qgis.version())')"
echo "== Install $ZIP -> $PLUGINS"
mkdir -p "$PLUGINS"
python3 -m zipfile -e "$ZIP" "$PLUGINS"
ls "$PLUGINS/ndvi_change"

echo "== earthengine-api"
if ! python3 -c "import ee" 2>/dev/null; then
    python3 -m pip install --quiet --disable-pip-version-check --user --break-system-packages earthengine-api
fi
python3 -c "import ee; print('earthengine-api', ee.__version__)"
python3 -m pip install --quiet --disable-pip-version-check --user --break-system-packages pytest

export NDVI_PLUGIN_PATH="$PLUGINS" QT_QPA_PLATFORM=offscreen
cd /tmp
echo "== Unit tests"
PYTHONPATH="$PLUGINS" python3 -m pytest /tests -q -p no:cacheprovider
echo "== QGIS post-processing tests"
python3 /tests/qgis_test_postprocess.py
echo "== Plugin load test"
python3 /tests/qgis_test_plugin_load.py
echo "== ALL OK"
