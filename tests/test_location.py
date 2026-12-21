"""Use tiny stand-ins for the running image and never touch the user's desktop."""
import errno
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pixora_actions as actions
import pixora_packages as pkg
import pixora_personal_data as personal
import pixora_runtime as runtime
import pixora_theme as theme


class LocationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.source = home / "Downloads/Pixora Dusk.AppImage"
        self.source.parent.mkdir()
        self.source.write_bytes(b"appimage")
        self.source.chmod(0o755)
        self.target = home / "My 100% Apps" / self.source.name
        self.menu = home / "data" / pkg.LAUNCHER
        for mock in (patch.dict(os.environ, HOME=tmp.name, XDG_CONFIG_HOME=str(home / "config")),
                     patch.multiple(theme, DATA=home / "data", STATE=home / "state"),
                     patch.multiple(runtime, IMAGE=self.source, IMAGE_STAT=self.source.stat())):
            mock.start()
            self.addCleanup(mock.stop)

    def plan(self, launcher=True):
        return actions.build("setup", keys=("nvim",), launcher=launcher, image_target=self.target)

    def test_move_and_retarget_shortcuts_on_confirmation(self):
        personal.apply_integrations(personal.integration_plan(personal.SCHEDULE, True, True))
        plan = self.plan()
        self.assertEqual(len(plan.move.shortcuts), 2)
        self.assertFalse(self.target.parent.exists())
        with patch.object(personal, "start_watcher") as watch:
            actions.execute(plan)
            watch.assert_called_once_with(replacing=True)
        self.assertFalse(self.source.exists())
        self.assertEqual(self.target.read_bytes(), b"appimage")
        self.assertEqual(runtime.IMAGE, self.target)
        self.assertIn("My 100%% Apps", self.menu.read_text())
        self.assertEqual(theme.packages().inspect(pkg.LAUNCHER).action, "same")
        for path, content in personal.service_entries().values():
            self.assertTrue(personal.managed(path, content))
            self.assertIn(b"My 100%% Apps", content)

    def test_no_shortcut_no_move(self):
        actions.execute(self.plan(False))
        self.assertTrue(self.source.exists())
        self.assertFalse(self.target.exists() or self.menu.exists())

    def test_edited_shortcut_cannot_be_stranded_after_review(self):
        personal.apply_integrations(personal.integration_plan(dolphin=True))
        plan = self.plan()
        path, data = personal.service_entries()["dolphin"]
        edited = data + b"# customized\n"
        path.write_bytes(edited)
        with self.assertRaisesRegex(ValueError, "Verknüpfung"):
            actions.execute(plan)
        self.assertEqual(path.read_bytes(), edited)
        self.assertTrue(self.source.exists())
        self.assertFalse(self.target.exists())
        actions.execute(actions.build("setup", keys=("nvim",), launcher=True))
        self.assertEqual(path.read_bytes(), edited)

    def test_move_existing_menu_without_offering_a_broken_shortcut_as_undo(self):
        actions.execute(actions.build("setup", keys=("nvim",), launcher=True))
        plan = self.plan()
        self.assertIn("relink", [item.action for item in plan.files])
        actions.execute(plan)
        self.assertEqual(self.menu.read_text(), pkg.desktop_entry())
        self.assertFalse(theme.packages().recovery_plan())

    def test_rollback_restores_integrations_and_source(self):
        personal.apply_integrations(personal.integration_plan(dolphin=True))
        plan = self.plan()
        with patch.object(pkg.Packages, "save", side_effect=OSError("test failure")):
            with self.assertRaisesRegex(OSError, "test failure"):
                actions.execute(plan)
        self.assertEqual(runtime.IMAGE, self.source)
        self.assertTrue(self.source.is_file())
        self.assertFalse(self.menu.exists() or self.target.parent.exists())
        self.assertTrue(personal.preferences()["dolphin"])

    def test_existing_or_new_destination_and_changes_to_source_are_rejected(self):
        plan = self.plan()
        self.target.parent.mkdir()
        self.target.write_bytes(b"keep")
        with self.assertRaises(ValueError):
            actions.execute(plan)
        self.assertEqual(self.target.read_bytes(), b"keep")
        self.target.unlink()
        self.target.symlink_to("missing")
        with self.assertRaises(ValueError):
            self.plan()
        self.target.unlink()
        self.source.write_bytes(b"different")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertFalse(self.menu.exists() or self.target.exists())

    def test_other_volume_migration_backs_up_checkout_shortcut_and_preserves_custom_entries(self):
        self.menu.parent.mkdir(parents=True)
        self.menu.write_text(pkg.DESKTOP_ENTRY + "NoDisplay=true\n")
        self.assertTrue(self.plan().errors)
        self.menu.write_text(pkg.DESKTOP_ENTRY)
        with patch.object(os, "link", side_effect=OSError(errno.EXDEV, "other volume")):
            actions.execute(self.plan())
        self.assertEqual(self.target.read_bytes(), b"appimage")
        self.assertTrue(os.access(self.target, os.X_OK))
        self.assertFalse(self.source.exists())
        manager = theme.packages()
        manager.remove(manager.removal_plan())
        self.assertEqual(self.menu.read_text(), pkg.DESKTOP_ENTRY)
        self.assertTrue(self.target.exists())
