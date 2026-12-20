import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile


class GalleryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.icons = self.root / "pixora/scalable/apps"
        self.icons.mkdir(parents=True)
        self.home = self.root / "README.md"
        self.home.write_text("Home")
        self.gallery = self.root / "ICONS.md"
        self.gallery.write_text("Before\n<!-- gallery:start -->\n<!-- gallery:end -->\nAfter\n")
        self.script = self.root / "scripts/update-readme.py"
        self.script.parent.mkdir()
        copyfile(Path(__file__).resolve().parents[1] / "scripts/update-readme.py", self.script)
        (self.icons / "original.svg").write_text("<svg/>")
        (self.icons / "old-alias.svg").symlink_to("original.svg")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "commit", "-qm", "Base icons")
        self.git("update-ref", "refs/remotes/origin/upstream-icons", "HEAD")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True)

    def generate(self, *args, expected=0):
        result = subprocess.run([sys.executable, self.script, *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)

    def test_working_tree_and_check(self):
        icon = self.icons / "some-app.svg"
        icon.write_text("<svg/>")
        (self.icons / "shortcut.svg").symlink_to("original.svg")
        self.generate()
        text = self.gallery.read_text()
        self.assertIn("**1 new design** · **1 alias**", text)
        self.assertIn('alt="some-app"', text)
        self.assertIn("`shortcut`", text)
        self.assertTrue(text.startswith("Before\n"))
        self.assertTrue(text.endswith("\nAfter\n"))
        self.generate("--check")
        renamed = icon.rename(self.icons / "renamed.svg")
        self.git("add", str(renamed))
        self.generate("--check", expected=1)
        self.assertEqual(self.gallery.read_text(), text)
        self.generate()
        self.assertIn('alt="renamed"', self.gallery.read_text())
        self.assertNotIn("some-app", self.gallery.read_text())
        renamed.unlink()
        self.generate()
        self.assertNotIn("renamed", self.gallery.read_text())

    def test_redesigned_upstream_icon(self):
        original = self.icons / "original.svg"
        original.write_text("<svg><path/></svg>")
        self.generate()
        self.assertIn('alt="original"', self.gallery.read_text())
        original.write_text("<svg/>")
        self.generate()
        self.assertNotIn('alt="original"', self.gallery.read_text())

    def test_replaced_alias_only_counts_new_artwork(self):
        alias = self.icons / "old-alias.svg"
        alias.unlink()
        alias.write_text("<svg/>")
        self.generate()
        self.assertNotIn('alt="old-alias"', self.gallery.read_text())
        alias.write_text("<svg><rect/></svg>")
        self.generate()
        self.assertIn('alt="old-alias"', self.gallery.read_text())

    def test_invalid_inputs_leave_gallery_untouched(self):
        before = self.gallery.read_text()
        (self.icons / "broken.svg").symlink_to("missing.svg")
        self.generate(expected=2)
        self.assertEqual(self.gallery.read_text(), before)
        self.gallery.write_text("No markers")
        self.generate(expected=2)
        self.assertEqual(self.gallery.read_text(), "No markers")

    def add_guide(self):
        kde = self.root / "kde"
        kde.mkdir()
        self.home.write_text("<!-- dusk:start -->\n<!-- dusk:end -->\n")
        for name in ("desktop", "switcher"):
            (kde / f"{name}.png").write_bytes(b"fixture")
        (kde / "README.md").write_text(
            "# Theme\n![Desktop example](desktop.png)\n"
            "## Alt+Tab window switcher\n![Window grid](switcher.png)\n"
        )
        return kde

    def test_guide_generates_feature_and_gallery(self):
        kde = self.add_guide()
        self.generate()
        root = self.home.read_text()
        self.assertIn("[![Desktop example](kde/desktop.png)](kde/GALLERY.md)", root)
        self.assertIn("Explore all 2 previews", root)
        page = kde / "GALLERY.md"
        self.assertIn("README.md#alttab-window-switcher", page.read_text())
        self.assertIn("[![Window grid](switcher.png)](switcher.png)", page.read_text())
        self.generate("--check")
        page.write_text("stale")
        self.generate("--check", expected=1)
        self.assertEqual(page.read_text(), "stale")
        self.generate("--kde-only", "--base", "no-such-branch")
        self.assertEqual(self.home.read_text(), root)
        self.generate("--check")

    def test_kde_validation_before_writes(self):
        kde = self.add_guide()
        self.generate()
        old = self.gallery.read_text()
        page = (kde / "GALLERY.md").read_text()
        (self.icons / "pending.svg").write_text("<svg/>")
        extra = kde / "new.png"
        extra.write_bytes(b"fixture")
        self.generate(expected=2)
        extra.unlink()
        (kde / "desktop.png").unlink()
        self.generate(expected=2)
        self.assertEqual(self.gallery.read_text(), old)
        self.assertEqual((kde / "GALLERY.md").read_text(), page)
