"""Check the desktop package without installing anything on the host."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DuskPackageTest(unittest.TestCase):
    def test_desktop_assets_and_links(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / "pixora-dusk").symlink_to(ROOT, target_is_directory=True)
            package = work / "package"
            subprocess.run(
                ["bash", "-eu", "-c", 'source "$1"; package', "test",
                 str(ROOT / "aur/pixora-dusk/PKGBUILD")],
                env={**os.environ, "srcdir": str(work), "pkgdir": str(package)},
                check=True,
            )
            share = package / "usr/share"
            for name in ("pixora", "pixora-dark", "pixora-accent", "PixoraDusk"):
                self.assertTrue((share / "icons" / name / "index.theme").is_file(), name)
            for name in ("plasma/look-and-feel/org.pixora.dusk/contents/defaults",
                         "plasma/desktoptheme/pixora-dusk/colors",
                         "plasma/wallpapers/org.pixora.daycycle/contents/images/wide-dusk.png",
                         "Kvantum/PixoraDusk/PixoraDusk.kvconfig",
                         "kitty/tab_bar.py",
                         "kitty/themes/Pixora Dusk.conf",
                         "kitty/themes/Pixora Dusk Plum.conf",
                         "kitty/themes/Pixora Dusk Graphite.conf",
                         "kitty/themes/Pixora Dusk Espresso.conf",
                         "nvim/site/colors/pixora-dusk.lua",
                         "nvim/site/lua/lualine/themes/pixora-dusk.lua",
                         "licenses/pixora-dusk/ATTRIBUTION.md"):
                self.assertTrue((share / name).is_file(), name)
            for path in share.rglob("*"):
                if path.is_symlink():
                    self.assertFalse(path.readlink().is_absolute(), path)
                    self.assertTrue(path.resolve(strict=True).is_relative_to(share), path)
                else:
                    self.assertEqual(path.stat().st_mode & 0o022, 0, path)
