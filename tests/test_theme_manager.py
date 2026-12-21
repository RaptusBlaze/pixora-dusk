"""Manager tests use private settings and a mock Plasma activity."""
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pixora_theme as manager


class ThemeManagerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        paths = patch.multiple(manager, STATE=self.home / "state", DATA=self.home / "data")
        paths.start()
        self.addCleanup(paths.stop)
        self.kitty = self.home / "kitty config"
        self.kitty.mkdir()
        config = patch.dict(os.environ, KITTY_CONFIG_DIRECTORY=str(self.kitty))
        config.start()
        self.addCleanup(config.stop)

    def test_kde_only_skips_extras_even_with_kitty_installed(self):
        env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(manager.DATA),
                   XDG_STATE_HOME=str(self.home / "states"))
        subprocess.run([ROOT / "scripts/install-global-theme.sh", "--kde-only"],
                       env=env, check=True, capture_output=True)
        self.assertTrue((manager.DATA / "plasma/look-and-feel/org.pixora.dusk/metadata.json").is_file())
        self.assertFalse((manager.DATA / "nvim").exists())
        self.assertEqual(list(self.kitty.iterdir()), [])
        self.assertEqual({p.name for p in (manager.DATA / "icons").iterdir()}, {"PixoraDusk"})

    def test_package_update_keeps_backup(self):
        env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(manager.DATA),
                   XDG_STATE_HOME=str(self.home / "states"))
        installer = ROOT / "scripts/install-global-theme.sh"
        subprocess.run([installer], env=env, check=True, capture_output=True)
        palette = self.kitty / manager.KITTY_THEME
        self.assertEqual(palette.read_bytes(), (ROOT / "extras/kitty" / manager.KITTY_THEME).read_bytes())
        self.assertFalse((self.kitty / "kitty.conf").exists())
        scheme = Path("nvim/site/colors/pixora-dusk.lua")
        self.assertEqual((manager.DATA / scheme).read_bytes(), (ROOT / "extras" / scheme).read_bytes())
        profile = manager.DATA / "konsole/PixoraDusk.profile"
        self.assertEqual(manager.terminal_profile("DepartureMono Nerd Font", 10), profile.name)
        preset = manager.terminal_profile("Monospace", 11)
        self.assertIn("Font=Monospace,11,", (profile.parent / preset).read_text())
        profile.write_text("previous")
        self.assertNotEqual(subprocess.run([installer], env=env, capture_output=True).returncode, 0)
        subprocess.run([installer, "--update"], env=env, check=True, capture_output=True)
        self.assertEqual(next(manager.DATA.glob("pixora-backup-*/konsole/PixoraDusk.profile")).read_text(),
                         "previous")
        self.assertIn("ColorScheme=PixoraDusk", profile.read_text())

    def test_kitty_switch_and_restore(self):
        path = self.kitty / "kitty.conf"
        original = "font_size 12\n# BEGIN_KITTY_THEME\n# Gruvbox\ninclude current-theme.conf\n# END_KITTY_THEME\n"
        path.write_text(original)
        (self.kitty / "current-theme.conf").write_text("background #1d2021\n")
        manager.apply_kitty()
        manager.apply_kitty()
        self.assertEqual(path.read_text(), "font_size 12\n" + manager.KITTY_BLOCK + "\n")
        self.assertNotIn("font_size", str(manager.history()))
        path.write_text(path.read_text().replace("font_size 12", "font_size 14"))
        manager.restore(["kitty"])
        self.assertEqual(path.read_text(), original.replace("font_size 12", "font_size 14"))
        self.assertEqual((self.kitty / "current-theme.conf").read_text(), "background #1d2021\n")

    def test_kitty_preserves_unmanaged_config(self):
        path = self.kitty / "kitty.conf"
        for text in ("", "font_size 12", "background_opacity 0.97\n"):
            path.write_text(text)
            manager.apply_kitty()
            manager.restore(["kitty"])
            self.assertEqual(path.read_text(), text)
        manager.apply_kitty()
        changed = path.read_text().replace(manager.KITTY_THEME, "other.conf")
        path.write_text(changed)
        with self.assertRaises(RuntimeError):
            manager.restore(["kitty"])
        self.assertEqual(path.read_text(), changed)

    def test_kitty_undo_removes_only_the_new_empty_config(self):
        path = self.kitty / "kitty.conf"
        manager.apply_kitty()
        manager.restore(["kitty"])
        self.assertFalse(path.exists())
        manager.apply_kitty()
        path.write_text("font_size 13" + path.read_text())
        manager.restore(["kitty"])
        self.assertEqual(path.read_text(), "font_size 13")

    def test_kitty_conflicts(self):
        config = self.kitty / "kitty.conf"
        config.write_text("# BEGIN_KITTY_THEME\ninclude other.conf")
        with self.assertRaises(RuntimeError):
            manager.apply_kitty()
        self.assertEqual(config.read_text(), "# BEGIN_KITTY_THEME\ninclude other.conf")
        self.assertFalse((self.kitty / manager.KITTY_THEME).exists())
        config.write_text(manager.KITTY_BLOCK + "\n" + manager.KITTY_BLOCK)
        with self.assertRaises(RuntimeError):
            manager.apply_kitty()
        config.write_text("")
        (self.kitty / "dark-theme.auto.conf").touch()
        with self.assertRaises(RuntimeError):
            manager.apply_kitty()
        self.assertFalse(manager.history())

    def test_multiple_changes_and_conflict(self):
        settings = {"terminal": manager.MISSING}
        with patch.object(manager, "read", settings.get), patch.object(manager, "write", settings.__setitem__):
            manager.change("terminal", "first")
            manager.change("terminal", "second")
            settings["terminal"] = "edited"
            with self.assertRaises(RuntimeError):
                manager.restore(["terminal"])
            self.assertEqual(settings["terminal"], "edited")
            settings["terminal"] = "second"
            manager.restore(["terminal"])
            self.assertEqual(settings["terminal"], manager.MISSING)
            self.assertFalse(manager.history())

    def test_per_monitor_undo(self):
        plugin = manager.DATA / "plasma/wallpapers" / manager.CYCLE
        plugin.mkdir(parents=True)
        (plugin / "metadata.json").write_text("{}")
        screens = {i: dict(id=i, plugin="org.kde.image", mode=0, panorama=False,
                           animate=True, image=str(i)) for i in range(3)}
        def apply(jobs):
            for item in jobs:
                screens[item["id"]] = item
        with patch.object(manager, "desktops", screens.values), patch.object(manager, "apply_desktops", apply):
            manager.wallpaper([0, 1], 0, True, True)
            self.assertEqual(screens[2]["plugin"], "org.kde.image")
            manager.wallpaper([1], 4, True, False)
            manager.restore(["screen-1"])
            self.assertEqual(screens[1]["plugin"], "org.kde.image")
            self.assertEqual(screens[0]["plugin"], manager.CYCLE)
            screens[0]["mode"] = 3
            with self.assertRaises(RuntimeError):
                manager.restore(["screen-0"])
