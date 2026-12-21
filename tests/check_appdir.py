"""Optional, offline AppDir experiment for Arch's /usr Python and Qt 6 layout.

Run after scripts/build-site.py. This tests the GUI against a partial runtime
and measures its size. All output stays inside a temporary directory.
"""
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import time

SOURCE = Path(__file__).resolve().parents[1] / "_site/pixora-dusk.tar.gz"
LIB = Path("/usr/lib")
STD = Path(sysconfig.get_path("stdlib"))
APP_RUN = """#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONHOME="$base/usr"
export LD_LIBRARY_PATH="$base/usr/lib"
export QT_PLUGIN_PATH="$base/usr/lib/qt6/plugins"
export QML_IMPORT_PATH="$base/usr/lib/qt6/qml"
export QT_QUICK_CONTROLS_STYLE=Basic
exec "$base/usr/bin/python3" -s -B "$base/usr/share/pixora-dusk/scripts/theme-manager.py" "$@"
"""
DESKTOP = """[Desktop Entry]
Type=Application
Name=Pixora Theme Manager
Exec=AppRun
Icon=pixora-dusk
Categories=Settings;DesktopSettings;
Terminal=false
"""


def copy(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(source, dest)


def select(source, dest, patterns):
    for pattern in patterns:
        for path in source.glob(pattern):
            if path.is_file():
                copy(path, dest / path.relative_to(source))


def stage_runtime(root):
    lib = root / "usr/lib"
    binary = root / "usr/bin/python3"
    copy(Path(sys.executable), binary)
    shutil.copytree(STD, lib / STD.name,
                    ignore=shutil.ignore_patterns("site-packages", "__pycache__", "test", "tests"))
    packages = lib / STD.name / "site-packages"
    modules = ("Core", "Gui", "Widgets", "Quick", "Qml", "QuickWidgets", "Svg", "Network", "OpenGL")
    select(STD / "site-packages/PySide6", packages / "PySide6", ["*.py", *(f"Qt{m}.*.so" for m in modules)])
    select(STD / "site-packages/shiboken6", packages / "shiboken6", ("*.py", "*.so"))
    select(LIB / "qt6/plugins", lib / "qt6/plugins", (
        "platforms/libqoffscreen.so", "platforms/libqxcb.so", "platforms/libqwayland.so",
        "wayland-*/lib*.so", "xcbglintegrations/lib*.so", "tls/*.so", "imageformats/libqsvg.so",
        "iconengines/libqsvgicon.so"))
    select(LIB / "qt6/qml", lib / "qt6/qml", (
        "QtQuick/*", "QtQuick/Window/*", "QtQuick/Controls/*", "QtQuick/Controls/Basic/**/*",
        "QtQuick/Controls/impl/**/*", "QtQuick/Templates/*", "QtQuick/Layouts/*", "QtQuick/Effects/*",
        "QtQml/*", "QtQml/Models/*", "QtQml/WorkerScript/*", "QtCore/*"))
    (binary.parent / "qt.conf").write_text("[Paths]\nPrefix=..\nPlugins=lib/qt6/plugins\nQmlImports=lib/qt6/qml\n")

    # Resolve Python and Qt dependencies only. The test deliberately uses the host
    # for the remaining libraries, including display drivers, fonts and OpenSSL.
    scan = [binary, *lib.rglob("*.so")]
    while scan:
        raw = subprocess.check_output(["readelf", "-d", scan.pop()], text=True,
                                      env={"PATH": "/usr/bin", "LC_ALL": "C"})
        for name in re.findall(r"Shared library: \[([^\]]+)\]", raw):
            if (name.startswith(("libQt6", "libpyside", "libshiboken", "libpython"))
                    and "/" not in name and not (lib / name).exists()):
                copy(LIB / name, lib / name)
                scan.append(lib / name)


def inspect_process(process, root):
    # The manager preview stays open for at least 3.4 seconds.
    time.sleep(1.7)
    lines = Path(f"/proc/{process.pid}/maps").read_text().splitlines()
    mapped = {line.split(None, 5)[-1] for line in lines if re.search(
        r"/(libQt6|libpython|PySide6/|libshiboken|libpyside|qt6/)", line)}
    unexpected = [path for path in mapped if not Path(path).is_relative_to(root)]
    qt = sum("/libQt6" in path for path in mapped)
    if not qt or unexpected:
        raise RuntimeError(f"Expected bundled Qt and Python libraries, found {unexpected}")
    print(f"Mapped {qt} bundled Qt libraries")


def preview(root, home, option, env):
    png = home / f"{option}.png"
    with subprocess.Popen([root / "AppRun", option, png], cwd=home, env=env) as process:
        try:
            if option == "--preview":
                inspect_process(process, root)
            if process.wait(timeout=20):
                raise RuntimeError(f"Preview failed with status {process.returncode}")
        finally:
            if process.poll() is None:
                process.kill()
    content = png.read_bytes()
    if not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(png)
    print(option, *struct.unpack(">II", content[16:24]))


def check(work):
    home = work / "temporary home"
    home.mkdir(mode=0o700)
    env = dict(PATH="/usr/bin", HOME=str(home), XDG_RUNTIME_DIR=str(home),
               XDG_CONFIG_HOME=str(home / "config"), XDG_CACHE_HOME=str(home / "cache"),
               XDG_DATA_HOME=str(home / "data"), XDG_STATE_HOME=str(home / "state"),
               QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", LANG="C.UTF-8")
    root = work / "Pixora Dusk.AppDir"
    with tarfile.open(SOURCE) as tar:
        tar.extractall(root / "usr/share", filter="data")
    stage_runtime(root)
    (root / "AppRun").write_text(APP_RUN)
    (root / "AppRun").chmod(0o755)
    (root / "pixora-dusk.desktop").write_text(DESKTOP)
    (root / "pixora-dusk.svg").symlink_to("usr/share/pixora-dusk/favicon.svg")
    (root / ".DirIcon").symlink_to("pixora-dusk.svg")
    subprocess.run(["desktop-file-validate", root / "pixora-dusk.desktop"], check=True, env=env)
    sample = work / "size-reference.tar.gz"
    subprocess.run(["tar", "-czf", sample, "-C", root, "."], check=True, env=env)
    entries = [root, *(f for f in root.rglob("*") if not f.is_symlink())]
    size = sum(f.stat().st_size for f in entries if f.is_file())
    print(f"Uncompressed {size / 1024**2:.1f} MiB, tar.gz {sample.stat().st_size / 1024**2:.1f} MiB")
    try:
        for entry in entries:
            entry.chmod(entry.stat().st_mode & ~0o222)
        for option in ("--preview", "--preview-setup"):
            preview(root, home, option, env)
    finally:
        for entry in entries:
            entry.chmod(entry.stat().st_mode | 0o200)


if __name__ == "__main__":
    if os.geteuid() == 0 or STD.parent != LIB or not (STD / "site-packages/PySide6").is_dir():
        sys.exit("Use an unprivileged user with Arch's /usr/bin/python3 and pyside6 packages.")
    with tempfile.TemporaryDirectory() as work:
        check(Path(work))
