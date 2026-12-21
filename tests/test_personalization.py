"""Color, timer, service menu and preferences tests in an isolated user directory."""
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

    def test_service_entries_quote_checkout_paths_and_keep_dolphin_argument(self):
        source = self.home / 'Pixora 100% "%f" $HOME'
        with patch.object(data, "__file__", str(source / "timer.py")), \
             patch.object(folders, "__file__", str(source / "folder.py")):
            data.apply_integrations(data.integration_plan(data.SCHEDULE, True, True))
            self.assertTrue(data.preferences()["automatic"])
            self.assertTrue(data.preferences()["dolphin"])
            services = data.service_entries()
            for key, (path, _) in services.items():
                lines = [line for line in path.read_text().splitlines() if line.startswith("Exec=")]
                self.assertTrue(lines)
                for line in lines:
                    self.assertIn(r'Pixora 100%% \\"%%f\\" \\$HOME/', line)
                    self.assertTrue(line.endswith(" %f" if key == "dolphin" else " --watch"))
            data.apply_integrations(data.cleanup_plan())
            self.assertFalse(any(path.exists() for path, _ in services.values()))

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

    def test_scheme_and_accent_leave_other_controls_untouched(self):
        scheme = theme.DATA / "color-schemes/PixoraMint.colors"
        scheme.parent.mkdir(parents=True)
        scheme.touch()
        choices = dict(palette="PixoraMint", accent="#123456")
        plan = data.build(**choices)
        self.assertFalse(plan.errors)
        self.assertEqual(set(plan.changes), {"palette", "accent_color"})
        self.assertFalse(theme.STATE.exists())
        with patch.object(theme, "write", self.values.__setitem__):
            data.execute(plan, **choices)
            self.assertEqual(self.values["palette"], "PixoraMint")
            self.assertEqual(self.values["accent_color"], "18,52,86")
            self.assertEqual(self.values["switcher"], theme.MISSING)
            self.assertEqual(self.values["icons"], theme.MISSING)
            theme.restore(["accent_color", "palette"])
        self.assertFalse(theme.history())

    def test_dolphin_and_accent_never_restart_schedule_or_change_scheme(self):
        data.apply_integrations(data.integration_plan(data.SCHEDULE, True))
        self.values["palette"] = "Custom"
        with patch.object(theme, "write", self.values.__setitem__):
            for choices in (dict(dolphin=True), dict(accent="#123456"), dict(dolphin=False)):
                plan = data.build(**choices)
                self.assertFalse(plan.errors)
                self.assertNotIn("palette", plan.changes)
                data.execute(plan, **choices)
                self.assertTrue(data.preferences()["automatic"])
                self.assertEqual(self.values["palette"], "Custom")
        data.start_watcher.assert_not_called()

    def test_stale_accent_and_missing_schedule_block_changes(self):
        prefs = data.preferences()
        plan = data.build(accent="#111111")
        self.values["accent_color"] = "23,24,25"
        with self.assertRaises(RuntimeError):
            data.execute(plan, accent="#111111")
        auto = data.build(**dict(prefs, automatic=True))
        self.assertIn("PixoraDusk.colors", auto.errors)
        self.assertIn("BreezeLight.colors", auto.errors)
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
        self.config_files = ui.Configuration(self.manager)

    def test_preview_and_portable_settings_are_read_only(self):
        self.values["palette"] = "PixoraDusk"
        self.manager.select(2)
        base = self.manager.preset()
        colors = self.manager.colors
        self.assertTrue(colors.comparison.isHidden())
        colors.scheme.setCurrentIndex(1)
        colors.swatches["#8fd3ff"].click()
        colors.slider.setValue(23)
        self.assertFalse(colors.comparison.isHidden())
        scene = self.manager.scene.rootObject()
        self.assertEqual(scene.property("comparePosition"), 0.23)
        self.assertEqual(scene.property("paletteData")["highlight"], "#8fd3ff")
        self.assertNotEqual(scene.property("beforePalette")["highlight"], "#8fd3ff")
        self.assertEqual(self.manager.preset(), dict(base, palette="PixoraEmber"))
        self.manager.apply.click()
        schedule = self.ui.Schedule(self.manager)
        self.addCleanup(schedule.close)
        schedule.automatic.setChecked(True)
        self.assertTrue(schedule.day.isEnabled())
        self.assertFalse(schedule.confirm.isEnabled())
        with patch.object(self.ui.browser, "assignments", return_value={"example.desktop": "apps/kate"}):
            values = self.config_files.portable()
        self.assertEqual(values["icons"], {"example.desktop": "apps/kate"})
        self.assertEqual(values["updates"], {"channel": "stable", "automatic": False})
        self.assertFalse(values["automatic"])
        self.assertEqual(values["accent"], "#8fd3ff")
        self.assertFalse(theme.STATE.exists())
        self.assertFalse(theme.DATA.exists())
        self.assertFalse(data.cleanup_plan())
        self.assertFalse(self.config.allKeys())

    def test_portable_validation(self):
        with patch.object(self.ui.browser, "assignments", return_value={}):
            values = self.config_files.portable()
        for invalid in (dict(automatic=1), dict(updates={"channel": "custom", "automatic": True}),
                        dict(version="custom"), dict(components=["unknown"]), dict(folders=[1, 2, 3]),
                        dict(favorites={"a/b": ["#4d9be6", "#ffffff"]}), dict(accent="#foo"),
                        dict(language="xx"), dict(icons={"foo": None}), dict(preset={})):
            with self.assertRaises(ValueError):
                data.validate_portable(dict(values, **invalid))
        self.assertEqual(data.validate_portable(dict(values, components=[]))["components"], [])

    def test_folder_presets_stay_read_only_through_preview_toggles(self):
        self.manager.select(9)
        panel = self.manager.folders
        panel.original.click()
        panel.original.click()
        self.assertFalse(panel.save_button.isEnabled())
        with patch("folder_panel.QInputDialog.getText", return_value=("Work", True)) as prompt:
            panel.save()
            prompt.assert_not_called()
        self.assertFalse(panel.settings.allKeys())
        self.assertFalse(theme.STATE.exists())

    def test_translated_built_in_folder_name_cannot_break_portable_export(self):
        self.manager.preview = False
        self.manager.language.setCurrentIndex(self.manager.language.findData("en"))
        self.manager.select(9)
        panel = self.manager.folders
        name = next(iter(self.ui.folder_colors.PRESETS))
        with patch("folder_panel.QInputDialog.getText", return_value=(name, True)), \
             patch("folder_panel.QMessageBox.warning") as warning:
            panel.save_button.click()
            warning.assert_called_once()
        self.assertFalse(panel.settings.allKeys())

    def test_one_configuration_menu_loads_legacy_and_full_files(self):
        manager = self.manager
        manager.preview = False
        menu = manager.presets.menu()
        load = next(action for action in menu.actions() if action.text() == "Konfiguration laden …")
        export = next(action for action in menu.actions() if action.text() == "Konfiguration exportieren …")
        path = self.home / "design.json"
        preset = dict(actions.BASE, version=1, mode=3, animate=False, palette="PixoraMint", switcher="thumbnail_grid")
        for key in ("widget", "accent", "variant"):
            del preset[key]
        path.write_text(json.dumps(preset))
        with patch.object(self.ui.QFileDialog, "getOpenFileName", return_value=(str(path), "")), \
             patch.object(self.ui.QFileDialog, "getSaveFileName", return_value=(str(path), "")), \
             patch.object(self.ui.browser, "assignments", return_value={}), \
             patch.object(self.ui.Review, "exec", return_value=0) as review:
            load.trigger()
            review.assert_not_called()
            self.assertEqual(manager.preset()["mode"], 3)
            self.assertFalse(manager.animate.isChecked())
            self.assertEqual(manager.preset()["palette"], "PixoraMint")
            self.assertEqual(manager.preset()["switcher"], "thumbnail_grid")
            export.trigger()
            self.assertEqual(data.load_configuration(path)["preset"], manager.preset())
            load.trigger()
            review.assert_called_once()
        self.assertFalse(theme.DATA.exists() or theme.STATE.exists())

    def test_schedule_and_dolphin_buttons_review_separately(self):
        manager = self.manager
        manager.preview = False
        manager.select(2)
        self.assertFalse(manager.schedule.isHidden())
        self.assertTrue(manager.dolphin.isHidden())
        for scheme in ("BreezeLight", "PixoraDusk"):
            path = theme.DATA / f"color-schemes/{scheme}.colors"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        dialog = self.ui.Schedule(manager)
        self.addCleanup(dialog.close)
        self.assertFalse(dialog.confirm.isEnabled())
        dialog.automatic.click()
        dialog.night.setTime(dialog.day.time())
        self.assertFalse(dialog.confirm.isEnabled())
        dialog.night.setTime(self.ui.QTime(22, 30))
        self.assertTrue(dialog.confirm.isEnabled())
        with patch.object(theme, "write", self.values.__setitem__), \
             patch.object(self.ui.Review, "exec", side_effect=[0, 1, 0, 1, 1]):
            dialog.confirm.click()
            self.assertFalse(theme.STATE.exists())
            dialog.confirm.click()
            self.assertTrue(data.preferences()["automatic"])
            self.assertEqual(data.preferences()["schedule"]["night"], "22:30")
            manager.select(9)
            self.assertFalse(manager.dolphin.isHidden())
            self.assertTrue(manager.schedule.isHidden())
            manager.dolphin.click()
            self.assertFalse(data.preferences()["dolphin"])
            manager.dolphin.click()
            self.assertTrue(data.preferences()["dolphin"])
            manager.dolphin.click()
            self.assertFalse(data.preferences()["dolphin"])
        self.assertEqual(self.values["icons"], theme.MISSING)
        self.assertTrue(data.preferences()["automatic"])
        data.start_watcher.assert_called_once()

    def test_colors_do_not_change_wallpaper_or_switcher_and_restore_individually(self):
        manager = self.manager
        manager.preview = False
        self.values.update(palette="PixoraDusk", switcher="thumbnail_grid")
        path = theme.DATA / "color-schemes/PixoraMint.colors"
        path.parent.mkdir(parents=True)
        path.touch()
        manager.select(2)
        self.assertFalse(manager.apply.isEnabled())
        manager.colors.scheme.setCurrentIndex(2)
        manager.colors.scheme.activated.emit(2)
        manager.colors.swatches["#fbb954"].click()
        self.assertTrue(manager.apply.isEnabled())
        with patch.object(theme, "write", self.values.__setitem__), \
             patch.object(theme, "wallpaper") as wallpaper, \
             patch.object(self.ui.Review, "exec", side_effect=[0, 1, 1, 1]):
            manager.apply.click()
            self.assertFalse(theme.STATE.exists())
            manager.apply.click()
            self.assertEqual(self.values["palette"], "PixoraMint")
            self.assertEqual(self.values["accent_color"], "251,185,84")
            self.assertEqual(self.values["switcher"], "thumbnail_grid")
            self.assertFalse(manager.apply.isEnabled())
            manager.undo.menu().actions()[1].trigger()
            self.assertEqual(self.values["palette"], "PixoraMint")
            self.assertEqual(self.values["accent_color"], theme.MISSING)
            self.assertIsNone(manager.undo.menu())
            manager.undo.click()
            self.assertEqual(self.values["palette"], "PixoraDusk")
            wallpaper.assert_not_called()
        self.assertEqual(theme.history(), {})

    def test_import_needs_review_and_network_consent_without_package_install(self):
        ui = self.ui
        with patch.object(ui.browser, "assignments", return_value={}):
            incoming = dict(self.config_files.portable(), language="en", components=["icons"],
                            favorites={"Work": ["#4d9be6", "#ffffff"]},
                            updates={"channel": "development", "automatic": True})
        path = self.home / "preset.json"
        path.write_text(json.dumps(incoming))
        self.manager.preview = False
        with patch.object(ui.QFileDialog, "getOpenFileName", return_value=(str(path), "")), \
             patch.object(ui.Review, "exec", return_value=0):
            self.config_files.import_file()
        self.assertFalse(self.config.allKeys())
        with patch.object(ui.Review, "exec", return_value=1), \
             patch.object(ui.QMessageBox, "question", side_effect=[ui.QMessageBox.No, ui.QMessageBox.Yes]):
            self.config_files.review()
            self.assertFalse(self.config.allKeys())
            self.config_files.review()
        self.assertEqual(self.manager.suggested_components, ("icons",))
        self.assertTrue(self.config.value("updates/automatic", type=bool))
        self.assertEqual(self.config.value("updates/channel"), "development")
        self.assertEqual(self.config.value("language"), "en")
        self.assertEqual(self.manager.folders.settings.value("Work"), incoming["favorites"]["Work"])
        self.assertFalse(theme.DATA.exists())
        self.assertIsNone(theme.packages().selection())
