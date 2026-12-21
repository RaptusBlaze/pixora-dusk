"""Profile, timer, service menu and preferences tests in an isolated user directory."""
from datetime import datetime
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import pixora_actions as actions
import pixora_personal_data as data
import pixora_personal_folder as folders
import pixora_theme as theme


class TemporaryHome(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        env = dict(HOME=str(home), XDG_DATA_HOME=str(home / "data"), XDG_DATA_DIRS=str(home / "system"),
                   XDG_CONFIG_HOME=str(home / "config"), XDG_CACHE_HOME=str(home / "cache"),
                   XDG_STATE_HOME=str(home / "state"), QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
        self.values = {k: theme.MISSING for k in theme.KEYS}
        for item in (patch.dict(os.environ, env), patch.object(theme, "STATE", home / "state/pixora"),
                     patch.object(theme, "DATA", home / "data"),
                     patch.object(theme, "read", lambda key: self.values.get(key, theme.MISSING)),
                     patch.object(theme, "desktops", return_value=[]),
                     patch.object(actions, "dependencies", return_value=[]),
                     patch.object(data, "start_watcher")):
            item.start()
            self.addCleanup(item.stop)


class PersonalTest(TemporaryHome):
    def test_schedule_boundaries_and_midnight(self):
        for hour, target in ((6, "PixoraDusk"), (7, "BreezeLight"), (18, "BreezeLight"), (19, "PixoraDusk")):
            now = datetime(2026, 8, 1, hour)
            self.assertEqual(data.palette_at(data.SCHEDULE, now), target)
            overnight = dict(data.SCHEDULE, day="19:00", night="07:00")
            self.assertNotEqual(data.palette_at(overnight, now), target)
        for invalid in (dict(night="07:00"), dict(day="24:00"), dict(palette="BreezeLight"),
                        dict(day=None), dict(day="7:30")):
            with self.assertRaises(ValueError):
                data.validate_schedule(dict(data.SCHEDULE, **invalid))

    def test_timer_only_changes_at_boundaries_and_stops_when_removed(self):
        self.assertFalse(data.cleanup_plan())
        self.assertEqual(data.integration_plan(**data.preferences()), ())
        plan = data.integration_plan(data.SCHEDULE, True, False)
        data.apply_integrations(plan)
        self.assertTrue(data.preferences()["automatic"])
        self.assertFalse(data.preferences()["dolphin"])
        targets = ["BreezeLight", "BreezeLight", "PixoraDusk"]

        def pause(seconds):
            if not targets:
                data.apply_integrations(data.cleanup_plan())

        with patch.object(data, "palette_at", side_effect=lambda schedule: targets.pop(0)), \
             patch.object(data.time, "sleep", side_effect=pause), patch.object(theme, "change") as change:
            data.watch()
        self.assertEqual([call.args for call in change.call_args_list],
                         [("palette", "BreezeLight"), ("palette", "PixoraDusk")])
        self.assertFalse(data.preferences()["automatic"])

    def test_dolphin_and_autostart_reject_conflicts_and_stale_review(self):
        services = data.service_entries()
        command, content = services["dolphin"]
        self.assertIn(b"X-KDE-RequiredNumberOfUrls=1", content)
        self.assertIn(b"X-KDE-Protocol=file", content)
        self.assertIn(b"--folder reset %f", content)
        plan = data.integration_plan(data.SCHEDULE, True, True)
        command.parent.mkdir(parents=True)
        command.write_text("external")
        with self.assertRaises(RuntimeError):
            data.apply_integrations(plan)
        self.assertFalse(services["automatic"][0].exists())
        with self.assertRaises(RuntimeError):
            data.integration_plan(data.SCHEDULE, True, True)
        self.assertFalse(data.cleanup_plan())
        command.unlink()
        data.apply_integrations(plan)
        self.assertTrue(command.stat().st_mode & 0o100)
        removal = data.cleanup_plan()
        self.assertEqual(len(removal), 2)
        command.write_text("external")
        with self.assertRaises(RuntimeError):
            data.apply_integrations(removal)
        data.apply_integrations(data.cleanup_plan())
        self.assertEqual(command.read_text(), "external")

    def test_profiles_keep_unrelated_choices_and_apply_only_reviewed_changes(self):
        base = dict(actions.BASE, size=31, variant="classic")
        for profile in data.PROFILES:
            self.assertEqual(data.preset(base, profile)["size"], 31)
        minimal = data.preset(base, "Minimal")
        self.assertEqual(minimal["mode"], 3)
        self.assertFalse(minimal["animate"])
        self.assertEqual(minimal["switcher"], "thumbnail_grid")
        scheme = theme.DATA / "color-schemes/PixoraMint.colors"
        scheme.parent.mkdir(parents=True)
        scheme.touch()
        plan = data.build(minimal, True, "#123456", data.preferences())
        self.assertFalse(plan.profile.errors)
        self.assertFalse(theme.STATE.exists())
        with patch.object(theme, "write", self.values.__setitem__):
            data.execute(plan, True, "#123456")
            self.assertEqual(self.values["palette"], "PixoraMint")
            self.assertEqual(self.values["accent_color"], "18,52,86")
            self.assertEqual(self.values["switcher"], "thumbnail_grid")
            self.assertEqual(self.values["icons"], theme.MISSING)
            theme.restore(["accent_color", "palette", "switcher"])
        self.assertFalse(theme.history())

    def test_stale_accent_and_missing_schedule_block_changes(self):
        prefs = data.preferences()
        plan = data.build(actions.BASE, False, "#111111", prefs)
        self.values["accent_color"] = "23,24,25"
        with self.assertRaises(RuntimeError):
            data.execute(plan, False, "#111111")
        auto = data.build(actions.BASE, False, None, dict(prefs, automatic=True))
        self.assertIn("PixoraDusk.colors", auto.profile.errors)
        self.assertIn("BreezeLight.colors", auto.profile.errors)
        self.assertFalse(theme.STATE.exists())

    def test_kconfig_color_conversion_and_compensation(self):
        self.assertEqual(theme.accent_hex(theme.MISSING), "transparent")
        self.assertEqual(theme.accent_hex("1,2,3"), "#010203")
        self.assertEqual(theme.accent_hex("1,2,3,128"), "#80010203")
        for bad in ("1,2", "-1,1,1", "3,2,512"):
            with self.assertRaises(ValueError):
                theme.accent_hex(bad)
        with patch.object(theme, "run", side_effect=["", RuntimeError("failed"), ""]) as run:
            with self.assertRaises(RuntimeError):
                theme.write("accent_color", "1,2,3")
        commands = [call.args for call in run.call_args_list]
        self.assertEqual(commands[0][-2:], ("AccentColor", "1,2,3"))
        self.assertEqual(commands[1], ("plasma-apply-colorscheme", "--accent-color", "#010203"))
        self.assertEqual(commands[2][-2:], ("AccentColor", "--delete"))


class FolderTest(TemporaryHome):
    def test_colors_preserve_comments_view_settings_and_other_icons(self):
        directory = self.home / "Project with spaces"
        directory.mkdir()
        path = directory / ".directory"
        old = b"# Notes\r\n[Desktop Entry]\r\nIcon=documents\r\n[Other]\r\nIcon=view\r\n"
        path.write_bytes(old)
        path.chmod(0o640)
        for color in folders.COLORS:
            folders.change_folder(directory, color)
            icon = path.read_text().split("Icon=", 1)[1].splitlines()[0]
            self.assertEqual(Path(icon).read_bytes(), folders.icon_data(color))
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        folders.change_folder(directory, "reset")
        self.assertEqual(path.read_bytes(), old)
        folders.change_folder(directory, "mint")
        path.write_bytes(path.read_bytes() + b"[Dolphin]\nViewMode=1\n")
        folders.change_folder(directory, "reset")
        self.assertIn("ViewMode=1", path.read_text())
        self.assertIn("Icon=documents", path.read_text())
        self.assertIn("Icon=view", path.read_text())

    def test_absent_original_and_external_edits(self):
        dotfile = self.home / ".directory"
        folders.change_folder(self.home, "gold")
        self.assertTrue(dotfile.is_file())
        folders.change_folder(self.home, "reset")
        self.assertFalse(dotfile.exists())
        folders.change_folder(self.home, "mint")
        dotfile.write_text("[Desktop Entry]\nIcon=other\n")
        for key in ("blue", "reset"):
            with self.assertRaises(RuntimeError):
                folders.change_folder(self.home, key)
        self.assertIn("Icon=other", dotfile.read_text())

    def test_unsafe_metadata_is_rejected(self):
        dotfile = self.home / ".directory"
        dotfile.symlink_to(self.home / "target")
        with self.assertRaises(ValueError):
            folders.change_folder(self.home, "blue")
        self.assertFalse(dotfile.resolve().exists())
        dotfile.unlink()
        for value in ("Icon=first\nIcon=second", "[Desktop Entry]", "Icon[en]=localized"):
            dotfile.write_text("[Desktop Entry]\n" + value)
            with self.assertRaises(ValueError):
                folders.change_folder(self.home, "gold")


class PersonalUiTest(TemporaryHome):
    def setUp(self):
        super().setUp()
        try:
            from PySide6.QtWidgets import QApplication
            from PySide6.QtCore import QSettings
            import PySide6.QtQuickWidgets
        except ImportError:
            self.skipTest("The optional manager requires PySide6 and QtQuickWidgets")
        import pixora_personal as ui
        self.ui = ui
        self.app = QApplication.instance() or QApplication([])
        self.config = QSettings(str(self.home / "manager.ini"), QSettings.IniFormat)
        window = runpy.run_path(str(SCRIPTS / "theme-manager.py"))
        self.manager = window["Manager"](preview=True, settings=self.config)
        self.addCleanup(self.manager.close)
        self.dialog = ui.Personalize(self.manager)
        self.addCleanup(self.dialog.close)

    def test_preview_and_portable_settings_are_read_only(self):
        dialog = self.dialog
        dialog.profile.setCurrentIndex(3)
        dialog.set_color("#8fd3ff")
        dialog.slider.setValue(23)
        self.assertEqual(dialog.compare.position, 23)
        self.assertEqual(dialog.compare.after[1]["highlight"], "#8fd3ff")
        self.assertNotEqual(dialog.compare.before[1]["highlight"], "#8fd3ff")
        self.assertEqual(dialog.selection()["palette"], "PixoraEmber")
        dialog.automatic.setChecked(True)
        self.assertTrue(dialog.day.isEnabled())
        self.assertFalse(dialog.confirm.isEnabled())
        with patch.object(self.ui.browser, "assignments", return_value={"example.desktop": "apps/kate"}):
            values = dialog.portable()
        self.assertEqual(values["icons"], {"example.desktop": "apps/kate"})
        self.assertEqual(values["updates"], {"channel": "stable", "automatic": False})
        self.assertTrue(values["automatic"])
        self.assertFalse(theme.STATE.exists())
        self.assertFalse(theme.DATA.exists())
        self.assertFalse(data.cleanup_plan())
        self.assertFalse(self.config.allKeys())

    def test_portable_validation(self):
        with patch.object(self.ui.browser, "assignments", return_value={}):
            values = self.dialog.portable()
        for invalid in (dict(automatic=1), dict(updates={"channel": "custom", "automatic": True}),
                        dict(version="custom"), dict(components=["unknown"]), dict(folders=[1, 2, 3]),
                        dict(favorites={"a/b": ["#4d9be6", "#ffffff"]}), dict(accent="#foo"),
                        dict(language="xx"), dict(icons={"foo": None}), dict(preset={})):
            with self.assertRaises(ValueError):
                data.validate_portable(dict(values, **invalid))
        self.assertEqual(data.validate_portable(dict(values, components=[]))["components"], [])

    def test_import_needs_review_and_network_consent_without_package_install(self):
        ui = self.ui
        with patch.object(ui.browser, "assignments", return_value={}):
            incoming = dict(self.dialog.portable(), language="en", components=["icons"],
                            favorites={"Work": ["#4d9be6", "#ffffff"]},
                            updates={"channel": "development", "automatic": True})
        path = self.home / "preset.json"
        path.write_text(json.dumps(incoming))
        with patch.object(ui.QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.dialog.import_file()
        self.assertFalse(self.config.allKeys())
        self.manager.preview = False
        with patch.object(ui.Review, "exec", return_value=0):
            self.dialog.review()
        self.assertFalse(self.config.allKeys())
        with patch.object(ui.Review, "exec", return_value=1), \
             patch.object(ui.QMessageBox, "question", side_effect=[ui.QMessageBox.No, ui.QMessageBox.Yes]):
            self.dialog.review()
            self.assertFalse(self.config.allKeys())
            self.dialog.review()
        self.assertEqual(self.manager.suggested_components, ("icons",))
        self.assertTrue(self.config.value("updates/automatic", type=bool))
        self.assertEqual(self.config.value("updates/channel"), "development")
        self.assertEqual(self.config.value("language"), "en")
        self.assertEqual(self.manager.folders.settings.value("Work"), incoming["favorites"]["Work"])
        self.assertFalse(theme.DATA.exists())
        self.assertIsNone(theme.packages().selection())
