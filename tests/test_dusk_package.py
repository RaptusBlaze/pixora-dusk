"""Check both Dusk packages without installing anything on the host."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DuskPackageTest(unittest.TestCase):
    def build(self, name):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        work = Path(temporary.name)
        (work / "pixora-dusk").symlink_to(ROOT, target_is_directory=True)
        package = work / "package"
        subprocess.run(
            ["bash", "-eu", "-c", 'source "$1"; package', "test", str(ROOT / "aur" / name / "PKGBUILD")],
            env={**os.environ, "srcdir": str(work), "pkgdir": str(package)}, check=True,
        )
        share = package / "usr/share"
        for theme in ("pixora", "pixora-dark", "pixora-accent"):
            self.assertTrue((share / "icons" / theme / "index.theme").is_file(), theme)
        for path in share.rglob("*"):
            if path.is_symlink():
                self.assertFalse(path.readlink().is_absolute(), path)
                self.assertTrue(path.resolve(strict=True).is_relative_to(share), path)
            else:
                self.assertEqual(path.stat().st_mode & 0o022, 0, path)
        return share

    def test_icons_only(self):
        share = self.build("pixora-dusk-icons")
        self.assertEqual({p.name for p in share.iterdir()}, {"icons", "licenses"})
        self.assertEqual({p.name for p in (share / "icons").iterdir()}, {"pixora", "pixora-dark", "pixora-accent"})
        self.assertTrue((share / "licenses/pixora-dusk-icons/ATTRIBUTION.md").is_file())
        self.assertNotIn("\tdepends = ", (ROOT / "aur/pixora-dusk-icons/.SRCINFO").read_text())

    def test_desktop_assets_and_links(self):
        share = self.build("pixora-dusk")
        self.assertTrue((share / "icons/PixoraDusk/index.theme").is_file())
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
