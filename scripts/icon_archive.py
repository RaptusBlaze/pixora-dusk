"""Build a reproducible, self-contained download of the three icon themes."""
import argparse
import gzip
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "pixora-dusk-icons"
THEMES = ("pixora", "pixora-dark", "pixora-accent")


def theme_file(path):
    return path.name == "index.theme" or path.suffix in (".png", ".svg")


def build(output, root=ROOT):
    root = root.resolve()
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"{NAME}.tar.gz"

    def normalize(entry):
        relative = Path(entry.name).relative_to(NAME)
        if entry.issym():
            target = (root / relative).resolve(strict=True)
            if Path(entry.linkname).is_absolute() or not any(
                    target.is_relative_to(root / theme) for theme in THEMES):
                raise ValueError(f"Icon link leaves the bundle: {relative}")
            if target.is_file() and not theme_file(target):
                raise ValueError(f"Icon link points to an excluded file: {relative}")
            entry.mode = 0o777
        elif entry.isdir():
            entry.mode = 0o755
        elif entry.isfile():
            if relative.parts[0] in THEMES and not theme_file(relative):
                return None
            entry.mode = 0o755 if relative.as_posix() in ("Pixora-Icons.sh", "scripts/install.sh") else 0o644
        else:
            raise ValueError(f"Unsupported archive member: {relative}")
        entry.uid = entry.gid = entry.mtime = 0
        entry.uname = entry.gname = ""
        return entry

    data = BytesIO()
    with gzip.GzipFile(fileobj=data, mode="wb", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.GNU_FORMAT) as tar:
            for name in THEMES:
                if not (root / name / "index.theme").is_file():
                    raise ValueError(f"Missing theme: {name}")
                tar.add(root / name, f"{NAME}/{name}", filter=normalize)
            for name in ("Pixora-Icons.sh", "scripts/install.sh", "LICENSE.md", "LICENSES/CC0-1.0.txt"):
                tar.add(root / name, f"{NAME}/{name}", filter=normalize)
            tar.add(root / "docs/install-icons.md", f"{NAME}/README.md", filter=normalize)

    archive.write_bytes(data.getvalue())
    digest = hashlib.sha256(data.getvalue()).hexdigest()
    (output / f"{archive.name}.sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    print(f"Built {build(parser.parse_args().output)}")
