import QtQuick
import org.kde.notificationmanager as Manager
import plasma.applet.org.kde.plasma.notifications as Notification
import "qrc:/qt/qml/plasma/applet/org/kde/plasma/notifications" as N

N.NotificationPopup {
    popupWidth: 380
    property int jobState: modelInterface.jobState
    visible: true
    modelInterface {
        applicationName: "Dolphin"
        notificationType: Manager.Notifications.JobType
        jobState: Manager.Notifications.JobStateRunning
        percentage: 62
        suspendable: true
        killable: true
        jobDetails: QtObject {
            property bool hasDetails: false
            property url effectiveDestUrl: ""
            property int totalFiles: 12
            property int speed: 1024
            property int totalBytes: 200000
            property int processedBytes: 124000
        }
        applicationIconSource: "system-file-manager"
        summary: "Dateien werden kopiert"
        body: "7 von 12 Dateien"
        actionNames: ["open", "folder"]
        actionLabels: ["Öffnen", "Ordner anzeigen"]
        hasSomeActions: true
        configurable: true
    }
}
