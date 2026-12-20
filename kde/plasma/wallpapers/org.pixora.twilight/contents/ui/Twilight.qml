import QtQuick

Rectangle {
    id: scene
    property bool twinkle: true
    property bool panorama: false
    readonly property bool portrait: height > width
    readonly property string image: panorama
        ? (portrait ? "PixoraDuskPanoramaRight/contents/images/1080x1920.png"
                    : "PixoraDuskPanoramaLeft/contents/images/2560x1440.png")
        : (portrait ? "PixoraDuskPortrait/contents/images/1080x1920.png"
                    : "PixoraDusk/contents/images/3840x2160.png")
    color: "#211e29"
    clip: true

    Image {
        anchors.fill: parent
        source: Qt.resolvedUrl("../../../../../wallpapers/" + scene.image)
        fillMode: Image.PreserveAspectCrop
        smooth: false
    }

    // Use the same tint on both crops so the connected horizon stays seamless.
    Rectangle { anchors.fill: parent; color: "#4019162a" }

    Timer {
        id: timer
        property int step: 0
        interval: 420
        repeat: true
        running: scene.visible && scene.twinkle
        onTriggered: step = (step + 1) % 29
    }
    Repeater {
        model: scene.twinkle ? 18 : 0
        Item {
            required property int index
            readonly property int unit: Math.max(1, Math.round(Math.min(scene.width, scene.height) / 480))
            readonly property int phase: (timer.step + index * 11) % 29
            x: Math.round(scene.width * ((index * 37 + 4) % 97) / 100)
            y: Math.round(scene.height * ((index * 13 + 2) % 16) / 100)
            visible: phase < 5
            opacity: [0.3, 0.6, 0.9, 0.6, 0.3][phase] ?? 0
            Rectangle {
                width: parent.phase === 2 ? 3 * parent.unit : parent.unit
                height: parent.unit
                x: parent.phase === 2 ? -parent.unit : 0
                color: "#fff1cd"
            }
            Rectangle {
                visible: parent.phase === 2
                width: parent.unit
                height: 3 * parent.unit
                y: -parent.unit
                color: "#fff1cd"
            }
        }
    }
}
