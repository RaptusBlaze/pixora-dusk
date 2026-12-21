"""Exercise the published downloads and local links without a network or desktop session."""
import configparser
import hashlib
from html.parser import HTMLParser
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pixora_packages as packages
import pixora_updates as updates

spec = importlib.util.spec_from_file_location("build_site", ROOT / "scripts/build-site.py")
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


class Page(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.tags = []
        self.feed(content)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(dict(attrs))

    def values(self, name):
        return [tag[name] for tag in self.tags if name in tag]


@unittest.skipUnless((ROOT / ".git").exists(), "Pages downloads require a Git checkout")
class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.output = cls.work / "pages"
        site.build(cls.output)
        cls.manifest = json.loads((cls.output / "downloads.json").read_text())
        cls.html = (cls.output / "index.html").read_text()
        cls.page = Page(cls.html)

    def test_build_metadata_and_checksums(self):
        self.assertEqual(self.manifest["schema"], 1)
        self.assertEqual(set(self.manifest["archives"]), {"full", "icons", "extras"})
        self.assertRegex(self.manifest["revision"], r"^[0-9a-f]{40,64}$")
        for field in ("version", "date", "revision"):
            self.assertIn(self.manifest[field], self.html)
        self.assertNotIn("{{", self.html)
        for entry in self.manifest["archives"].values():
            name = entry["file"]
            content = (self.output / name).read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            self.assertEqual(entry["size"], len(content))
            self.assertEqual(entry["sha256"], digest)
            self.assertIn(str(len(content)), self.page.values("value"))
            self.assertIn(name, self.page.values("href"))
            self.assertIn(name + ".sha256", self.page.values("href"))
            self.assertEqual((self.output / (name + ".sha256")).read_text(), f"{digest}  {name}\n")

    def test_two_choices_with_or_without_a_built_image(self):
        self.assertNotIn("AppImage", self.html)
        self.assertEqual(self.html.count("<article>"), 2)
        image = self.work / site.IMAGE
        content = b"example image"
        image.write_bytes(content)
        stamp = {key: self.manifest[key] for key in ("version", "date", "revision")}
        stamp.update(file=image.name, size=len(content), sha256=hashlib.sha256(content).hexdigest())
        metadata = image.with_name("appimage.json")
        metadata.write_text(json.dumps(stamp))
        out = self.work / "with-image"
        out.mkdir()
        info = site.stage_image(image, out, self.manifest)
        html = site.render((ROOT / "site/index.html").read_text(), self.manifest, info)
        self.assertNotIn("{{", html)
        self.assertEqual(html.count("<article>"), 2)
        main, more = html.split('<details id="more-downloads">')
        self.assertIn(image.name, Page(main).values("href"))
        self.assertIn(image.name + ".sha256", Page(main).values("href"))
        self.assertIn("pixora-dusk-icons.tar.gz", Page(main).values("href"))
        for archive in ("pixora-dusk.tar.gz", "pixora-dusk-extras.tar.gz"):
            self.assertNotIn(archive, main)
            self.assertIn(archive, Page(more).values("href"))
        self.assertEqual((out / image.name).read_bytes(), content)
        self.assertEqual((out / (image.name + ".sha256")).read_text(), f"{stamp['sha256']}  {image.name}\n")
        image.write_bytes(b"corrupt image")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            site.stage_image(image, out, self.manifest)
        metadata.write_text(json.dumps(dict(stamp, revision="a" * 40)))
        with self.assertRaisesRegex(ValueError, "commit"):
            site.stage_image(image, out, self.manifest)
        self.assertEqual((out / image.name).read_bytes(), content)

    def test_scope_and_links(self):
        roots = {}
        for key, entry in self.manifest["archives"].items():
            roots[key] = set()
            prefix = entry["file"].removesuffix(".tar.gz")
            with tarfile.open(self.output / entry["file"]) as bundle:
                for member in bundle:
                    path = Path(member.name).relative_to(prefix)
                    self.assertFalse(any(part.startswith(".") or part == "__pycache__" for part in path.parts))
                    roots[key].add(path.parts[0])
                    if member.issym():
                        self.assertFalse(Path(member.linkname).is_absolute())
                        dest = os.path.normpath(os.path.join(os.path.dirname(member.name), member.linkname))
                        self.assertTrue(dest.startswith(prefix + "/"))
                        self.assertIsNotNone(bundle.getmember(dest))
        self.assertTrue({"pixora", "pixora-dark", "pixora-accent", "Pixora-Icons.sh"} <= roots["icons"])
        self.assertFalse({"extras", "kde", "Pixora-Setup.sh"} & roots["icons"])
        self.assertEqual(roots["extras"], set(site.EXTRAS) | {"README.md", "BUILD.json"})
        self.assertEqual(roots["full"], set(site.FULL) | {"BUILD.json"})

    def test_exported_manager_identifies_build_and_plans_icons(self):
        with tarfile.open(self.output / "pixora-dusk.tar.gz") as bundle:
            bundle.extractall(self.work, filter="data")
        source = self.work / "pixora-dusk"
        self.assertFalse((source / ".git").exists())
        for path in ("Pixora-Setup.sh", "Pixora-Icons.sh", "scripts/install-global-theme.sh"):
            self.assertTrue(os.access(source / path, os.X_OK))
        self.assertTrue((source / "pixora-dark/scalable").is_symlink())
        home = self.work / "mock home"
        home.mkdir()
        env = dict(PATH=os.environ["PATH"], HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
        build = subprocess.check_output(
            [sys.executable, "-B", "-c", "import json,pixora_version;print(json.dumps(pixora_version.current()))"],
            cwd=source / "scripts", env=env)
        self.assertEqual(json.loads(build), {k: self.manifest[k] for k in ("version", "revision", "date")})
        subprocess.run(["./scripts/install-global-theme.sh", "--components", "icons", "--dry-run"],
                       cwd=source, env=env, check=True, capture_output=True)
        self.assertFalse((home / ".local/share/icons").exists())

    def test_manual_installation_from_downloads(self):
        with tarfile.open(self.output / "pixora-dusk-icons.tar.gz") as bundle:
            guide = bundle.extractfile("pixora-dusk-icons/README.md").read().decode()
            self.assertIn("## Manual installation", guide)
            self.assertIn("~/.local/share/icons/", guide)

        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with tarfile.open(self.output / "pixora-dusk.tar.gz") as bundle:
                bundle.extractall(root, filter="data")
            source = root / "pixora-dusk"
            guide = (source / "docs/manual-desktop.md").read_text()
            data = root / "user data"
            installed = set()
            for items, folder in re.findall(r"^\| (.+?) \| `([^`]+/)` \|$", guide, re.M):
                for item in re.findall(r"`([^`]+)`", items):
                    dest = data / folder / Path(item).name
                    self.assertTrue(dest.resolve().is_relative_to(data))
                    self.assertTrue((source / item).resolve(strict=True).is_relative_to(source))
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    packages.copy_item(source / item, dest)
                    installed.add(dest.relative_to(data).as_posix())
            expected = {path for key in packages.DEFAULT_SELECTION for path in packages.COMPONENTS[key]}
            # The legacy Xcursor link lives outside XDG_DATA_HOME.
            self.assertEqual(installed, expected - {packages.CURSOR})
            shutil.rmtree(source)
            self.assertTrue((data / "icons/pixora-dark/scalable").is_symlink())
            self.assertTrue((data / "plasma/desktoptheme/pixora-dusk/colors").is_symlink())
            for link in data.rglob("*"):
                if link.is_symlink():
                    self.assertTrue(link.resolve(strict=True).is_relative_to(data), link)

    def test_guides_link_to_bundled_files_or_the_matching_commit(self):
        revision = self.manifest["revision"]
        for key in ("full", "extras"):
            archive = self.manifest["archives"][key]["file"]
            prefix = archive.removesuffix(".tar.gz") + "/"
            with tarfile.open(self.output / archive) as bundle:
                paths = set(bundle.getnames())
                for document in ("README.md", "extras/README.md", "ATTRIBUTION.md"):
                    guide = prefix + document
                    content = bundle.extractfile(guide).read().decode()
                    for link in re.findall(r"\]\(([^)]+)\)", content):
                        if link.startswith(("#", "https://")):
                            continue
                        path = os.path.normpath(os.path.join(os.path.dirname(guide), link.split("#")[0]))
                        self.assertIn(path, paths, (guide, link))
                    if document == "extras/README.md":
                        self.assertIn(f"/{revision}/README.md#guided-setup" if key == "extras"
                                      else "../README.md#guided-setup", content)

    def test_manager_can_use_published_component_sources(self):
        manifest, archive = updates.CHANNELS["development"]
        info = updates.release("development", (self.output / manifest).read_text())
        root = updates.unpack(info, (self.output / archive).read_bytes(), self.work / "download")
        self.assertFalse((root / "scripts").exists())
        self.assertFalse((root / "kde/plasma/wallpapers/org.pixora.login").exists())
        for component, names in packages.COMPONENTS.items():
            for name in names:
                # The manager generates these from the cursor and base Kvantum assets.
                if name == packages.CURSOR or name in packages.kvantum.STYLES[1:]:
                    continue
                path = packages.package_source(name).relative_to(ROOT)
                self.assertTrue((root / path).exists(), (component, path))

    def test_reject_incompatible_download_before_writing_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            output = Path(work)
            manifest, archive = updates.CHANNELS["development"]
            (output / archive).write_bytes(b"partial download")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                site.write_feed(output, "development", self.manifest)
            self.assertFalse((output / manifest).exists())

    def test_page_references_and_gallery(self):
        ids = self.page.values("id")
        self.assertEqual(len(ids), len(set(ids)))
        self.assertCountEqual(self.page.values("data-language"), ("en", "de"))
        self.assertIn("Nur Symbole", self.page.values("data-de"))
        for ref in self.page.values("src") + self.page.values("href"):
            if ref.startswith("#"):
                self.assertIn(ref[1:], ids)
            elif not ref.startswith("https://"):
                self.assertTrue((self.output / ref).is_file(), ref)
        for name in self.page.values("data-view") + self.page.values("data-phase"):
            self.assertTrue((self.output / f"{name}.png").is_file())
        gallery = (self.output / "catalog.js").read_text()
        icons = json.loads(gallery.removeprefix("const icons = ").removesuffix(";\n"))
        self.assertTrue(any(icon["aliases"] for icon in icons))
        for icon in icons:
            self.assertTrue((self.output / icon["src"]).is_file())

    def test_preview_uses_the_installed_color_schemes(self):
        self.assertIn("#colors", self.page.values("href"))
        self.assertIn("profiles", self.page.values("id"))  # Keep old links working.
        self.assertFalse(self.page.values("data-profile"))
        buttons = {tag["data-scheme"]: tag["aria-pressed"] for tag in self.page.tags
                   if "data-scheme" in tag and "aria-pressed" in tag}
        self.assertEqual(buttons, {"dusk": "true", "mint": "false", "ember": "false"})
        css = (self.output / "style.css").read_text()
        for key in buttons:
            scheme = configparser.ConfigParser(interpolation=None)
            scheme.read(ROOT / "kde/color-schemes" / f"Pixora{key.title()}.colors")
            self.assertIn(scheme["General"]["Name"], self.html)
            rule = re.search(rf"\[data-scheme={key}\]\s*\{{([^}}]+)\}}", css)
            self.assertIsNotNone(rule)
            for var, name in (("selection", "BackgroundNormal"), ("focus", "DecorationFocus")):
                rgb = bytes(map(int, scheme["Colors:Selection"][name].split(",")))
                self.assertRegex(rule[1], rf"--{var}:\s*#{rgb.hex()}\b")

    @unittest.skipUnless(shutil.which("node"), "JavaScript syntax check needs Node")
    def test_scripts_parse(self):
        for name in ("catalog.js", "site.js"):
            subprocess.run(["node", "--check", self.output / name], check=True)


class ChangeNotesTest(unittest.TestCase):
    def test_plain_text_and_release_fallback(self):
        notes = "# History\n## Unreleased\n\n## 0.1.0\n- Added [icons](URL) and\n  `setup`\n## Older\n- Older"
        self.assertEqual(site.changes(notes), ["Added icons and setup"])
        self.assertEqual(len(site.changes("## Unreleased\n" + "- Added\n" * 22)), 12)

    def test_stable_changes_match_the_tag(self):
        notes = "## Unreleased\n- Draft\n## 0.3.0 · 2026-12-21\n- Added `setup`\n## 0.2.0\n- Older"
        self.assertEqual(site.changes(notes, "0.3.0"), ["Added setup"])
        self.assertEqual(site.changes(notes, "0.2.0"), ["Older"])
        self.assertEqual(site.changes(notes, "0.1.0"), [])


@unittest.skipUnless(shutil.which("git"), "Snapshot test needs Git")
class SnapshotTest(unittest.TestCase):
    def test_only_approved_committed_files_and_internal_links(self):
        with tempfile.TemporaryDirectory() as work, patch.object(site, "FULL", ("scripts",)):
            checkout = Path(work) / "repo"
            scripts = checkout / "scripts"
            scripts.mkdir(parents=True)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false",
                     "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
                    cwd=checkout, env=dict(PATH=os.environ["PATH"], HOME=work), text=True).strip()

            git("init", "--quiet")
            (checkout / "unrelated.txt").touch()
            (scripts / ".private").touch()
            (scripts / "script.py").write_text("committed")
            changelog = checkout / "CHANGELOG.md"
            changelog.write_text("## 0.2.0 · 2026-12-20\n")
            git("add", ".")
            git("commit", "-qm", "snapshot")
            changelog.write_text("## 9.9.9 · 2026-12-21\n")
            (scripts / "script.py").write_text("changed")
            (scripts / "staged.py").touch()
            git("add", ".")
            (scripts / "local.py").touch()
            build = site.current(checkout)
            self.assertEqual(build["revision"], git("rev-parse", "HEAD"))
            self.assertEqual(build["version"], "0.2.0")
            dest = Path(work) / "snapshot"
            site.snapshot(checkout, git("rev-parse", "HEAD"), dest)
            self.assertEqual(list(dest.iterdir()), [dest / "scripts"])
            self.assertEqual(list((dest / "scripts").iterdir()), [dest / "scripts/script.py"])
            self.assertEqual((dest / "scripts/script.py").read_text(), "committed")
            (scripts / "bad").symlink_to("../../private")
            git("add", "scripts/bad")
            git("commit", "-qm", "outside link")
            with self.assertRaises((tarfile.FilterError, ValueError)):
                site.snapshot(checkout, git("rev-parse", "HEAD"), Path(work) / "unsafe")
