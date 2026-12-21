"""Identify the source build in Git checkouts and exported archives."""
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def current(root=ROOT):
    stamp = root / "BUILD.json"
    checkout = (root / ".git").exists()
    if stamp.is_file() and not checkout:
        data = json.loads(stamp.read_text())
        return {key: str(data[key]) for key in ("version", "revision", "date")}
    revision = date = ""
    if checkout:
        # A local release draft must not relabel an archive of the previous commit.
        def git(*args):
            return subprocess.check_output(["git", "-C", str(root), *args], encoding="utf-8",
                                           stderr=subprocess.DEVNULL, timeout=3)

        try:
            revision, date = git("log", "-1", "--format=%H %cs").strip().split()
            notes = git("show", revision + ":CHANGELOG.md")
        except (OSError, ValueError, subprocess.SubprocessError):
            revision = date = ""
    if not revision:
        notes = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    release = re.search(r"^## (\d+\.\d+\.\d+) · (\d{4}-\d{2}-\d{2})", notes, re.M)
    version, released = release.groups() if release else ("0.0.0", "")
    return dict(version=version, revision=revision, date=date or released)


def display(build):
    if not build:
        return "—"
    revision = build.get("revision", "")
    return build["version"] + (" · " + revision[:8] if revision else "")


def recent(revision):
    """Include a bounded first-parent history for the offline comparison UI."""
    lines = subprocess.check_output(
        ["git", "-C", str(ROOT), "log", "-65", "--first-parent", "--format=%H%x09%s", revision],
        text=True).splitlines()
    return [[sha, subject[:180]] for sha, subject in (line.split("\t", 1) for line in lines if "\t" in line)]
