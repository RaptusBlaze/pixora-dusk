"""Install selected components under an isolated home, with no live Plasma session."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pixora_actions as actions
import pixora_packages as packages
import pixora_theme as theme


class SetupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.config = self.home / "config"
        self.data = self.home / "data"
        self.state = self.home / "state/pixora"
        self.env = dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.config), XDG_DATA_HOME=str(self.data),
                        XDG_STATE_HOME=str(self.state.parent), XDG_DATA_DIRS=str(self.home / "system"),
                        KITTY_CONFIG_DIRECTORY=str(self.config / "kitty"), ZDOTDIR=str(self.home))
        for mock in (patch.dict(os.environ, self.env), patch.multiple(theme, DATA=self.data, STATE=self.state)):
            mock.start()
            self.addCleanup(mock.stop)

    def cli(self, *args, check=True):
        return subprocess.run([ROOT / "scripts/install-global-theme.sh", *args], env=os.environ,
                              capture_output=True, text=True, check=check)

    def setup_components(self, *keys):
        return actions.execute(actions.build("setup", keys=keys))

    def test_portable_manager_copies_icons_and_tracks_the_launcher_icon(self):
        image = self.home / "Pixora 100%.AppImage"
        with patch.object(packages.runtime, "IMAGE", image):
            self.assertEqual(packages.desktop_exec("ignored"), f'"{self.home}/Pixora 100%%.AppImage"')
            manager = theme.packages()
            # Activation without a previous wizard selection can also add themes.
            with patch.dict(os.environ, XDG_DATA_DIRS=str(self.home / "system")):
                files = manager.install_plan(icons=True, extras=False)
            icons = [item for item in files if item.name in packages.ICON_FILES]
            self.assertEqual(len(icons), 3)
            self.assertTrue(all(item.new for item in icons))
            manager.install(icons)
            self.assertFalse(any(item.path.is_symlink() for item in icons))
            manager.install_launcher()
            logo = self.data / packages.LAUNCHER_ICON
            self.assertEqual(logo.read_bytes(), packages.APP_ICON.read_bytes())
            logo.write_text("custom")
            self.assertEqual(manager.inspect(packages.LAUNCHER_ICON).action, "blocked")
            manager.remove(manager.removal_plan())
            self.assertEqual(logo.read_text(), "custom")
            self.assertFalse((self.data / packages.LAUNCHER).exists())

    def test_icon_only_copies_and_filters_activation_and_updates(self):
        plan = actions.build("setup", keys=["icons"])
        self.assertFalse(plan.errors)
        self.assertFalse(self.data.exists() or self.state.exists())
        self.assertGreater(plan.install_bytes, 1000000)
        self.assertEqual(plan.backup_bytes, 0)
        actions.execute(plan)
        self.assertEqual({p.name for p in self.data.iterdir()}, {"icons"})
        for name in packages.ICONS:
            root = self.data / "icons" / name
            self.assertFalse(root.is_symlink())
            self.assertEqual(packages.digest(root), packages.digest(ROOT / name))
        self.assertTrue((self.data / "icons/pixora-dark/scalable/apps/kate.svg").is_file())
        self.assertFalse(self.config.exists())
        self.assertEqual(theme.packages().selection(), ("icons",))
        self.assertEqual({i.name for i in actions.build("install").files}, set(packages.ICON_FILES))
        with patch.object(actions, "dependencies", return_value=[]), \
             patch.object(theme, "read", return_value="breeze"), \
             patch.object(theme, "desktops", side_effect=AssertionError):
            plan = actions.build("all", dict(actions.BASE, screens=[0], kitty=True, terminal=True))
            self.assertEqual(plan.changes, {"icons": ("breeze", "pixora-dark")})
            self.assertFalse(plan.errors)
        self.assertNotIn("plasma/", self.cli("--update", "--dry-run").stdout)

    def test_partial_overrides_block_and_existing_checkout_links_survive(self):
        dark = self.data / "icons/pixora-dark"
        dark.mkdir(parents=True)
        marker = dark / "custom.svg"
        marker.write_text("custom")
        plan = actions.build("setup", keys=["icons"])
        self.assertIn(str(dark), plan.errors)
        item = next(i for i in plan.files if i.path == dark)
        self.assertEqual((item.action, item.reason), ("blocked", "overlay"))
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertEqual(marker.read_text(), "custom")
        self.assertFalse(self.state.exists())
        dark.rename(self.home / "saved")
        dark.symlink_to(ROOT / dark.name)
        self.setup_components("icons")
        self.assertTrue(dark.is_symlink())
        self.assertNotIn("icons/pixora-dark", theme.packages().entries)

    def test_incomplete_managed_theme_is_not_an_overlay(self):
        manager = theme.packages()
        name = "icons/pixora-dark"
        path = manager.destination(name)
        path.mkdir(parents=True)
        index = path / "index.theme"
        index.write_text("[Icon Theme]")
        manager.record_created(name)
        index.unlink()
        item = manager.inspect(name, copy_icon=True)
        self.assertEqual((item.action, item.reason), ("blocked", "incomplete_theme"))

    def test_blocked_components_include_shared_assets_and_dependents(self):
        manager = theme.packages()
        keys = ("plasma", "wallpapers", "kitty", "nvim", "lazyvim")
        for name, blocked in (("wallpapers/PixoraDusk", ("plasma", "wallpapers")),
                              (packages.NVIM, ("nvim", "lazyvim")),
                              (packages.LAZYVIM, ("lazyvim",))):
            with self.subTest(asset=name):
                path = manager.destination(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(self.home / "other")
                items = manager.install_plan(components=keys)
                self.assertEqual(packages.blocked_components(keys, items), blocked)
                self.assertFalse(packages.blocked_components(("kitty",), items))
                path.unlink()
        self.assertFalse(packages.blocked_components(keys, manager.install_plan(components=keys)))

    def test_independent_groups_and_shared_assets(self):
        self.setup_components("plasma", "wallpapers", "kitty")
        self.assertEqual(theme.packages().selection(), ("plasma", "wallpapers", "kitty"))
        names = [item.name for item in actions.build("install").files]
        self.assertEqual(names.count("wallpapers/PixoraDusk"), 1)
        self.assertTrue((self.data / "plasma/desktoptheme/pixora-dusk/colors").is_file())
        self.assertFalse((self.data / "icons").exists())
        self.assertFalse((self.data / "ksysguard").exists())
        self.assertTrue((self.config / packages.KITTY).is_file())
        self.assertFalse((self.config / "kitty/kitty.conf").exists())
        self.assertFalse((self.data / "nvim").exists())
        self.setup_components("frames", "cursors", "widgets", "konsole", "kvantum", "p10k")
        self.assertTrue((self.config / "Kvantum/PixoraMint/PixoraMint.svg").is_file())
        self.assertTrue((self.home / ".p10k-dusk.zsh").is_file())
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertTrue((self.home / packages.CURSOR / "index.theme").is_file())
        self.assertTrue((self.data / "plasma/plasmoids/org.pixora.dashboard/metadata.json").is_file())
        self.assertTrue((self.data / "kwin/effects/pixorafocus/metadata.json").is_file())
        self.assertTrue((self.config / packages.KITTY).exists())
        self.assertNotIn(packages.KITTY, {i.name for i in actions.build("install").files})

    def test_uninstall_preserves_base_of_an_edited_dark_theme(self):
        self.setup_components("icons")
        dark = self.data / "icons/pixora-dark"
        (dark / "custom").write_text("edited")
        owner = theme.packages()
        owner.remove(owner.removal_plan())
        self.assertTrue((dark / "scalable/apps/kate.svg").is_file())
        self.assertFalse((self.data / "icons/pixora-accent").exists())

    def test_cursor_compatibility_directory_already_links_to_xdg_icons(self):
        icons = self.data / "icons"
        icons.mkdir(parents=True)
        link = self.home / ".icons"
        link.symlink_to(icons)
        self.setup_components("cursors")
        installed = self.home / packages.CURSOR
        self.assertTrue((installed / "index.theme").is_file())
        self.assertFalse(installed.is_symlink())
        self.assertNotIn(packages.CURSOR, theme.packages().entries)
        self.assertFalse(actions.build("install").errors)
        actions.execute(actions.build("setup", keys=["cursors"], mode="reinstall"))
        owner = theme.packages()
        owner.remove(owner.removal_plan(legacy=True))
        self.assertFalse(installed.exists())
        self.assertEqual(link.readlink(), icons)

    def test_install_manager_relocates_only_an_intact_managed_entry(self):
        launcher = self.data / packages.LAUNCHER
        subprocess.run([ROOT / "scripts/install-manager.sh"], check=True)
        checkout = self.home / 'Pixora 100% "Dawn" $HOME'
        shutil.copytree(ROOT / "scripts", checkout / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("CHANGELOG.md", "favicon.svg"):
            shutil.copyfile(ROOT / name, checkout / name)
        subprocess.run([checkout / "scripts/install-manager.sh"], check=True)
        self.assertIn(f"Icon={checkout}/favicon.svg\n", launcher.read_text())
        self.assertIn(r'Pixora 100%% \\"Dawn\\" \\$HOME/scripts/theme-manager.py"', launcher.read_text())
        self.assertEqual(theme.packages().entries[packages.LAUNCHER]["digest"], packages.digest(launcher))
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", launcher], check=True)
        edited = launcher.read_text() + "NoDisplay=true\n"
        launcher.write_text(edited)
        result = subprocess.run([ROOT / "scripts/install-manager.sh"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(launcher.read_text(), edited)

    def test_unused_p10k_copy_can_be_removed_without_a_shell_config(self):
        self.setup_components("p10k")
        with patch.object(theme, "desktops", return_value=[]), \
             patch.object(theme, "read", return_value=theme.MISSING):
            actions.execute(actions.build("remove"))
        self.assertFalse((self.home / ".p10k-dusk.zsh").exists())

    def test_checkout_inside_destination_is_blocked(self):
        dest = self.data / "icons/pixora"
        with patch.object(packages, "ROOT", dest / "repo"):
            item = theme.packages().inspect("icons/pixora", copy_icon=True)
            self.assertEqual((item.action, item.reason), ("blocked", "location"))

    def test_lazyvim_requires_layout_and_selects_neovim(self):
        plan = actions.build("setup", keys=["lazyvim"])
        self.assertEqual(plan.components, ("nvim", "lazyvim"))
        self.assertTrue(plan.errors)
        config = self.config / "nvim"
        (config / "lua/config").mkdir(parents=True)
        (config / "init.lua").touch()
        (config / "lua/config/lazy.lua").write_text('return {"LazyVim/LazyVim", {import="plugins"}}')
        self.setup_components("lazyvim")
        self.assertTrue(theme.packages().destination(packages.LAZYVIM).is_file())
        self.assertTrue((self.data / packages.NVIM).is_file())
        self.assertFalse((self.data / "plasma").exists())

    def test_matching_external_mime_rules_stay_unmanaged(self):
        originals = {}
        for name in packages.MIME_FILES:
            path = self.data / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(packages.package_source(name), path)
            originals[path] = path.stat().st_ino, path.read_bytes()
        with patch.object(shutil, "which", return_value=None), \
             patch.object(packages.Packages, "update_mime") as refresh:
            for mode in ("update", "repair", "reinstall"):
                with self.subTest(mode=mode):
                    plan = actions.build("setup", keys=["mime"], mode=mode)
                    self.assertFalse(plan.errors)
                    self.assertEqual({i.name: i.action for i in plan.files},
                                     dict.fromkeys(packages.MIME_FILES, "same"))
                    self.assertIsNone(actions.execute(plan))
                    self.assertFalse(theme.packages().entries)
            manager = theme.packages()
            manager.remove(manager.removal_plan(legacy=True))
            refresh.assert_not_called()
        for path, original in originals.items():
            self.assertEqual((path.stat().st_ino, path.read_bytes()), original)

    def test_mime_rule_conflicts_protect_links_edits_and_foreign_files(self):
        manager = theme.packages()
        name = packages.MIME_FILES[0]
        path = manager.destination(name)
        path.parent.mkdir(parents=True)

        def assert_blocked(reason):
            item = manager.inspect(name)
            self.assertEqual((item.action, item.reason), ("blocked", reason))

        path.symlink_to(packages.package_source(name))
        assert_blocked("link")
        path.unlink()
        path.mkdir()
        assert_blocked("occupied")
        path.rmdir()
        path.write_text("local rule")
        assert_blocked("external")
        manager.record_created(name)
        # An edit remains protected even if the new content matches the source.
        path.write_bytes(packages.package_source(name).read_bytes())
        for mode in ("update", "repair", "reinstall"):
            plan = actions.build("setup", keys=["mime"], mode=mode)
            item = next(i for i in plan.files if i.path == path)
            self.assertEqual((item.action, item.reason), ("blocked", "edited"))
            with self.assertRaises(RuntimeError):
                actions.execute(plan)
        self.assertFalse((self.data / packages.MIME_FILES[1]).exists())

    def test_external_mime_match_is_specific_to_the_selected_source(self):
        manager = theme.packages()
        name = packages.MIME_FILES[0]
        path = manager.destination(name)
        path.parent.mkdir(parents=True)
        shutil.copyfile(packages.package_source(name), path)
        self.assertEqual(manager.inspect(name).action, "same")
        manager.source = self.home / "download"
        self.assertEqual(manager.inspect(name).reason, "source")
        source = manager.asset(name)
        source.parent.mkdir(parents=True)
        source.write_text("different online rule")
        item = manager.inspect(name)
        self.assertEqual((item.action, item.reason), ("blocked", "external"))
        with self.assertRaises(RuntimeError):
            manager.install([item], update=True)
        self.assertEqual(path.read_bytes(), packages.package_source(name).read_bytes())
        self.assertFalse(self.state.exists())

    def test_mime_rebuild_and_failure_rollback(self):
        with patch.object(shutil, "which", return_value=None):
            self.assertIn("update-mime-database", actions.build("setup", keys=["mime"]).errors)
        with patch.object(shutil, "which", return_value="tool"), \
             patch.object(packages.Packages, "update_mime", side_effect=[RuntimeError("fail"), None]) as refresh:
            with self.assertRaisesRegex(RuntimeError, "fail"):
                self.setup_components("mime", "nvim")
            self.assertEqual(refresh.call_count, 2)
            self.assertFalse(self.state.exists())
            self.assertFalse(any(f.is_file() for f in self.data.rglob("*")))
        with patch.object(shutil, "which", return_value="tool"), \
             patch.object(packages.Packages, "update_mime") as refresh:
            self.setup_components("mime")
            for name in packages.MIME_FILES:
                self.assertEqual((self.data / name).read_bytes(), packages.package_source(name).read_bytes())
            self.setup_components("mime")
            self.assertEqual(refresh.call_count, 1)
            owner = theme.packages()
            owner.remove(owner.removal_plan())
            self.assertEqual(refresh.call_count, 2)
            self.assertFalse((self.data / packages.MIME_FILES[0]).exists())

    def test_storage_and_invalid_selection(self):
        with patch.object(shutil, "disk_usage") as usage:
            usage.return_value.free = 1
            plan = actions.build("setup", keys=["frames"])
            self.assertTrue(plan.errors)
            with self.assertRaises(RuntimeError):
                actions.execute(plan)
        for choice in ([], ["../../outside"], [None], ["nvim", 42]):
            with self.assertRaises(ValueError):
                actions.build("setup", keys=choice)
        self.assertFalse(self.data.exists() or self.state.exists())

    def test_stale_preview_and_saved_choice(self):
        plan = actions.build("setup", keys=["nvim"])
        self.setup_components("konsole")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertFalse((self.data / packages.NVIM).exists())
        theme.packages().choice.write_text(json.dumps(["unknown"]))
        with self.assertRaises(ValueError):
            actions.build("install")
        self.assertNotEqual(self.cli("--update", check=False).returncode, 0)

    def test_cli_roundtrip_and_recovery_of_local_files(self):
        profile = self.data / "konsole/PixoraDusk.profile"
        profile.parent.mkdir(parents=True)
        profile.write_text("custom")
        self.cli("--components", "konsole", "--dry-run")
        self.assertFalse(self.state.exists())
        self.assertNotEqual(self.cli("--components", "konsole", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(actions.build("setup", keys=["konsole"]).backup_bytes, 6)
        self.cli("--components", "konsole", "--update")
        self.assertFalse((self.data / "plasma").exists())
        self.assertEqual(theme.packages().selection(), ("konsole",))
        self.assertIn("recover", self.cli("--restore-backup", "--dry-run").stdout)
        self.assertNotEqual(profile.read_text(), "custom")
        self.cli("--restore-backup")
        self.assertEqual(profile.read_text(), "custom")
        self.assertNotIn("konsole/PixoraDusk.profile", theme.packages().entries)
        self.assertFalse(actions.build("recover").files)

    def test_kde_only_replaces_the_selection_and_persists_on_updates(self):
        self.setup_components("nvim")
        self.cli("--kde-only")
        self.assertEqual(theme.packages().selection(), tuple(packages.KDE_GROUPS))
        listing = self.cli("--update", "--dry-run").stdout
        self.assertIn("konsole/PixoraDusk.profile", listing)
        self.assertNotIn("nvim/", listing)
        self.assertNotIn("icons/pixora", listing)
        self.assertTrue((self.data / packages.NVIM).exists())

    def test_recovery_rechecks_snapshot_and_backup(self):
        source = self.data / packages.NVIM
        source.parent.mkdir(parents=True)
        source.write_text("personal")
        backup = self.setup_components("nvim")
        plan = actions.build("recover")
        installed = source.read_bytes()
        source.write_text("edited")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertTrue(actions.build("recover").errors)
        source.write_bytes(installed)
        (backup / packages.NVIM).write_text("damaged")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertEqual(source.read_bytes(), installed)

    def test_last_update_and_original_uninstall_backup_are_distinct(self):
        path = self.data / packages.NVIM
        path.parent.mkdir(parents=True)
        path.write_text("original")
        self.setup_components("nvim")
        first = path.read_bytes()
        upgraded = self.home / "upgraded"
        upgraded.write_text("upgrade")
        source = packages.package_source
        with patch.object(packages, "package_source", lambda n: upgraded if n == packages.NVIM else source(n)):
            actions.execute(actions.build("install"))
        self.assertEqual(path.read_text(), "upgrade")
        actions.execute(actions.build("recover"))
        self.assertEqual(path.read_bytes(), first)
        owner = theme.packages()
        owner.remove(owner.removal_plan())
        self.assertEqual(path.read_text(), "original")

    def test_failed_swap_or_state_save_reverts_files_and_selection(self):
        self.setup_components("kitty")
        old_receipt = theme.packages().receipt.read_bytes()
        profile = self.data / "konsole/PixoraDusk.profile"
        profile.parent.mkdir(parents=True)
        profile.write_text("original")
        rename = Path.rename
        def fail_second(stage, dest):
            if stage.name == "new" and dest == profile:
                raise OSError("swap")
            return rename(stage, dest)
        write = packages.save_json
        def fail_choice(path, data):
            if path.name == "components.json":
                raise OSError("save")
            write(path, data)
        for mock in (patch.object(Path, "rename", fail_second), patch.object(packages, "save_json", fail_choice)):
            with mock, self.assertRaises(OSError):
                self.setup_components("konsole", "nvim")
            self.assertEqual(profile.read_text(), "original")
            self.assertFalse((profile.parent / "PixoraDusk.colorscheme").exists())
            self.assertFalse((self.data / packages.NVIM).exists())
            self.assertEqual(theme.packages().selection(), ("kitty",))
            self.assertEqual(theme.packages().receipt.read_bytes(), old_receipt)
            self.assertFalse(list(self.home.rglob(".pixora-stage-*")))
