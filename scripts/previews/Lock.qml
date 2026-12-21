import QtQuick
import "../../kde/plasma/wallpapers/org.pixora.twilight/contents/ui" as Pixora

Window {
    id: preview
    visible: true
    width: 1440
    height: 810
    readonly property bool ready: backdrop.ready
    readonly property date instant: new Date(2026, 5, 21, 21, 48)
    Pixora.Twilight {
        id: backdrop
        anchors.fill: parent
        clock: QtObject { readonly property date dateTime: preview.instant }
        twinkle: false
    }
    Pixora.PixelClock {
        anchors.fill: parent
        instant: preview.instant
    }
}
