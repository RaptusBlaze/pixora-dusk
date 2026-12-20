import QtQuick
import plasma.applet.org.kde.plasma.notifications as Notification
import "qrc:/qt/qml/plasma/applet/org/kde/plasma/notifications" as N

N.NotificationPopup {
    popupWidth: 380
    visible: true
    modelInterface {
        applicationName: "Dolphin"
        applicationIconSource: "system-file-manager"
        summary: "Kopiervorgang abgeschlossen"
        body: "12 Dateien nach Games kopiert."
        actionNames: ["open", "folder"]
        actionLabels: ["Öffnen", "Ordner anzeigen"]
        hasSomeActions: true
        configurable: true
    }
}
