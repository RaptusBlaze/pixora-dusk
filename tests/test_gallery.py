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
        self.readme = self.root / "README.md"
        self.readme.write_text("Before\n<!-- gallery:start -->\n<!-- gallery:end -->\nAfter\n")
        self.script = self.root / "scripts/update-readme.py"
        self.script.parent.mkdir()
        copyfile(Path(__file__).resolve().parents[1] / "scripts/update-readme.py", self.script)
        (self.icons / "original.svg").write_text("<svg/>")
        (self.icons / "old-alias.svg").symlink_to("original.svg")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "commit", "-qm", "Base icons")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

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
        text = self.readme.read_text()
        self.assertIn("**1 new design** · **1 alias**", text)
        self.assertIn('alt="some-app"', text)
        self.assertIn("`shortcut`", text)
        self.assertTrue(text.startswith("Before\n"))
        self.assertTrue(text.endswith("\nAfter\n"))
        self.generate("--check")
        renamed = icon.rename(self.icons / "renamed.svg")
        self.git("add", str(renamed))
        self.generate("--check", expected=1)
        self.assertEqual(self.readme.read_text(), text)
        self.generate()
        self.assertIn('alt="renamed"', self.readme.read_text())
        self.assertNotIn("some-app", self.readme.read_text())
        renamed.unlink()
        self.generate()
        self.assertNotIn("renamed", self.readme.read_text())

    def test_redesigned_upstream_icon(self):
        original = self.icons / "original.svg"
        original.write_text("<svg><path/></svg>")
        self.generate()
        self.assertIn('alt="original"', self.readme.read_text())
        original.write_text("<svg/>")
        self.generate()
        self.assertNotIn('alt="original"', self.readme.read_text())

    def test_replaced_alias_only_counts_new_artwork(self):
        alias = self.icons / "old-alias.svg"
        alias.unlink()
        alias.write_text("<svg/>")
        self.generate()
        self.assertNotIn('alt="old-alias"', self.readme.read_text())
        alias.write_text("<svg><rect/></svg>")
        self.generate()
        self.assertIn('alt="old-alias"', self.readme.read_text())

    def test_invalid_inputs_leave_readme_untouched(self):
        before = self.readme.read_text()
        (self.icons / "broken.svg").symlink_to("missing.svg")
        self.generate(expected=2)
        self.assertEqual(self.readme.read_text(), before)
        self.readme.write_text("No markers")
        self.generate(expected=2)
        self.assertEqual(self.readme.read_text(), "No markers")
