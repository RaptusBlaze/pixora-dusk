"""Verify the download as an end user, with no checkout at install time."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import icon_archive


class IconArchiveTest(unittest.TestCase):
    def test_standalone_copy_keeps_all_artwork_and_links(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            icon_archive.build(work)
            archive = work / "pixora-dusk-icons.tar.gz"
            checksum = (work / f"{archive.name}.sha256").read_text()
            self.assertEqual(checksum, f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")
            subprocess.run(["tar", "-xzf", archive], cwd=work, check=True)
            source = work / "pixora-dusk-icons"
            themes = {"pixora", "pixora-dark", "pixora-accent"}
            files = {str(p.relative_to(source)) for p in source.rglob("*")
                     if p.relative_to(source).parts[0] not in themes and not p.is_dir()}
            self.assertEqual(files, {"README.md", "LICENSE.md", "LICENSES/CC0-1.0.txt",
                                     "Pixora-Icons.sh", "scripts/install.sh"})
            self.assertTrue(os.access(source / "Pixora-Icons.sh", os.X_OK))
            data = work / "user data"
            subprocess.run([source / "scripts/install.sh"], cwd=work, input="2\n\n", text=True,
                           env=dict(os.environ, XDG_DATA_HOME=str(data)), check=True, capture_output=True)
            shutil.rmtree(source)
            self.assertEqual(list(data.iterdir()), [data / "icons"])
            icons = data / "icons"
            self.assertEqual({p.name for p in icons.iterdir()}, themes)
            for theme in themes:
                for original in (ROOT / theme).rglob("*"):
                    installed = icons / original.relative_to(ROOT)
                    if original.is_symlink():
                        self.assertEqual(installed.readlink(), original.readlink())
                        self.assertTrue(installed.resolve(strict=True).is_relative_to(icons), installed)
                    elif original.is_file() and (original.name == "index.theme" or original.suffix in (".png", ".svg")):
                        self.assertEqual(installed.read_bytes(), original.read_bytes(), installed)

    def test_rejects_outside_alias_before_publishing(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / "pixora").mkdir()
            (work / "pixora/index.theme").touch()
            (work / "private.svg").touch()
            (work / "pixora/alias.svg").symlink_to("../private.svg")
            with self.assertRaisesRegex(ValueError, "leaves the bundle"):
                icon_archive.build(work / "out", root=work)
            self.assertEqual(list((work / "out").iterdir()), [])
