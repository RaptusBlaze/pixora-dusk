"""Build update feeds and exercise the manager's reader before publishing."""
import json
from pathlib import Path
import re
import tarfile
import tempfile

from pixora_updates import CHANNELS, release, unpack


def safe_member(member, destination):
    """Keep the link spelling used in the icon archive and package fingerprints."""
    checked = tarfile.data_filter(member, destination)
    if member.issym() and member.linkname != checked.linkname and ".." not in Path(member.linkname).parts:
        checked = checked.replace(linkname=member.linkname)
    return checked


def changes(notes, version=None):
    """Use the tagged section for stable builds and the latest notes for main."""
    for section in re.split(r"^## ", notes, flags=re.M)[1:]:
        heading, _, body = section.partition("\n")
        if version and heading.split()[:1] != [version]:
            continue
        items = re.findall(r"^- (.+(?:\n +.+)*)", body, flags=re.M)
        if items or version:
            return [re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", " ".join(line.replace("`", "").split()))
                    for line in items[:12]]
    return []


def write_feed(output, channel, data):
    """Both the Pages job and local builds must catch incompatible archives."""
    manifest, archive = CHANNELS[channel]
    content = json.dumps(data, indent=2) + "\n"
    info = release(channel, content)
    with tempfile.TemporaryDirectory() as work:
        unpack(info, (output / archive).read_bytes(), Path(work) / "update")
    (output / manifest).write_text(content, encoding="utf-8")
