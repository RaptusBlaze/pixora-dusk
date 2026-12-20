"""Check Pixora's shared Milou highlight and the ANSI palette Konsole loads."""

import configparser
from pathlib import Path
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1] / "kde"


class RunnerKonsoleTest(unittest.TestCase):
    def test_milou_highlight(self):
        svg = ROOT / "plasma/desktoptheme/pixora-dusk/widgets/viewitem.svg"
        elements = {e.get("id"): e for e in ElementTree.parse(svg).getroot()}
        for prefix in ("hover", "selected+hover"):
            left = elements[prefix + "-left"]
            self.assertIn("#fbb954", {p.get("fill") for p in left})
            self.assertNotIn("#fbb954", {p.get("fill") for p in elements[prefix + "-center"]})
            self.assertEqual(left[0].get("width"), "6")

    def test_konsole_profile_and_palette(self):
        profile = configparser.ConfigParser()
        profile.read(ROOT / "konsole/PixoraDusk.profile")
        self.assertEqual(profile["Appearance"]["Font"].split(",")[0], "DepartureMono Nerd Font")
        scheme = profile["Appearance"]["ColorScheme"]
        palette = configparser.ConfigParser()
        palette.read(ROOT / "konsole" / (scheme + ".colorscheme"))
        self.assertEqual(palette["General"]["Description"], profile["General"]["Name"])
        for suffix in ("", "Intense", "Faint"):
            colors = []
            for name in ["Background", "Foreground"] + [f"Color{i}" for i in range(8)]:
                section = palette[name + suffix]
                self.assertEqual(list(section), ["color"])
                rgb = tuple(map(int, section["Color"].split(",")))
                self.assertEqual(len(rgb), 3)
                self.assertTrue(all(0 <= value <= 255 for value in rgb))
                colors.append(rgb)
            self.assertEqual(len(set(colors[2:])), 8)
            self.assertNotIn(colors[0], colors[1:])
