"""Start the existing manager or one of its desktop actions from the same image."""
import os
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parents[2]
scripts = root / "usr/share/pixora-dusk/scripts"
sys.path.insert(0, str(scripts))
import pixora_runtime as runtime

# The mount disappears on exit. When explicitly unpacked, AppRun itself
# is the permanent entry point. Ignore unrelated parent AppImage variables.
image = os.environ.pop("APPIMAGE", "")
mount = os.environ.pop("APPDIR", "")
if image and mount and Path(mount).resolve() == root:
    runtime.IMAGE = Path(image).resolve(strict=True)
    runtime.IMAGE_STAT = runtime.IMAGE.stat()
    runtime.EXTRACT = root.name.startswith("appimage_extracted_")
else:
    runtime.IMAGE = root / "AppRun"
for name in ("ARGV0", "OWD", "APPIMAGE_EXTRACT_AND_RUN"):
    os.environ.pop(name, None)
runtime.HOST_ENV = os.environ.copy()

args = sys.argv[1:]
if args == ["--watch"]:
    target = "pixora_personal_data.py"
elif len(args) == 3 and args[0] == "--folder":
    target = "pixora_personal_folder.py"
elif args == ["--version"]:
    from pixora_version import current, display
    print("Pixora Dusk", display(current()))
    sys.exit(0)
elif not args or args == ["--setup"] or (len(args) == 2 and args[0] in ("--preview", "--preview-setup")):
    # The wheels use origin-relative library paths. Never put bundled libraries
    # on LD_LIBRARY_PATH for KDE programs launched by the manager.
    for name in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "QT_QPA_PLATFORMTHEME",
                 "QT_STYLE_OVERRIDE", "QML_IMPORT_PATH", "QML2_IMPORT_PATH", "QT_QUICK_CONTROLS_CONF"):
        os.environ.pop(name, None)
    os.environ["QT_QUICK_CONTROLS_STYLE"] = "Basic"
    target = "theme-manager.py"
else:
    sys.exit("Usage: Pixora-Dusk-x86_64.AppImage [--setup | --version]")

runpy.run_path(str(scripts / target), run_name="__main__")
