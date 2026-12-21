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

    def test_kitty_palette_matches_konsole(self):
        scheme = configparser.ConfigParser()
        scheme.read(ROOT / "konsole/PixoraDusk.colorscheme")
        source = (ROOT.parent / "extras/kitty/themes/Pixora Dusk.conf").read_text()
        colors = dict(line.split() for line in source.splitlines() if line and not line.startswith("#"))
        sections = {"background": "Background", "foreground": "Foreground"}
        sections.update({f"color{i}": f"Color{i % 8}" + ("Intense" if i >= 8 else "") for i in range(16)})
        for key, section in sections.items():
            rgb = bytes(map(int, scheme[section]["Color"].split(",")))
            self.assertEqual(colors[key], "#" + rgb.hex(), key)
        for value in colors.values():
            self.assertRegex(value, "^#[0-9a-f]{6}$")
        for key in ("font_family", "font_size", "background_opacity", "map"):
            self.assertNotIn(key, colors)
