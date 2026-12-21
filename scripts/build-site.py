#!/usr/bin/env python3
"""Stage a bilingual Pages site, downloads and the manager's update manifest."""
import argparse
import gzip
import hashlib
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import tarfile
import tempfile
from urllib.parse import quote

from icon_archive import build as build_icon_archive
from pixora_publish import changes, safe_member, write_feed
from pixora_version import current, recent

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
IMAGE = "Pixora-Dusk-x86_64.AppImage"
FULL = ("pixora", "pixora-dark", "pixora-accent", "kde", "extras", "scripts", "docs",
        "aur", "Pixora-Setup.sh", "Pixora-Icons.sh", "favicon.svg", "README.md",
        "ICONS.md", "CHANGELOG.md", "ATTRIBUTION.md", "LICENSE.md", "LICENSES")
EXTRAS = ("extras", "ATTRIBUTION.md", "LICENSE.md", "LICENSES")


def snapshot(root, revision, dest):
    """Only distribute committed project files, never local or staged additions."""
    if not re.fullmatch(r"[a-f0-9]{40,64}", revision):
        raise ValueError("Build downloads from a Git checkout")

    contents = subprocess.check_output(["git", "archive", "--format=tar", revision, "--", *FULL], cwd=root)
    with tarfile.open(fileobj=BytesIO(contents)) as source:
        members = [entry for entry in source if not any(p.startswith(".") for p in Path(entry.name).parts)]
        source.extractall(dest, members=members, filter=safe_member)
    for entry in members:
        if entry.issym():
            target = (dest / entry.name).resolve(strict=True)
            if Path(entry.linkname).is_absolute() or not target.is_relative_to(dest):
                raise ValueError(f"Unsafe bundle link: {entry.name}")


def bundle(source, output, name, entries):
    """Keep actual launcher modes and relative links with deterministic tar headers."""
    archive = output / f"{name}.tar.gz"

    def normalize(entry):
        if entry.issym():
            link = source / Path(entry.name).relative_to(name)
            if link.resolve(strict=True).relative_to(source).parts[0] not in entries:
                raise ValueError(f"Link target excluded from {name}: {link}")
        else:
            entry.mode = 0o755 if entry.isdir() or entry.mode & 0o111 else 0o644
        entry.uid = entry.gid = entry.mtime = 0
        entry.uname = entry.gname = ""
        return entry

    with archive.open("wb") as stream, gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.GNU_FORMAT) as tar:
            if entries == EXTRAS:
                guide = source / "EXTRAS.md"
                guide.write_text(
                    "# Pixora Dusk extras\n\n"
                    "Follow the manual steps in [extras/README.md](extras/README.md) from this folder. "
                    "Setup and the Theme Manager are available in the full download.\n\n"
                    "Die manuellen Schritte in [extras/README.md](extras/README.md) gelten für diesen "
                    "Ordner. Setup und Theme Manager sind im Komplettpaket enthalten.\n",
                    encoding="utf-8")
                tar.add(guide, f"{name}/README.md", filter=normalize)
            for path in (*entries, "BUILD.json"):
                tar.add(source / path, f"{name}/{path}", filter=normalize)
    return archive


def source_links(source, revision, document, excluded):
    """Keep offline links local and pin references outside this download to its source."""
    guide = source / document

    def link(match):
        ref = match[1]
        if not ref.startswith(excluded):
            return match[0]
        path, marker, fragment = ref.partition("#")
        target = (guide.parent / path).resolve().relative_to(source)
        kind = "tree" if (source / target).is_dir() else "blob"
        url = f"https://github.com/RaptusBlaze/pixora-dusk/{kind}/{revision}/{quote(target.as_posix())}"
        return f"]({url}{marker}{fragment})"

    guide.write_text(re.sub(r"\]\(([^)]+)\)", link, guide.read_text(encoding="utf-8")), encoding="utf-8")


def downloads(source, output, version):
    # Work on the disposable snapshot only. The full guide keeps its KDE links.
    revision = version["revision"]
    (source / "BUILD.json").write_text(json.dumps(version, indent=2) + "\n", encoding="utf-8")
    source_links(source, revision, "README.md", ("CONTRIBUTING.md",))
    full = bundle(source, output, "pixora-dusk", FULL)
    source_links(source, revision, "extras/README.md", ("../kde/", "../README.md#"))
    source_links(source, revision, "ATTRIBUTION.md", ("kde/", "aur/"))
    archives = {
        "full": full,
        "icons": build_icon_archive(output, source),
        "extras": bundle(source, output, "pixora-dusk-extras", EXTRAS),
    }
    manifest = dict(schema=1, **version, changes=changes((source / "CHANGELOG.md").read_text()), archives={})
    manifest["recent"] = recent(version["revision"])
    for key, archive in archives.items():
        sha256 = hashlib.sha256(archive.read_bytes()).hexdigest()
        archive.with_suffix(".gz.sha256").write_text(f"{sha256}  {archive.name}\n", encoding="ascii")
        manifest["archives"][key] = dict(file=archive.name, size=archive.stat().st_size, sha256=sha256)
    write_feed(output, "development", manifest)
    return manifest


def stage_image(image, output, version):
    """Keep executables out of the manager's component update feed."""
    info = json.loads(image.with_name("appimage.json").read_text(encoding="utf-8"))
    if (image.name != IMAGE or info["file"] != IMAGE or image.is_symlink() or
            any(info[key] != version[key] for key in ("version", "revision", "date"))):
        raise ValueError("Build the AppImage from the same commit as the site")
    with tempfile.TemporaryDirectory(dir=output) as work:
        staged = Path(work) / IMAGE
        copyfile(image, staged)
        with staged.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if staged.stat().st_size != info["size"] or digest != info["sha256"]:
            raise ValueError("AppImage size or SHA-256 mismatch")
        staged.chmod(0o755)
        staged.replace(output / IMAGE)
    (output / (IMAGE + ".sha256")).write_text(f"{digest}  {IMAGE}\n", encoding="ascii")
    return info


def render(template, manifest, image=None):
    # Pre-render metadata so a direct link, checksum and size are usable without JS.
    fields = {key: manifest[key] for key in ("date", "revision", "version")}
    fields["short"] = fields["revision"][:8]
    downloads = dict(manifest["archives"])
    if image:
        downloads["appimage"] = image
    template = re.sub(r"{{([#^])appimage}}(.*?){{/appimage}}",
                      lambda m: m[2] if (m[1] == "#") == bool(image) else "", template, flags=re.S)
    for key, entry in downloads.items():
        size = entry["size"]
        fields[f"{key}_size"] = f"{size / 1024**2:.1f} MiB" if size >= 1024**2 else f"{size / 1024:.0f} KiB"
        fields[f"{key}_bytes"] = str(size)
        fields[f"{key}_file"] = entry["file"]
    return re.sub(r"{{(\w+)}}", lambda match: escape(fields[match[1]]), template)


def gallery(source, output):
    # Publish one image per drawing. All its aliases remain searchable.
    theme = source / "pixora/scalable"
    groups = {}
    for path in sorted(theme.rglob("*.svg")):
        target = path.resolve(strict=True).relative_to(theme)
        aliases = groups.setdefault(target, [])
        if path.is_symlink():
            aliases.append(path.stem)
    (output / "icons").mkdir(exist_ok=True)
    rows = []
    for i, (path, aliases) in enumerate(sorted(groups.items())):
        dest = f"icons/{i}.svg"
        copyfile(theme / path, output / dest)
        rows.append(dict(name=path.stem, category=path.parent.name, aliases=aliases,
                         src=dest, source=quote(path.as_posix())))
    (output / "catalog.js").write_text("const icons = " + json.dumps(rows) + ";\n", encoding="utf-8")
    print(f"Built {len(rows)} previews with {sum(map(len, groups.values()))} aliases")


def build(output=OUT, image=None):
    output.mkdir(exist_ok=True)
    version = current()
    with tempfile.TemporaryDirectory() as work:
        source = Path(work)
        snapshot(ROOT, version["revision"], source)
        manifest = downloads(source, output, version)
        gallery(source, output)
        copyfile(source / "favicon.svg", output / "favicon.svg")
        for name in ("desktop", "setup", "manager", "dashboard", "switcher", "lock", "windows",
                     "konsole", "controls"):
            copyfile(source / "kde" / f"{name}.png", output / f"{name}.png")
        for name in ("dolphin", "konsole", "plasma", "preferences-desktop-icons"):
            copyfile(source / "pixora/scalable/apps" / f"{name}.svg", output / f"{name}.svg")
        scenes = source / "kde/plasma/wallpapers/org.pixora.daycycle/contents/images"
        for phase in ("dawn", "day", "dusk", "night"):
            copyfile(scenes / f"wide-{phase}.png", output / f"{phase}.png")
    for name in ("style.css", "site.js"):
        copyfile(ROOT / "site" / name, output / name)
    copyfile(ROOT / ".github/social-preview.png", output / "social-preview.png")
    template = (ROOT / "site/index.html").read_text(encoding="utf-8")
    info = stage_image(image, output, version) if image else None
    if image is None:
        # A local archive-only rebuild must not retain an old executable.
        for name in (IMAGE, IMAGE + ".sha256"):
            (output / name).unlink(missing_ok=True)
    (output / "index.html").write_text(render(template, manifest, info), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--appimage", type=Path, help="Stage a tested AppImage and its checksum")
    build(image=parser.parse_args().appimage)
