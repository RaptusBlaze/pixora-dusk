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
        cls.icons_page = ui["ICONS"]
        cls.packages_page = ui["PACKAGES"]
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

    def test_setup_centers_the_mouse_without_stretching_it(self):
        from pixora_setup import Setup
        window = self.manager(preview=True, settings=self.settings)
        self.addCleanup(window.close)
        wizard = Setup(window)
        box = wizard.checks["cursors"]
        for scale in (1.0, 1.5, 2.0):
            with self.subTest(scale=scale):
                image = box.icon().pixmap(box.iconSize(), scale).toImage()
                self.assertEqual(image.size(), box.iconSize() * scale)
                columns = [x for x in range(image.width())
                           if any(image.pixelColor(x, y).alpha() for y in range(image.height()))]
                self.assertTrue(columns)
                left, right = columns[0], image.width() - 1 - columns[-1]
                self.assertGreater(min(left, right), 0)
                self.assertLessEqual(abs(left - right), 1)

    def test_manager_previews_without_native_kde_qml_modules(self):
        import pixora_preview
        with patch.object(pixora_preview, "kde_module", return_value=False), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING), \
             patch.object(self.theme, "history", return_value={}):
            window = self.manager(preview=True, settings=self.settings)
            self.addCleanup(window.close)
            window.show()
            window.mode.setCurrentIndex(3)
            self.assertEqual(window.scene.rootObject().property("phase"), 3)
            for page in (1, 2, 4, 5, 6, 7):
                with self.subTest(page=page):
                    window.select(page)
                    self.app.processEvents()
                    root = window.scene.rootObject()
                    self.assertIsNotNone(root, window.status.text())
                    self.assertEqual(root.property("page"), page)
                    self.assertFalse(root.property("nativePreview"))

    def test_setup_first_run_selection_review_and_back(self):
        from PySide6.QtCore import QSettings
        from pixora_setup import Setup
        from pixora_packages import COMPONENTS, DEFAULT_SELECTION
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, KITTY_CONFIG_DIRECTORY=tmp + "/kitty"), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING):
            settings = QSettings(tmp + "/local.ini", QSettings.IniFormat)
            window = self.manager(settings=settings)
            self.addCleanup(window.close)
            self.assertTrue(window.first_run())
            wizard = Setup(window)
            self.assertEqual(wizard.checks.keys(), COMPONENTS.keys())
            self.assertEqual({k for k, b in wizard.checks.items() if b.isChecked()}, set(DEFAULT_SELECTION))
            wizard.reset.click()
            self.assertFalse(wizard.next.isEnabled())
            wizard.checks["lazyvim"].click()
            self.assertTrue(wizard.checks["nvim"].isChecked())
            self.assertFalse(wizard.checks["nvim"].isEnabled())
            wizard.next.click()
            self.assertFalse(wizard.next.isEnabled())
            wizard.language.setCurrentIndex(1)
            self.assertIn("No LazyVim", wizard.files.topLevelItem(0).text(1))
            wizard.back.click()
            wizard.only_icons.click()
            wizard.next.click()
            self.assertTrue(wizard.next.isEnabled())
            self.assertIn("MiB", wizard.totals.text())
            self.assertEqual(wizard.files.topLevelItemCount(), 4)
            self.assertTrue(wizard.plan.launcher)
            wizard.language.setCurrentIndex(0)
            self.assertEqual(wizard.next.text(), "Installieren")
            wizard.cancel.click()
            self.assertFalse(self.theme.DATA.exists() or self.theme.STATE.exists())
            with patch.object(Setup, "exec", return_value=0):
                window.setup()
            self.assertFalse(window.first_run())
            self.assertFalse(self.theme.DATA.exists() or self.theme.STATE.exists())

    def test_setup_success_update_and_restore_through_packages(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QDialog
        from pixora_setup import Setup
        from pixora_review import Review
        from pixora_packages import NVIM
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, KITTY_CONFIG_DIRECTORY=tmp + "/kitty"), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING):
            window = self.manager(settings=QSettings(tmp + "/local.ini", QSettings.IniFormat))
            self.addCleanup(window.close)
            target = self.theme.DATA / NVIM
            target.parent.mkdir(parents=True)
            target.write_text("custom")
            window.select(self.packages_page)
            def choose(dialog):
                dialog.language.setCurrentIndex(1)
                dialog.pick(["nvim"])
                dialog.next.click()
                self.assertIn("Backup about 6 B", dialog.totals.text())
                dialog.next.click()
                self.assertEqual(dialog.pages.currentWidget(), dialog.finished_page)
                self.assertTrue(dialog.next.isHidden())
                dialog.cancel.click()
                return dialog.result()
            with patch.object(Setup, "exec", choose):
                window.setup_button.click()
            self.assertTrue(window.english)
            self.assertFalse(window.first_run())
            self.assertTrue(window.recover.isEnabled())
            self.assertFalse(window.full.isEnabled())
            self.assertNotEqual(target.read_text(), "custom")
            self.assertEqual(len(window.package_items), 2)
            wizard = Setup(window)
            self.assertEqual([k for k, b in wizard.checks.items() if b.isChecked()], ["nvim"])
            wizard.cancel.click()
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                window.apply.click()
                self.assertFalse((self.theme.DATA / "plasma").exists())
                window.recover.trigger()
            self.assertFalse(window.recover.isEnabled())
            self.assertEqual(target.read_text(), "custom")

    def test_manage_from_setup_does_not_save_selection_and_reviews_both_actions(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QDialog
        from pixora_setup import Setup
        from pixora_review import Review
        from pixora_packages import NVIM
        import pixora_actions as actions
        import pixora_maintenance as maintenance
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, KITTY_CONFIG_DIRECTORY=tmp + "/kitty"), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING):
            actions.execute(actions.build("setup", keys=("nvim",)))
            window = self.manager(settings=QSettings(tmp + "/local.ini", QSettings.IniFormat))
            self.addCleanup(window.close)

            def manage(dialog):
                dialog.pick(["icons"])
                dialog.manage.click()
                return dialog.result()

            with patch.object(Setup, "exec", manage):
                window.setup()
            self.assertEqual(window.forms.currentIndex(), self.packages_page)
            self.assertEqual(self.theme.packages().selection(), ("nvim",))
            self.assertFalse(window.deactivate.isEnabled())
            self.assertTrue(window.uninstall.isEnabled())
            with patch.object(Review, "exec", return_value=QDialog.Rejected):
                window.uninstall.click()
            self.assertTrue((self.theme.DATA / NVIM).is_file())
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                window.uninstall.click()
            self.assertFalse((self.theme.DATA / NVIM).exists())
            self.assertFalse(window.uninstall.isEnabled())
            window.saved_keys = {"screen-3", "icons", "cursor"}
            window.inventory.setCurrentItem(window.inventory.topLevelItem(0))
            self.assertTrue(window.deactivate.isEnabled())
            with patch.object(window, "review") as review:
                window.deactivate.click()
                review.assert_called_once_with("restore", keys=["icons"])
            self.assertEqual(maintenance.restore_keys("wallpapers", window.saved_keys), ["screen-3"])

    def test_package_details_and_opt_in_updates(self):
        import hashlib
        import io
        import json
        import tarfile
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QCheckBox, QDialog
        import pixora_maintenance as maintenance
        from pixora_packages import COMPONENTS, EDITOR_FILES, NVIM
        from pixora_review import Review
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, KITTY_CONFIG_DIRECTORY=tmp + "/kitty"), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING), \
             patch.object(maintenance, "fetch") as fetch:
            window = self.manager(settings=QSettings(tmp + "/local.ini", QSettings.IniFormat))
            self.addCleanup(window.close)
            self.assertFalse(fetch.called)
            window.select(self.packages_page)
            self.assertEqual(window.inventory.topLevelItemCount(), len(COMPONENTS))
            window.inventory.setCurrentItem(window.inventory.topLevelItem(list(COMPONENTS).index("nvim")))
            details = maintenance.Details(window)
            self.assertEqual(details.key, "nvim")
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                details.run("update")
            target = self.theme.DATA / NVIM
            previous = target.read_bytes()
            dialog = maintenance.Updates(window)
            self.assertEqual(dialog.target.currentData(), ("nvim",))
            self.assertFalse(dialog.download.isEnabled())
            dialog.findChild(QCheckBox).click()
            dialog.channels.setCurrentIndex(1)
            self.assertTrue(window.settings.value("updates/automatic", type=bool))
            self.assertEqual(window.settings.value("updates/channel"), "development")
            maintenance.automatic(window)
            self.assertTrue(fetch.call_args.args[1].endswith("/downloads.json"))
            body = io.BytesIO()
            with tarfile.open(fileobj=body, mode="w:gz") as archive:
                for path in ["pixora/index.theme", *("extras/" + n for n in EDITOR_FILES)]:
                    entry = tarfile.TarInfo("pixora-dusk/" + path)
                    entry.size = 3
                    archive.addfile(entry, io.BytesIO(b"new"))
            content = body.getvalue()
            data = dict(schema=1, revision="a"*40, date="2026-12-01", version="0.3.0", changes=["improved"],
                        archives={"full": dict(file="pixora-dusk.tar.gz", size=len(content),
                                               sha256=hashlib.sha256(content).hexdigest())})
            fetch.return_value = None
            dialog.check_online()
            fetch.call_args.args[3](json.dumps(data).encode(), "")
            self.assertIn("improved", dialog.notes.toPlainText())
            # The local checkout matches, but the online revision is unknown.
            status = window.inventory.currentItem().text(1)
            self.assertIn(status, ("Stand vergleichen", "Compare versions"))
            self.assertIn(status, dialog.notes.toPlainText().splitlines()[0])
            self.assertTrue(dialog.download.isEnabled())
            dialog.obtain()
            with patch.object(Review, "exec", return_value=QDialog.Rejected):
                fetch.call_args.args[3](content, "")
            self.assertEqual(target.read_bytes(), previous)
            dialog.obtain()
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                fetch.call_args.args[3](content, "")
            self.assertEqual(target.read_bytes(), b"new")
            self.assertEqual(window.groups["nvim"][1], ["0.3.0 · aaaaaaaa"])
            self.assertEqual(len(window.groups["nvim"][2]), 2)
            self.assertFalse((self.theme.DATA / "icons").exists())
            backups = maintenance.Backups(window)
            self.assertTrue(backups.restore.isEnabled())
            self.assertFalse(backups.trash.isEnabled())
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                backups.revert()
            self.assertEqual(target.read_bytes(), previous)
            self.assertEqual(backups.tree.topLevelItemCount(), 2)
            self.theme.packages().receipt.write_text("[]")
            window.select(self.packages_page)
            self.assertFalse(window.details.isEnabled())
            self.assertTrue(window.diagnostics.isEnabled())
            self.assertEqual(window.inventory.topLevelItemCount(), 0)

    def test_application_menu_entry_still_opens_setup_on_first_run(self):
        from PySide6.QtCore import QSettings
        with tempfile.TemporaryDirectory() as tmp, \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING):
            self.theme.packages().install_launcher()
            window = self.manager(settings=QSettings(tmp + "/local.ini", QSettings.IniFormat))
            self.addCleanup(window.close)
            self.assertTrue(window.first_run())

    def test_kitty_variant_preview_and_selection(self):
        with patch.object(self.theme, "read", return_value=self.theme.kitty_block("plum")), \
             patch.object(self.theme, "history", return_value={}):
            window = self.manager(preview=True, settings=self.settings)
            self.addCleanup(window.close)
            window.select(6)
            self.assertEqual(window.variant.currentData(), "plum")
            for key, accent in (("plum", "#80cec1"), ("graphite", "#87c9d5"), ("espresso", "#b3c18b")):
                window.variant.setCurrentIndex(window.variant.findData(key))
                self.assertIn(accent, window.bar_sample[0].styleSheet())
                self.assertEqual(window.preset()["variant"], key)
                window.select(8)
                self.assertFalse(window.editor.pixmap().isNull())
                window.select(6)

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
                                           "Terminal profile", "Kitty color scheme", "Task switcher",
                                           "Neovim · LazyVim", "Icons", "Installation")):
                window.select(index)
                self.assertEqual(window.title.text(), title)
            self.assertEqual(window.apply.text(), "Update locally")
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

    def test_icon_preview_cancel_apply_and_restore(self):
        from PySide6.QtWidgets import QDialog
        import pixora_actions as actions
        from pixora_review import Review

        values = {"icons": "pixora-dark"}
        with tempfile.TemporaryDirectory() as tmp, \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", lambda key: values.get(key, self.theme.MISSING)), \
             patch.object(self.theme, "write", values.__setitem__), \
             patch.object(actions, "dependencies", return_value=[]):
            window = self.manager(settings=self.settings)
            self.addCleanup(window.close)
            window.select(self.icons_page)
            self.assertIs(window.view.currentWidget(), window.folders.preview)
            self.assertTrue(all(not label.pixmap().isNull() for _, _, label in window.folders.samples))
            window.folders.drives.setCurrentIndex(window.folders.drives.findData("pixora"))
            window.folders.linked.click()
            choice = window.folders.selection()
            with patch.object(Review, "exec", return_value=QDialog.Rejected):
                window.apply.click()
            self.assertFalse(self.theme.DATA.exists())
            self.assertFalse(self.theme.STATE.exists())
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                window.apply.click()
                self.assertEqual(actions.folder_colors.selection(values["icons"]), choice)
                self.assertTrue(window.undo.isEnabled())
                window.select(8)
                window.select(self.icons_page)
                window.language.setCurrentIndex(window.language.findData("en"))
                self.assertIn("Drives Pixora", window.status.text())
                self.assertEqual(window.folders.selection(), choice)
                window.undo.click()
                self.assertEqual(values["icons"], "pixora-dark")
                self.assertFalse(window.undo.isEnabled())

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
            window.select(self.packages_page)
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
                window.select(self.packages_page)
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
                window.remove.trigger()
                self.assertFalse(self.theme.packages().receipt.exists())
                self.assertFalse((self.theme.DATA / "konsole/PixoraDusk.profile").exists())

    def test_lazyvim_extras_review_and_undo(self):
        from PySide6.QtWidgets import QDialog
        from pixora_review import Review
        from pixora_packages import LAZYVIM, NVIM
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, XDG_CONFIG_HOME=tmp), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "read", return_value=self.theme.MISSING):
            window = self.manager(settings=self.settings)
            self.addCleanup(window.close)
            window.language.setCurrentIndex(window.language.findData("en"))
            window.select(8)
            self.assertFalse(window.apply.isEnabled())
            self.assertIn("No LazyVim", window.status.text())
            config = Path(tmp) / "nvim"
            (config / "lua/config").mkdir(parents=True)
            (config / "init.lua").touch()
            (config / "lua/config/lazy.lua").write_text(
                'return {{"LazyVim/LazyVim"}, { import = "plugins" }}')
            plugin = self.theme.packages().destination(LAZYVIM)
            window.select(8)
            self.assertTrue(window.apply.isEnabled())
            self.assertFalse(window.editor.pixmap().isNull())
            with patch.object(Review, "exec", return_value=QDialog.Rejected):
                window.apply.click()
                self.assertFalse(plugin.exists())
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                window.apply.click()
                self.assertTrue(plugin.exists())
                self.assertTrue(window.undo.isEnabled())
                self.assertFalse(window.apply.isEnabled())
                window.undo.click()
                self.assertFalse(plugin.exists())
                self.assertTrue((self.theme.DATA / NVIM).is_file())
                self.assertTrue(window.apply.isEnabled())

    def test_kitty_extras_review_and_undo(self):
        from PySide6.QtCore import QObject, Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QDialog
        from pixora_review import Review
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, KITTY_CONFIG_DIRECTORY=tmp), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "run", return_value=self.theme.MISSING):
            conf = Path(tmp) / "kitty.conf"
            conf.write_text("background_opacity 0.97\n")
            window = self.manager(settings=self.settings)
            self.addCleanup(window.close)
            window.show()
            window.select(8)
            for key, option in (("kitty_nvim", "watcher pixora-nvim.py"), ("kitty_style", "cursor_trail"),
                                ("kitty_tabs", "tab_bar_style custom")):
                window.extra.setCurrentIndex(window.extra.findData(key))
                self.assertTrue(window.apply.isEnabled())
                if key == "kitty_tabs":
                    self.app.processEvents()
                    preview = window.scene.rootObject().findChild(QObject, "kittyTabsPreview")
                    self.assertEqual(preview.property("current"), 0)
                    samples = preview.property("samples").toVariant()
                    ssh = next(sample for sample in samples if sample[3].startswith("ssh "))
                    self.assertEqual(ssh[4].split()[0], "demo@nas")
                    row = preview.findChild(QObject, "kittyTabRow")
                    buttons = {b.property("text"): b for b in row.childItems()}
                    for title, mark in (("LazyVim", ""), ("api · just build", "✓"), ("web · just build", "✗")):
                        button = buttons[title]
                        self.assertEqual(button.property("marker"), mark)
                        pos = button.mapToScene(button.boundingRect().center()).toPoint()
                        QTest.mouseClick(window.scene, Qt.LeftButton, Qt.NoModifier, pos)
                        self.assertEqual(preview.property("current"), button.property("index"))
                        self.assertEqual(button.property("marker"), "")
                    self.assertEqual(window.plugin_path.toolTip(), str(Path(tmp) / "tab_bar.py"))
                with patch.object(Review, "exec", return_value=QDialog.Accepted):
                    window.apply.click()
                    self.assertIn(option, conf.read_text())
                    self.assertTrue(window.undo.isEnabled())
                    self.assertFalse(window.apply.isEnabled())
                    window.undo.click()
                    self.assertEqual(conf.read_text(), "background_opacity 0.97\n")

    def test_p10k_preview_apply_and_restore(self):
        from PySide6.QtCore import QObject
        from PySide6.QtWidgets import QDialog
        from pixora_review import Review
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, HOME=tmp, ZDOTDIR=tmp), \
             patch.multiple(self.theme, DATA=Path(tmp) / "data", STATE=Path(tmp) / "state"), \
             patch.object(self.theme, "desktops", return_value=[]), \
             patch.object(self.theme, "run", return_value=self.theme.MISSING):
            rc = Path(tmp) / ".zshrc"
            original = "source ~/.p10k-lean16.zsh\n"
            rc.write_text(original)
            window = self.manager(settings=self.settings)
            self.addCleanup(window.close)
            window.select(8)
            window.extra.setCurrentIndex(window.extra.findData("p10k"))
            self.assertTrue(window.apply.isEnabled())
            self.assertIsNotNone(window.scene.rootObject().findChild(QObject, "promptPreview"))
            self.assertEqual(window.scheme_path.toolTip(), str(rc))
            self.assertEqual(rc.read_text(), original)
            with patch.object(Review, "exec", return_value=QDialog.Accepted):
                window.apply.click()
                self.assertEqual(rc.read_text(), "source ~/.p10k-dusk.zsh\n")
                self.assertTrue(window.undo.isEnabled())
                self.assertFalse(window.apply.isEnabled())
                window.undo.click()
                self.assertEqual(rc.read_text(), original)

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
