"""Read-only review dialog, with explicit confirmation and optional legacy cleanup."""
from collections import Counter
import json
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import folder_colors
import pixora_actions as actions
from pixora_packages import COMPONENTS, component_selection
import pixora_theme as theme

TITLES = {
    "icons": ("Symbole", "Icons"), "plasma": ("Plasma und Farben", "Plasma and colors"),
    "frames": ("Fensterrahmen", "Window frames"), "cursors": ("Mauszeiger", "Cursors"),
    "wallpapers": ("Hintergründe", "Wallpapers"), "widgets": ("Widgets", "Widgets"),
    "kvantum": ("Kvantum", "Kvantum"), "konsole": ("Konsole", "Konsole"), "kitty": ("Kitty", "Kitty"),
    "nvim": ("Neovim", "Neovim"), "lazyvim": ("LazyVim", "LazyVim"),
    "p10k": ("Powerlevel10k", "Powerlevel10k"), "mime": ("Dateitypen", "File types"),
}

LABELS = {
    "relink": ("Pfad aktualisieren", "Update path"),
    "accent_color": ("Akzentfarbe", "Accent color"),
    "rollback": ("Frühere Version wiederherstellen", "Restore previous version"),
    "repair": ("Reparieren", "Repair"), "update": ("Installieren / aktualisieren", "Install / update"),
    "reinstall": ("Neu installieren", "Reinstall"), "uninstall": ("Komponente entfernen", "Remove component"),
    "replace_rules": ("Sichern und ersetzen", "Back up and replace"),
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
    "same": ("Aktuell", "Up to date"), "blocked": ("Geschützt", "Protected"),
    "remove": ("Entfernen", "Remove"), "restore": ("Wiederherstellen", "Restore"),
    "edited": ("Bearbeitet · bleibt", "Edited · kept"), "used": ("In Gebrauch · bleibt", "In use · kept"),
    "legacy": ("Ältere Kopie · bleibt", "Older copy · kept"), "foreign": ("Unverwaltet · bleibt", "Unmanaged · kept"),
    "install": ("Pakete aktualisieren", "Update packages"), "all": ("Design aktivieren", "Activate theme"),
    "recover": ("Sicherung wiederherstellen", "Restore backup"),
    "apply": ("Übernehmen", "Apply"), "profile": ("Profil anlegen", "Create profile"),
}


def name(key, en):
    return LABELS.get(key, (key, key))[en]


def problem_text(manager, issue):
    if issue == "update-mime-database":
        return ("Installiere „shared-mime-info“, damit Pixora Dateitypen registrieren kann.",
                "Install shared-mime-info so Pixora can register file types.")[manager.english]
    return manager.translate(issue)


def conflict_text(item, en):
    """Explain what the manager is protecting without requiring the user to decode a path."""
    messages = {
        "overlay": ("Der Ordner enthält eigene Symbole.", "This folder contains custom icons."),
        "incomplete_theme": ("Dem installierten Symbolthema fehlt die Datei index.theme.",
                             "The installed icon theme is missing index.theme."),
        "link": ("Eine Verknüpfung verweist auf einen anderen Speicherort.",
                 "A link points to a different location."),
        "location": ("Der Zielordner liegt außerhalb des sicheren Installationsbereichs.",
                     "The destination is outside the safe installation area."),
        "occupied": ("Der Name ist bereits durch eine andere Datei oder einen Ordner belegt.",
                     "Another file or folder already uses this name."),
        "external": ("Hier liegt bereits eine eigene Datei.", "There is already a custom file here."),
        "custom": ("Eigene Änderungen bleiben erhalten. Zum Ersetzen einzeln aktualisieren.",
                   "Local changes are kept. Update this component separately to replace them."),
        "edited": ("Die Datei wurde nach der Installation geändert.", "The file was edited after installation."),
        "custom_style": ("Hier liegt bereits ein eigener Kvantum-Stil.", "A custom Kvantum style is already here."),
        "source": ("Diese Datei fehlt in der gewählten Quelle.", "The selected source is missing this file."),
        "launcher": ("Der Menüeintrag wurde angepasst.", "The menu entry was customized."),
    }
    return messages.get(item.reason, ("Pixora lässt diese Datei unverändert.", "Pixora will keep this file."))[en]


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
        self.heading = QLabel(name(plan.action, en))
        self.heading.setWordWrap(True)
        self.heading.setObjectName("title")
        layout.addWidget(self.heading)
        if plan.skipped:
            kept = QLabel()
            kept.setTextFormat(Qt.PlainText)
            kept.setWordWrap(True)
            kept.setObjectName("note")
            lines = [("Diesmal übersprungen", "Skipped this time")[en]]
            for key, issue in plan.skipped.items():
                reason = problem_text(parent, issue) if isinstance(issue, str) else conflict_text(issue, en)
                lines.append(TITLES[key][en] + " · " + reason)
            kept.setText("\n".join(lines))
            layout.addWidget(kept)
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
        self.cancel = QPushButton(("Abbrechen", "Cancel")[en])
        self.cancel.clicked.connect(self.reject)
        self.cancel.setDefault(True)
        buttons.addWidget(self.cancel)
        buttons.addStretch()
        self.confirm = QPushButton(name(plan.action, en))
        self.confirm.setObjectName("remove" if plan.action == "remove" else "apply")
        self.confirm.setAutoDefault(False)
        self.confirm.clicked.connect(self.accept)
        buttons.addWidget(self.confirm)
        layout.addLayout(buttons)
        self.populate()
        if plan.action in ("install", "update", "repair", "reinstall", "uninstall", "rollback", "replace_rules"):
            self.resize(820, min(560, 220 + 38 * (self.tree.topLevelItemCount() + len(plan.skipped))))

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

    def package_rows(self):
        """Group by component and let users expand just the file changes they want to inspect."""
        plan, en = self.plan, self.en
        keys = component_selection(plan.keys) if plan.keys else plan.components or COMPONENTS
        groups = {}
        for item in plan.files:
            if item.action == "same" and item.name not in plan.versions:
                continue
            owners = [TITLES[k][en] for k in keys if k not in plan.skipped and item.name in COMPONENTS[k]]
            title = " + ".join(owners) or item.name
            groups.setdefault(title, []).append(item)

        self.tree.setRootIsDecorated(True)
        self.tree.setColumnCount(2)
        self.tree.setColumnWidth(0, 300)
        self.tree.setHeaderLabels(("Komponente", "Änderungen") if not en else ("Component", "Changes"))
        def operation(item):
            if item.name in plan.versions:
                return " → ".join(plan.versions[item.name])
            return name(item.action, en)

        for title, items in groups.items():
            counts = Counter(map(operation, items))
            summary = "   ·   ".join(f"{n} × {op}" if n > 1 else op for op, n in counts.items())
            parent = row(self.tree, title, summary)
            for item in items:
                child = row(parent, item.path.name, operation(item))
                child.setToolTip(0, str(item.path))
                child.setToolTip(1, str(item.path))
            if plan.action == "replace_rules":
                parent.setExpanded(True)
        self.tree.setVisible(bool(groups))

    def populate(self):
        self.tree.clear()
        plan, en = self.plan, self.en
        grouped = not plan.errors and plan.action in ("install", "update", "repair", "reinstall", "replace_rules")
        if plan.version_only:
            self.confirm.setText(("Version speichern", "Record version")[en])
        if grouped:
            self.package_rows()
        elif plan.action in ("install", "update", "repair", "reinstall", "uninstall", "rollback", "replace_rules"):
            self.tree.setHeaderLabels(("Aktion", "Datei", "Ziel") if not en else
                                      ("Action", "File", "Destination"))
        explained = {str(i.path) for i in plan.files if i.action in ("blocked", "used")}
        for error in plan.errors:
            if error not in explained:
                row(self.tree, ("Hinweis", "Notice")[en], problem_text(self.parent(), error), "—")
        for key in plan.kept:
            row(self.tree, name(key, en), ("Extern geändert", "Changed externally")[en], ("Bleibt", "Kept")[en])
        for key, (old, new) in plan.changes.items():
            label = f'Monitor {old["screen"] + 1}' if isinstance(old, dict) else name(key, en)
            target = describe(key, new, en)
            if key == "terminal" and plan.action in ("all", "apply"):
                target = f'Pixora · {plan.preset["font"]} {plan.preset["size"]} pt'
            row(self.tree, label, describe(key, old, en), target)
        changed = bool(plan.changes or plan.integrations or plan.versions) or any(
            item.action in ("remove", "restore", "recover", "add", "replace", "rollback") for item in plan.files)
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
        for item in (() if grouped else plan.files):
            if item.action == "same":
                continue
            target = str(item.backup or item.path)
            if item.action in ("used", "foreign", "legacy", "edited", "blocked"):
                target = ("Bleibt erhalten", "Kept")[en]
            if item.action == "blocked" and item.reason:
                target = conflict_text(item, en)
            elif item.action == "blocked" and item.backup:
                target = ("Sicherung fehlt oder ist verändert", "Backup missing or changed")[en]
            if item.action in ("recover", "rollback"):
                entry = row(self.tree, name("restore", en), str(item.backup), str(item.path))
                continue
            entry = row(self.tree, name(item.action, en), item.name, target)
            entry.setToolTip(1, str(item.path))
            if item.backup:
                entry.setToolTip(2, str(item.backup))
        if plan.errors and plan.action == "uninstall" and any(i.action == "used" for i in plan.files):
            summary = ("Noch in Gebrauch. Deaktiviere die Komponente oder wähle zuerst ein anderes Design.",
                       "Still in use. Deactivate the component or switch to another theme first.")[en]
        elif plan.errors and explained:
            summary = ("Die Dateien bleiben erhalten. Öffne die Komponente unter „Pakete“ für die nächsten Schritte.",
                       "Your files will be kept. Open the component in Packages for next steps.")[en]
        elif plan.errors:
            summary = ("Bitte prüfe die Hinweise oben. Es wurde nichts geändert.",
                       "Check the messages above. Nothing has changed.")[en]
        elif plan.action == "replace_rules":
            summary = ("Pixora sichert deine bisherigen Regeln vor dem Ersetzen. "
                       "Beim Deinstallieren stellt Pixora sie wieder her.",
                       "Pixora will back up your rules before replacing them. "
                       "Uninstalling restores your previous rules.")[en]
            self.cancel.setText(("Meine Regeln behalten", "Keep my rules")[en])
        elif plan.skipped and not plan.files:
            summary = ("Es gibt nichts zu ändern. Deine Auswahl bleibt erhalten.",
                       "No changes to make. Your selection stays unchanged.")[en]
        elif plan.skipped and not changed:
            summary = ("Alle übrigen Komponenten sind aktuell.", "All other components are up to date.")[en]
        elif plan.skipped and plan.version_only:
            summary = ("Nur die Versionsangaben der übrigen Komponenten ändern sich.",
                       "Only the version records for the remaining components will change.")[en]
        elif plan.version_only:
            summary = ("Alle Dateien stimmen überein. Pixora speichert nur den Versionsstand.",
                       "All files match. Pixora will only record the version.")[en]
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
        elif plan.action in ("update", "repair", "reinstall", "install") and any(i.action == "replace" for i in plan.files):
            self.cancel.setText(("Meine Dateien behalten", "Keep my files")[en])
            self.confirm.setText(("Sichern und ersetzen", "Back up and replace")[en])
            summary = ("Pixora sichert deine bisherigen Dateien. Unter „Weitere Aktionen“ kannst du sie wiederherstellen.",
                       "Pixora will back up your files. You can restore them under More actions.")[en]
        elif plan.action == "update":
            self.confirm.setText(("Installieren", "Install")[en])
            summary = ("Mit Abbrechen bleibt alles unverändert.", "Cancel to leave everything unchanged.")[en]
        elif plan.action == "all":
            summary = ("Panel-Layout und Anmeldung bleiben erhalten. Einige Änderungen erfordern eine neue Sitzung.",
                       "Panel layout and login stay unchanged. Some changes require a new session.")[en]
        else:
            summary = ("Mit Abbrechen bleibt alles unverändert.", "Cancel to leave everything unchanged.")[en]
        if plan.skipped and changed and not plan.errors and not plan.version_only:
            self.confirm.setText(("Übrige aktualisieren", "Update remaining")[en])
            summary = ("Deine Auswahl für künftige Updates bleibt erhalten.",
                       "Your selection for future updates stays unchanged.")[en]
        self.note.setText(summary)
        self.confirm.setEnabled(changed and not plan.errors)
        if plan.action in ("install", "update", "repair", "reinstall", "uninstall", "replace_rules") and not self.confirm.isEnabled():
            self.confirm.hide()
            self.cancel.setText(("Schließen", "Close")[en])
