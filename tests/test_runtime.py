"""Exercise the launcher without a network connection or a real desktop."""
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pixora_runtime as runtime


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name) / "user cache"
        self.env = self.cache / "pixora" / f"manager-{sys.implementation.cache_tag}"
        self.python = self.env / "bin/python"
        self.args = ["scripts/theme-manager.py", "--setup"]
        for mock in (patch.dict(os.environ, XDG_CACHE_HOME=str(self.cache), LANGUAGE="de_DE:en",
                                DISPLAY="", WAYLAND_DISPLAY=""),
                     patch.dict(sys.modules, {"PySide6": None}), patch.object(sys, "argv", self.args)):
            mock.start()
            self.addCleanup(mock.stop)
        self.run_command = self.mock(runtime.subprocess, "run")
        self.run_command.return_value.returncode = 0
        self.restart = self.mock(os, "execv")
        self.ask = self.mock(runtime, "dialog")
        self.ask.return_value = True
        self.mock(runtime, "notify")

    def mock(self, module, name):
        obj = patch.object(module, name)
        self.addCleanup(obj.stop)
        return obj.start()

    def cached(self):
        self.python.parent.mkdir(parents=True)
        (self.env / "pyvenv.cfg").touch()
        self.python.touch()

    def test_existing_bindings_win_without_cache_or_download(self):
        qt = SimpleNamespace(QtNetwork=True, QtQuickWidgets=True, QtSvg=True, QtWidgets=True)
        with patch.dict(sys.modules, {"PySide6": qt}):
            runtime.ensure_gui()
        self.assertFalse(self.cache.exists())
        self.run_command.assert_not_called()
        self.ask.assert_not_called()
        self.restart.assert_not_called()

    def test_cancel_does_not_create_an_environment(self):
        self.ask.return_value = False
        with self.assertRaises(SystemExit) as result:
            runtime.ensure_gui()
        self.assertEqual(result.exception.code, 0)
        self.assertTrue(self.ask.call_args.kwargs["question"])
        self.assertIn("herunterladen", self.ask.call_args.args[0])
        self.assertFalse(self.env.exists())
        self.run_command.assert_not_called()
        self.restart.assert_not_called()

    def test_graphical_setup_closes_progress_when_pip_fails(self):
        zenity = self.mock(runtime.subprocess, "Popen")
        self.run_command.return_value.returncode = 1
        with patch.dict(os.environ, DISPLAY=":0"), patch.object(runtime.shutil, "which", return_value="zenity"):
            with self.assertRaises(RuntimeError):
                runtime.prepare(self.env)
        self.assertIn("--progress", zenity.call_args.args[0])
        zenity.return_value.stdin.close.assert_called_once()
        zenity.return_value.wait.assert_called_once()

    def test_installs_only_in_venv_and_retains_setup_flag(self):
        runtime.ensure_gui()
        create, install = [c.args[0] for c in self.run_command.call_args_list]
        self.assertEqual(create, [sys.executable, "-I", "-m", "venv", self.env])
        self.assertEqual(install[0], self.python)
        self.assertIn("--require-virtualenv", install)
        self.assertIn("--only-binary=:all:", install)
        self.assertIn(runtime.PACKAGE, install)
        self.assertEqual(self.restart.call_args.args[0], self.python)
        self.assertEqual(self.restart.call_args.args[1][-2:], self.args)

    def test_cached_environment_also_works_for_the_application_menu(self):
        self.cached()
        with patch.object(sys, "argv", self.args[:1]):
            runtime.ensure_gui()
        self.ask.assert_not_called()
        self.run_command.assert_called_once()
        probe = self.run_command.call_args.args[0]
        self.assertEqual(probe[0], self.python)
        self.assertIn(runtime.PROBE, probe)
        self.assertNotIn("--setup", self.restart.call_args.args[1])

    def test_failed_installation_stops_before_launch(self):
        for codes in ((1,), (0, 1)):
            with self.subTest(codes=codes), self.assertRaises(SystemExit) as result:
                self.run_command.side_effect = [SimpleNamespace(returncode=code) for code in codes]
                runtime.ensure_gui()
            self.assertEqual(result.exception.code, 1)
            self.assertFalse(self.ask.call_args.kwargs.get("question"))
            self.restart.assert_not_called()

    def test_damaged_runtime_cannot_start_a_download_loop(self):
        with patch.object(sys, "prefix", str(self.env)), self.assertRaises(SystemExit) as result:
            runtime.ensure_gui()
        self.assertEqual(result.exception.code, 1)
        self.run_command.assert_not_called()
        self.restart.assert_not_called()

    def test_unknown_cache_directory_is_not_modified(self):
        self.env.mkdir(parents=True)
        with self.assertRaises(SystemExit):
            runtime.ensure_gui()
        self.run_command.assert_not_called()
        self.assertEqual(list(self.env.iterdir()), [])

    def test_portable_entry_does_not_create_a_venv_or_download(self):
        image = self.cache / "Pixora Dusk.AppImage"
        with patch.object(runtime, "IMAGE", image):
            runtime.ensure_gui()
            self.assertEqual(runtime.command("fallback.py"), [str(image)])
            with patch.object(runtime, "EXTRACT", True):
                self.assertEqual(runtime.command("fallback.py"), [str(image), "--appimage-extract-and-run"])
        self.run_command.assert_not_called()
        self.ask.assert_not_called()
        self.assertFalse(self.cache.exists())
