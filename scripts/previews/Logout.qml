import QtQuick
import "../../kde/plasma/shells/org.pixora.dusk/contents/logout" as Pixora

Window {
    visible: true
    width: 1120
    height: 630
    Pixora.Logout {
        anchors.fill: parent
        preview: true
    }
}
