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
from pixora_packages import (APP_ICON, CURSOR, KITTY, KVANTUM, LAUNCHER, LAZYVIM, NVIM,
                             OLD_DESKTOP_ENTRY, P10K, TAB_BAR, WATCHER)


class ReviewTest(unittest.TestCase):
    def test_folder_theme_keeps_activated_base_and_rechecks_before_install(self):
        self.settings["icons"] = "breeze"
        theme.change("icons", "pixora-dark")
        choice = ("dusk", ("#484a77", "#8fd3ff"), "pixora", True)
        plan = actions.build("apply", keys=["icons"], folders=choice)
        self.assertFalse(theme.DATA.exists())
        self.settings["icons"] = "other"
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertFalse(theme.DATA.exists())
        self.settings["icons"] = "pixora-dark"
        actions.execute(plan)
        second = ("pixora", ("original", "original"), "dusk", False)
        actions.execute(actions.build("apply", keys=["icons"], folders=second))
        target = theme.DATA / "icons" / self.settings["icons"]
        self.assertIn("Inherits=pixora-dark,hicolor", (target / "index.theme").read_text())
        actions.execute(actions.build("restore", keys=["icons"]))
        self.assertEqual(self.settings["icons"], "breeze")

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
            if key in ("kitty", "variant", "p10k") or key in theme.KITTY_EXTRAS:
                original_write(key, value)
            else:
                self.settings[key] = value

        for mock in (
            patch.dict(os.environ, HOME=str(home), ZDOTDIR=str(home), XDG_CONFIG_HOME=str(home / "config"),
                       KITTY_CONFIG_DIRECTORY=str(self.kitty), XDG_DATA_DIRS=str(home / "system")),
            patch.object(theme, "DATA", home / "data"),
            patch.object(theme, "STATE", home / "state"),
            patch.object(theme, "read", lambda k: self.settings[k] if k in self.settings else original_read(k)),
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

    def test_kitty_and_neovim_variants_roundtrip(self):
        original = self.conf.read_bytes()
        for variant in ("plum", "graphite", "espresso", "classic", "plum"):
            preset = dict(actions.BASE, variant=variant)
            actions.execute(actions.build("apply", preset, ["kitty"]))
            self.assertEqual(theme.read("kitty"), theme.kitty_block(variant))
            self.assertEqual(theme.read("variant"), variant if variant != "classic" else theme.MISSING)
            self.assertFalse(actions.build("apply", preset, ["kitty"]).changes)
        actions.execute(actions.build("restore", keys=["kitty"]))
        self.assertEqual(self.conf.read_bytes(), original)
        self.assertFalse(theme.variant_path().exists())
        self.assertFalse(theme.history())
        with self.assertRaises(ValueError):
            actions.build("apply", dict(actions.BASE, variant="../foo"), ["kitty"])

    def test_kitty_extras_are_independent(self):
        original = "background_opacity 0.97\nwatcher personal.py\nallow_remote_control no"
        self.conf.write_text(original)
        watcher = theme.packages().destination(WATCHER)
        actions.execute(actions.build("apply", keys=["kitty"]))
        palette = self.conf.read_text()
        self.assertFalse(watcher.exists())
        plan = actions.build("apply", keys=["kitty_nvim"])
        self.assertFalse(watcher.exists())
        actions.execute(plan)
        self.assertTrue(watcher.is_file())
        self.assertIn("dynamic_background_opacity yes\nwatcher pixora-nvim.py", self.conf.read_text())
        self.assertNotIn("cursor_trail", self.conf.read_text())
        actions.execute(actions.build("apply", keys=["kitty_nvim"]))
        actions.execute(actions.build("apply", keys=["kitty_style"]))
        self.assertEqual(self.conf.read_text().count("watcher pixora-nvim.py"), 1)
        actions.execute(actions.build("restore", keys=["kitty_nvim"]))
        self.assertFalse(watcher.exists())
        self.assertIn("tab_bar_style powerline", self.conf.read_text())
        self.assertNotIn("window_padding_width", self.conf.read_text())
        actions.execute(actions.build("restore", keys=["kitty_style"]))
        self.assertEqual(self.conf.read_text(), palette)
        actions.execute(actions.build("apply", keys=["kitty_nvim"]))
        actions.execute(actions.build("remove"))
        self.assertEqual(self.conf.read_text(), original)
        self.assertFalse(watcher.exists())

    def test_p10k_switches_only_the_profile_and_undo_preserves_other_edits(self):
        rc = self.home / ".zshrc"
        lean = self.home / ".p10k-lean16.zsh"
        lean.write_text("# personal")
        dusk = self.home / ".p10k-dusk.zsh"
        self.assertNotIn(P10K, {i.name for i in theme.packages().install_plan()})
        for line in ("source ~/.p10k-lean16.zsh", 'source "$HOME/.p10k.zsh"',
                     "[[ ! -f ~/.p10k.zsh ]] || source ~/.p10k.zsh"):
            original = "source /path/powerlevel10k.zsh-theme\n" + line + "  # profile"
            rc.write_text(original)
            plan = actions.build("apply", keys=["p10k"])
            self.assertFalse(plan.errors)
            self.assertFalse(dusk.exists())
            self.assertEqual(rc.read_text(), original)
            actions.execute(plan)
            self.assertEqual(rc.read_text(), original.replace(line, theme.P10K_SOURCE))
            self.assertEqual(dusk.read_bytes(), (theme.ROOT / "extras" / P10K).read_bytes())
            self.assertFalse(actions.build("apply", keys=["p10k"]).changes)
            rc.write_text(rc.read_text() + "\nexport PAGER=moor\n")
            actions.execute(actions.build("restore", keys=["p10k"]))
            self.assertEqual(rc.read_text(), original + "\nexport PAGER=moor\n")
            self.assertEqual(lean.read_text(), "# personal")
            self.assertFalse(dusk.exists())
        actions.execute(actions.build("apply", keys=["p10k"]))
        actions.execute(actions.build("remove"))
        self.assertFalse(dusk.exists())
        self.assertEqual(rc.read_text(), original + "\nexport PAGER=moor\n")

    def test_p10k_rejects_ambiguous_or_foreign_configs(self):
        rc = self.home / ".zshrc"
        dusk = self.home / ".p10k-dusk.zsh"
        for value in ("# source ~/.p10k.zsh", "source ~/.p10k.zsh\nsource ~/.p10k-lean16.zsh",
                      "source ~/.p10k-dusk.zsh", "source ~/.p10k.zsh && echo next"):
            rc.write_text(value)
            self.assertTrue(actions.build("apply", keys=["p10k"]).errors)
        rc.write_text("source ~/.p10k.zsh\n")
        plan = actions.build("apply", keys=["p10k"])
        dusk.write_text("# private")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertTrue(actions.build("apply", keys=["p10k"]).errors)
        self.assertEqual(dusk.read_text(), "# private")
        dusk.unlink()
        rc.rename(self.home / "dot_zshrc")
        rc.symlink_to("dot_zshrc")
        self.assertTrue(actions.build("apply", keys=["p10k"]).errors)

    def test_p10k_dotfile_sync_and_user_edits(self):
        rc = self.home / ".zshrc"
        original = "source ~/.p10k-lean16.zsh\n"
        rc.write_text(original)
        actions.execute(actions.build("apply", keys=["p10k"]))
        rc.write_text(original)
        actions.execute(actions.build("apply", keys=["p10k"]))
        self.assertEqual(theme.read("p10k"), theme.P10K_SOURCE)
        undo = actions.build("restore", keys=["p10k"])
        rc.write_text('source "$HOME/.p10k-dusk.zsh"\n')
        with self.assertRaises(RuntimeError):
            actions.execute(undo)
        actions.execute(actions.build("remove"))
        dusk = self.home / ".p10k-dusk.zsh"
        self.assertTrue(dusk.exists())
        rc.write_text(theme.P10K_SOURCE + "\n")
        dusk.write_text("# custom")
        self.assertTrue(actions.build("restore", keys=["p10k"]).errors)
        actions.execute(actions.build("remove"))
        self.assertEqual(dusk.read_text(), "# custom")
        self.assertEqual(rc.read_text(), original)

    def test_kitty_undo_separates_later_settings(self):
        for key in ("kitty", *theme.KITTY_EXTRAS):
            for ending in ("", "\n", "\r\n"):
                with self.subTest(key=key, ending=ending):
                    self.conf.write_bytes(b"font_size 12" + ending.encode())
                    actions.execute(actions.build("apply", keys=[key]))
                    with self.conf.open("ab") as out:
                        out.write(b"background_opacity 0.62\n")
                    actions.execute(actions.build("restore", keys=[key]))
                    self.assertEqual(self.conf.read_bytes(),
                                     b"font_size 12" + (ending or "\n").encode() + b"background_opacity 0.62\n")

    def install_logout(self):
        actions.execute(actions.build("setup", keys=["wallpapers"]))
        service = "dbus-1/services/org.kde.LogoutPrompt.service"
        path = theme.DATA / service
        path.parent.mkdir(parents=True)
        path.write_bytes((theme.ROOT / "kde" / service).read_bytes())
        return path, "plasma/shells/org.pixora.dusk"

    def test_active_logout_keeps_installed_shell_and_wallpaper_until_disabled(self):
        from pixora_maintenance_data import scope
        path, shell = self.install_logout()
        cycle = "plasma/wallpapers/org.pixora.daycycle"
        scoped = scope(["wallpapers"], "uninstall")
        self.assertIn(str(theme.DATA / cycle), scoped.errors)
        plan = actions.build("remove")
        self.assertEqual({i.name for i in plan.files if i.action == "used"}, {shell, cycle})
        actions.execute(plan)
        self.assertTrue((theme.DATA / shell / "contents/logout/Logout.qml").is_file())
        self.assertTrue((theme.DATA / cycle / "contents/ui/Daycycle.qml").is_file())
        path.write_text("unrelated logout service")
        actions.execute(actions.build("remove"))
        self.assertFalse((theme.DATA / shell).exists() or (theme.DATA / cycle).exists())
        self.assertEqual(path.read_text(), "unrelated logout service")

    def test_legacy_logout_keeps_installed_twilight_dependencies(self):
        _, shell = self.install_logout()
        logout = theme.DATA / shell / "contents/logout/Logout.qml"
        logout.write_text('import "../../../../wallpapers/org.pixora.twilight/contents/ui" as Pixora')
        twilight = "plasma/wallpapers/org.pixora.twilight"
        used = {i.name for i in actions.build("remove").files if i.action == "used"}
        self.assertEqual(used, {shell, twilight, "plasma/wallpapers/org.pixora.daycycle"})
        (theme.DATA / twilight / "contents/ui/Twilight.qml").write_text('Image { source: "PixoraDusk" }')
        used = {i.name for i in actions.build("remove").files if i.action == "used"}
        self.assertEqual(used, {shell, twilight, "wallpapers/PixoraDusk",
                                "wallpapers/PixoraDuskPortrait", "wallpapers/PixoraDuskPanoramaLeft",
                                "wallpapers/PixoraDuskPanoramaRight"})

    def test_twilight_on_lock_screen_or_desktop_keeps_daycycle(self):
        actions.execute(actions.build("setup", keys=["wallpapers"]))
        expected = {"plasma/wallpapers/org.pixora.twilight", "plasma/wallpapers/org.pixora.daycycle"}
        self.screens[0]["plugin"] = "org.pixora.twilight"
        self.assertEqual({i.name for i in actions.build("remove").files if i.action == "used"}, expected)
        self.screens[0]["plugin"] = "other"
        locker = self.home / "config/kscreenlockerrc"
        locker.parent.mkdir(exist_ok=True)
        locker.touch()
        with patch.object(theme, "run", return_value="org.pixora.twilight") as read:
            plan = actions.build("remove")
            read.assert_called_once_with("kreadconfig6", "--file", str(locker), "--group", "Greeter",
                                         "--key", "WallpaperPlugin")
            self.assertEqual({i.name for i in plan.files if i.action == "used"}, expected)
            read.return_value = "org.kde.image"
            self.assertFalse(any(i.action == "used" for i in actions.build("remove").files))

    def test_uninstall_skips_redirected_kitty_and_preserves_referenced_files(self):
        actions.execute(actions.build("install"))
        keys = ("kitty", *theme.KITTY_EXTRAS)
        for key in keys:
            actions.execute(actions.build("apply", keys=[key]))
        stale = actions.build("remove")
        original = self.conf.read_bytes()
        dotfile = self.home / "kitty-dotfile"
        self.conf.rename(dotfile)
        self.conf.symlink_to(dotfile)
        with self.assertRaises(RuntimeError):
            actions.execute(stale)
        plan = actions.build("remove", legacy=True)
        self.assertFalse(plan.errors)
        self.assertEqual(set(plan.kept), set(keys))
        actions.execute(plan)
        self.assertEqual(self.conf.readlink(), dotfile)
        self.assertEqual(dotfile.read_bytes(), original)
        self.assertEqual(set(theme.history()), set(keys))
        self.assertFalse((theme.DATA / "konsole/PixoraDusk.profile").exists())
        for name in (KITTY, TAB_BAR, WATCHER):
            self.assertTrue(theme.packages().destination(name).is_file())
        self.conf.unlink()
        dotfile.rename(self.conf)
        actions.execute(actions.build("remove"))
        self.assertEqual(self.conf.read_bytes(), b"font_size 12\n")
        self.assertFalse(theme.history())

    def test_tab_bar_wins_in_either_order_and_restores_independently(self):
        original = "tab_bar_style fade\nbackground_opacity 0.62"
        self.conf.write_text(original)
        tabs = theme.packages().destination(TAB_BAR)
        self.assertNotIn(TAB_BAR, {i.name for i in theme.packages().install_plan()})
        for order in (("kitty_style", "kitty_tabs"), ("kitty_tabs", "kitty_style")):
            for key in order:
                actions.execute(actions.build("apply", keys=[key]))
            self.assertEqual(tabs.read_bytes(), (theme.ROOT / "extras" / TAB_BAR).read_bytes())
            text = self.conf.read_text()
            self.assertLess(text.index("tab_bar_style powerline"), text.index("tab_bar_style custom"))
            self.assertFalse(actions.build("apply", keys=["kitty_tabs"]).changes)
            actions.execute(actions.build("restore", keys=["kitty_tabs"]))
            self.assertFalse(tabs.exists())
            self.assertIn("tab_bar_style powerline", self.conf.read_text())
            self.assertNotIn("tab_bar_style custom", self.conf.read_text())
            actions.execute(actions.build("restore", keys=["kitty_style"]))
            self.assertEqual(self.conf.read_text(), original)
        actions.execute(actions.build("apply", keys=["kitty_tabs"]))
        actions.execute(actions.build("apply", keys=["kitty_style"]))
        actions.execute(actions.build("restore", keys=["kitty_style"]))
        self.assertIn("tab_bar_style custom", self.conf.read_text())
        actions.execute(actions.build("remove"))
        self.assertFalse(tabs.exists())
        self.assertEqual(self.conf.read_text(), original)

    def test_tab_bar_protects_user_scripts_and_custom_templates(self):
        tabs = theme.packages().destination(TAB_BAR)
        original = self.conf.read_text()
        plan = actions.build("apply", keys=["kitty_tabs"])
        self.assertFalse(tabs.exists())
        tabs.symlink_to(self.conf)
        self.assertTrue(actions.build("apply", keys=["kitty_tabs"]).errors)
        tabs.unlink()
        tabs.write_text("# mine")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertTrue(actions.build("apply", keys=["kitty_tabs"]).errors)
        self.assertEqual(tabs.read_text(), "# mine")
        tabs.unlink()
        self.conf.write_text(original + "tab_bar_style custom\n")
        self.assertTrue(actions.build("apply", keys=["kitty_tabs"]).errors)
        self.conf.write_text(original)
        actions.execute(plan)
        self.conf.write_text(self.conf.read_text() + 'active_tab_title_template "{custom}"\n')
        self.assertTrue(actions.build("restore", keys=["kitty_tabs"]).errors)
        actions.execute(actions.build("remove"))
        self.assertTrue(tabs.is_file())
        self.assertIn("{custom}", self.conf.read_text())

    def test_tab_bar_keeps_edited_file(self):
        tabs = theme.packages().destination(TAB_BAR)
        actions.execute(actions.build("apply", keys=["kitty_tabs"]))
        undo = actions.build("restore", keys=["kitty_tabs"])
        tabs.write_text("# edited")
        with self.assertRaises(RuntimeError):
            actions.execute(undo)
        for action in ("apply", "restore"):
            self.assertTrue(actions.build(action, keys=["kitty_tabs"]).errors)
        actions.execute(actions.build("remove"))
        self.assertEqual(tabs.read_text(), "# edited")

    def test_kitty_extra_keeps_edited_and_foreign_files(self):
        watcher = theme.packages().destination(WATCHER)
        plan = actions.build("apply", keys=["kitty_nvim"])
        watcher.write_text("# existing")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertTrue(actions.build("apply", keys=["kitty_nvim"]).errors)
        watcher.unlink()
        actions.execute(actions.build("apply", keys=["kitty_nvim"]))
        undo = actions.build("restore", keys=["kitty_nvim"])
        watcher.write_text("# edited")
        with self.assertRaises(RuntimeError):
            actions.execute(undo)
        self.assertTrue(actions.build("restore", keys=["kitty_nvim"]).errors)
        actions.execute(actions.build("remove"))
        self.assertEqual(watcher.read_text(), "# edited")

    def test_kitty_extra_can_be_reapplied_after_dotfile_sync(self):
        original = self.conf.read_bytes()
        actions.execute(actions.build("apply", keys=["kitty_nvim"]))
        self.conf.write_bytes(original)
        actions.execute(actions.build("apply", keys=["kitty_nvim"]))
        self.assertIn("watcher pixora-nvim.py", self.conf.read_text())
        self.conf.write_bytes(original)
        actions.execute(actions.build("restore", keys=["kitty_nvim"]))
        self.assertNotIn("kitty_nvim", theme.history())
        self.assertFalse(theme.packages().destination(WATCHER).exists())
        self.assertEqual(self.conf.read_bytes(), original)

    def test_kitty_extra_keeps_external_references(self):
        actions.execute(actions.build("apply", keys=["kitty_nvim"]))
        self.conf.write_text(self.conf.read_text().replace("opacity yes", "opacity no"))
        self.assertTrue(actions.build("restore", keys=["kitty_nvim"]).errors)
        actions.execute(actions.build("remove"))
        self.assertIn("watcher pixora-nvim.py", self.conf.read_text())
        self.assertTrue(theme.packages().destination(WATCHER).is_file())

    def lazyvim(self):
        config = self.home / "config/nvim"
        (config / "lua/config").mkdir(parents=True)
        (config / "init.lua").write_text('require("config.lazy")')
        (config / "lua/config/lazy.lua").write_text(
            """require('lazy').setup({spec = { {'LazyVim/LazyVim'}, {import='plugins'} }})""")
        plugin = theme.packages().destination(LAZYVIM)
        plugin.parent.mkdir()
        return plugin

    def test_lazyvim_is_independent_and_reversible(self):
        self.assertTrue(actions.build("apply", keys=["lazyvim"]).errors)
        plugin = self.lazyvim()
        original = plugin.with_name("colorscheme.lua")
        original.write_text("custom configuration")
        scheme = theme.DATA / NVIM
        self.assertNotIn(LAZYVIM, [item.name for item in actions.build("all").files])
        plan = actions.build("apply", keys=["lazyvim"])
        self.assertFalse(plugin.exists() or scheme.exists())
        actions.execute(plan)
        self.assertIn('colorscheme = "pixora-dusk"', plugin.read_text())
        self.assertTrue(scheme.is_file())
        actions.execute(actions.build("apply", keys=["lazyvim"]))
        actions.execute(actions.build("restore", keys=["lazyvim"]))
        self.assertFalse(plugin.exists())
        self.assertTrue(scheme.is_file())
        actions.execute(actions.build("apply", keys=["lazyvim"]))
        actions.execute(actions.build("remove"))
        self.assertFalse(plugin.exists() or scheme.exists())
        self.assertEqual(original.read_text(), "custom configuration")

    def test_lazyvim_keeps_external_edits_and_rejects_stale_reviews(self):
        plugin = self.lazyvim()
        plan = actions.build("apply", keys=["lazyvim"])
        plugin.write_text("user file")
        with self.assertRaises(RuntimeError):
            actions.execute(plan)
        self.assertFalse((theme.DATA / NVIM).exists())
        self.assertEqual(plugin.read_text(), "user file")
        plugin.unlink()
        actions.execute(actions.build("apply", keys=["lazyvim"]))
        undo = actions.build("restore", keys=["lazyvim"])
        plugin.write_text("edited")
        with self.assertRaises(RuntimeError):
            actions.execute(undo)
        self.assertTrue(actions.build("restore", keys=["lazyvim"]).errors)
        actions.execute(actions.build("remove", legacy=True))
        self.assertEqual(plugin.read_text(), "edited")
        self.assertTrue((theme.DATA / NVIM).is_file())

    def test_lazyvim_rejects_redirected_plugins(self):
        plugin = self.lazyvim()
        plugin.parent.rename(self.home / "dotfiles")
        plugin.parent.symlink_to(self.home / "dotfiles")
        self.assertTrue(actions.build("apply", keys=["lazyvim"]).errors)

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
