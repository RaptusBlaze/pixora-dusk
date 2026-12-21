#!/usr/bin/env python3
"""Publish the last numbered release for managed data updates, including pre-split 0.2."""
import gzip
import hashlib
from io import BytesIO
from pathlib import Path
import re
import subprocess
import tarfile

from pixora_publish import changes, write_feed
from pixora_updates import CHANNELS, ROOTS
from pixora_version import recent

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build(output):
    tags = git("tag", "--merged", "HEAD").decode().splitlines()
    versions = [t for t in tags if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    if not versions:
        print("No numbered release in this checkout")
        return
    tag = max(versions, key=lambda t: tuple(map(int, t[1:].split("."))))
    revision, date = git("log", "-1", "--format=%H %cs", tag).decode().split()
    tree = set(git("ls-tree", "--name-only", revision).decode().splitlines())
    assets = ROOTS | {"mime", "LICENSE.md", "LICENSES", "ATTRIBUTION.md"}
    raw = git("archive", revision, "--", *sorted(tree.intersection(assets)))
    _, name = CHANNELS["stable"]
    output.mkdir(exist_ok=True, parents=True)
    archive = output / name
    with (tarfile.open(fileobj=BytesIO(raw)) as source, archive.open("wb") as stream,
          gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed,
          tarfile.open(fileobj=compressed, mode="w") as bundle):
        for entry in source:
            path = Path(entry.name)
            if path.parts[0] == "mime":
                path = Path("extras") / path
            elif "extras" not in tree and path.parts[0] == "kde" and len(path.parts) > 1 and (
                    path.parts[1] in ("kitty", "lazyvim", "nvim", "zsh")):
                path = Path("extras").joinpath(*path.parts[1:])
            handle = source.extractfile(entry) if entry.isfile() else None
            entry.name = "pixora-dusk/" + str(path)
            bundle.addfile(entry, handle)
    notes = git("show", revision + ":CHANGELOG.md").decode()
    data = dict(schema=1, version=tag[1:], revision=revision, date=date,
                changes=changes(notes, tag[1:]), recent=recent(revision),
                archives={"full": dict(file=name, size=archive.stat().st_size,
                                       sha256=hashlib.sha256(archive.read_bytes()).hexdigest())})
    write_feed(output, "stable", data)
    print(f"Built {tag} · {archive}")


if __name__ == "__main__":
    build(ROOT / "_site")
