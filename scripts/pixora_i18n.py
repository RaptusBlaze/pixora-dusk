"""English text for the German Pixora manager and its session backend."""


def system_language(languages):
    for tag in languages:
        code = tag.lower().split("-")[0].split("_")[0]
        if code in ("de", "en"):
            return code
    return "en"


NOTES = [
    ("Morgen ab 05 Uhr, Tag ab 09 Uhr, Abend ab 17 Uhr und Nacht ab 21 Uhr. "
     "Für ein durchgehendes Panorama alle beteiligten Bildschirme auswählen.",
     "Dawn starts at 05:00, day at 09:00, dusk at 17:00 and night at 21:00. "
     "Select all participating displays for a continuous panorama."),
    ("Das Startbild erscheint beim Anmelden. Die Vorschau von Pixora Dawn zeigt Stufe vier von sechs.",
     "The splash screen appears at login. The Pixora Dawn preview shows stage four of six."),
    ("Die Akzentfarbe gilt für KDE-Anwendungen. Plasma und Kvantum verwenden teilweise eigene Farben.",
     "The accent color applies to KDE applications. Plasma and Kvantum also use their own colors."),
    ("Teste die Bedienelemente direkt in der Vorschau. Öffne Qt-Anwendungen nach dem Übernehmen neu.",
     "Try the controls in the preview. Reopen Qt applications after applying the style."),
    ("Der Plasma-Stil ändert KRunner, Startmenü, Systemleiste und Plasma-Widgets gemeinsam.",
     "Plasma style changes KRunner, the application launcher, the panel and Plasma widgets together."),
    ("Farbe und Schrift gelten für neue Konsole-Fenster. Bestehende Profile bleiben erhalten.",
     "New Konsole windows use the selected colors and font. Existing profiles are preserved."),
    ("Die Palette gilt für Kitty und Pixora Dusk in Neovim. Beide neu starten. Die Deckkraft bleibt erhalten.",
     "The palette applies to Kitty and Pixora Dusk in Neovim. Restart both apps. Opacity stays unchanged."),
    ("Das Raster zeigt die geöffneten Fenster beim Wechsel mit Alt + Tab.",
     "The grid shows open windows when switching with Alt + Tab."),
    ("LazyVim lädt Pixora Dusk beim nächsten Start. Eine eigene Plugin-Datei lässt deine "
     "bisherige Farbauswahl unberührt. „Vorherige Einstellung“ entfernt nur diese Datei.",
     "LazyVim loads Pixora Dusk on the next start. A separate plugin file preserves your "
     "existing color scheme selection. “Restore previous” removes only that file."),
    ("Ordner und Laufwerke lassen sich unabhängig wählen. Mit Originalfarben behalten beide ihre eigenen Farben.",
     "Choose folder and drive designs separately. Select Original colors to keep each design’s own colors."),
    ("Installiert lokale Pixora-Pakete und sichert abweichende Versionen vor dem Update. "
     "Die systemweite Anmeldung bleibt unverändert.",
     "Installs local Pixora packages and backs up modified versions before updating. "
     "The system login screen stays unchanged."),
]

EXTRA_NOTES = {
    "kitty_nvim": (
        "Kitty wird bei aktivem Neovim vollständig deckend. Die Deckkraft gilt für das ganze Fenster. "
        "Erfordert Shell-Integration und einen Neustart von Kitty.",
        "Kitty becomes fully opaque when Neovim is active. Opacity applies to the whole window. "
        "Requires shell integration and a Kitty restart."),
    "kitty_style": (
        "Das optionale Profil ergänzt Powerline-Tabs, eine kurze Cursorspur und "
        "Hintergrundunschärfe auf unterstützten Systemen. Kitty danach neu starten.",
        "The optional profile adds Powerline tabs, a short cursor trail and background blur "
        "on supported systems. Restart Kitty afterwards."),
    "kitty_tabs": (
        "Gold markiert den aktiven Tab, ein Buch den Pager. Die Tableiste hat Vorrang vor Powerline. "
        "Kitty danach neu starten.",
        "Gold marks the active tab and a book marks a pager. This tab bar takes precedence over "
        "Powerline. Restart Kitty afterwards."),
    "p10k": (
        "Wechselt das Powerlevel10k-Profil in der .zshrc. Die bisherige Profildatei bleibt erhalten. "
        "Öffne danach eine neue Zsh mit Nerd Font.",
        "Switches the Powerlevel10k profile in .zshrc and keeps the previous profile file. "
        "Open a new Zsh shell with a Nerd Font afterwards."),
}

ENGLISH = {
    "Sprache": "Language",
    "Tageszeiten": "Day cycle",
    "Hintergrund": "Wallpaper",
    "Startbild": "Splash screen",
    "Plasma-Start": "Plasma startup",
    "Farben": "Colors",
    "Farbschema": "Color scheme",
    "Anwendungsstil": "Application style",
    "Stil": "Style",
    "Akzent": "Accent",
    "Aktuellen Stil behalten": "Keep current style",
    "Wie unter Farben": "Match Colors",
    "Installiert · Qt 6": "Installed · Qt 6",
    "Für den Pixora-Stil Kvantum für Qt 6 installieren und den Manager neu starten.":
        "Install Kvantum for Qt 6 and restart the manager to use the Pixora style.",
    "Plasma-Stil": "Plasma style",
    "Terminalprofil": "Terminal profile",
    "Kitty-Farbschema": "Kitty color scheme",
    "Kitty · Deckkraft für Neovim": "Kitty · Neovim opacity",
    "Kitty · Darstellung": "Kitty · Appearance",
    "Kitty · Tableiste": "Kitty · Tab bar",
    "Kitty nach dem Übernehmen neu starten.": "Restart Kitty after applying.",
    "Kitty · Eingerichtet": "Kitty · Configured",
    "Dusk für die nächste Zsh einrichten.": "Set up Dusk for the next Zsh session.",
    "Powerlevel10k · Dusk eingerichtet": "Powerlevel10k · Dusk configured",
    "Keine eindeutige Powerlevel10k-Profilzeile in einer regulären .zshrc gefunden.":
        "Expected one Powerlevel10k profile line in a regular .zshrc file.",
    "Konflikt · {}": "Conflict · {}",
    "Pixora Dusk für LazyVim einrichten.": "Set up Pixora Dusk for LazyVim.",
    "LazyVim · Pixora Dusk eingerichtet": "LazyVim · Pixora Dusk configured",
    "Keine LazyVim-Konfiguration mit Plugin-Import gefunden.":
        "No LazyVim configuration with a plugins import found.",
    "Abweichende Datei. Bitte zuerst die Pakete prüfen.": "File differs. Check Packages first.",
    "Fensterumschalter": "Task switcher",
    "Symbole": "Icons",
    "Ordner und Laufwerke": "Folders and drives",
    "Ordner": "Folders", "Laufwerke": "Drives", "Ordnerform": "Folder shape",
    "Originalfarben": "Original colors", "Ordnerfarben übernehmen": "Use folder colors",
    "Vorlage": "Preset", "Speichern …": "Save …", "Vorlage speichern": "Save preset",
    "Ordnerfarbe": "Folder color", "Symbolfarbe": "Symbol color", "Eigene Kombination": "Custom colors",
    "Violett · Himmelblau": "Violet · Sky blue", "Violett · Türkis": "Violet · Turquoise",
    "Himmelblau": "Sky blue", "Türkis": "Turquoise", "Weiß": "White", "Hellgelb": "Light yellow",
    "Lindgrün": "Lime", "Pfirsich": "Peach", "Lavendel": "Lavender", "Blau": "Blue",
    "Flieder": "Lilac", "Violett": "Violet", "Pflaume": "Plum", "Grün": "Green",
    "Petrol": "Deep teal", "Blaugrün": "Teal", "Koralle": "Coral", "Rot": "Red",
    "Rost": "Rust", "Weinrot": "Wine red", "Brombeere": "Blackberry", "Karmin": "Carmine",
    "Kupfer": "Copper", "Kontur": "Outline", "Grauviolett": "Gray violet", "Rosenholz": "Rosewood",
    "Schwarz": "Black", "KDE-Akzentfarbe": "KDE accent color",
    "Bitte einen neuen Namen ohne Schrägstrich wählen.": "Choose a new name without slashes.",
    "Vorlage konnte nicht gespeichert werden.": "Could not save preset.",
    "Ungültiges Basisdesign.": "Invalid base theme.",
    "Das lokale Ordnerdesign wurde extern geändert.": "The local folder theme has been modified externally.",
    "Pakete": "Packages",
    "Komponenten wählen …": "Choose components …",
    "Auswahl aktivieren …": "Activate selection …",
    "Sicherung wiederherstellen …": "Restore backup …",
    "Gesicherte Dateien wiederhergestellt.": "Backed-up files restored.",
    "Auswahl gespeichert. Die Komponenten sind installiert.": "Selection saved. Components installed.",
    "Ungültige Komponentenauswahl.": "Invalid component selection.",
    "Nicht genügend freier Speicherplatz.": "Not enough free disk space.",
    "Installation": "Installation",
    "Automatisch": "Automatic",
    "Morgen": "Dawn",
    "Tag": "Day",
    "Abend": "Dusk",
    "Nacht": "Night",
    "Animationen": "Animations",
    "Tageszeit": "Time of day",
    "Bildschirme": "Displays",
    "Darstellung": "Appearance",
    "Schrift": "Font",
    "Punktgröße": "Point size",
    "Beispiel": "Sample",
    "Interaktive Vorschau": "Interactive preview",
    "Voreinstellungen": "Presets",
    "Auswahl anwenden …": "Apply selection …",
    "Konsole einbeziehen": "Include Konsole",
    "Kitty einbeziehen": "Include Kitty",
    "Voreinstellung laden …": "Load preset …",
    "Auswahl exportieren …": "Export selection …",
    "Pixora Dusk aktivieren …": "Activate Pixora Dusk …",
    "Lokale Installation entfernen …": "Uninstall local packages …",
    "Die Auswahl hat sich geändert. Vorschau erneut öffnen.": "The selection has changed. Open the preview again.",
    "Geladen. Mit „Auswahl anwenden“ prüfen und aktivieren.": "Loaded. Use “Apply selection” to review and activate.",
    "Voreinstellung gespeichert.": "Preset saved.",
    "Ungültige Voreinstellung.": "Invalid preset.",
    "Entfernung abgeschlossen.": "Uninstall complete.",
    "Aktiver Tab": "Active tab",
    "Inaktiver Tab": "Inactive tab",
    "Auswahl": "Selection",
    "Quelle": "Source",
    "Vorschauraster": "Thumbnail grid",
    "Akzente": "Accents",
    "Vorherige Einstellung": "Restore previous",
    "Übernehmen": "Apply",
    "Pakete aktualisieren": "Update packages",
    "Aktiv · {}": "Active · {}",
    "KDE-Standard": "KDE default",
    "Kitty verwendet die bisherige Farbauswahl.": "Kitty is using its existing colors.",
    "Mindestens einen Bildschirm auswählen.": "Select at least one display.",
    "Für diese Auswahl ist keine Sicherung vorhanden.": "No backup is available for this selection.",
    "Vorherige Einstellung wiederhergestellt.": "Previous settings restored.",
    "Auswahl übernommen.": "Settings applied.",
    "Pakete installiert.": "Packages installed.",
    "Sicherung · {}": "Backup · {}",
    "Verknüpfte kitty.conf bitte direkt in Kitty verwalten.": "Manage the symlinked kitty.conf in Kitty.",
    "Der Theme-Block in kitty.conf ist nicht eindeutig.": "The theme block in kitty.conf is ambiguous.",
    "Kitty verwendet automatische Farbschemata. Bitte in Kitty auswählen.":
        "Kitty uses automatic color schemes. Select the theme in Kitty.",
    "Abweichende Kitty-Palette. Bitte zuerst die Pakete prüfen.":
        "The Kitty palette has changed. Check Packages first.",
    "Keine Antwort von Plasma": "No response from Plasma",
    "Desktop nicht verfügbar": "Desktop unavailable",
    "Extern geändert. Bitte zuerst den gespeicherten Stand prüfen.":
        "Changed outside Pixora. Check the saved settings first.",
    "KDE hat die Auswahl nicht übernommen.": "KDE did not apply the selection.",
    "Bitte zuerst die Pixora-Pakete installieren.": "Install the Pixora packages first.",
    "Bildschirm und Tageszeit auswählen.": "Select a display and a time of day.",
    "Bildschirm nicht mehr verfügbar.": "Display no longer available.",
    "Dieser Hintergrund wurde außerhalb von Pixora geändert.": "This wallpaper was changed outside Pixora.",
    "Plasma hat die Auswahl nicht vollständig übernommen.": "Plasma did not apply all selected settings.",
    "Bildschirm fehlt oder wurde extern geändert.": "Display missing or changed outside Pixora.",
    "Plasma hat den Hintergrund nicht wiederhergestellt.": "Plasma did not restore the wallpaper.",
    "Extern geänderte Einstellung bleibt erhalten.": "Settings changed outside Pixora were preserved.",
    "KDE hat die Einstellung nicht wiederhergestellt.": "KDE did not restore the setting.",
    "Ungültige Schrift": "Invalid font",
    "Konsole-Profil wurde extern geändert.": "The Konsole profile was changed outside Pixora.",
}
