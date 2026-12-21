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
        self.colors = SimpleNamespace(color1=1, color2=2, color3=3, color4=4, color5=5, color6=6, color12=12)
        self.tabs = [SimpleNamespace(tab_id=1, os_window_id=5, is_active=False, needs_attention=False,
                                     num_of_windows_with_progress=0)]
        manager = SimpleNamespace(tab_bar=SimpleNamespace(last_laid_out_tabs=self.tabs))
        self.live_tabs = {1: self.live}
        self.infos = {1: self.info}
        boss = SimpleNamespace(tab_for_id=self.live_tabs.get, os_window_map={5: manager})
        modules = {
            "kittens.ssh.utils": SimpleNamespace(get_connection_data=None),
            "kitty.fast_data_types": SimpleNamespace(get_boss=lambda: boss, get_options=lambda: self.colors,
                                                    truncate_point_for_length=None, wcswidth=len),
            "kitty.tab_bar": SimpleNamespace(TabAccessor=self.infos.get, as_rgb=int),
        }
        with patch.dict(sys.modules, modules):
            self.module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "extras/kitty/tab_bar.py"))

    def tab(self, exe, *children):
        self.info.active_oldest_exe = exe
        self.window.child.foreground_processes = [{"cmdline": None}, *({"cmdline": cmd} for cmd in children)]
        return self.module["describe"](self.tabs[0], self.colors)[:4]

    def draw(self):
        output = []
        cursor = SimpleNamespace(x=0, fg=0)
        screen = SimpleNamespace(cursor=cursor, draw=lambda text: output.append((text, cursor.fg)))
        data = SimpleNamespace(default_bg=0, tab_fg=lambda _: 4, bell_on_tab="!")
        self.module["draw_tab"](data, screen, self.tabs[0], 0, 60, 1, True, SimpleNamespace())
        return output

    def test_inactive_results_and_focus(self):
        for result, mark in ((0, (" ✓", 6)), (1, (" ✗", 1))):
            self.tabs[0].is_active = True
            self.window.at_prompt = False
            self.window.last_cmd_cmdline = "just build private"
            self.window.last_cmd_output_start_time = 1.5
            self.tab("just", ["just", "build", "private"])
            self.assertIn((" ●", 6), self.draw())
            self.tabs[0].is_active = False
            self.window.at_prompt = True
            self.window.last_cmd_output_start_time = 0
            self.window.last_cmd_exit_status = result
            self.tab("zsh")
            self.assertIn(("just build", 4), self.draw())
            self.assertIn(mark, self.draw())
            self.tabs[0].needs_attention = True
            self.assertIn((" !", 1), self.draw())
            self.tabs[0].needs_attention = False
            self.tabs[0].is_active = True
            self.assertIn(("project", 3), self.draw())
            self.tabs[0].is_active = False
            self.assertNotIn(mark, self.draw())

    def test_new_command_cancels_pending_result(self):
        self.window.last_cmd_cmdline = "cargo build"
        self.window.last_cmd_output_start_time = 2
        self.tab("cargo")
        self.window.last_cmd_output_start_time = 3
        self.tab("git")
        self.window.last_cmd_output_start_time = 0
        self.window.at_prompt = True
        self.tab("zsh")
        self.assertIn(("project", 4), self.draw())

    def test_shell_can_report_task_before_child_is_visible(self):
        self.window.last_cmd_output_start_time = 1
        self.window.last_cmd_cmdline = "just --set token 'private value' build private"
        self.assertEqual(self.tab("zsh", ["zsh"]), ("", 0xF5A063, "just build", True))
        self.assertEqual(self.tab("less"), ("", 6, "project", False))
        self.window.last_cmd_output_start_time = 0
        self.window.last_cmd_exit_status = 1
        self.window.at_prompt = True
        self.tab("zsh")
        self.assertIn((" ✗", 1), self.draw())
        self.window.at_prompt = False
        self.window.last_cmd_output_start_time = 2
        for command in ("just 'unfinished", "just build | less", "echo just", "just $(echo private)"):
            self.window.last_cmd_cmdline = command
            self.assertEqual(self.tab("zsh"), ("", 4, "project", False))

    def test_disambiguate_only_matching_automatic_runner_titles(self):
        self.tab("just", ["just", "build", "private"])
        self.info.active_oldest_wd = "/tmp/api"
        self.tabs.append(SimpleNamespace(tab_id=2, is_active=True))
        self.infos[2] = SimpleNamespace(active_oldest_wd="/tmp/web", active_oldest_exe="just")
        other = SimpleNamespace(foreground_processes=[{"cmdline": ["just", "build"]}])
        self.live_tabs[2] = SimpleNamespace(name="", active_window=SimpleNamespace(
            at_prompt=False, override_title=None, child=other))

        def titles():
            return [item.text for item in self.module["tab_labels"](self.tabs[0], self.colors).values()]

        self.assertEqual(titles(), ["api · just build", "web · just build"])
        self.live.name = "Backend"
        self.assertEqual(titles(), ["Backend", "just build"])
        self.live.name = ""
        other.foreground_processes[0]["cmdline"] = ["just", "test"]
        self.assertEqual(titles(), ["just build", "just test"])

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
