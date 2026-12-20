"""Check the real widgets offscreen, without querying or changing a Plasma session."""
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
i18n = runpy.run_path(str(SCRIPTS / "pixora_i18n.py"))


class LanguageTest(unittest.TestCase):
    def test_preferred_ui_language(self):
        resolve = i18n["system_language"]
        self.assertEqual(resolve(["de-AT", "en"]), "de")
        self.assertEqual(resolve(["fr", "de_CH"]), "de")
        self.assertEqual(resolve(["en-US", "de"]), "en")
        self.assertEqual(resolve(["fr-FR"]), "en")


class ManagerUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PySide6.QtWidgets import QApplication
            from PySide6.QtCore import QSettings
            import PySide6.QtQuickWidgets
        except ImportError:
            raise unittest.SkipTest("The optional manager requires PySide6 with QtQuickWidgets")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        env = patch.dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software",
                         XDG_CONFIG_HOME=cls.tmp.name, XDG_CACHE_HOME=cls.tmp.name)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.app = QApplication.instance() or QApplication([])
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            ui = runpy.run_path(str(SCRIPTS / "theme-manager.py"))
        cls.manager = ui["Manager"]
        cls.theme = ui["theme"]
        cls.settings = QSettings(str(Path(cls.tmp.name) / "manager.ini"), QSettings.IniFormat)

    def test_kitty_tabs_show_distinct_samples(self):
        from PySide6.QtCore import QObject, QPoint, Qt
        from PySide6.QtTest import QTest
        with patch.object(self.theme, "read", return_value=self.theme.MISSING), \
             patch.object(self.theme, "history", return_value={}):
            window = self.manager(preview=True, settings=self.settings)
            self.addCleanup(window.close)
            window.show()
            window.select(6)
            self.app.processEvents()
            self.assertFalse(window.windowIcon().pixmap(32, 32).isNull())
            root = window.scene.rootObject()
            self.assertIsNotNone(root)
            shell = root.findChild(QObject, "shellPreview")
            python = root.findChild(QObject, "pythonPreview")
            self.assertTrue(shell.property("visible"))
            for tab in (1, 0, 1):
                QTest.mouseClick(window.scene, Qt.LeftButton, Qt.NoModifier, QPoint(70 + 140 * tab, 16))
                self.assertEqual(python.property("visible"), tab == 1)
                self.assertEqual(shell.property("visible"), tab == 0)
                self.assertEqual(root.property("selected"), 1)

    def test_manager_languages_and_actions(self):
        rows = [dict(id=i, screen=i, plugin=self.theme.CYCLE, panorama=True, mode=0, animate=True)
                for i in range(2)]
        with patch.object(self.theme, "desktops", return_value=rows), \
             patch.object(self.theme, "history", return_value={"screen-1": {}}), \
             patch.object(self.theme, "read", return_value="thumbnail_grid"):
            window = self.manager(settings=self.settings)
            self.addCleanup(window.close)
            window.language.setCurrentIndex(window.language.findData("de"))
            window.mode.setCurrentIndex(3)
            window.targets[1].setChecked(False)
            self.assertFalse(window.undo.isEnabled())
            self.assertEqual(window.mode.currentText(), "Abend")
            window.language.setCurrentIndex(window.language.findData("en"))
            self.assertEqual(window.mode.currentText(), "Dusk")
            self.assertEqual(window.translate("Ungültige Schrift"), "Invalid font")
            self.assertEqual(window.mode.currentData(), 3)
            self.assertFalse(window.targets[1].isChecked())
            window.targets[0].setChecked(False)
            self.assertFalse(window.apply.isEnabled())
            self.assertIn("Select at least one display", window.status.text())
            window.targets[1].setChecked(True)
            self.assertTrue(window.apply.isEnabled())
            self.assertTrue(window.undo.isEnabled())
            self.assertEqual(window.status.text(), "")
            for index, title in enumerate(("Wallpaper", "Plasma startup", "Color scheme", "Application style", "Plasma style",
                                           "Terminal profile", "Kitty color scheme", "Task switcher", "Installation")):
                window.select(index)
                self.assertEqual(window.title.text(), title)
            self.assertEqual(window.apply.text(), "Update packages")
            self.assertTrue(window.undo.isHidden())
            window.select(7)
            self.assertEqual(window.status.text(), "Active · Thumbnail grid")
            window.options[7].setCurrentIndex(0)
            window.language.setCurrentIndex(window.language.findData("de"))
            self.assertEqual(window.options[7].currentData(), "org.pixora.dusk")
            self.assertEqual(window.status.text(), "Aktiv · Vorschauraster")
            reopened = self.manager(settings=self.settings)
            self.addCleanup(reopened.close)
            self.assertEqual(reopened.language.currentData(), "de")
            self.assertEqual(reopened.apply.text(), "Übernehmen")
            self.assertEqual(reopened.translate("Ungültige Schrift"), "Ungültige Schrift")

    def test_preview_cancel_preset_and_uninstall(self):
        from PySide6.QtWidgets import QDialog, QFileDialog
        from pixora_review import Review
        import pixora_actions as actions

        root = Path(self.tmp.name)
        rows = [dict(id=i, screen=i, plugin="other", mode=0, panorama=False, animate=True)
                for i in range(3)]
        with patch.dict(os.environ, HOME=str(root), KITTY_CONFIG_DIRECTORY=str(root / "kitty"),
                        XDG_DATA_DIRS=str(root / "system")), \
             patch.multiple(self.theme, DATA=root / "data", STATE=root / "state"), \
             patch.object(self.theme, "desktops", return_value=rows), \
             patch.object(actions, "dependencies", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING):
            window = self.manager(settings=self.settings)
            self.addCleanup(window.close)
            window.targets[0].click()
            window.targets[1].click()
            window.select(2)
            window.options[2].setCurrentIndex(2)
            window.options[2].activated.emit(2)
            window.select(8)
            output = root / "preset.json"
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(output), "")):
                window.export_preset()
            saved = actions.load_preset(output)
            self.assertEqual(saved["screens"], [0, 1])
            self.assertEqual(saved["palette"], "PixoraMint")
            window.load_preset(saved)
            window.select(2)
            self.assertEqual(window.options[2].currentData(), "PixoraMint")
            with patch.object(Review, "exec", return_value=QDialog.Rejected), \
                 patch.object(actions, "execute") as execute:
                window.activate()
                execute.assert_not_called()
            self.assertFalse(self.theme.STATE.exists())
            self.assertFalse(self.theme.DATA.exists())
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                window.select(8)
                window.apply.click()
                self.assertTrue((self.theme.DATA / "konsole/PixoraDusk.profile").exists())
                with patch.object(actions, "kvantum_available", return_value=True):
                    dialog = Review(window, actions.build("all", dict(saved, widget="kvantum")))
                    self.assertTrue(dialog.confirm.isEnabled())
                    dialog.options["kitty"].click()
                    self.assertTrue(dialog.plan.preset["kitty"])
                    self.assertEqual(dialog.plan.changes["kvantum"][1], "PixoraMint")
                    self.assertNotIn("screen-2", dialog.plan.changes)
                    dialog.reject()
                window.remove.click()
                self.assertFalse(self.theme.packages().receipt.exists())
                self.assertFalse((self.theme.DATA / "konsole/PixoraDusk.profile").exists())

    def test_application_style_preview_and_undo(self):
        import pixora_actions as actions
        with patch.object(self.theme, "history", return_value={"kvantum": {}}), \
             patch.object(self.theme, "read", return_value="Fusion"), \
             patch.object(actions, "kvantum_available", return_value=False):
            window = self.manager(preview=True, settings=self.settings)
            self.addCleanup(window.close)
            window.select(3)
            self.assertFalse(window.app_style.model().item(1).isEnabled())
            self.assertFalse(window.apply.isEnabled())
            self.assertTrue(window.undo.isEnabled())
            window.app_style.setCurrentIndex(2)
            self.assertEqual(window.preset()["widget"], "Breeze")
            window.controls.slider.setValue(52)
            window.controls.reset.click()
            self.assertEqual(window.controls.slider.value(), 100)
            with patch.object(window, "review") as review:
                window.undo.click()
                review.assert_called_once_with("restore", keys=["kvantum", "widget"])
                window.activate()
                self.assertEqual(review.call_args.args[1]["widget"], "Breeze")

    def test_native_kvantum_preview(self):
        from PySide6.QtGui import QPalette
        import pixora_actions as actions
        if not actions.kvantum_available():
            self.skipTest("Qt 6 Kvantum is optional")
        with patch.object(self.theme, "history", return_value={}), \
             patch.object(self.theme, "read", return_value="Breeze"):
            window = self.manager(preview=True, settings=self.settings)
            self.addCleanup(window.close)
            home = os.environ["XDG_CONFIG_HOME"]
            window.select(3)
            window.app_style.setCurrentIndex(1)
            for i, color in enumerate(("#365982", "#854539", "#24625d")):
                window.options[2].setCurrentIndex(i)
                self.assertEqual(window.controls.panel.palette().color(QPalette.Active, QPalette.Highlight).name(), color)
                self.assertEqual(os.environ["XDG_CONFIG_HOME"], home)
            window.accent.setCurrentIndex(2)
            saved = window.preset()
            window.app_style.setCurrentIndex(0)
            window.load_preset(saved)
            window.select(3)
            self.assertEqual(window.preset()["widget"], "kvantum")
            self.assertEqual(window.controls.panel.palette().color(QPalette.Active, QPalette.Highlight).name(), "#854539")
