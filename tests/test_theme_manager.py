"""Manager tests use private settings and a mock Plasma activity."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pixora_theme", ROOT / "scripts/pixora_theme.py")
manager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manager)


class ThemeManagerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        manager.STATE = self.home / "state"
        manager.DATA = self.home / "data"

    def test_package_update_keeps_backup(self):
        env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(manager.DATA))
        installer = ROOT / "scripts/install-global-theme.sh"
        subprocess.run([installer], env=env, check=True, capture_output=True)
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
