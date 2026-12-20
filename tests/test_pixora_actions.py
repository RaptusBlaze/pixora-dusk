"""Install real assets under a temporary HOME. Mock only KDE session operations."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pixora_actions as actions
import pixora_theme as theme
from pixora_packages import APP_ICON, CURSOR, KITTY, KVANTUM, LAUNCHER, OLD_DESKTOP_ENTRY


class ReviewTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        self.settings = {key: theme.MISSING for key in theme.KEYS}
        self.screens = [dict(id=11, screen=0, plugin="other", mode=2, panorama=False, animate=True)]
        self.preset = dict(actions.BASE, screens=[0], terminal=True, font="Monospace", kitty=True)
        self.kitty = home / "kitty"
        self.kitty.mkdir()
        self.conf = self.kitty / "kitty.conf"
        self.conf.write_text("font_size 12\n")
        original_read, original_write = theme.read, theme.write

        def write(key, value):
            if key == "kitty":
                original_write(key, value)
            else:
                self.settings[key] = value

        for mock in (
            patch.dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / "config"),
                       KITTY_CONFIG_DIRECTORY=str(self.kitty), XDG_DATA_DIRS=str(home / "system")),
            patch.object(theme, "DATA", home / "data"),
            patch.object(theme, "STATE", home / "state"),
            patch.object(theme, "read", lambda k: original_read(k) if k == "kitty" else self.settings[k]),
            patch.object(theme, "write", write),
            patch.object(theme, "desktops", lambda: [dict(d) for d in self.screens]),
            patch.object(theme, "apply_desktops", lambda rows: self.screens[0].update(rows[0])),
            patch.object(actions, "dependencies", return_value=[]),
        ):
            mock.start()
            self.addCleanup(mock.stop)

    def test_launcher_updates_only_known_icon(self):
        packages = theme.packages()
        launcher = packages.destination(LAUNCHER)
        launcher.parent.mkdir(parents=True)
        launcher.write_text(OLD_DESKTOP_ENTRY)
        packages.install_launcher()
        self.assertIn(f"Icon={APP_ICON}\n", launcher.read_text())
        self.assertNotIn(LAUNCHER, packages.entries)
        launcher.write_text(OLD_DESKTOP_ENTRY)
        packages.record_created(LAUNCHER)
        packages.install_launcher()
        self.assertEqual(next(i.action for i in packages.removal_plan() if i.name == LAUNCHER), "remove")
        custom = OLD_DESKTOP_ENTRY + "NoDisplay=true\n"
        launcher.write_text(custom)
        with self.assertRaises(RuntimeError):
            packages.install_launcher()
        self.assertEqual(launcher.read_text(), custom)

    def test_roundtrip(self):
        plan = actions.build("all", self.preset)
        self.assertFalse(theme.DATA.exists())
        self.assertFalse(theme.STATE.exists())
        self.assertEqual(self.conf.read_text(), "font_size 12\n")
        actions.execute(plan)
        theme.packages().install_launcher()
        self.assertTrue((theme.DATA / LAUNCHER).exists())
        self.assertTrue((self.home / CURSOR).is_symlink())
        self.assertTrue((theme.DATA / "icons/pixora-dark/index.theme").exists())
        self.assertEqual(self.settings["global"], "org.pixora.dusk")
        self.assertEqual(self.screens[0]["plugin"], theme.CYCLE)
        self.assertIn("Pixora Dusk", self.conf.read_text())
        self.assertFalse(actions.build("all", self.preset).changes)
        actions.execute(actions.build("remove"))
        self.assertFalse(theme.history())
        self.assertFalse(theme.packages().entries)
        self.assertEqual(self.screens[0]["plugin"], "other")
        self.assertEqual(self.conf.read_text(), "font_size 12\n")
        self.assertTrue(all(v == theme.MISSING for v in self.settings.values()))
        self.assertFalse((self.home / CURSOR).is_symlink())
        self.assertFalse(any(f.is_file() or f.is_symlink() for f in theme.DATA.rglob("*")))

    def test_application_style_defaults(self):
        for plugin, current, expected in (
            (False, theme.MISSING, "Breeze"),
            (False, "kvantum", "Breeze"),
            (False, "Fusion", None),
            (True, "Breeze", None),
            (True, "kvantum-dark", None),
            (True, "Fusion", None),
        ):
            with self.subTest(plugin=plugin, current=current), patch.object(
                    actions, "kvantum_available", return_value=plugin):
                self.settings["widget"] = current
                plan = actions.build("all", self.preset)
                self.assertNotIn("kvantum", plan.changes)
                self.assertEqual(plan.changes.get("widget"), (current, expected) if expected else None)
                self.assertNotIn(KVANTUM, [item.name for item in plan.files])

    @patch.object(actions, "kvantum_available", return_value=True)
    def test_active_kvantum_is_untouched(self, _):
        self.settings.update(widget="kvantum", kvantum="PixoraDusk")
        plan = actions.build("all")
        self.assertNotIn("widget", plan.changes)
        self.assertNotIn("kvantum", plan.changes)
        self.assertNotIn(KVANTUM, [item.name for item in plan.files])

    @patch.object(actions, "kvantum_available", return_value=True)
    def test_opt_in_and_restore_kvantum(self, _):
        self.settings.update(widget="Fusion", kvantum="Previous")
        target = theme.packages().destination(KVANTUM)
        plan = actions.build("all", dict(actions.BASE, widget="kvantum"))
        self.assertFalse(target.exists())
        self.assertEqual(plan.changes["widget"], ("Fusion", "kvantum"))
        self.assertEqual(plan.changes["kvantum"], ("Previous", "PixoraDusk"))
        actions.execute(plan)
        self.assertTrue((target / "PixoraDusk.kvconfig").is_file())
        self.assertNotIn("widget", actions.build("all").changes)
        actions.execute(actions.build("remove"))
        self.assertEqual(self.settings["widget"], "Fusion")
        self.assertEqual(self.settings["kvantum"], "Previous")
        self.assertFalse(target.exists())

    @patch.object(actions, "kvantum_available", return_value=True)
    def test_custom_kvantum_files_cannot_be_overwritten(self, _):
        target = theme.packages().destination(KVANTUM)
        target.mkdir(parents=True)
        custom = target / "PixoraDusk.svg"
        custom.write_text("custom")
        self.assertFalse(actions.build("all").errors)
        plan = actions.build("all", dict(actions.BASE, widget="kvantum"))
        self.assertIn(str(target), plan.errors)
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertEqual(custom.read_text(), "custom")

    def test_stale_preview_and_external_changes(self):
        plan = actions.build("all", self.preset)
        self.settings["palette"] = "BreezeLight"
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertFalse(theme.DATA.exists())
        actions.execute(actions.build("all", self.preset))
        self.settings["palette"] = "PixoraMint"
        plan = actions.build("remove")
        self.assertIn("palette", plan.kept)
        item = theme.DATA / "konsole/PixoraDusk.profile"
        item.write_text("external")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertTrue(theme.history())
        actions.execute(actions.build("remove"))
        self.assertEqual(item.read_text(), "external")
        self.assertEqual(self.settings["palette"], "PixoraMint")
        self.assertTrue((theme.DATA / "color-schemes/PixoraMint.colors").is_file())
        self.assertIn("palette", theme.history())

    def test_backup_legacy_and_symlinks(self):
        old = theme.DATA / "konsole/PixoraDusk.profile"
        old.parent.mkdir(parents=True)
        old.write_text("original")
        actions.execute(actions.build("install"))
        palette = theme.packages().destination(KITTY)
        outside = self.home / "important"
        outside.write_text("unrelated")
        palette.unlink()
        palette.symlink_to(outside)
        packages = theme.packages()
        packages.entries.pop(CURSOR)
        packages.save()
        actions.execute(actions.build("remove"))
        self.assertEqual(old.read_text(), "original")
        self.assertTrue(palette.is_symlink())
        self.assertTrue((self.home / CURSOR).is_symlink())
        actions.execute(actions.build("remove", legacy=True))
        self.assertFalse((self.home / CURSOR).is_symlink())
        self.assertEqual(outside.read_text(), "unrelated")

    def test_damaged_backup_keeps_installed_file(self):
        target = theme.DATA / "konsole/PixoraDusk.profile"
        target.parent.mkdir(parents=True)
        target.write_text("original")
        backup = actions.execute(actions.build("install"))
        installed = target.read_bytes()
        (backup / "konsole/PixoraDusk.profile").unlink()
        plan = actions.build("remove")
        self.assertEqual(next(item.action for item in plan.files if item.path == target), "blocked")
        actions.execute(plan)
        self.assertEqual(target.read_bytes(), installed)
        self.assertIn("konsole/PixoraDusk.profile", theme.packages().entries)

    def test_unmanaged_kitty_include_is_preserved(self):
        self.conf.write_text("include themes/Pixora Dusk.conf\n")
        actions.execute(actions.build("install"))
        actions.execute(actions.build("remove"))
        self.assertTrue(theme.packages().destination(KITTY).is_file())

    def test_linked_parent_outside_installation(self):
        outside = self.home / "other"
        outside.mkdir()
        theme.DATA.mkdir()
        (theme.DATA / "konsole").symlink_to(outside, target_is_directory=True)
        plan = actions.build("install")
        self.assertTrue(plan.errors)
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertEqual(list(outside.iterdir()), [])

    def test_preview_install_conflict(self):
        target = theme.DATA / "konsole/PixoraDusk.profile"
        target.parent.mkdir(parents=True)
        target.symlink_to(self.conf)
        plan = actions.build("install")
        self.assertTrue(plan.errors)
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertFalse(theme.STATE.exists())
        self.assertEqual(self.conf.read_text(), "font_size 12\n")

    def test_preset_schema(self):
        path = self.home / "sample.json"
        path.write_text(json.dumps(self.preset))
        self.assertEqual(actions.load_preset(path), self.preset)
        for override in (dict(version=True), dict(screens=[-1]), dict(mode=5), dict(font="foo\nbar"),
                         dict(style="../foreign"), dict(command="anything"), dict(kitty=1)):
            with self.assertRaises(ValueError):
                actions.validate({**self.preset, **override})

    @patch.object(actions, "kvantum_available", return_value=True)
    def test_independent_application_style_and_accents(self, _):
        self.settings.update(widget="Fusion", kvantum="Previous")
        for accent in ("PixoraDusk", "PixoraMint", "PixoraEmber"):
            preset = dict(actions.BASE, widget="kvantum", palette=accent)
            plan = actions.build("apply", preset, ["widget"])
            self.assertFalse(plan.errors)
            self.assertEqual(plan.changes["kvantum"][1], accent)
            self.assertEqual(len(plan.files), 1)
            self.assertNotIn("palette", plan.changes)
            actions.execute(plan)
            target = theme.packages().destination("Kvantum/" + accent)
            self.assertTrue((target / (accent + ".svg")).is_file())
            self.assertEqual(self.settings["kvantum"], accent)
            self.assertEqual(self.settings["widget"], "kvantum")
        actions.execute(actions.build("apply", dict(actions.BASE, widget="Breeze"), ["widget"]))
        self.assertEqual(self.settings["widget"], "Breeze")
        actions.execute(actions.build("restore", keys=["kvantum", "widget"]))
        self.assertEqual(self.settings["widget"], "Fusion")
        self.assertEqual(self.settings["kvantum"], "Previous")
        actions.execute(actions.build("remove"))
        self.assertFalse(theme.packages().entries)

    @patch.object(actions, "kvantum_available", return_value=False)
    def test_unavailable_explicit_kvantum_and_old_presets(self, _):
        preset = dict(actions.BASE, widget="kvantum", accent="PixoraMint")
        plan = actions.build("apply", preset, ["widget"])
        self.assertTrue(plan.errors)
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        path = self.home / "old.json"
        previous = dict(actions.BASE, version=1)
        del previous["widget"], previous["accent"]
        path.write_text(json.dumps(previous))
        self.assertEqual(actions.load_preset(path), actions.BASE)
        for override in (dict(widget="unknown"), dict(accent="../../elsewhere")):
            with self.assertRaises(ValueError):
                actions.validate({**preset, **override})
