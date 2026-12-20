"""Check Pixora's window frames against the colors KDE actually reads."""

import configparser
from pathlib import Path
import unittest
from xml.etree import ElementTree


KDE = Path(__file__).resolve().parents[1] / "kde"
THEME = KDE / "aurorae/themes/Pixora"


class WindowStyleTest(unittest.TestCase):
    def test_header_colors(self):
        colors = configparser.ConfigParser()
        colors.read(KDE / "color-schemes/PixoraDusk.colors")
        settings = configparser.ConfigParser()
        settings.read(THEME / "Pixorarc")
        frame = ElementTree.parse(THEME / "decoration.svg")
        for state, suffix in (("active", ""), ("inactive", "-inactive")):
            header = colors["Colors:Header" + ("][Inactive" if suffix else "")]
            rgb = colors["Colors:Window"]["BackgroundNormal"]
            self.assertEqual(header["BackgroundNormal"], rgb)
            self.assertEqual(colors["WM"][state + "Background"], rgb)
            fill = "#%02x%02x%02x" % tuple(map(int, rgb.split(",")))
            name = "decoration" + suffix
            self.assertEqual(frame.find(f".//*[@id='{name}-center']").get("fill"), fill)
            self.assertEqual(frame.find(f".//*[@id='{name}-top']")[-1].get("fill"), fill)
            text = colors["WM"][state + "Foreground"]
            self.assertEqual(settings["General"][state + "TextColor"],
                             "#%02x%02x%02x" % tuple(map(int, text.split(","))))

    def test_window_buttons(self):
        for svg in THEME.glob("*.svg"):
            if svg.name == "decoration.svg":
                continue
            tree = ElementTree.parse(svg)
            def palette(state):
                group = tree.find(f".//*[@id='{state}-center']")
                return {node.get("fill") for node in group.iter() if node.get("fill")}
            self.assertNotEqual(palette("inactive"), palette("active"), svg)
            self.assertEqual(palette("hover-inactive"), palette("hover"), svg)
