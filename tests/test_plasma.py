"""Check the element names Plasma 6 consumes in Pixora Dusk."""

import configparser
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
STYLE = Path("kde/plasma/desktoptheme/pixora-dusk")
GENERATOR = Path("scripts/generate-plasma.mjs")
PARTS = "topleft top topright left center right bottomleft bottom bottomright".split()


class PlasmaStyleTest(unittest.TestCase):
    def test_logout_requires_matching_daycycle_assets(self):
        script = ROOT / "scripts/enable-logout.sh"
        shell = Path("plasma/shells/org.pixora.dusk")
        cycle = Path("plasma/wallpapers/org.pixora.daycycle")
        service = Path("dbus-1/services/org.kde.LogoutPrompt.service")
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            env = dict(os.environ, HOME=tmp, XDG_DATA_HOME=str(data))
            shutil.copytree(ROOT / "kde" / shell, data / shell)
            missing = subprocess.run([script, "--enable"], env=env, capture_output=True, text=True)
            if "does not match the supported logout layout" in missing.stderr:
                self.skipTest("Requires the supported Plasma logout layout")
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn(str(cycle), missing.stderr)
            self.assertFalse((data / service).exists())
            shutil.copytree(ROOT / "kde" / cycle, data / cycle)
            night = cycle / "contents/images/panorama-night.png"
            (data / night).write_bytes(b"damaged")
            mismatch = subprocess.run([script, "--enable"], env=env, capture_output=True, text=True)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn(str(cycle), mismatch.stderr)
            self.assertFalse((data / service).exists())
            shutil.copyfile(ROOT / "kde" / night, data / night)
            subprocess.run([script, "--enable"], env=env, check=True)
            self.assertEqual((data / service).read_bytes(), (ROOT / "kde" / service).read_bytes())

    def test_logout_is_opt_in(self):
        shell = Path("plasma/shells/org.pixora.dusk")
        metadata = json.loads((ROOT / "kde" / shell / "metadata.json").read_text())
        self.assertEqual(metadata["KPackageStructure"], "Plasma/Shell")
        self.assertEqual(metadata["KPlugin"]["Id"], shell.name)
        installer = (ROOT / "scripts/dusk-packages.txt").read_text()
        self.assertIn(str(shell), installer)
        service = Path("dbus-1/services/org.kde.LogoutPrompt.service")
        self.assertNotIn(str(service), installer)
        source = ROOT / "kde" / service
        script = ROOT / "scripts/enable-logout.sh"
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, XDG_DATA_HOME=tmp)
            dest = Path(tmp) / service
            dest.parent.mkdir(parents=True)
            dest.write_text("existing service")
            for option in ("--enable", "--disable"):
                self.assertNotEqual(subprocess.run([script, option], env=env, capture_output=True).returncode, 0)
                self.assertEqual(dest.read_text(), "existing service")
            dest.unlink()
            dest.symlink_to(source)
            self.assertNotEqual(subprocess.run([script, "--disable"], env=env, capture_output=True).returncode, 0)
            self.assertTrue(dest.is_symlink())
            dest.unlink()
            shutil.copyfile(source, dest)
            for _ in range(2):
                subprocess.run([script, "--disable"], env=env, check=True)
                self.assertFalse(dest.exists())

    def test_focus_is_opt_in(self):
        package = ROOT / "kde/kwin/effects/pixorafocus"
        metadata = json.loads((package / "metadata.json").read_text())
        self.assertFalse(metadata["KPlugin"]["EnabledByDefault"])
        self.assertNotIn("pixorafocusEnabled", (ROOT / "scripts/dusk-packages.txt").read_text())
        defaults = ElementTree.parse(package / "contents/config/main.xml")
        ui = ElementTree.parse(package / "contents/ui/config.ui")
        for name, value in (("Saturation", "45"), ("Brightness", "92"), ("Duration", "150")):
            self.assertEqual(defaults.findtext(f".//{{*}}entry[@name='{name}']/{{*}}default"), value)
            self.assertIsNotNone(ui.find(f".//widget[@name='kcfg_{name}']"))

    def test_window_switcher(self):
        defaults = configparser.ConfigParser()
        defaults.read(ROOT / "kde/plasma/look-and-feel/org.pixora.dusk/contents/defaults")
        name = defaults["kwinrc][WindowSwitcher"]["LayoutName"]
        package = ROOT / "kde/kwin/tabbox" / name
        metadata = json.loads((package / "metadata.json").read_text())
        self.assertEqual(metadata["KPackageStructure"], "KWin/WindowSwitcher")
        self.assertEqual(metadata["KPlugin"]["Id"], name)
        self.assertTrue((package / "contents/ui/main.qml").is_file())
        self.assertIn(str(package.relative_to(ROOT / "kde")),
                      (ROOT / "scripts/dusk-packages.txt").read_text())

    def test_sensor_faces(self):
        installer = (ROOT / "scripts/dusk-packages.txt").read_text()
        for name in ("coregrid", "cpupixels", "pixelring", "memorygrid", "network", "gpu", "dashboard"):
            face = ROOT / "kde/ksysguard/sensorfaces" / ("org.pixora." + name)
            with self.subTest(face=name):
                metadata = json.loads((face / "metadata.json").read_text())
                self.assertEqual(metadata["KPackageStructure"], "KSysguard/SensorFace")
                self.assertEqual(metadata["KPlugin"]["Id"], face.name)
                self.assertIn(str(face.relative_to(ROOT / "kde")), installer)
                for path in ("faceproperties", "ui/FullRepresentation.qml", "ui/CompactRepresentation.qml"):
                    self.assertTrue((face / "contents" / path).is_file(), path)

    def test_monitor_presets(self):
        installer = (ROOT / "scripts/dusk-packages.txt").read_text()
        for name in ("gpu", "dashboard"):
            app = ROOT / "kde/plasma/plasmoids" / ("org.pixora." + name)
            metadata = json.loads((app / "metadata.json").read_text())
            self.assertEqual(metadata["KPackageStructure"], "Plasma/Applet")
            self.assertEqual(metadata["KPlugin"]["Id"], app.name)
            self.assertEqual(metadata["X-Plasma-RootPath"], "org.kde.plasma.systemmonitor")
            self.assertIn(str(app.relative_to(ROOT / "kde")), installer)
            preset = configparser.ConfigParser()
            preset.read(app / "contents/config/faceproperties")
            self.assertEqual(preset["Config"]["chartFace"], app.name)
            sensors = json.loads(preset["Config"]["highPrioritySensorIds"])
            self.assertIn("gpu/gpu0/usage", sensors)
            if name == "dashboard":
                self.assertIn("cpu/cpu.*/usage", sensors)
                self.assertIn("memory/swap/used", sensors)
                self.assertIn("network/all/download", sensors)
                self.assertIn("network/all/upload", sensors)

    def elements(self, name, variant="", category="widgets"):
        svg = ROOT / STYLE / variant / category / (name + ".svg")
        tree = ElementTree.parse(svg)
        for node in tree.iter():
            if "opacity" in node.attrib:
                self.assertTrue(0 <= float(node.get("opacity")) <= 1, svg)
        ids = [node.get("id") for node in tree.iter() if "id" in node.attrib]
        self.assertEqual(len(ids), len(set(ids)), svg)
        return set(ids)

    def check_frames(self, ids, prefixes):
        for prefix in prefixes:
            for part in PARTS:
                self.assertIn(f"{prefix}-{part}" if prefix else part, ids)

    def test_desktop_widgets(self):
        for variant in ("", "opaque", "solid", "translucent"):
            ids = self.elements("background", variant)
            self.check_frames(ids, ["", "mask", "blurred", "blurred-mask"])
            for prefix in ("", "blurred-"):
                for side in ("left", "right", "top", "bottom"):
                    for kind in ("margin", "inset"):
                        self.assertIn(f"{prefix}hint-{side}-{kind}", ids)

    def test_panels(self):
        for variant in ("", "opaque", "solid", "translucent"):
            self.check_frames(self.elements("panel-background", variant), ["", "mask", "shadow", "thick"])
            self.check_frames(self.elements("tooltip", variant), ["", "mask", "shadow"])
        tasks = self.elements("tasks")
        for edge in ("", "north-", "east-", "west-"):
            for state in ("normal", "focus", "hover", "attention", "minimized", "progress"):
                self.check_frames(tasks, [edge + state])

    def test_panel_and_popup_shadows_are_clear(self):
        for variant in ("", "opaque", "solid", "translucent"):
            for name in ("widgets/panel-background.svg", "widgets/tooltip.svg", "dialogs/background.svg"):
                self.check_clear_shadow(ROOT / STYLE / variant / name)

    def check_clear_shadow(self, svg):
        tree = ElementTree.parse(svg)
        for part in PARTS:
            shadow = tree.find(f".//*[@id='shadow-{part}']")
            self.assertIsNotNone(shadow, svg)
            self.assertTrue(all(node.get("fill") == "none" for node in shadow), svg)

    def test_popups(self):
        for variant in ("", "opaque", "solid", "translucent"):
            with self.subTest(variant=variant):
                background = self.elements("background", variant, "dialogs")
                self.check_frames(background, ["", "mask", "shadow"])
                for side in ("left", "right", "top", "bottom"):
                    for kind in ("margin", "inset"):
                        self.assertIn(f"hint-{side}-{kind}", background)
                        self.assertIn(f"shadow-hint-{side}-{kind}", background)

        self.check_frames(self.elements("plasmoidheading"), ["header", "footer"])
        tabs = self.elements("tabbar")
        for edge in ("north", "south", "east", "west"):
            prefix = f"{edge}-active-tab"
            self.check_frames(tabs, [prefix])
            for side in ("left", "right", "top", "bottom"):
                self.assertIn(f"{prefix}-hint-{side}-margin", tabs)

    def test_controls(self):
        frames = {
            "button": "normal hover pressed focus shadow toolbutton-hover toolbutton-focus toolbutton-pressed",
            "lineedit": "base hover focus focusframe",
            "listitem": "normal pressed hover section",
            "viewitem": "normal hover selected selected+hover",
            "slider": "groove groove-highlight",
            "switch": "active inactive",
            "scrollbar": "background-horizontal background-vertical slider mouseover-slider",
            "bar_meter_horizontal": "bar-active bar-inactive",
            "bar_meter_vertical": "bar-active bar-inactive",
        }
        for name, prefixes in frames.items():
            self.check_frames(self.elements(name), prefixes.split())
        for name, expected in {
            "switch": "handle handle-active handle-hover handle-pressed handle-focus handle-shadow hint-bar-size",
            "checkmarks": "checkbox radiobutton",
            "radiobutton": "normal symbol checked hover focus shadow hint-size",
            "scrollbar": "hint-scrollbar-size",
            "busywidget": "busywidget",
            "line": "horizontal-line vertical-line",
        }.items():
            self.assertFalse(set(expected.split()) - self.elements(name), name)
        slider = self.elements("slider")
        for axis in ("horizontal", "vertical"):
            for state in ("handle", "focus", "hover", "shadow"):
                self.assertIn(f"{axis}-slider-{state}", slider)

    @unittest.skipUnless(shutil.which("node"), "Node.js required to regenerate artwork")
    def test_generated_svgs_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest / GENERATOR).parent.mkdir()
            shutil.copyfile(ROOT / GENERATOR, dest / GENERATOR)
            shutil.copy(ROOT / "scripts/pixel-sheet.mjs", dest / "scripts")
            subprocess.run(["node", dest / GENERATOR], check=True)
            for generated in (dest / STYLE).rglob("*.svg"):
                relative = generated.relative_to(dest)
                self.assertEqual((ROOT / relative).read_bytes(), generated.read_bytes(), relative)
