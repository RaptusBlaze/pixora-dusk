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

    def test_only_explicit_mime_replacement_backs_up_and_restores_external_rules(self):
        name, other = pkg.MIME_FILES
        path = self.data / name
        path.parent.mkdir(parents=True)
        path.write_text("original")
        # A second rule already matching the local source stays independently installed.
        shutil.copyfile(pkg.package_source(other), self.data / other)
        with patch.object(shutil, "which", return_value="tool"), patch.object(pkg.Packages, "update_mime") as refresh:
            for mode in ("update", "repair", "reinstall"):
                with self.subTest(mode=mode), self.assertRaises(RuntimeError):
                    data.apply(data.scope(("mime",), mode))
            plan = data.scope(("mime",), "replace_rules")
            self.assertEqual({i.name: i.action for i in plan.files}, {name: "replace", other: "same"})
            self.assertEqual(path.read_text(), "original")
            self.assertFalse(self.state.exists() or data.history())
            refresh.assert_not_called()
            backup = data.apply(plan)
            self.assertEqual((backup / name).read_text(), "original")
            self.assertEqual(path.read_bytes(), pkg.package_source(name).read_bytes())
            self.assertEqual(set(theme.packages().entries), {name})
            self.assertTrue(data.history()[0].protected)
            removal = data.scope(("mime",), "uninstall")
            self.assertEqual([(i.name, i.action) for i in removal.files], [(name, "restore")])
            data.apply(removal)
            self.assertEqual(refresh.call_count, 2)
        self.assertEqual(path.read_text(), "original")
        self.assertEqual((self.data / other).read_bytes(), pkg.package_source(other).read_bytes())
        self.assertFalse(theme.packages().entries)

    def test_mime_replacement_rechecks_the_original_and_never_takes_over_links(self):
        path = self.data / pkg.MIME_FILES[0]
        path.parent.mkdir(parents=True)
        path.write_text("custom")
        with patch.object(shutil, "which", return_value="tool"), patch.object(pkg.Packages, "update_mime") as refresh:
            plan = data.scope(("mime",), "replace_rules")
            path.write_text("edited after review")
            with self.assertRaises(RuntimeError):
                data.apply(plan)
            plan = data.scope(("mime",), "replace_rules")
            original = self.root / "rule.xml"
            path.rename(original)
            path.symlink_to(original)
            with self.assertRaises(RuntimeError):
                data.apply(plan)
            with self.assertRaises(RuntimeError):
                data.scope(("mime",), "replace_rules")
            refresh.assert_not_called()
        self.assertTrue(path.is_symlink())
        self.assertEqual(original.read_text(), "edited after review")
        self.assertFalse((self.data / pkg.MIME_FILES[1]).exists())
        self.assertFalse(self.state.exists() or data.history())

    def test_mime_replacement_rejects_other_groups_even_if_all_their_files_are_filtered(self):
        data.apply(self.online("1"))
        manager = theme.packages()
        pkg.save_json(manager.choice, [])
        self.assertFalse(manager.install_plan(components=("nvim",)))
        path = self.data / pkg.MIME_FILES[0]
        path.parent.mkdir(parents=True)
        path.write_text("external")
        with self.assertRaises(RuntimeError):
            data.scope(("mime", "nvim"), "replace_rules")

    def test_explicit_mime_takeover_preserves_a_managed_online_rule(self):
        source = self.root / "download"
        shutil.copytree(ROOT / "extras/mime", source / "extras/mime")
        name, other = pkg.MIME_FILES
        online = source / "extras/mime" / Path(name).name
        online.write_text("online")
        local = self.data / other
        local.parent.mkdir(parents=True)
        shutil.copyfile(pkg.package_source(other), local)
        with patch.object(shutil, "which", return_value="tool"), patch.object(pkg.Packages, "update_mime"):
            data.apply(data.scope(("mime",), "update", source, self.online("1").build))
            local.write_text("custom")
            plan = data.scope(("mime",), "replace_rules")
            self.assertEqual([i.name for i in plan.files], [other])
            data.apply(plan)
        self.assertEqual((self.data / name).read_text(), "online")
        self.assertEqual(local.read_bytes(), pkg.package_source(other).read_bytes())

    def test_batch_keeps_legacy_and_changed_selections(self):
        data.apply(self.online("1"))
        choice = theme.packages().choice
        choice.unlink()
        self.assertFalse(any(i.name in pkg.EDITOR_FILES for i in actions.build("install", batch=True).files))
        newer = self.online("2")
        plan = data.scope(("nvim",), "update", newer.source, newer.build, batch=True)
        data.apply(plan)
        self.assertFalse(choice.exists())
        self.assertEqual(self.target.read_text(), "2")
        pkg.save_json(choice, [])
        stale = data.scope(("nvim",), "update", batch=True)
        self.assertIn(data.STALE, stale.errors)
        with self.assertRaises(RuntimeError):
            data.apply(stale)
        self.assertEqual(theme.packages().selection(), ())

    def test_batch_checks_space_for_remaining_components(self):
        pkg.save_json(theme.packages().choice, ("nvim", "mime"))
        path = self.data / pkg.MIME_FILES[0]
        path.parent.mkdir(parents=True)
        path.write_text("external")
        with patch.object(shutil, "disk_usage") as usage:
            usage.return_value.free = 0
            plan = actions.build("install", batch=True)
        self.assertEqual(set(plan.skipped), {"mime"})
        self.assertIn("Nicht genügend freier Speicherplatz.", plan.errors)

    def test_batch_skips_whole_mime_group_and_rechecks_conflict_locally_and_online(self):
        keys = ("nvim", "mime")
        choice = theme.packages().choice
        pkg.save_json(choice, keys)
        original_choice = choice.stat().st_ino
        path = self.data / pkg.MIME_FILES[0]
        path.parent.mkdir(parents=True)
        path.write_text("external")
        online = self.online("3")
        shutil.copytree(ROOT / "extras/mime", online.source / "extras/mime")
        with self.assertRaises(RuntimeError):
            data.scope(("mime",), "replace_rules", online.source, online.build)
        with self.assertRaises(RuntimeError):
            data.scope(("mime",), "replace_rules", build=online.build)
        with patch.object(shutil, "which", return_value="tool"), patch.object(pkg.Packages, "update_mime") as refresh:
            self.assertTrue(actions.build("install").errors)
            self.assertTrue(data.scope(keys, "update", online.source, online.build).errors)
            for build, apply, expected in (
                    (lambda: actions.build("install", batch=True), actions.execute, pkg.package_source(pkg.NVIM)),
                    (lambda: data.scope(keys, "update", online.source, online.build, batch=True),
                     data.apply, online.source / "extras" / pkg.NVIM)):
                plan = build()
                self.assertFalse(plan.errors)
                self.assertEqual(set(plan.skipped), {"mime"})
                self.assertEqual({i.name for i in plan.files}, set(pkg.EDITOR_FILES))
                before = pkg.digest(self.target)
                path.write_text(path.read_text() + " edited")
                with self.assertRaises(RuntimeError):
                    apply(plan)
                self.assertEqual(pkg.digest(self.target), before)
                apply(build())
                self.assertEqual(self.target.read_bytes(), expected.read_bytes())
                self.assertEqual(theme.packages().selection(), keys)
                self.assertEqual(choice.stat().st_ino, original_choice)
                self.assertEqual(set(theme.packages().entries), set(pkg.EDITOR_FILES))
                self.assertFalse((self.data / pkg.MIME_FILES[1]).exists())
            refresh.assert_not_called()
        self.assertEqual(path.read_text(), "external edited edited")

    def test_batch_does_not_hide_download_errors(self):
        online = self.online("4")
        pkg.save_json(theme.packages().choice, ("nvim", "mime"))
        plan = data.scope(("nvim", "mime"), "update", online.source, online.build, batch=True)
        self.assertTrue(plan.errors)
        self.assertNotIn(data.STALE, plan.errors)
        self.assertFalse(plan.skipped)
        with self.assertRaises(RuntimeError):
            data.apply(plan)
        self.assertFalse(self.target.exists() or theme.packages().receipt.exists())

    def test_batch_keeps_personal_edits_until_individual_review(self):
        data.apply(self.online("1"))
        self.target.write_text("custom")
        newer = self.online("2")
        for plan in (actions.build("install", batch=True),
                     data.scope(("nvim",), "update", newer.source, newer.build, batch=True)):
            self.assertEqual(plan.skipped["nvim"].reason, "custom")
            self.assertFalse(plan.files)
        self.assertEqual(self.target.read_text(), "custom")
        self.assertEqual((self.data / pkg.LUALINE).read_text(), "1")
        backup = data.apply(newer)
        self.assertEqual((backup / pkg.NVIM).read_text(), "custom")
        self.assertEqual(self.target.read_text(), "2")

    def test_batch_keeps_shared_files_required_by_the_remaining_group(self):
        pkg.save_json(theme.packages().choice, ("plasma", "wallpapers", "nvim"))
        conflict = self.data / "color-schemes/PixoraDusk.colors"
        conflict.parent.mkdir(parents=True)
        conflict.symlink_to(self.root / "custom.colors")
        plan = actions.build("install", batch=True)
        self.assertEqual(set(plan.skipped), {"plasma"})
        self.assertFalse(plan.errors)
        actions.execute(plan)
        self.assertTrue(self.target.exists())
        self.assertTrue(conflict.is_symlink())
        for name in pkg.COMPONENTS["wallpapers"]:
            self.assertTrue((self.data / name).exists(), name)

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
        data.apply(data.scope(("cursors",), "update", source, first))
        plan = data.scope(("cursors",), "update", source, second)
        self.assertEqual(set(plan.versions), {asset})
        data.apply(plan)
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

    def test_local_wallpaper_version_review_stays_separate_from_kitty(self):
        first = dict(version="0.2.0", revision="a"*40, date="2026-12-20")
        # Existing identical wallpaper images are not owned by the manager.
        foreign = {n for n in pkg.COMPONENTS["wallpapers"] if n.startswith("wallpapers/")}
        for name in foreign:
            pkg.copy_item(pkg.package_source(name), self.data / name)
        data.apply(data.scope(("wallpapers",), "update", build=first))
        data.apply(data.scope(("kitty",), "update"))
        kitty = self.config / pkg.KITTY
        kitty.write_text("custom")
        owned = set(pkg.COMPONENTS["wallpapers"]) - foreign
        before = {n: (self.data / n).stat().st_ino for n in owned}
        plan = data.scope(("wallpapers",), "update")
        self.assertEqual(set(plan.versions), owned)
        self.assertTrue(all(i.action == "same" for i in plan.files))
        self.assertTrue(all(old == "0.2.0 · aaaaaaaa" for old, new in plan.versions.values()))
        batch = actions.build("install")
        self.assertEqual(batch.versions, plan.versions)
        self.assertEqual([i.name for i in batch.files if i.action == "replace"], [pkg.KITTY])
        self.assertIsNone(data.apply(plan))
        packages = theme.packages()
        self.assertTrue(all(packages.entries[n]["build"] == plan.build for n in owned))
        self.assertTrue(foreign.isdisjoint(packages.entries))
        self.assertFalse(actions.build("install").versions)
        self.assertEqual({n: (self.data / n).stat().st_ino for n in owned}, before)
        self.assertEqual(kitty.read_text(), "custom")

    def test_local_version_review_preserves_online_builds_and_modified_receipts(self):
        data.apply(data.scope(("nvim",), "update"))
        packages = theme.packages()
        online = dict(version="0.3.0", revision="c"*40, channel="stable")
        packages.entries[pkg.NVIM]["build"] = online
        packages.entries[pkg.LUALINE].pop("build")
        packages.save()
        plan = data.scope(("nvim",), "update")
        self.assertEqual(set(plan.versions), {pkg.LUALINE})
        self.assertEqual(plan.versions[pkg.LUALINE][0], "—")
        packages.entries[pkg.LUALINE]["digest"] = "previously different"
        packages.save()
        with self.assertRaises(RuntimeError):
            data.apply(plan)
        batch = actions.build("install")
        self.assertFalse(batch.versions)
        actions.execute(batch)
        self.assertEqual(theme.packages().entries, packages.entries)

    def test_record_version_does_not_opt_in_to_future_updates(self):
        data.apply(self.online("1"))
        choice = theme.packages().choice
        choice.write_text("[]")
        for value in ((), None):
            if value is None:
                choice.unlink()
            build = dict(version="0.5.0", revision=("c" if value is None else "b") * 40, channel="stable")
            plan = data.scope(("nvim",), "update", self.root / "test-1", build)
            self.assertTrue(plan.version_only)
            self.assertEqual(plan.components, value)
            data.apply(plan)
            self.assertEqual(theme.packages().selection(), value)
            self.assertEqual(theme.packages().entries[pkg.NVIM]["build"], build)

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
