"""Exercise both update channels with local metadata and synthetic archives."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pixora_updates as updates


def archive(*items):
    raw = BytesIO()
    with tarfile.open(fileobj=raw, mode="w:gz") as tar:
        for name, value in (("pixora/index.theme", b"theme"), *items):
            entry = tarfile.TarInfo("pixora-dusk/" + name)
            if isinstance(value, str):
                entry.type = tarfile.SYMTYPE
                entry.linkname = value
                tar.addfile(entry)
            else:
                entry.size = len(value)
                tar.addfile(entry, BytesIO(value))
    return raw.getvalue()


def metadata(channel, content):
    return dict(schema=1, revision="a"*40, date="2026-12-01", version="0.3.0", changes=["changes"],
                recent=[["a"*40, "new"], ["b"*40, "before"]],
                archives={"full": dict(file=updates.CHANNELS[channel][1], size=len(content),
                                       sha256=hashlib.sha256(content).hexdigest())})


class UpdateTest(unittest.TestCase):
    def unpack(self, content, channel="stable"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        info = updates.release(channel, json.dumps(metadata(channel, content)))
        return updates.unpack(info, content, Path(tmp.name) / "bundle")

    def test_release_and_comparison(self):
        for channel in updates.CHANNELS:
            content = archive(("pixora-dark/16", "../pixora/16"), ("pixora/16/image", b"icon"),
                              ("scripts/theme-manager.py", b"ignored"))
            info = updates.release(channel, json.dumps(metadata(channel, content)))
            self.assertEqual(info.url, updates.BASE + updates.CHANNELS[channel][1])
            self.assertEqual(info.since(info.build), ())
            self.assertEqual(info.since(dict(revision="b"*40)), ("new",))
            self.assertIsNone(info.since(dict(revision="c"*40)))
            target = self.unpack(content, channel)
            self.assertFalse((target / "scripts").exists())
            self.assertEqual((target / "pixora-dark/16/image").read_bytes(), b"icon")

    def test_reject_bad_metadata_and_content(self):
        raw = metadata("stable", b"archive")
        info = updates.release("stable", json.dumps(raw))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                updates.unpack(info, b"damaged", Path(tmp) / "bundle")
            self.assertFalse(list(Path(tmp).iterdir()))
        for key, value in (("size", 0), ("size", updates.MAX_DOWNLOAD + 1), ("sha256", "abc"),
                           ("file", "https://example.org/a.tar.gz")):
            damaged = metadata("stable", b"archive")
            damaged["archives"]["full"][key] = value
            with self.assertRaises(ValueError):
                updates.release("stable", json.dumps(damaged))
        for bad in (b"[]", b"not-json", b" " * (updates.MAX_METADATA + 1), b"{}"):
            with self.assertRaises(ValueError):
                updates.release("development", bad)

    def test_skip_system_greeter_but_keep_desktop_wallpapers(self):
        wallpapers = "kde/plasma/wallpapers/"
        login = wallpapers + "org.pixora.login"
        daycycle = wallpapers + "org.pixora.daycycle/contents/"
        content = archive((login + "/metadata.json", b"greeter"),
                          (login + "/contents/images", "../../org.pixora.daycycle/contents/images"),
                          (daycycle + "images/wide-dawn.png", b"dawn"))
        for channel in updates.CHANNELS:
            with self.subTest(channel=channel):
                source = self.unpack(content, channel)
                self.assertFalse((source / login).exists())
                self.assertEqual((source / daycycle / "images/wide-dawn.png").read_bytes(), b"dawn")
        with self.assertRaises(ValueError):
            self.unpack(archive((login + "-other/contents/images", "../../org.pixora.daycycle/contents/images")))

    def test_unsafe_archive_members(self):
        for item in (("../outside", b"file"), ("pixora/index.theme", b"duplicate"),
                     ("pixora/link", "../../etc/passwd"), ("pixora/link", "/etc/passwd"),
                     ("extras/lazyvim/plugin", "../file"), ("pixora/bad", "../kde/launcher")):
            with self.subTest(item=item), self.assertRaises((ValueError, OSError)):
                self.unpack(archive(item))
        with self.assertRaises((ValueError, OSError)):
            self.unpack(archive(("pixora/tree", "../pixora"), ("pixora/tree/overwrite", b"x")))
