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
    ("Der Plasma-Stil ändert KRunner, Startmenü, Systemleiste und Plasma-Widgets gemeinsam.",
     "Plasma style changes KRunner, the application launcher, the panel and Plasma widgets together."),
    ("Farbe und Schrift gelten für neue Konsole-Fenster. Bestehende Profile bleiben erhalten.",
     "New Konsole windows use the selected colors and font. Existing profiles are preserved."),
    ("Die Farben gelten ab dem nächsten Kitty-Start. Schrift, Transparenz und Tastenkürzel bleiben erhalten.",
     "Colors take effect the next time Kitty starts. Your font, opacity and keyboard shortcuts are preserved."),
    ("Das Raster zeigt die geöffneten Fenster beim Wechsel mit Alt + Tab.",
     "The grid shows open windows when switching with Alt + Tab."),
    ("Installiert lokale Pixora-Pakete und sichert abweichende Versionen vor dem Update. "
     "Die systemweite Anmeldung bleibt unverändert.",
     "Installs local Pixora packages and backs up modified versions before updating. "
     "The system login screen stays unchanged."),
]

ENGLISH = {
    "Sprache": "Language",
    "Tageszeiten": "Day cycle",
    "Hintergrund": "Wallpaper",
    "Startbild": "Splash screen",
    "Plasma-Start": "Plasma startup",
    "Farben": "Colors",
    "Farbschema": "Color scheme",
    "Plasma-Stil": "Plasma style",
    "Terminalprofil": "Terminal profile",
    "Kitty-Farbschema": "Kitty color scheme",
    "Fensterumschalter": "Task switcher",
    "Pakete": "Packages",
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
