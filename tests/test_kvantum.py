"""Check the Qt Widgets style and the generated Kvantum element names."""

import configparser
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
THEME = Path("kde/Kvantum/PixoraDusk")
SVG = THEME / "PixoraDusk.svg"


class KvantumTest(unittest.TestCase):
    def test_frames(self):
        config = configparser.ConfigParser(interpolation=None)
        config.read(ROOT / THEME / "PixoraDusk.kvconfig")
        ids = [node.get("id") for node in ElementTree.parse(ROOT / SVG).iter() if node.get("id")]
        self.assertEqual(len(ids), len(set(ids)))
        for section in config.values():
            if "frame.element" not in section:
                continue
            for state in ("normal", "focused", "pressed", "toggled", "disabled"):
                prefix = section["frame.element"] + "-" + state
                self.assertIn(prefix, ids)
                for side in "top bottom left right topleft topright bottomleft bottomright".split():
                    self.assertIn(prefix + "-" + side, ids)
        for name in ("radio-checked", "check-checked", "check-tristate", "thumb", "arrow-down"):
            self.assertIn(name + "-normal", ids)

    @unittest.skipUnless(shutil.which("node"), "Node.js required to regenerate artwork")
    def test_regeneration(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest / "scripts").mkdir()
            for script in ("generate-kvantum.mjs", "pixel-sheet.mjs"):
                shutil.copy(ROOT / "scripts" / script, dest / "scripts")
            subprocess.run(["node", dest / "scripts/generate-kvantum.mjs"], check=True)
            self.assertEqual((dest / SVG).read_bytes(), (ROOT / SVG).read_bytes())
