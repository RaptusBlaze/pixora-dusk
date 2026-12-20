"""Check the two installed formats of the Pixora Dusk cursor theme."""

import json
from pathlib import Path
from struct import unpack_from
import unittest
from xml.etree import ElementTree


THEME = Path(__file__).resolve().parents[1] / "kde/icons/PixoraDusk"
SIZES = (16, 24, 32, 48, 64, 96)


class CursorTest(unittest.TestCase):
    def test_matching_names_and_aliases(self):
        svg = THEME / "cursors_scalable"
        binary = THEME / "cursors"
        names = {p.name for p in svg.iterdir()}
        self.assertEqual(names, {p.name for p in binary.iterdir()})
        self.assertTrue({"default", "left_ptr", "text", "pointer", "grab",
                         "grabbing", "wait", "progress", "move"} <= names)
        for name in names:
            with self.subTest(name=name):
                for folder in (svg, binary):
                    path = folder / name
                    self.assertEqual(path.resolve(strict=True).parent, folder.resolve())
                    if path.is_symlink():
                        self.assertFalse(path.readlink().is_absolute())
                self.assertEqual((svg / name).resolve().name, (binary / name).resolve().name)

    def test_cursor_frames(self):
        for folder in (THEME / "cursors_scalable").iterdir():
            if folder.is_symlink():
                continue
            with self.subTest(name=folder.name):
                frames = json.loads((folder / "metadata.json").read_text())
                self.assertEqual(len(frames), 8 if folder.name in ("wait", "progress") else 1)
                for frame in frames:
                    root = ElementTree.parse(folder / frame["filename"]).getroot()
                    self.assertEqual(root.get("viewBox"), "0 0 16 16")
                    self.assertEqual(frame["nominal_size"], 16)
                data = (THEME / "cursors" / folder.name).read_bytes()
                self.assertEqual(unpack_from("<4sIII", data), (b"Xcur", 16, 65536, len(frames) * len(SIZES)))
                for i, size in enumerate(SIZES):
                    for j, frame in enumerate(frames):
                        offset = 16 + (i * len(frames) + j) * 12
                        kind, nominal, pos = unpack_from("<III", data, offset)
                        self.assertEqual((kind, nominal), (0xFFFD0002, size))
                        hot = tuple((frame[key] * size + 8) // 16 for key in ("hotspot_x", "hotspot_y"))
                        self.assertEqual(unpack_from("<9I", data, pos),
                                         (36, kind, size, 1, size, size, *hot, frame.get("delay", 0)))
                        self.assertLess(max(hot), size)
                        self.assertLessEqual(pos + 36 + size * size * 4, len(data))
