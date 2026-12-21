"""Exercise installation, relocation and replacement without touching user icons."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
THEMES = ("pixora", "pixora-dark", "pixora-accent")


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="pixora-install-")
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name)
        self.repo = self.work / "source checkout"
        (self.repo / "scripts").mkdir(parents=True)
        shutil.copy2(ROOT / "scripts/install.sh", self.repo / "scripts/install.sh")
        for name in THEMES:
            theme = self.repo / name
            theme.mkdir()
            (theme / "index.theme").write_text(f"[Icon Theme]\nName={name}\n")
        for name in ("pixora", "pixora-accent"):
            places = self.repo / name / "scalable/places"
            places.mkdir(parents=True)
            (places / "folder.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>\n')
            (places / "inode-directory.svg").symlink_to("folder.svg")
        (self.repo / "pixora-dark/scalable").symlink_to("../pixora/scalable")
        self.data = self.work / "user data"
        self.icons = self.data / "icons"
        self.env = os.environ.copy()
        self.env["XDG_DATA_HOME"] = str(self.data)

    def run_installer(self, answers, *args):
        return subprocess.run(
            ["bash", str(self.repo / "scripts/install.sh"), *args],
            input=answers, text=True, capture_output=True,
            cwd=self.work, env=self.env,
        )

    def assert_complete(self, links):
        for name in THEMES:
            target = self.icons / name
            self.assertEqual(target.is_symlink(), links)
            self.assertEqual((target / "index.theme").read_bytes(), (self.repo / name / "index.theme").read_bytes())
            if links:
                self.assertEqual(target.resolve(), (self.repo / name).resolve())
            self.assertFalse((target / name).exists(), "reinstall nested the theme")
        self.assertEqual((self.icons / "pixora-dark/scalable").resolve(), (self.icons / "pixora/scalable").resolve())
        self.assertEqual(os.readlink(self.icons / "pixora-accent/scalable/places/inode-directory.svg"), "folder.svg")
        self.assertEqual(list(self.icons.glob(".pixora-install.*")), [])

    def test_links_from_unrelated_directory_and_paths_with_spaces(self):
        result = self.run_installer("1\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_complete(links=True)

    def test_copies_survive_source_removal(self):
        result = self.run_installer("2\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_complete(links=False)
        shutil.rmtree(self.repo)
        for name in THEMES:
            self.assertTrue((self.icons / name / "index.theme").is_file())
            self.assertTrue((self.icons / name / "scalable/places/inode-directory.svg").is_file())

    def test_graphical_entry_uses_same_copy_and_backup(self):
        path = self.repo / "Pixora-Icons.sh"
        shutil.copy2(ROOT / path.name, path)
        tools = self.work / "tools"
        tools.mkdir()
        for name in ("kdialog", "kcmshell6"):
            tool = tools / name
            tool.write_text('#!/bin/bash\necho "$*" >>"$LOG"\nexit "$RESPONSE"\n')
            tool.chmod(0o755)
        log = self.work / "dialogs"
        env = dict(self.env, PATH=str(tools) + os.pathsep + self.env["PATH"],
                   LANGUAGE="de", RESPONSE="1", LOG=str(log))
        subprocess.run([path], cwd=self.work, env=env, check=True)
        self.assertFalse(self.icons.exists())
        env["RESPONSE"] = "0"
        for _ in range(2):
            subprocess.run([path], cwd=self.work, env=env, check=True)
            self.assert_complete(links=False)
        self.assertIn("gesichert", log.read_text())
        self.assertIn("--restore", log.read_text())
        self.assertIn("kcm_icons", log.read_text())
        self.assertEqual(len(list(self.icons.glob(".pixora-backup.*"))), 1)
        self.assertNotEqual(self.run_installer("", "--gui-copy", "").returncode, 0)

    def test_reinstall_between_both_modes(self):
        for answers, links in [("1\n\n", True), ("Y\n2\n\n", False), ("\n1\n\n", True)]:
            result = self.run_installer(answers)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_complete(links)

    def test_backup_and_restore_partial_override_and_linked_installation(self):
        local = self.icons / "pixora-dark/scalable"
        local.mkdir(parents=True)
        (local / "my.svg").symlink_to(self.work / "private.svg")
        result = self.run_installer("y\n1\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        backup = next(self.icons.glob(".pixora-backup.*"))
        self.assertIn(str(backup), result.stdout)
        self.assertEqual(self.run_installer("n\n", "--restore", backup).returncode, 0)
        self.assert_complete(links=True)
        result = self.run_installer("y\n", "--restore", str(backup) + "/")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((local / "my.svg").readlink(), self.work / "private.svg")
        self.assertFalse((self.icons / "pixora").is_symlink())
        self.assertFalse((self.icons / "pixora-accent").exists())
        undo, = set(self.icons.glob(".pixora-backup.*")) - {backup}
        self.assertEqual(self.run_installer("y\n", "--restore", undo).returncode, 0)
        self.assert_complete(links=True)

    def test_incomplete_or_redirected_backup_is_rejected(self):
        self.assertEqual(self.run_installer("2\n\n").returncode, 0)
        self.assertEqual(self.run_installer("y\n1\n\n").returncode, 0)
        backup = next(self.icons.glob(".pixora-backup.*"))
        alias = self.icons / ".pixora-backup.12345678"
        alias.symlink_to(backup)
        self.assertNotEqual(self.run_installer("y\n", "--restore", alias).returncode, 0)
        shutil.rmtree(backup / "pixora")
        self.assertNotEqual(self.run_installer("y\n", "--restore", backup).returncode, 0)
        self.assert_complete(links=True)

    def test_swap_failure_restores_every_previous_variant(self):
        self.assertEqual(self.run_installer("2\n\n").returncode, 0)
        marker = self.icons / "pixora/keep"
        marker.write_text("custom")
        tools = self.work / "tools"
        tools.mkdir()
        move = tools / "mv"
        move.write_text('#!/bin/sh\ncase "$3" in */.pixora-install.*/pixora-dark) exit 72;; esac\n'
                        'exec /usr/bin/mv "$@"\n')
        move.chmod(0o755)
        self.env["PATH"] = str(tools) + os.pathsep + self.env["PATH"]
        self.assertEqual(self.run_installer("y\n1\n\n").returncode, 72)
        self.assert_complete(links=False)
        self.assertEqual(marker.read_text(), "custom")
        self.assertFalse(list(self.icons.glob(".pixora-*")))

    def test_cancel_after_reinstall_confirmation_keeps_existing_themes(self):
        self.assertEqual(self.run_installer("2\n\n").returncode, 0)
        marker = self.icons / "pixora-accent/local-marker"
        marker.write_text("keep this\n")
        self.assertEqual(self.run_installer("y\ncancel\n").returncode, 1)
        self.assertEqual(marker.read_text(), "keep this\n")
        self.assert_complete(links=False)

    def test_accent_only_installation_is_detected(self):
        accent = self.icons / "pixora-accent"
        accent.mkdir(parents=True)
        marker = accent / "local-marker"
        marker.write_text("keep this\n")
        self.assertEqual(self.run_installer("n\n").returncode, 0)
        self.assertEqual(marker.read_text(), "keep this\n")
        self.assertFalse((self.icons / "pixora").exists())

    def test_copy_failure_keeps_existing_installation(self):
        self.assertEqual(self.run_installer("2\n\n").returncode, 0)
        marker = self.icons / "pixora-accent/local-marker"
        marker.write_text("keep this\n")
        tools = self.work / "tools"
        tools.mkdir()
        failing_copy = tools / "cp"
        failing_copy.write_text("#!/bin/sh\nexit 73\n")
        failing_copy.chmod(0o755)
        self.env["PATH"] = str(tools) + os.pathsep + self.env["PATH"]
        self.assertEqual(self.run_installer("y\n2\n\n").returncode, 73)
        self.assertEqual(marker.read_text(), "keep this\n")
        self.assert_complete(links=False)

    def test_source_cannot_be_its_own_destination(self):
        self.data.mkdir()
        shutil.move(self.repo, self.icons)
        self.repo = self.icons
        result = self.run_installer("")
        self.assertEqual(result.returncode, 1)
        self.assertIn("contains the source theme", result.stderr)
        for name in THEMES:
            self.assertTrue((self.repo / name / "index.theme").is_file())

    def test_eof_does_not_create_installation(self):
        self.assertEqual(self.run_installer("").returncode, 1)
        self.assertFalse(self.icons.exists())


if __name__ == "__main__":
    unittest.main()
