"""Exercise the finished AppImage without touching a real Plasma session."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

IMAGE = Path(__file__).resolve().parents[1] / "dist/Pixora-Dusk-x86_64.AppImage"


def exercise():
    """Run inside the image's Python. Drive its actual first-run and restart paths."""
    from importlib.util import find_spec
    from PySide6.QtWidgets import QApplication, QDialog, QMainWindow

    root = Path(os.environ["APPDIR"])
    fresh = not (Path.home() / "data/applications/org.pixora.ThemeManager.desktop").exists()
    if fresh:
        lib = root / "usr/lib"
        assert not list(lib.glob("libpython*.so*"))
        assert not list(lib.rglob("*.pyi"))
        for module in ("dbm", "shelve", "sqlite3", "_dbm", "_sqlite3", "_testcapi"):
            assert find_spec(module) is None, module
    seen = []

    def setup(dialog):
        assert fresh and not seen and not dialog.parent().isVisible()
        seen.append("setup")
        dialog.show()
        QApplication.processEvents()
        assert dialog.desktop.isChecked() and dialog.launcher.isChecked()
        assert dialog.launcher_hint.toolTip() == str(Path.home() / "Applications/Pixora Dusk.AppImage")
        assert "Pixora Dusk.AppImage" in dialog.launcher_hint.text()
        dialog.next.click()
        assert dialog.pages.currentWidget() == dialog.review_page, dialog.info.text()
        dialog.next.click()
        assert dialog.pages.currentWidget() == dialog.finished_page, dialog.info.text()
        dialog.cancel.click()  # Later, without activating anything.
        return dialog.result()

    def manager(app):
        from PySide6.QtNetwork import QSslSocket
        import pixora_actions as actions
        import pixora_browser_data as browser
        import pixora_personal_data as personal
        import pixora_runtime as runtime
        import pixora_theme as theme
        assert seen == (["setup"] if fresh else [])
        assert runtime.IMAGE == Path.home() / "Applications/Pixora Dusk.AppImage"
        assert runtime.HOST_ENV["QT_STYLE_OVERRIDE"] == "test-host-style"
        assert "QT_STYLE_OVERRIDE" not in os.environ
        window, = [w for w in app.topLevelWidgets() if isinstance(w, QMainWindow)]
        assert window.isVisible() and not window.first_run()
        assert browser.catalog(), "Empty bundled icon gallery"
        assert QSslSocket.supportsSsl(), QSslSocket.availableBackends()
        window.settings.sync()
        for page in (0, 1, 2, 4, 5, 6, 7):
            window.select(page)
            app.processEvents()
            assert window.scene.rootObject() is not None, window.status.text()
        maps = Path("/proc/self/maps").read_text().splitlines()
        libs = {line.split(None, 5)[-1] for line in maps if re.search(
            r"/(libQt6|libpython|PySide6/|libshiboken|libpyside|qt6/|libicu)", line)}
        assert any("/libQt6Core" in path for path in libs)
        assert all(Path(path).is_relative_to(root) for path in libs), sorted(libs)
        if fresh:
            personal.apply_integrations(personal.integration_plan(personal.SCHEDULE, True, True))
        else:
            assert personal.preferences()["automatic"] and personal.preferences()["dolphin"]
            personal.apply_integrations(personal.cleanup_plan())
            if shutil.which("kreadconfig6") and shutil.which("kwriteconfig6"):
                previous = theme.read("icons")
                actions.execute(actions.build("apply", keys=["icons"]))
                assert theme.read("icons") == "pixora-dark"
                actions.execute(actions.build("restore", keys=["icons"]))
                assert theme.read("icons") == previous
                print("KConfig icon activation and restore passed.", file=sys.stderr)
            packages = theme.packages()
            packages.remove(packages.removal_plan())
            assert not (theme.DATA / "applications/org.pixora.ThemeManager.desktop").exists()
            assert not (theme.DATA / "icons/hicolor/scalable/apps/org.pixora.ThemeManager.svg").exists()
            assert not (theme.DATA / "icons/pixora").exists()
        window.close()
        return 0

    with patch.object(QDialog, "exec", setup), patch.object(QApplication, "exec", manager):
        runpy.run_path(str(root / "usr/bin/pixora.py"), run_name="__main__")


def check(image, work, platform, mounted):
    stamp = json.loads(image.with_name("appimage.json").read_text())
    with image.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == stamp["sha256"]
    home = work / "temporary home"
    home.mkdir(mode=0o700)
    env = dict(PATH="/usr/bin:/bin", HOME=str(home), TMPDIR=str(work), LANG="C.UTF-8",
               XDG_RUNTIME_DIR=str(home), XDG_CONFIG_HOME=str(home / "config"),
               XDG_DATA_HOME=str(home / "data"), XDG_STATE_HOME=str(home / "state"),
               XDG_CACHE_HOME=str(home / "cache"), XDG_DATA_DIRS=str(home / "shared"),
               DBUS_SESSION_BUS_ADDRESS=f"unix:path={work}/no-bus", DBUS_SYSTEM_BUS_ADDRESS=f"unix:path={work}/no-bus",
               QT_QPA_PLATFORM=platform, QT_QUICK_BACKEND="software", QT_STYLE_OVERRIDE="test-host-style",
               QT_PLUGIN_PATH="/invalid/plugins", QML_IMPORT_PATH="/invalid/qml", PYTHONHOME="/invalid/python")
    if platform == "xcb":
        env.update({k: os.environ[k] for k in ("DISPLAY", "XAUTHORITY") if k in os.environ})
    elif platform == "wayland":
        env["WAYLAND_DISPLAY"] = str(Path(os.environ["XDG_RUNTIME_DIR"]) / os.environ["WAYLAND_DISPLAY"])
    app = work / "Pixora Dusk.AppImage"
    shutil.copy(image, app)
    command = [str(app)] + ([] if mounted else ["--appimage-extract-and-run"])

    def run(*args, environment=env):
        return subprocess.run(args, cwd=work, env=environment, check=True, timeout=60, stdout=subprocess.PIPE).stdout

    version = run(*command, "--version").decode().strip()
    assert version == f"Pixora Dusk {stamp['version']} · {stamp['revision'][:8]}", version
    print(version, platform, "mounted" if mounted else "extracted", flush=True)
    png = home / "setup.png"
    run(*command, "--preview-setup", png)
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert not (home / "data/applications").exists()

    # Start with a new mount location each time. Use the bundled interpreter
    # to drive Qt in-process without adding automation hooks to the application.
    root = work / "squashfs-root"
    menu = home / "data/applications/org.pixora.ThemeManager.desktop"
    schedule = home / "config/autostart/org.pixora.Schedule.desktop"
    dolphin = home / "data/kio/servicemenus/pixora-folder.desktop"
    for attempt in range(2):
        run(app, "--appimage-extract")
        assert run(root / "AppRun", "--version").decode().strip() == version
        target = work / (f".mount_test{attempt}" if mounted else f"appimage_extracted_{attempt}")
        root.rename(target)
        run(target / "usr/bin/python3.13", "-I", "-B", "-c",
            "import runpy,sys; runpy.run_path(sys.argv.pop())['exercise']()", Path(__file__).resolve(),
            environment=dict(env, APPDIR=str(target), APPIMAGE=str(app)))
        if not attempt:
            assert not app.exists()
            app = home / "Applications" / app.name
            command[0] = str(app)
            run("desktop-file-validate", menu)
            run("desktop-file-validate", schedule)
            for path, tail in ((menu, []), (schedule, ["--watch"]), (dolphin, ["--folder", "blue", "%f"])):
                line = next(s[5:] for s in path.read_text().splitlines() if s.startswith("Exec="))
                assert shlex.split(line) == command + tail, line
            for path in home.rglob("*"):
                if path.is_symlink():
                    assert path.resolve(strict=True).is_relative_to(home), path
            assert (home / "data/icons/hicolor/scalable/apps/org.pixora.ThemeManager.svg").is_file()
            assert (home / "data/icons/pixora/index.theme").is_file()
            assert not list(home.rglob("pyvenv.cfg"))
            # Drop the old tree before the next start.
            shutil.rmtree(target)
            run(*command, "--preview", home / "manager.png")
            assert (home / "manager.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            folder = home / "Folder with spaces"
            folder.mkdir()
            run(*command, "--folder", "blue", folder)
            icon = (folder / ".directory").read_text().split("Icon=")[1].strip()
            assert Path(icon).is_relative_to(home) and Path(icon).is_file()
            run(*command, "--folder", "reset", folder)
            assert not (folder / ".directory").exists()
    assert not schedule.exists() and not dolphin.exists()
    run(*command, "--watch")  # Disabled watchers must exit immediately.
    print("Setup, restart, previews, bundled Qt, menu, watcher and Dolphin passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?", type=Path, default=IMAGE)
    parser.add_argument("--mounted", action="store_true", help="Exercise a normal FUSE mount")
    parser.add_argument("--platform", choices=("offscreen", "xcb", "wayland"), default="offscreen")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(args.image.resolve(), Path(tmp), args.platform, args.mounted)
