"""Exercise the upstream comparison in an isolated Git repository."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/upstream-icons.py"


class UpstreamIconsTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "Fixture")
        return self.git("rev-parse", "HEAD")

    def compare(self, *args, success=True):
        result = subprocess.run([sys.executable, SCRIPT, "mirror", *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q", "-b", "mirror")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.icons = self.root / "pixora/scalable/apps"
        self.icons.mkdir(parents=True)
        self.png = self.root / "pixora/16/apps/own.png"
        self.png.parent.mkdir(parents=True)
        self.png.write_bytes(b"old")
        for name in ("own", "update", "deleted", "kept"):
            (self.icons / f"{name}.svg").write_text("<svg/>")
        self.base = self.commit()
        self.git("switch", "-qc", "main")
        self.marker = self.root / ".github/upstream-icons-base"
        self.marker.parent.mkdir()
        self.marker.write_text(self.base + "\n")
        (self.icons / "own.svg").write_text("Dusk")
        (self.icons / "deleted.svg").unlink()
        self.commit()
        self.git("switch", "-q", "mirror")

    def review_branch(self):
        self.tip = self.commit()
        self.git("switch", "-qc", "sync/upstream-icons-" + self.tip, "main")

    def test_selective_import_and_repeat(self):
        (self.icons / "update.svg").write_text("<svg>new</svg>")
        (self.icons / "add.svg").write_text("<svg/>")
        (self.icons / "alias.svg").symlink_to("add.svg")
        (self.icons / "kept.svg").unlink()
        (self.icons / "deleted.svg").write_text("upstream")
        self.png.write_bytes(b"updated")
        (self.root / "other.py").write_text("raise Exception()")
        self.review_branch()
        report = self.compare()
        self.assertIn("3 proposed", report)
        self.assertIn("3 held", report)
        self.assertIn("raw.githubusercontent.com", report)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.compare("--apply")
        self.assertEqual(self.png.read_bytes(), b"old")
        self.assertEqual((self.icons / "own.svg").read_text(), "Dusk")
        self.assertFalse((self.icons / "deleted.svg").exists())
        self.assertTrue((self.icons / "kept.svg").is_file())
        self.assertTrue((self.icons / "alias.svg").samefile(self.icons / "add.svg"))
        self.assertFalse((self.root / "other.py").exists())
        self.assertEqual(self.marker.read_text().strip(), self.tip)
        self.commit()
        self.assertIn("No new upstream", self.compare())

    def test_unsafe_aliases_and_custom_targets_are_held(self):
        (self.icons / "custom.svg").symlink_to("own.svg")
        (self.icons / "escape.svg").symlink_to("../../../../outside.svg")
        (self.icons / "cycle.svg").symlink_to("cycle.svg")
        (self.icons / "missing.svg").symlink_to("deleted.svg")
        self.review_branch()
        report = self.compare("--apply")
        self.assertIn("4 held", report)
        self.assertEqual(self.git("diff", "--name-only"), ".github/upstream-icons-base")

    def test_no_changes_and_apply_guards(self):
        self.git("switch", "-q", "main")
        self.assertIn("No new upstream", self.compare())
        self.git("switch", "-q", "mirror")
        (self.icons / "add.svg").write_text("<svg/>")
        self.review_branch()
        (self.root / "local").write_text("unsaved")
        self.compare("--apply", success=False)
        self.git("switch", "-q", "main")
        (self.root / "local").unlink()
        self.compare("--apply", success=False)
        self.assertEqual(self.marker.read_text().strip(), self.base)
