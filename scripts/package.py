"""Build release archives into dist/.

dist/ndvi_change-<version>.zip          plugin, for QGIS "Install from ZIP" (any OS)
dist/ndvi_change-<version>-windows.zip  plugin zip + install.bat + install.ps1
"""

import configparser
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = "ndvi_change"
EXCLUDE_DIRS = {"__pycache__"}
EXCLUDE_EXT = {".pyc", ".pyo"}


def plugin_version():
    meta = configparser.ConfigParser()
    meta.read(os.path.join(ROOT, PLUGIN, "metadata.txt"), encoding="utf-8")
    return meta["general"]["version"]


def build_plugin_zip(path):
    src = os.path.join(ROOT, PLUGIN)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, dirs, files in os.walk(src):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS and not d.startswith("."))
            for name in sorted(files):
                if os.path.splitext(name)[1] in EXCLUDE_EXT or name.startswith("."):
                    continue
                full = os.path.join(folder, name)
                zf.write(full, os.path.relpath(full, ROOT).replace(os.sep, "/"))


def build_windows_zip(path, plugin_zip):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(plugin_zip, os.path.basename(plugin_zip))
        for name in ("install.bat", "install.ps1"):
            zf.write(os.path.join(ROOT, "installer", name), name)
        zf.write(os.path.join(ROOT, "README.md"), "README.md")


def main():
    version = plugin_version()
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    plugin_zip = os.path.join(dist, "{}-{}.zip".format(PLUGIN, version))
    windows_zip = os.path.join(dist, "{}-{}-windows.zip".format(PLUGIN, version))
    build_plugin_zip(plugin_zip)
    build_windows_zip(windows_zip, plugin_zip)
    for path in (plugin_zip, windows_zip):
        print("{}  {:,} bytes".format(path, os.path.getsize(path)))


if __name__ == "__main__":
    main()
