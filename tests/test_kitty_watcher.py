"""Exercise the watcher callbacks without requiring a display or Kitty in CI."""
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class KittyWatcherTest(unittest.TestCase):
    def setUp(self):
        self.opacity = {1: 0.97, 2: 0.8}
        self.timers = []
        api = SimpleNamespace(
            get_options=lambda: SimpleNamespace(dynamic_background_opacity=True),
            background_opacity_of=self.opacity.get,
            change_background_opacity=self.opacity.__setitem__,
            add_timer=lambda callback, delay, repeat: self.timers.append(callback),
        )
        with patch.dict(sys.modules, {"kitty.fast_data_types": api}):
            self.watcher = runpy.run_path(str(Path(__file__).resolve().parents[1] / "extras/kitty/pixora-nvim.py"))
        self.boss = SimpleNamespace(os_window_map={})

    def focus(self, wid, exe):
        pane = SimpleNamespace(os_window_id=wid, get_exe_of_child=lambda: exe)
        self.boss.os_window_map[wid] = SimpleNamespace(active_window=pane)
        self.watcher["on_focus_change"](self.boss, pane, {"focused": True})
        return pane

    def test_shell_launch_and_exit(self):
        pane = self.focus(1, "zsh")
        command = self.watcher["on_cmd_startstop"]
        command(self.boss, pane, {"is_start": True, "cmdline": "vi"})
        pane.get_exe_of_child = lambda: "/usr/bin/nvim"
        self.timers.pop()(1)
        self.assertEqual(self.opacity[1], 1)
        self.watcher["on_focus_change"](self.boss, pane, {"focused": True})
        command(self.boss, pane, {"is_start": False})
        self.assertEqual(self.opacity[1], 0.97)

    def test_inactive_panes_and_separate_windows(self):
        first = self.focus(1, "nvim")
        self.focus(2, "nvim")
        self.assertEqual(self.opacity, {1: 1, 2: 1})
        self.focus(1, "zsh")
        self.watcher["on_cmd_startstop"](self.boss, first, {"is_start": True})
        self.timers.pop()(1)
        self.assertEqual(self.opacity, {1: 0.97, 2: 1})
        self.focus(2, "nvim-qt")
        self.assertEqual(self.opacity, {1: 0.97, 2: 0.8})
