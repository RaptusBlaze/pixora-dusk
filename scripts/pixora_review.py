"""Read-only review dialog, with explicit confirmation and optional legacy cleanup."""
import json
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import folder_colors
import pixora_actions as actions
import pixora_theme as theme

LABELS = {
    "relink": ("Pfad aktualisieren", "Update path"),
    "accent_color": ("Akzentfarbe", "Accent color"),
    "rollback": ("Frühere Version wiederherstellen", "Restore previous version"),
    "repair": ("Reparieren", "Repair"), "update": ("Installieren / aktualisieren", "Install / update"),
    "reinstall": ("Neu installieren", "Reinstall"), "uninstall": ("Komponente entfernen", "Remove component"),
    "kvantum": ("Kvantum-Design", "Kvantum theme"),
    "global": ("Globales Design", "Global theme"), "widget": ("Anwendungsstil", "Application style"),
    "icons": ("Symbole", "Icons"), "cursor": ("Mauszeiger", "Cursor"),
    "library": ("Fensterdekoration", "Decoration engine"), "decoration": ("Fensterrahmen", "Window borders"),
    "border": ("Rahmenbreite", "Border width"), "automatic": ("Automatische Breite", "Automatic width"),
    "splash": ("Startbild", "Splash screen"), "style": ("Plasma-Stil", "Plasma style"),
    "palette": ("Farbschema", "Color scheme"), "switcher": ("Alt + Tab", "Alt + Tab"),
    "terminal": ("Konsole", "Konsole"), "kitty": ("Kitty", "Kitty"),
    "variant": ("Neovim · Palette", "Neovim · Palette"),
    "kitty_nvim": ("Kitty · Deckkraft", "Kitty · Opacity"),
    "kitty_style": ("Kitty · Darstellung", "Kitty · Appearance"),
    "kitty_tabs": ("Kitty · Tableiste", "Kitty · Tab bar"),
    "p10k": ("Powerlevel10k · Dusk", "Powerlevel10k · Dusk"),
    "add": ("Installieren", "Install"), "replace": ("Sichern + ersetzen", "Back up + replace"),
    "same": ("Aktuell", "Up to date"), "blocked": ("Konflikt", "Conflict"),
    "remove": ("Entfernen", "Remove"), "restore": ("Wiederherstellen", "Restore"),
    "edited": ("Bearbeitet · bleibt", "Edited · kept"), "used": ("In Gebrauch · bleibt", "In use · kept"),
    "legacy": ("Ältere Kopie · bleibt", "Older copy · kept"), "foreign": ("Unverwaltet · bleibt", "Unmanaged · kept"),
    "install": ("Pakete aktualisieren", "Update packages"), "all": ("Design aktivieren", "Activate theme"),
    "recover": ("Sicherung wiederherstellen", "Restore backup"),
    "apply": ("Übernehmen", "Apply"), "profile": ("Profil anlegen", "Create profile"),
}


def name(key, en):
    return LABELS.get(key, (key, key))[en]


def describe(key, value, en):
    if isinstance(value, dict):
        if value["plugin"] != theme.CYCLE:
            return value["plugin"]
        phase = (("Auto", "Morgen", "Tag", "Abend", "Nacht"),
                 ("Auto", "Dawn", "Day", "Dusk", "Night"))[en][value["mode"]]
        return " · ".join((phase, "Panorama" if value["panorama"] else "Solo",
                            ("Animiert", "Animated")[en] if value["animate"] else ("Statisch", "Static")[en]))
    if value == theme.MISSING:
        return ("Standard", "Default")[en]
    if key == "palette":
        return {"PixoraDusk": "Pixora Dusk", "PixoraMint": "Pixora Mint", "PixoraEmber": "Pixora Ember",
                "BreezeLight": "Breeze Light", "BreezeDark": "Breeze Dark"}.get(value, value)
    if key == "accent_color":
        try:
            return theme.accent_hex(value).upper()
        except ValueError:
            return value
    if key in theme.KITTY_EXTRAS:
        return " · ".join(value.splitlines()[1:-1])
    if key == "kitty":
        return next((line[2:] for line in value.splitlines()[1:] if line.startswith("# ")),
                    ("Eigene Farben", "Custom colors")[en])
    if key == "icons" and (choice := folder_colors.selection(value)):
        return folder_colors.describe(choice, en)
    if key == "splash" and value == "org.pixora.dusk":
        return "Pixora Dawn"
    return {"org.pixora.dusk": "Pixora Dusk", "pixora-dusk": "Pixora Dusk",
            "org.kde.breeze.desktop": "Breeze", "thumbnail_grid": ("Vorschauraster", "Thumbnail grid")[en],
            "__aurorae__svg__Pixora": "Pixora", "org.kde.kwin.aurorae": "Aurorae",
            "false": ("Aus", "Off")[en], "true": ("Ein", "On")[en]}.get(value, value)


def row(tree, *columns):
    entry = QTreeWidgetItem(tree, columns)
    for i, text in enumerate(columns):
        entry.setToolTip(i, text)
    return entry


def schedule_summary(content, en):
    if not content:
        return "—"
    values = json.loads(content)
    palette = describe("palette", values["palette"], en)
    return f'{values["day"]} Breeze Light · {values["night"]} {palette}'


class Review(QDialog):
    def __init__(self, parent, plan):
        super().__init__(parent)
        self.plan = plan
        self.en = parent.english
        en = self.en
        self.setWindowTitle(("Änderungsvorschau", "Review changes")[en])
        self.resize(820, 560)
        layout = QVBoxLayout(self)
        heading = QLabel(name(plan.action, en))
        heading.setObjectName("title")
        layout.addWidget(heading)
        self.options = {}
        if plan.action == "all":
            toggles = QHBoxLayout()
            for key, app in (("terminal", "Konsole"), ("kitty", "Kitty")):
                if plan.components is not None and app.lower() not in plan.components:
                    continue
                box = QCheckBox((app + " einbeziehen", "Include " + app)[en])
                box.setChecked(plan.preset[key])
                box.toggled.connect(self.rebuild)
                self.options[key] = box
                toggles.addWidget(box)
            layout.addLayout(toggles)
        if plan.action == "remove":
            self.legacy = QCheckBox(("Auch identische ältere Kopien und passende Verknüpfungen entfernen",
                                     "Also remove identical older copies and matching links")[en])
            self.legacy.toggled.connect(self.rebuild)
            layout.addWidget(self.legacy)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setHeaderLabels(("Bereich", "Bisher", "Danach") if not en else ("Component", "Before", "After"))
        self.tree.setColumnWidth(0, 195)
        self.tree.setColumnWidth(1, 268)
        layout.addWidget(self.tree)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.PlainText)
        layout.addWidget(self.note)
        buttons = QHBoxLayout()
        cancel = QPushButton(("Abbrechen", "Cancel")[en])
        cancel.clicked.connect(self.reject)
        cancel.setDefault(True)
        buttons.addWidget(cancel)
        buttons.addStretch()
        self.confirm = QPushButton(name(plan.action, en))
        self.confirm.setObjectName("remove" if plan.action == "remove" else "apply")
        self.confirm.setAutoDefault(False)
        self.confirm.clicked.connect(self.accept)
        buttons.addWidget(self.confirm)
        layout.addLayout(buttons)
        self.populate()

    def rebuild(self):
        try:
            preset = dict(self.plan.preset, **{k: box.isChecked() for k, box in self.options.items()})
            legacy = self.plan.action == "remove" and self.legacy.isChecked()
            self.plan = actions.build(self.plan.action, preset, self.plan.keys, legacy)
            self.populate()
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            self.tree.clear()
            self.confirm.setEnabled(False)
            self.note.setText(self.parent().translate(str(exc)))

    def populate(self):
        self.tree.clear()
        plan, en = self.plan, self.en
        for error in plan.errors:
            row(self.tree, name("blocked", en), self.parent().translate(error), "—")
        for key in plan.kept:
            row(self.tree, name(key, en), ("Extern geändert", "Changed externally")[en], ("Bleibt", "Kept")[en])
        for key, (old, new) in plan.changes.items():
            label = f'Monitor {old["screen"] + 1}' if isinstance(old, dict) else name(key, en)
            target = describe(key, new, en)
            if key == "terminal" and plan.action in ("all", "apply"):
                target = f'Pixora · {plan.preset["font"]} {plan.preset["size"]} pt'
            row(self.tree, label, describe(key, old, en), target)
        changed = bool(plan.changes or plan.integrations or plan.versions)
        for key, (old, new) in plan.versions.items():
            row(self.tree, key, old, ("Version merken · ", "Record version · ")[en] + new)
        for item in plan.integrations:
            if plan.action == "remove":
                row(self.tree, name("remove", en), str(item.path), "—")
            elif item.path.suffix == ".json":
                row(self.tree, ("Zeitplan", "Schedule")[en], schedule_summary(item.before, en),
                    schedule_summary(item.after, en))
            else:
                status = ("Aus", "An") if not en else ("Off", "On")
                title = (("Zeitplan bei Anmeldung", "Schedule at sign-in") if item.path.parent.name == "autostart"
                         else ("Ordnerfarben in Dolphin", "Dolphin folder colors"))[en]
                entry = row(self.tree, title, status[bool(item.before)], status[bool(item.after)])
                entry.setToolTip(0, str(item.path))
        for item in plan.files:
            if item.action == "same":
                continue
            changed |= item.action in ("remove", "restore", "recover", "add", "replace", "rollback")
            target = str(item.backup or item.path)
            if item.action in ("used", "foreign", "legacy", "edited", "blocked"):
                target = ("Bleibt erhalten", "Kept")[en]
            if item.action == "blocked" and item.backup:
                target = ("Sicherung fehlt oder ist verändert", "Backup missing or changed")[en]
            if item.action in ("recover", "rollback"):
                entry = row(self.tree, name("restore", en), str(item.backup), str(item.path))
                continue
            entry = row(self.tree, name(item.action, en), item.name, target)
            entry.setToolTip(1, str(item.path))
            if item.backup:
                entry.setToolTip(2, str(item.backup))
        if plan.errors:
            summary = ("Konflikte oder fehlende Programme zuerst beheben.", "Resolve conflicts or missing tools first.")[en]
        elif plan.action == "remove":
            kept = len(plan.kept) + sum(item.action not in ("remove", "restore") for item in plan.files)
            summary = (f"{kept} Einträge bleiben erhalten. Sicherungen, Voreinstellungen und Systempakete bleiben unberührt.",
                       f"{kept} entries kept. Backups, presets and system packages stay untouched.")[en]
        elif plan.action == "recover":
            summary = ("Nur zuletzt ersetzte Dateien werden zurückgesetzt. Neue Dateien und Einstellungen bleiben erhalten.",
                       "Only the last batch of replaced files will be restored. New files and settings are kept.")[en]
        elif plan.action == "uninstall":
            summary = ("Aktive, gemeinsam genutzte und bearbeitete Dateien bleiben erhalten.",
                       "Active, shared and edited files will be kept.")[en]
        elif not changed:
            summary = ("Alles aktuell.", "Already up to date.")[en]
        elif plan.action == "all":
            summary = ("Panel-Layout und Anmeldung bleiben erhalten. Einige Änderungen erfordern eine neue Sitzung.",
                       "Panel layout and login stay unchanged. Some changes require a new session.")[en]
        else:
            summary = ("Mit Abbrechen bleibt alles unverändert.", "Cancel to leave everything unchanged.")[en]
        self.note.setText(summary)
        self.confirm.setEnabled(changed and not plan.errors)
