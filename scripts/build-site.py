#!/usr/bin/env python3
"""Stage the public GitHub Pages files without copying the checkout or symlinks."""
import json
from pathlib import Path
from shutil import copyfile
from urllib.parse import quote

from icon_archive import build as build_icon_archive

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
THEME = ROOT / "pixora/scalable"
KDE = ROOT / "kde"


def build():
    OUT.mkdir(exist_ok=True)
    build_icon_archive(OUT)
    for name in ("index.html", "style.css", "site.js"):
        copyfile(ROOT / "site" / name, OUT / name)
    copyfile(ROOT / ".github/social-preview.png", OUT / "social-preview.png")
    copyfile(ROOT / "favicon.svg", OUT / "favicon.svg")
    for name in ("desktop", "setup", "manager", "dashboard", "switcher", "lock", "windows"):
        copyfile(KDE / f"{name}.png", OUT / f"{name}.png")
    scenes = KDE / "plasma/wallpapers/org.pixora.daycycle/contents/images"
    for phase in ("dawn", "day", "dusk", "night"):
        copyfile(scenes / f"wide-{phase}.png", OUT / f"{phase}.png")

    # Publish one image per drawing. All its aliases remain searchable.
    groups = {}
    for path in sorted(THEME.rglob("*.svg")):
        target = path.resolve(strict=True).relative_to(THEME)
        aliases = groups.setdefault(target, [])
        if path.is_symlink():
            aliases.append(path.stem)
    (OUT / "icons").mkdir(exist_ok=True)
    rows = []
    for i, (path, aliases) in enumerate(sorted(groups.items())):
        dest = f"icons/{i}.svg"
        copyfile(THEME / path, OUT / dest)
        rows.append(dict(name=path.stem, category=path.parent.name, aliases=aliases,
                         src=dest, source=quote(path.as_posix())))
    (OUT / "catalog.js").write_text("const icons = " + json.dumps(rows) + ";\n", encoding="utf-8")
    print(f"Built {len(rows)} previews with {sum(map(len, groups.values()))} aliases")


if __name__ == "__main__":
    build()
