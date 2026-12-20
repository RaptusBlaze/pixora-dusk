import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.ksvg as KSvg

KSvg.FrameSvgItem {
    component Glyph: Image {
        property string name
        width: 32
        height: 32
        source: "../../pixora/scalable/" + name + ".svg"
        sourceSize: Qt.size(width, height)
        smooth: false
    }

    imagePath: "widgets/panel-background"
    Row {
        anchors.verticalCenter: parent.verticalCenter
        x: 10
        spacing: 4
        Item {
            width: 48
            height: 48
            Glyph {
                name: "places/start-here-kde"
                anchors.centerIn: parent
            }
        }
        KSvg.SvgItem {
            imagePath: "widgets/line"
            elementId: "vertical-line"
            width: 2
            height: 28
            y: 10
        }
        Repeater {
            model: ["focus", "normal", "minimized", "hover", "attention", "progress"]
            KSvg.FrameSvgItem {
                width: 54
                height: 48
                imagePath: "widgets/tasks"
                prefix: modelData
                Glyph {
                    name: "apps/" + ["dolphin", "firefox", "kitty", "kate", "gwenview", "konsole"][index]
                    anchors.centerIn: parent
                }
            }
        }
    }
    Row {
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        anchors.rightMargin: 16
        spacing: 14
        Glyph {
            name: "status/battery-full"
            width: 24
            height: 24
        }
        Glyph {
            name: "status/audio-volume-high"
            width: 24
            height: 24
        }
        Text {
            text: "18:42"
            font.pixelSize: 17
            color: "#f5ecdf"
        }
    }
}
