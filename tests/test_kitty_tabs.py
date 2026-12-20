"""Exercise Kitty tab classification without starting a GUI."""
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class KittyTabsTest(unittest.TestCase):
    def setUp(self):
        self.window = SimpleNamespace(override_title=None, at_prompt=False,
                                      child=SimpleNamespace(foreground_processes=[]))
        self.live = SimpleNamespace(active_window=self.window, name="")
        self.info = SimpleNamespace(active_oldest_wd="/tmp/project")
        self.colors = SimpleNamespace(color2=2, color3=3, color4=4, color5=5, color6=6, color12=12)
        boss = SimpleNamespace(tab_for_id=lambda _: self.live)
        modules = {
            "kittens.ssh.utils": SimpleNamespace(get_connection_data=None),
            "kitty.fast_data_types": SimpleNamespace(get_boss=lambda: boss, get_options=None,
                                                    truncate_point_for_length=None, wcswidth=None),
            "kitty.tab_bar": SimpleNamespace(TabAccessor=lambda _: self.info, as_rgb=None),
        }
        with patch.dict(sys.modules, modules):
            self.describe = runpy.run_path(str(Path(__file__).resolve().parents[1] / "kde/kitty/tab_bar.py"))["describe"]

    def tab(self, exe, *children):
        self.info.active_oldest_exe = exe
        self.window.child.foreground_processes = [{"cmdline": None}, *({"cmdline": cmd} for cmd in children)]
        return self.describe(SimpleNamespace(tab_id=1), self.colors)

    def test_pager_replaces_busy_dot_and_preserves_titles(self):
        for exe in ("moor", "less", "more", "most", "ov", "delta", "bat", "man"):
            self.assertEqual(self.tab(exe), ("", 6, "project", False))
        self.live.name = "Docs"
        self.assertEqual(self.tab("git", ["/usr/bin/less", "-R"]), ("", 6, "Docs", False))
        self.assertEqual(self.tab("zsh", ["git", "log"], ["moor"]), ("", 6, "Docs", False))

    def test_only_executables_select_the_pager(self):
        self.assertEqual(self.tab("git", ["git", "show", "less"]), ("", 3, "project", True))
        self.assertEqual(self.tab("nvim", ["nvim", "man"]), ("", 2, "project", False))
        self.window.at_prompt = True
        self.assertEqual(self.tab("zsh", ["less"]), ("", 4, "project", False))

    def test_runner_shows_only_first_target(self):
        for cmd, title in (
            (["just", "build", "private-argument"], "just build"),
            (["just", "--set", "token", "private", "-f", "alt", "ci::check"], "just ci::check"),
            (["just", "--quiet", "env=local", "test"], "just test"),
            (["just", "--unknown", "private"], "just"),
            (["just"], "just"),
            (["make", "-j", "2", "-C", "src", "build"], "make build"),
            (["gmake", "-j8", "debug"], "gmake debug"),
            (["task", "web:build", "--", "private"], "task web:build"),
            (["task", "--", "private"], "task"),
            (["go-task", "-t", "local.yml", "test"], "go-task test"),
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.tab(cmd[0], cmd, ["sleep", "2"]), ("", 0xF5A063, title, True))

    def test_runner_priority_and_manual_title(self):
        self.assertEqual(self.tab("just", ["just", "docs"], ["less", "file"]), ("", 6, "project", False))
        self.assertEqual(self.tab("make", ["make", "edit"], ["nvim"]), ("", 2, "project", False))
        self.live.name = "Backend"
        self.assertEqual(self.tab("just", ["just", "run"], ["docker", "compose", "up"]),
                         ("", 0xF5A063, "Backend", True))

    def test_package_and_container_tools(self):
        for exe in ("cargo", "npm run dev", "pnpm", "bun", "yarn", "npx"):
            self.assertEqual(self.tab(exe), ("", 0xFFCAAF, "project", True))
        self.assertEqual(self.tab("node", ["node", "/usr/bin/pnpm.cjs", "install"]),
                         ("", 0xFFCAAF, "project", True))
        self.assertEqual(self.tab("node", ["node", "app.js", "pnpm"])[0], "")
        for exe in ("docker", "docker-compose", "podman", "podman-compose"):
            self.assertEqual(self.tab(exe), ("", 12, "project", True))
