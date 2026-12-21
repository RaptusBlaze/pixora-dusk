"""Start the manager with the existing Qt bindings or a private user environment."""
import fcntl
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import sys

from pixora_i18n import system_language


PACKAGE = "PySide6-Essentials>=6.8,<7"
PROBE = "from PySide6 import QtNetwork, QtQuickWidgets, QtSvg, QtWidgets"

# Only the bundled entry point sets these. A checkout can itself be
# launched from a terminal or IDE packaged as an unrelated AppImage.
IMAGE = None
IMAGE_STAT = None
EXTRACT = False
HOST_ENV = None


def command(script, image=None):
    if image or IMAGE:
        return [str(image or IMAGE)] + (["--appimage-extract-and-run"] if EXTRACT else [])
    return ["python3", "-B", str(script)]


def message(de, en):
    locale = next((os.environ[k] for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
                   if os.environ.get(k)), "en")
    return de if system_language(locale.split(":")) == "de" else en


def dialog(text, *, question=False):
    """Work from the file manager before we have a Qt installation."""
    if os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"):
        if shutil.which("kdialog"):
            return subprocess.run(["kdialog", "--title", "Pixora Dusk",
                                   "--yesno" if question else "--error", text]).returncode == 0
        if shutil.which("zenity"):
            return subprocess.run(["zenity", "--title=Pixora Dusk", "--no-markup",
                                   "--question" if question else "--error", "--text", text]).returncode == 0
        if not sys.stdin.isatty() and shutil.which("notify-send"):
            actions = ["--action=install=" + message("Herunterladen", "Download"),
                       "--action=cancel=" + message("Abbrechen", "Cancel")] if question else []
            result = subprocess.run(["notify-send", *actions, "Pixora Dusk", text],
                                    text=True, capture_output=True)
            return result.returncode == 0 and result.stdout.strip() == "install"
    print(text, file=sys.stderr)
    if question and sys.stdin.isatty():
        return input(message("Herunterladen? [j/N] ", "Download? [y/N] ")).strip().lower() in ("j", "y")
    return False


def notify():
    text = message("Pixora richtet PySide6 ein. Der Manager öffnet sich anschließend.",
                   "Pixora is setting up PySide6. The manager will open when ready.")
    print(text, file=sys.stderr)
    if (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")) and shutil.which("notify-send"):
        subprocess.run(["notify-send", "Pixora Dusk", text], check=False)


@contextmanager
def download_progress():
    """Provide feedback before Qt is available, also when launched from Dolphin."""
    process = None
    address = []
    title = message("PySide6 wird eingerichtet …", "Setting up PySide6 …")
    if os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"):
        if shutil.which("zenity"):
            process = subprocess.Popen(["zenity", "--progress", "--title=Pixora Dusk", "--text", title,
                                        "--pulsate", "--no-cancel", "--auto-close"], stdin=subprocess.PIPE)
        elif shutil.which("kdialog") and shutil.which("qdbus6"):
            result = subprocess.run(["kdialog", "--title", "Pixora Dusk", "--progressbar", title, "0"],
                                    text=True, capture_output=True)
            if result.returncode == 0 and len(result.stdout.split()) == 2:
                address = result.stdout.split()
    try:
        if not (process or address):
            notify()
        yield
    finally:
        if process:
            process.stdin.close()
            process.wait()
        if address:
            subprocess.run(["qdbus6", *address, "close"], check=False)


def usable(python):
    if not python.is_file():
        return False
    return subprocess.run([python, "-I", "-B", "-c", PROBE], stderr=subprocess.DEVNULL).returncode == 0


def prepare(directory):
    python = directory / "bin/python"
    config = directory / "pyvenv.cfg"
    if directory.is_symlink() or config.is_symlink() or (directory.exists() and not config.is_file()):
        raise RuntimeError(message("Unbekannter Ordner", "Unrecognized directory") + f" · {directory}")
    if usable(python):
        return python
    if not dialog(message(
            "PySide6 fehlt. Soll Pixora die Oberfläche einmalig von PyPI herunterladen "
            "(ca. 85 MB) und nur für dein Konto einrichten?",
            "PySide6 is missing. Download the GUI dependencies from PyPI (about 85 MB) "
            "and set them up for your account?") + f"\n\n{directory}", question=True):
        raise SystemExit(0)
    with download_progress():
        install_runtime(directory, python)
    return python


def install_runtime(directory, python):
    if subprocess.run([sys.executable, "-I", "-m", "venv", directory]).returncode:
        raise RuntimeError(message(
            "Die Python-Umgebung konnte nicht erstellt werden. Prüfe den freien Speicher und "
            "installiere ggf. python3-venv oder PySide6 über deine Paketverwaltung.",
            "Could not create the Python environment. Check free disk space and install "
            "python3-venv or PySide6 with your package manager if needed."))
    if subprocess.run([python, "-I", "-m", "pip", "--isolated", "--require-virtualenv",
                       "--disable-pip-version-check", "--no-input", "install", "--only-binary=:all:",
                       "--force-reinstall", "--retries", "1", PACKAGE]).returncode:
        raise RuntimeError(message(
            "PySide6 konnte nicht geladen werden. Prüfe deine Internetverbindung und starte Pixora "
            "erneut oder installiere PySide6 über deine Paketverwaltung.",
            "Could not download PySide6. Check your connection and start Pixora again "
            "or install PySide6 with your package manager."))


def ensure_gui():
    if IMAGE:
        # A broken bundle must never bootstrap a second Python environment.
        return
    if sys.version_info < (3, 10):
        dialog(message("Pixora benötigt Python ab Version 3.10.", "Pixora needs Python 3.10 or later."))
        raise SystemExit(1)
    try:
        from PySide6 import QtNetwork, QtQuickWidgets, QtSvg, QtWidgets
        return
    except (ImportError, OSError):
        pass

    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache").absolute() / "pixora"
    directory = cache / f"manager-{sys.implementation.cache_tag}"
    try:
        if Path(sys.prefix) == directory:
            raise RuntimeError(message(
                "Qt kann nicht geladen werden. Installiere PySide6 über deine Paketverwaltung.",
                "Qt could not be loaded. Install PySide6 with your package manager."))
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        # A second launch waits for the first download and then reuses it.
        with (cache / "manager.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            python = prepare(directory)
        os.execv(python, [str(python), "-E", "-s", "-B", *sys.argv])
    except (OSError, RuntimeError) as exc:
        dialog(str(exc))
        raise SystemExit(1)
