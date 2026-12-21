import QtQuick
import "../../kde/plasma/shells/org.pixora.dusk/contents/logout" as Pixora

Window {
    visible: true
    width: 1120
    height: 630
    readonly property bool ready: prompt.backgroundReady
    Pixora.Logout {
        id: prompt
        anchors.fill: parent
        preview: true
        // Keep the gallery reproducible without changing the greeter's schedule.
        daycycleClock: QtObject { readonly property date dateTime: new Date(2026, 0, 1, 18, 0) }
    }
}
