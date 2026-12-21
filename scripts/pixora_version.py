"""Identify the source build in Git checkouts and exported archives."""
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def current():
    stamp = ROOT / "BUILD.json"
    if stamp.is_file() and not (ROOT / ".git").exists():
        data = json.loads(stamp.read_text())
        return {key: str(data[key]) for key in ("version", "revision", "date")}
    notes = (ROOT / "CHANGELOG.md").read_text()
    release = re.search(r"^## (\d+\.\d+\.\d+) · (\d{4}-\d{2}-\d{2})", notes, re.M)
    version, date = release.groups() if release else ("0.0.0", "")
    revision = ""
    if (ROOT / ".git").exists():
        try:
            revision, date = subprocess.check_output(
                ["git", "-C", str(ROOT), "log", "-1", "--format=%H %cs"],
                text=True, stderr=subprocess.DEVNULL, timeout=3).strip().split()
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return dict(version=version, revision=revision, date=date)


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
