"""Exercise the login installer entirely inside a temporary directory."""

import importlib.util
import json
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
        self.assertIn("WallpaperPluginId=org.pixora.login", self.config.read_text())
        self.assertIn("Image=" + (self.data / login.WALLPAPER).as_uri() + "/", self.config.read_text())
        self.assertFalse(any(p.is_symlink() for p in self.data.rglob("*")))
        plugin = self.data / login.PLUGIN
        self.assertEqual(json.loads((plugin / "metadata.json").read_text())["KPlugin"]["Id"], login.PLUGIN.name)
        self.assertEqual(set(self.data.rglob("*.qml")), {
            plugin / "contents/ui" / name for name in ("main.qml", "LoginBackground.qml", "Daycycle.qml")})
        desktop = login.ROOT / "kde/plasma/wallpapers/org.pixora.daycycle/contents"
        self.assertEqual((plugin / "contents/ui/Daycycle.qml").read_bytes(), (desktop / "ui/Daycycle.qml").read_bytes())
        for shape in ("portrait", "panorama", "wide"):
            for phase in ("dawn", "day", "dusk", "night"):
                image = Path("images") / f"{shape}-{phase}.png"
                self.assertEqual((plugin / "contents" / image).read_bytes(), (desktop / image).read_bytes())
        for name in ("system-reboot", "system-hibernate", "password-show-on", "go-next"):
            self.assertTrue((self.data / login.ICONS / f"scalable/{name}.svg").is_file())
        for _ in range(2):
            login.configure(self.home, login.assets(), True)
            login.wallpaper_change(self.config, self.home, True)()
            for path, original in self.before.items():
                self.assertEqual(path.read_bytes(), original)

    def test_static_upgrade_downgrade_and_restore_keep_original_config(self):
        self.stage("--static")
        static = self.config.read_bytes()
        self.assertIn(b"WallpaperPluginId=org.kde.image", static)
        self.assertFalse(any(self.data.rglob("*.qml")))
        self.stage("--pixel-font")
        self.assertEqual(self.config.read_bytes(), static.replace(
            b"WallpaperPluginId=org.kde.image", b"WallpaperPluginId=org.pixora.login"))
        self.stage("--static")
        self.assertEqual(self.config.read_bytes(), static)
        self.assertEqual(Path(str(self.config) + ".pixora-before").read_bytes(), self.before[self.config])
        login.wallpaper_change(self.config, self.home, True)()
        self.assertEqual(self.config.read_bytes(), self.before[self.config])

    def test_only_update_an_intact_managed_plugin(self):
        self.stage()
        plugin = self.data / login.PLUGIN
        scene = login.PLUGIN / "contents/ui/Daycycle.qml"
        update = login.assets()
        update[scene] += b"\n// updated scene\n"
        login.configure(self.home, update, False)
        self.assertEqual((self.data / scene).read_bytes(), update[scene])
        before = self.globals.read_bytes()
        for target in (self.data / scene, plugin / "contents/ui/qmldir"):
            with self.subTest(target=target):
                target.write_bytes(b"edited")
                with self.assertRaises(SystemExit):
                    login.configure(self.home, login.assets(), False, pixel_font=True)
                self.assertEqual(target.read_bytes(), b"edited")
                self.assertEqual(self.globals.read_bytes(), before)
                if target == self.data / scene:
                    target.write_bytes(update[scene])
        # A conflicting plugin must never prevent recovery of the greeter.
        login.configure(self.home, login.assets(static=True), True)
        login.wallpaper_change(self.config, self.home, True)()
        for path, original in self.before.items():
            self.assertEqual(path.read_bytes(), original)

    def test_reject_foreign_package_before_switching_wallpaper(self):
        dest = self.data / login.PLUGIN
        dest.parent.mkdir(parents=True)
        dest.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(SystemExit):
            login.configure(self.home, login.assets(), False)
        self.assertTrue(dest.is_symlink())
        for path, original in self.before.items():
            self.assertEqual(path.read_bytes(), original)

    def test_reject_redirected_wallpaper_parent(self):
        parent = self.data / login.PLUGIN.parent
        parent.parent.mkdir(parents=True)
        parent.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(SystemExit):
            login.configure(self.home, login.assets(), False)
        self.assertFalse((self.root / login.PLUGIN.name).exists())
        self.assertEqual(self.globals.read_bytes(), self.before[self.globals])

    def test_external_plugin_change_blocks_switch_and_restore(self):
        self.stage()
        edited = self.config.read_text().replace("org.pixora.login", "org.kde.color")
        self.config.write_text(edited)
        for restore in (True, False):
            with self.assertRaises(SystemExit):
                login.wallpaper_change(self.config, self.home, restore)
            self.assertEqual(self.config.read_text(), edited)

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
