"""Exercise the login installer entirely inside a temporary directory."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/install-login.py"
spec = importlib.util.spec_from_file_location("pixora_login", SCRIPT)
login = importlib.util.module_from_spec(spec)
spec.loader.exec_module(login)


class LoginTest(unittest.TestCase):
    def setUp(self):
        tree = tempfile.TemporaryDirectory()
        self.addCleanup(tree.cleanup)
        self.root = Path(tree.name)
        self.home = self.root / "home"
        self.data = self.home / ".local/share"
        self.config = self.root / "etc/plasmalogin.conf"
        self.globals = self.home / ".config/kdeglobals"
        self.style = self.home / ".config/plasmarc"
        self.before = {
            self.globals: b"[General]\nfont=existing\n[Icons]\nTheme=breeze\n",
            self.style: b"[Theme]\nname=default\n",
            self.config: (b"# Preserve this comment\n[Autologin]\nUser=example\nSession=plasma\n"
                          b"[Greeter][Wallpaper][org.kde.image][General]\nImage=file:///old.jpg"),
        }
        for path, data in self.before.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def stage(self, *options):
        subprocess.run([sys.executable, "-I", SCRIPT, "--stage", self.root, *options],
                       check=True, stdout=subprocess.DEVNULL)

    def test_font_upgrade_keeps_original_backup(self):
        self.stage()
        original = {path: path.read_bytes() for path in self.before}
        for _ in range(2):
            self.stage("--pixel-font")
            self.assertEqual(self.globals.read_bytes(), original[self.globals].replace(
                b"font=existing", b"font=" + login.PIXEL_FONT.encode()))
            self.assertEqual(self.config.read_bytes(), original[self.config])
            self.assertEqual(self.style.read_bytes(), original[self.style])
            self.assertEqual(self.globals.with_suffix(".pixora-before").read_bytes(),
                             self.before[self.globals])
        self.stage()
        self.assertEqual(self.globals.read_bytes(), original[self.globals])
        self.stage("--pixel-font")
        login.configure(self.home, login.assets(), True)
        self.assertEqual(self.globals.read_bytes(), self.before[self.globals])

    def test_fresh_pixel_font_and_conflict(self):
        self.globals.unlink()
        self.stage("--pixel-font")
        self.assertIn("font=" + login.PIXEL_FONT, self.globals.read_text())
        edited = self.globals.read_text().replace(login.PIXEL_FONT, "another font")
        self.globals.write_text(edited)
        for pixel in (True, False):
            with self.assertRaises(SystemExit):
                login.configure(self.home, login.assets(), False, pixel_font=pixel)
            self.assertEqual(self.globals.read_text(), edited)

    def test_install_twice_and_restore(self):
        self.stage()
        self.stage()
        self.assertIn(b"User=example\nSession=plasma\n", self.config.read_bytes())
        self.assertIn(b"font=existing", self.globals.read_bytes())
        self.assertIn(b"Theme=pixora-login", self.globals.read_bytes())
        self.assertIn(b"name=pixora-dusk", self.style.read_bytes())
        self.assertIn("Image=" + (self.data / login.WALLPAPER).as_uri() + "/", self.config.read_text())
        self.assertFalse(any(p.is_symlink() or p.suffix == ".qml" for p in self.data.rglob("*")))
        for name in ("system-reboot", "system-hibernate", "password-show-on", "go-next"):
            self.assertTrue((self.data / login.ICONS / f"scalable/{name}.svg").is_file())
        for _ in range(2):
            login.configure(self.home, login.assets(), True)
            login.wallpaper_change(self.config, self.home, True)()
            for path, original in self.before.items():
                self.assertEqual(path.read_bytes(), original)

    def test_restore_preserves_later_edits(self):
        self.stage()
        self.style.write_text("[Theme]\nname=other\n")
        current = self.globals.read_bytes()
        with self.assertRaises(SystemExit):
            login.configure(self.home, login.assets(), True)
        self.assertEqual(self.globals.read_bytes(), current)
        self.assertIn("other", self.style.read_text())

    def test_conflicting_asset_leaves_settings_untouched(self):
        path = self.data / login.ICONS / "index.theme"
        path.parent.mkdir(parents=True)
        path.write_text("existing")
        with self.assertRaises(SystemExit):
            login.configure(self.home, login.assets(), False)
        self.assertEqual(path.read_text(), "existing")
        for path, original in self.before.items():
            self.assertEqual(path.read_bytes(), original)
