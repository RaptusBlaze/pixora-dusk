import QtQuick
import "../../kde/plasma/wallpapers/org.pixora.twilight/contents/ui" as Pixora

Window {
    visible: true
    width: 1440
    height: 810
    Pixora.Twilight {
        anchors.fill: parent
        panorama: true
        twinkle: false
    }
    Pixora.PixelClock {
        anchors.fill: parent
        instant: new Date(2026, 5, 21, 21, 48)
    }
}
