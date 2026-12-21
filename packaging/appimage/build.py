#!/usr/bin/env python3
"""Build a type 2 AppImage from the committed desktop download and pinned runtimes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from pixora_publish import safe_member

NAME = "Pixora-Dusk-x86_64.AppImage"
ID = "org.pixora.ThemeManager"
PYTHON = "python3.13"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dependencies(cache, offline):
    cache.mkdir(parents=True, exist_ok=True)
    for name, info in json.loads((HERE / "sources.json").read_text()).items():
        path = cache / name
        if not path.exists():
            if offline:
                raise FileNotFoundError(path)
            print(f"Downloading {name}", flush=True)
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                target = Path(tmp) / name
                subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                                "--proto", "=https", "--retry", "3", "--max-time", "300",
                                "-o", target, info["url"]], check=True)
                if sha256(target) != info["sha256"]:
                    raise ValueError(f"SHA-256 mismatch for {name}")
                target.replace(path)
        if path.is_symlink() or sha256(path) != info["sha256"]:
            raise ValueError(f"Check the cached file {path}")


def python_runtime(work, usr, cache, licenses):
    # The full distribution includes the component notices and source metadata.
    # Its interpreter embeds CPython. Leave out the separate shared library,
    # CPython test extensions and the database modules unused by the manager.
    subprocess.run(["tar", "--zstd", "-xf", cache / "python-full.tar.zst", "-C", work,
                    "--no-same-owner", "--exclude=__pycache__", "--exclude=site-packages",
                    "--exclude=ensurepip", "--exclude=idlelib", "--exclude=tkinter",
                    "--exclude=_tkinter*.so", "--exclude=*.a", "--exclude=test",
                    "--exclude=lib-dynload/_test*.so", "--exclude=lib-dynload/_sqlite3*.so",
                    "--exclude=lib-dynload/_dbm*.so", "--exclude=lib-dynload/_gdbm*.so",
                    "--exclude=sqlite3", "--exclude=dbm", "--exclude=shelve.py",
                    "python/PYTHON.json", "python/licenses", "python/install/bin/" + PYTHON,
                    "python/install/lib/" + PYTHON], check=True)
    tree = work / "python"
    (tree / "licenses").rename(licenses / "python")
    (tree / "PYTHON.json").rename(licenses / "python/PYTHON.json")
    (tree / "install/bin").rename(usr / "bin")
    (tree / "install/lib").rename(usr / "lib")
    subprocess.run(["strip", "--strip-unneeded", usr / "bin" / PYTHON,
                    *(usr / "lib" / PYTHON / "lib-dynload").glob("*.so")], check=True)


def qt_runtime(usr, cache):
    packages = usr / "lib" / PYTHON / "site-packages"
    packages.mkdir()
    bindings = {"Qt" + m for m in ("Core", "Gui", "Widgets", "Network", "Qml", "Quick", "QuickWidgets",
                                   "OpenGL", "Svg")}
    plugins = {"tls", "iconengines",
               "xcbglintegrations", "wayland-decoration-client", "wayland-graphics-integration-client",
               "wayland-shell-integration", "networkinformation"}
    extra_plugins = {"libqoffscreen.so", "libqwayland.so", "libqxcb.so", "libqxdgdesktopportal.so",
                     "libcomposeplatforminputcontextplugin.so", "libibusplatforminputcontextplugin.so",
                     "libqjpeg.so", "libqsvg.so", "libqico.so", "libqwebp.so", "libqgif.so"}
    qml = {"QtCore", "QtQml", "QtQml/Models", "QtQml/WorkerScript", "QtQuick", "QtQuick/Window",
           "QtQuick/Controls", "QtQuick/Controls/Basic", "QtQuick/Controls/Basic/impl",
           "QtQuick/Controls/impl", "QtQuick/Effects", "QtQuick/Templates", "QtQuick/Layouts"}
    for wheel in ("shiboken", "pyside"):
        with zipfile.ZipFile(cache / wheel) as archive:
            for name in archive.namelist():
                path = Path(name)
                if path.suffix == ".pyi":
                    continue
                if ".dist-info/" in name:
                    keep = path.name == "METADATA" or "sboms" in path.parts
                elif len(path.parts) == 2:
                    keep = (name.startswith("shiboken6/") or path.suffix == ".py"
                            or path.name.startswith("libpyside") or path.name.split(".")[0] in bindings)
                elif name.startswith("PySide6/Qt/plugins/"):
                    keep = path.parent.name in plugins or path.name in extra_plugins
                elif name.startswith("PySide6/Qt/qml/"):
                    keep = str(path.parent.relative_to("PySide6/Qt/qml")) in qml
                elif name.startswith("PySide6/Qt/translations/"):
                    keep = path.name in ("qtbase_de.qm", "qtdeclarative_de.qm")
                else:
                    keep = False
                if keep:
                    archive.extract(name, packages)
            if wheel == "pyside":
                # Follow only libraries provided by the wheel. The Linux desktop
                # supplies its window system, GPU drivers, glibc and OpenSSL.
                libs = {Path(p).name: p for p in archive.namelist() if p.startswith("PySide6/Qt/lib/")}
                todo = [usr / "bin" / PYTHON, *(packages.parent / "lib-dynload").glob("*.so"),
                        *packages.rglob("*.so*")]
                while todo:
                    paths, todo = todo, []
                    info = subprocess.check_output(["readelf", "-d", *paths], text=True,
                                                   env={**os.environ, "LC_ALL": "C"})
                    for lib in sorted(set(re.findall(r"Shared library: \[([^\]]+)\]", info))):
                        if lib.startswith("libpython"):
                            raise ValueError(f"Portable runtime now requires {lib}. Revisit Python packaging.")
                        if lib in libs and not (packages / libs[lib]).exists():
                            todo.append(archive.extract(libs[lib], packages))
                        elif lib.startswith(("libQt6", "libicu")) and lib not in libs:
                            raise ValueError(f"Missing wheel library {lib}")


def stage(work, cache, archive):
    app = work / "Pixora Dusk.AppDir"
    usr = app / "usr"
    licenses = usr / "share/licenses/pixora-dusk"
    licenses.mkdir(parents=True)
    python_runtime(work, usr, cache, licenses)
    qt_runtime(usr, cache)
    for name in ("runtime-LICENSE", "ICU-LICENSE", "GPL-3.0-only.txt", "LGPL-3.0-only.txt",
                 "BSD-3-Clause.txt", "Apache-2.0.txt"):
        shutil.copyfile(cache / name, licenses / name)
    for name in ("sources.json", "NOTICES.md"):
        shutil.copyfile(HERE / name, licenses / name)
    with tarfile.open(archive) as tar:
        tar.extractall(usr / "share", filter=safe_member)
        for entry in tar.getmembers():
            if entry.issym() and os.readlink(usr / "share" / entry.name) != entry.linkname:
                raise ValueError(f"Changed package link: {entry.name}")
    project = usr / "share/pixora-dusk"
    shutil.copyfile(HERE / "main.py", usr / "bin/pixora.py")
    shutil.copyfile(HERE / "AppRun", app / "AppRun")
    (app / "AppRun").chmod(0o755)
    desktop = app / (ID + ".desktop")
    shutil.copyfile(HERE / desktop.name, desktop)
    subprocess.run(["desktop-file-validate", desktop], check=True)
    (app / (ID + ".svg")).symlink_to("usr/share/pixora-dusk/favicon.svg")
    (app / ".DirIcon").symlink_to(ID + ".svg")
    for entry in app.rglob("*"):
        if entry.is_symlink():
            entry.resolve(strict=True).relative_to(app)
        else:
            entry.chmod(0o755 if entry.is_dir() or entry.stat().st_mode & 0o111 else 0o644)
    return app, json.loads((project / "BUILD.json").read_text())


def build(cache, output, offline=False):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("The pinned runtime targets Linux x86-64.")
    site = ROOT / "_site"
    info = json.loads((site / "downloads.json").read_text())
    archive = site / "pixora-dusk.tar.gz"
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if revision != info["revision"] or sha256(archive) != info["archives"]["full"]["sha256"]:
        raise ValueError("Rebuild the current desktop download with scripts/build-site.py")
    dependencies(cache, offline)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        app, stamp = stage(work, cache, archive)
        if stamp["revision"] != revision:
            raise ValueError("Unexpected BUILD.json in the desktop archive")
        fs = work / "payload.squashfs"
        subprocess.run(["mksquashfs", app, fs, "-noappend", "-all-root", "-no-xattrs", "-no-progress",
                        "-processors", "4", "-comp", "zstd", "-Xcompression-level", "19",
                        "-b", "1M", "-mkfs-time", "0", "-all-time", "0"],
                       env={k: v for k, v in os.environ.items() if k != "SOURCE_DATE_EPOCH"}, check=True)
        with tempfile.TemporaryDirectory(dir=output) as out:
            image = Path(out) / NAME
            with image.open("wb") as stream:
                for part in (cache / "runtime-20251108", fs):
                    with part.open("rb") as src:
                        shutil.copyfileobj(src, stream)
            image.chmod(0o755)
            stamp.update(file=NAME, size=image.stat().st_size, sha256=sha256(image))
            image.replace(output / NAME)
        (output / (NAME + ".sha256")).write_text(f"{stamp['sha256']}  {NAME}\n")
        (output / "appimage.json").write_text(json.dumps(stamp, indent=2) + "\n")
    print(f"Built {output / NAME} ({stamp['size'] / 1024**2:.1f} MiB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "dist/appimage-cache")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--offline", action="store_true", help="Use verified, cached inputs only")
    args = parser.parse_args()
    build(args.cache.resolve(), args.output.resolve(), args.offline)
