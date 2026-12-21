"""Versioned release and development data. Downloaded code never runs in the manager."""
from dataclasses import dataclass
from datetime import date
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tarfile

BASE = "https://raptusblaze.github.io/pixora-dusk/"
CHANNELS = {"stable": ("stable.json", "pixora-dusk-stable.tar.gz"),
            "development": ("downloads.json", "pixora-dusk.tar.gz")}
MAX_METADATA = 128 * 1024
MAX_DOWNLOAD = 64 * 1024 ** 2
MAX_EXPANDED = 256 * 1024 ** 2
ROOTS = {"kde", "pixora", "pixora-dark", "pixora-accent", "extras"}


@dataclass(frozen=True)
class Release:
    channel: str
    build: dict
    changes: tuple
    size: int
    sha256: str
    recent: tuple = ()

    def since(self, installed):
        if not installed or not installed.get("revision"):
            return None
        if self.build["revision"] == installed["revision"]:
            return ()
        for i, (revision, _) in enumerate(self.recent):
            if installed["revision"] == revision:
                return tuple(subject for _, subject in self.recent[:i])
        return None

    @property
    def url(self):
        return BASE + CHANNELS[self.channel][1]


def release(channel, content):
    """Treat the publisher's response as data. URLs are always fixed locally."""
    if len(content) > MAX_METADATA:
        raise ValueError("downloads.json")
    try:
        data = json.loads(content)
        build = {k: data[k] for k in ("version", "revision", "date")}
        archive = data["archives"]["full"]
        date.fromisoformat(build["date"])
        if (data["schema"] != 1 or not re.fullmatch(r"\d+\.\d+\.\d+", build["version"])
                or not re.fullmatch("[a-f0-9]{40,64}", build["revision"])
                or archive["file"] != CHANNELS[channel][1]
                or type(archive["size"]) is not int or not 0 < archive["size"] <= MAX_DOWNLOAD
                or not re.fullmatch("[a-f0-9]{64}", archive["sha256"])
                or not isinstance(data["changes"], list)
                or not all(isinstance(s, str) for s in data["changes"])):
            raise ValueError
        recent = tuple((sha, text) for sha, text in data.get("recent", []))
        if recent and (recent[0][0] != build["revision"] or len(recent) > 65 or any(
                not re.fullmatch("[a-f0-9]{40,64}", sha) or not isinstance(text, str) for sha, text in recent)):
            raise ValueError
        return Release(channel, build, tuple(data["changes"][:12]), archive["size"], archive["sha256"], recent)
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError("Invalid Pixora update metadata") from exc


def unpack(info, content, target):
    """Extract only data trees into a new private directory. Create links last."""
    if len(content) != info.size or hashlib.sha256(content).hexdigest() != info.sha256:
        raise ValueError("SHA-256 · " + info.url)
    target.mkdir(mode=0o700)
    total, seen, links = 0, set(), {}
    with tarfile.open(fileobj=BytesIO(content), mode="r:gz") as archive:
        for index, member in enumerate(archive):
            path = Path(member.name)
            total += member.size
            if (index >= 30000 or total > MAX_EXPANDED or member.size < 0 or len(member.name) > 1024
                    or ".." in path.parts or path.is_absolute() or not path.parts
                    or path.parts[0] != "pixora-dusk" or path in seen):
                raise ValueError(member.name)
            seen.add(path)
            if len(path.parts) < 2 or path.parts[1] not in ROOTS:
                continue
            # Only install-login.py handles this system greeter. Its shared
            # artwork links do not belong in per-user update transactions.
            if path.parts[1:5] == ("kde", "plasma", "wallpapers", "org.pixora.login"):
                continue
            dest = target.joinpath(*path.parts[1:])
            if member.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                dest.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as src, dest.open("xb") as out:
                    while block := src.read(65536):
                        out.write(block)
                if member.mode & 0o111:
                    dest.chmod(0o755)
            elif member.issym() and not Path(member.linkname).is_absolute():
                links[dest] = member.linkname
            else:
                raise ValueError(member.name)
    for dest, link in links.items():
        # Links are copied to different roots. Forbid cross-component references
        # except the shared icon family and Plasma's color scheme.
        logical = dest.relative_to(target)
        path = Path(os.path.normpath(logical.parent / link))
        if (not path.parts or path.parts[0] == ".."
                or logical.parts[0] == "extras"
                or (logical.parts[0] == "kde" and not (
                    (logical.parts[:3] == ("kde", "icons", "PixoraDusk") and path.parts[:3] == logical.parts[:3])
                    or (str(logical) == "kde/plasma/desktoptheme/pixora-dusk/colors"
                        and str(path) == "kde/color-schemes/PixoraDusk.colors")))
                or (logical.parts[0].startswith("pixora") and path.parts[0] not in
                    {"pixora", "pixora-dark", "pixora-accent"})):
            raise ValueError(str(dest))
        dest.parent.mkdir(parents=True, exist_ok=True)
    for dest, link in links.items():
        dest.symlink_to(link)
    for dest in links:
        if not dest.resolve(strict=True).is_relative_to(target.resolve()):
            raise ValueError(str(dest))
    if not (target / "pixora/index.theme").is_file():
        raise ValueError("pixora/index.theme")
    return target
