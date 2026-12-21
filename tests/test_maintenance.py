"""Scoped transactions must not affect other components, user settings or the real desktop."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pixora_actions as actions
import pixora_maintenance_data as data
import pixora_packages as pkg
import pixora_theme as theme


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / "state"
        self.data = self.root / "share"
        self.config = self.root / "config"
        env = dict(HOME=str(self.root), XDG_DATA_HOME=str(self.data), XDG_CONFIG_HOME=str(self.config),
                   XDG_STATE_HOME=str(self.state), KITTY_CONFIG_DIRECTORY=str(self.config / "kitty"),
                   ZDOTDIR=str(self.root))
        for mock in (patch.dict(os.environ, env), patch.multiple(theme, DATA=self.data, STATE=self.state),
                     patch.object(theme, "read", return_value=theme.MISSING),
                     patch.object(theme, "desktops", return_value=[])):
            mock.start()
            self.addCleanup(mock.stop)
        self.target = self.data / pkg.NVIM

    def online(self, version):
        build = dict(version="0.4." + version, revision=version * 40, channel="stable", date="2026-12-21")
        source = self.root / ("test-" + version)
        for name in pkg.EDITOR_FILES:
            dest = source / "extras" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(version)
        return data.scope(("nvim",), "update", source, build)

    def test_progress_launcher_and_repair(self):
        steps = []
        plan = actions.build("setup", keys=("nvim",), launcher=True)
        actions.execute(plan, lambda *args: steps.append(args))
        self.assertEqual(steps[-1][0], steps[-1][1])
        self.assertIn("prepare", [s[2] for s in steps])
        self.assertEqual((self.data / pkg.LAUNCHER).read_text(), pkg.DESKTOP_ENTRY)
        self.assertTrue(all(i.action == "replace" for i in data.scope(("nvim",), "reinstall").files))
        self.target.write_text("custom")
        (self.data / pkg.LUALINE).unlink()
        plan = data.scope(("nvim",), "repair")
        self.assertEqual([i.action for i in plan.files], ["replace", "add"])
        backup = data.apply(plan, lambda *args: steps.append(args))
        self.assertIn("backup", [s[2] for s in steps])
        self.assertEqual((backup / pkg.NVIM).read_text(), "custom")
        self.assertEqual(self.target.read_bytes(), pkg.package_source(pkg.NVIM).read_bytes())
        self.assertTrue(data.history()[0].protected)
        self.assertEqual(data.history()[0].size, actions.file_size(backup))

    def test_edited_launcher_and_foreign_files(self):
        path = self.data / pkg.LAUNCHER
        path.parent.mkdir(parents=True)
        path.write_text("custom")
        self.target.parent.mkdir(parents=True)
        self.target.write_text("user")
        self.assertTrue(actions.build("setup", keys=("nvim",), launcher=True).errors)
        data.apply(data.scope(("nvim",), "repair"))
        self.assertEqual(self.target.read_text(), "user")
        self.assertEqual(path.read_text(), "custom")

    def test_bad_receipts_cannot_authorize_changes(self):
        state = theme.packages().receipt
        state.parent.mkdir(parents=True)
        for damaged in ([], {"a": []}, {"a": {"digest": "broken"}}):
            state.write_text(json.dumps(damaged))
            with self.assertRaises(ValueError):
                data.scope(("nvim",), "update")
        self.assertFalse(self.target.exists())

    def test_activation_does_not_replace_online_files_with_local_copies(self):
        source = self.root / "download"
        build = self.online("4").build
        for name in pkg.KITTY_PALETTES.values():
            path = source / "extras" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("online")
        for component in ("Kvantum", "color-schemes"):
            shutil.copytree(ROOT / "kde" / component, source / "kde" / component)
        config = source / "kde/Kvantum/PixoraDusk/PixoraDusk.kvconfig"
        config.write_text(config.read_text() + "\n# online\n")
        data.apply(data.scope(("kitty", "kvantum"), "update", source, build))
        with patch.object(actions, "kvantum_available", return_value=True), \
                patch.object(actions, "dependencies", return_value=[]):
            plan = actions.build("all", dict(actions.BASE, widget="kvantum", kitty=True))
        self.assertFalse(plan.errors)
        self.assertFalse(plan.files)
        self.assertEqual(theme.check_kitty()[1].read_text(), "online")
        (self.config / pkg.KITTY).write_text("edited")
        with self.assertRaises(RuntimeError):
            theme.check_kitty()

    def test_online_versions_and_rollback_preserve_original(self):
        self.target.parent.mkdir(parents=True)
        self.target.write_text("untouched")
        data.apply(self.online("1"))
        first = data.apply(self.online("2"))
        data.apply(self.online("3"))
        self.assertEqual(self.target.read_text(), "3")
        self.assertFalse(actions.build("install").files)
        self.assertEqual([s.protected for s in data.history()], [True, False, True])
        self.assertIn("0.4.1", data.history()[1].versions())
        data.apply(data.rollback(first))
        self.assertEqual(self.target.read_text(), "1")
        self.assertEqual(theme.packages().entries[pkg.NVIM]["build"]["version"], "0.4.1")
        data.apply(data.scope(("nvim",), "uninstall"))
        self.assertEqual(self.target.read_text(), "untouched")
        self.assertEqual(theme.packages().selection(), ())
        self.assertFalse(actions.build("install").files)

    def test_conflicts_after_review_and_invalid_backups(self):
        data.apply(self.online("1"))
        snap = data.apply(self.online("2"))
        plan = data.rollback(snap)
        self.target.write_text("edited")
        with self.assertRaises(RuntimeError):
            data.apply(plan)
        self.assertEqual(self.target.read_text(), "edited")
        (snap / pkg.NVIM).write_text("edited backup")
        self.assertFalse(data.history()[0].valid)
        with self.assertRaises(ValueError):
            data.rollback(snap)
        manifest = snap / "manifest.json"
        value = json.loads(manifest.read_text())
        value["files"]["../../outside"] = {}
        manifest.write_text(json.dumps(value))
        self.assertFalse(data.history())
        with self.assertRaises(ValueError):
            data.rollback(snap)

    def test_selection_edits_and_shared_assets(self):
        data.apply(data.scope(("plasma", "wallpapers"), "update"))
        plan = data.scope(("plasma",), "uninstall")
        self.assertIn("used", [item.action for item in plan.files])
        data.apply(plan)
        self.assertTrue((self.data / "wallpapers/PixoraDusk").is_dir())
        self.assertEqual(theme.packages().selection(), ("wallpapers",))
        plan = data.scope(("wallpapers",), "uninstall")
        data.apply(data.scope(("nvim",), "update"))
        with self.assertRaises(RuntimeError):
            data.apply(plan)
        self.assertTrue((self.data / "wallpapers/PixoraDusk").is_dir())

    def test_active_desktop_is_protected(self):
        data.apply(data.scope(("cursors",), "update"))
        with patch.object(theme, "read", side_effect=lambda k: "PixoraDusk" if k == "cursor" else theme.MISSING):
            removal = data.scope(("cursors",), "uninstall")
            self.assertTrue(removal.errors)
            with self.assertRaises(RuntimeError):
                data.apply(removal)
        self.assertTrue((self.root / pkg.CURSOR).exists())

    def test_cursor_link_does_not_keep_an_update_pending(self):
        source = self.root / "download"
        asset = "icons/PixoraDusk"
        shutil.copytree(ROOT / "kde" / asset, source / "kde" / asset, symlinks=True)
        first = dict(version="0.2.0", revision="a"*40, channel="stable", date="2026-12-20")
        second = dict(first, revision="b"*40, channel="development")
        for build in (first, second):
            data.apply(data.scope(("cursors",), "update", source, build))
        packages = theme.packages()
        self.assertEqual(packages.entries[pkg.CURSOR]["build"], first)
        self.assertEqual(list(data.installed_builds(packages, "cursors")), [second])
        self.assertTrue((self.root / pkg.CURSOR).is_symlink())

    def test_unchecked_wallpaper_still_needs_shared_files(self):
        data.apply(data.scope(("plasma", "wallpapers"), "update"))
        actions.execute(actions.build("setup", keys=("plasma",)))
        self.assertEqual(theme.packages().selection(), ("plasma",))
        data.apply(data.scope(("plasma",), "uninstall"))
        self.assertTrue((self.data / "wallpapers/PixoraDusk").is_dir())
        self.assertEqual(theme.packages().selection(), ())

    def test_unchanged_files_can_record_a_new_online_build(self):
        data.apply(self.online("1"))
        original = self.target.stat()
        second = self.online("2")
        for name in pkg.EDITOR_FILES:
            (second.source / "extras" / name).write_text("1")
        plan = data.scope(("nvim",), "update", second.source, second.build)
        self.assertEqual(set(plan.versions), set(pkg.EDITOR_FILES))
        self.assertIsNone(data.apply(plan))
        self.assertEqual(theme.packages().entries[pkg.NVIM]["build"], second.build)
        self.assertEqual(self.target.stat().st_ino, original.st_ino)

    def test_uninstall_reviews_and_removes_only_our_integrations(self):
        from pixora_personal_data import service_entries
        entries = service_entries()
        for path, content in entries.values():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        plan = actions.build("remove")
        self.assertEqual(len(plan.integrations), 2)
        foreign = entries["dolphin"][0]
        foreign.write_text("my edits")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        actions.execute(actions.build("remove"))
        self.assertFalse(entries["automatic"][0].exists())
        self.assertEqual(foreign.read_text(), "my edits")
