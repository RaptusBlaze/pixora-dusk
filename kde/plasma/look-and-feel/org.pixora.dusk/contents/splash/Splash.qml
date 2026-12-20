// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    property int stage: 0
    property bool animated: Kirigami.Units.longDuration > 1
    readonly property int completed: Math.max(0, Math.min(6, stage))
    readonly property int unit: Math.max(1, Math.round(Math.min(width, height) / 300))
    readonly property bool portrait: height > width
    readonly property bool ready: sky.status === Image.Ready && mark.status === Image.Ready
    color: "#17152a"
    clip: true

    Image {
        id: sky
        anchors.fill: parent
        source: "../../../../../wallpapers/PixoraDawn/contents/images/"
                + (root.portrait ? "1080x1920.png" : "3840x2160.png")
        fillMode: Image.PreserveAspectCrop
        smooth: false
    }

    // Let dawn brighten as Plasma starts. Only KDE advances the progress bar.
    Rectangle {
        anchors.fill: parent
        color: "#18152f"
        opacity: 0.65 - root.completed * 0.09
        Behavior on opacity {
            enabled: root.animated
            NumberAnimation { duration: Kirigami.Units.longDuration }
        }
    }
    Timer {
        id: shimmer
        property int step: 0
        running: root.animated && root.visible && root.completed < 6
        repeat: true
        interval: 160
        onTriggered: step = (step + 1) % 48
    }
    Repeater {
        model: 12
        Item {
            required property int index
            readonly property int phase: (shimmer.step + 7 * index) % 24
            x: Math.round(root.width * (0.05 + index * 0.08))
            y: Math.round(root.height * (0.04 + (index * 13 % 19) / 100))
            width: root.unit * 5
            height: width
            opacity: [0.25, 0.6, 1, 0.8, 0.5, 0.25][phase] ?? 0
            Rectangle { anchors.centerIn: parent; width: root.unit; height: parent.height; color: "#ffdaa8" }
            Rectangle { anchors.centerIn: parent; width: parent.width; height: root.unit; color: "#ffdaa8" }
            Rectangle { anchors.centerIn: parent; width: root.unit; height: width; color: "#fff3cd" }
        }
    }

    Column {
        anchors.centerIn: parent
        spacing: 7 * root.unit
        Image {
            id: mark
            anchors.horizontalCenter: parent.horizontalCenter
            source: "mark.svg"
            sourceSize: Qt.size(32 * root.unit, 32 * root.unit)
            smooth: false
        }

        Rectangle {
            width: 75 * root.unit
            height: 7 * root.unit
            color: "#211e29"
            Row {
                anchors.centerIn: parent
                spacing: root.unit
                Repeater {
                    model: 6
                    Rectangle {
                        required property int index
                        width: 11 * root.unit
                        height: 3 * root.unit
                        color: index < root.completed ? "#ffb866" : "#484261"
                        Rectangle {
                            width: parent.width
                            height: root.unit
                            color: "#ffedb8"
                            visible: index < root.completed
                        }
                    }
                }
            }
        }
    }
}
