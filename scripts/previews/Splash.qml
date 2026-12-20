import QtQuick
import "../../kde/plasma/look-and-feel/org.pixora.dusk/contents/splash" as Pixora

Window {
    visible: true
    width: 1440
    height: 810
    Pixora.Splash {
        anchors.fill: parent
        stage: 4
        animated: false
    }
}
