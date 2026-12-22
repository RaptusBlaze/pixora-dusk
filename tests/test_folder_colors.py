"""Folder theme generation uses only a temporary XDG data directory."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "scripts"), *sys.path]):
    import folder_colors as folders


class FolderColorsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.enterContext(patch.object(folders.theme, "DATA", self.data))

    def test_dolphin_colors_survive_accent_and_custom_themes(self):
        colors = "red yellow orange green cyan blue violet brown grey".split()
        accent = folders.SOURCE / "scalable/places"
        for color in colors:
            link = accent / f"folder-{color}.svg"
            self.assertFalse(link.readlink().is_absolute())
            self.assertTrue(link.samefile(folders.ARTWORK / link.name))

        for style in folders.STYLES:
            prefix = "pixora-dusk-" if style == "dusk" else ""
            for body in (folders.ACCENT, "#905ea9"):
                name = folders.build(body, "#ffffff", "pixora-dark", style)
                places = self.data / "icons" / name / "scalable/places"
                for color in colors:
                    filename = f"folder-{color}.svg"
                    self.assertEqual((places / filename).read_bytes(),
                                     (folders.ARTWORK / (prefix + filename)).read_bytes())
                for filename in ("folder-tar.svg", "folder-temp.svg"):
                    root = ET.parse(places / filename).getroot()
                    roles = {e.get("data-pixora-role"): e for e in root}
                    self.assertEqual(roles["glyph"].get("fill"), "#ffffff")
                    if body == folders.ACCENT:
                        self.assertEqual(roles["body"].get("class"), "ColorScheme-Accent")
                    else:
                        self.assertEqual(roles["body"].get("fill"), body)

    def test_layers(self):
        path = folders.SOURCE / "scalable/places/folder-games.svg"
        for body, glyph in folders.PRESETS.values():
            root = ET.fromstring(folders.render(path, body, glyph))
            roles = {e.get("data-pixora-role"): e for e in root}
            self.assertEqual(roles["body"].get("fill"), body)
            self.assertEqual(roles["glyph"].get("fill"), glyph)
            if "tab" in roles:
                self.assertIn("rim", roles)
            else:
                self.assertIn("shadow", roles)
                self.assertIn("glyph-shade", roles)
            self.assertNotIn(b"currentColor", ET.tostring(root))
        for pair in [(folders.ACCENT, glyph), (body, folders.ACCENT)]:
            root = ET.fromstring(folders.render(path, *pair))
            for e in root:
                role = e.get("data-pixora-role")
                if role in ("body", "glyph"):
                    self.assertEqual(e.get("class") == "ColorScheme-Accent",
                                     pair[role == "glyph"] == folders.ACCENT)
        with self.assertRaises(ValueError):
            folders.render(path, "../bad", glyph)

    def test_both_shapes_preserve_original_artwork_and_aliases(self):
        names = {path.name for path in folders.ARTWORK.glob("folder*.svg") if not path.is_symlink()}
        self.assertEqual({"pixora-dusk-" + name for name in names},
                         {p.name for p in folders.ARTWORK.glob("pixora-dusk-folder*.svg")})
        for style in folders.STYLES:
            name = folders.build(*folders.ORIGINAL, "pixora-dark", style)
            self.assertEqual(folders.selection(name), (style, folders.ORIGINAL, "dusk", False))
            places = self.data / "icons" / name / "scalable/places"
            for filename in names:
                prefix = "pixora-dusk-" if style == "dusk" else ""
                self.assertEqual((places / filename).read_bytes(),
                                 (folders.ARTWORK / (prefix + filename)).read_bytes())
            self.assertTrue((places / "folder-downloads.svg").samefile(places / "folder-download.svg"))

    def test_shape_and_colors_are_independent(self):
        pair = folders.PRESETS["Violett · Türkis"]
        results = []
        for style in folders.STYLES:
            name = folders.build(*pair, "pixora-dark", style)
            self.assertEqual(folders.selection(name), (style, pair, "dusk", False))
            svg = (self.data / "icons" / name / "scalable/places/folder-games.svg").read_text()
            for color in pair:
                self.assertIn(color, svg)
            results.append(svg)
        self.assertNotEqual(*results)
        self.assertEqual(folders.selection("pixora-folders-484a77-30e1b9-012345abcdef"), ("dusk", pair, "dusk", False))
        self.assertIsNone(folders.selection("pixora-folders-dusk-original-30e1b9-012345abcdef"))

    def test_drives_are_independent(self):
        pair = folders.PRESETS["Violett · Türkis"]
        self.assertEqual(len(folders.DRIVES), 7)
        for style in folders.STYLES:
            for drives in folders.STYLES:
                for linked in (False, True):
                    name = folders.build(*pair, "pixora-dark", style, drives, linked)
                    self.assertEqual(folders.selection(name), (style, pair, drives, linked))
                    root = self.data / "icons" / name
                    self.assertIn("scalable/devices", (root / "index.theme").read_text())
                    device = root / "scalable/devices"
                    for filename in folders.DRIVES:
                        data = (device / filename).read_bytes()
                        prefix = "pixora-dusk-" if drives == "dusk" else ""
                        original = (folders.DEVICES / (prefix + filename)).read_bytes()
                        if linked:
                            self.assertIn(pair[1].encode(), data)
                        else:
                            self.assertEqual(data, original)
                    self.assertTrue((device / "drive-removable-media-usb-symbolic.svg").samefile(
                        device / "drive-removable-media.svg"))
                    self.assertTrue((root / "scalable/apps/preferences-system-disks.svg").samefile(
                        device / "drive-harddisk.svg"))
                    badge = root / "scalable/status/emblem-unmounted.svg"
                    self.assertEqual(badge.exists(), drives == "dusk")

    def test_drive_accent_and_original_colors(self):
        for style in folders.STYLES:
            for filename in folders.DRIVES:
                svg = folders.render_drive(filename, style, (folders.ACCENT, "#30e1b9"))
                self.assertIn(b"fill:currentColor", svg)
                self.assertIn(b"#30e1b9", svg)
        with self.assertRaises(ValueError):
            folders.render_drive("../folder.svg", "dusk")

    def test_install_reuse_and_conflict(self):
        pair = folders.PRESETS["Violett · Türkis"]
        name = folders.build(*pair, "pixora-dark")
        self.assertEqual(folders.selection(name), ("dusk", pair, "dusk", False))
        self.assertEqual(name, folders.build(*pair, "pixora-dark"))
        root = self.data / "icons" / name
        self.assertIn("Inherits=pixora-dark,hicolor", (root / "index.theme").read_text())
        for link in root.rglob("*"):
            if link.is_symlink():
                self.assertFalse(link.readlink().is_absolute())
                self.assertTrue(link.resolve(strict=True).is_relative_to(root))
        places = root / "scalable/places"
        self.assertTrue((places / "folder-downloads.svg").samefile(places / "folder-download.svg"))
        icon = places / "folder-music.svg"
        icon.write_text("changed")
        with self.assertRaises(ValueError):
            folders.build(*pair, "pixora-dark")
        self.assertEqual(icon.read_text(), "changed")
