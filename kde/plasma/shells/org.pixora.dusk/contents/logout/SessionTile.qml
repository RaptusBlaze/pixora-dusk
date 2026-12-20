// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: tile
    objectName: "pixoraSessionTile"
    required property Item control
    readonly property bool selected: control.activeFocus || control.hovered
    readonly property bool de: Qt.locale().name.startsWith("de")
    readonly property int iconSize: height >= 112 ? 48 : 32

    Repeater {
        model: 3
        Rectangle {
            anchors.centerIn: parent
            width: tile.width - index * 4
            height: tile.height - (2 - index) * 4
            color: tile.control.down ? "#294566" : tile.selected ? "#365982" : "#3b3448"
        }
    }
    Column {
        anchors.centerIn: parent
        width: parent.width - 8
        spacing: 8
        Kirigami.Icon {
            anchors.horizontalCenter: parent.horizontalCenter
            width: tile.iconSize
            height: width
            source: tile.control.icon.name
            smooth: false
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: {
                if (tile.control.icon.name === "system-reboot-update")
                    return tile.de ? "Neustart\nmit Updates" : "Restart\nwith updates"
                if (tile.control.icon.name === "system-shutdown-update")
                    return tile.de ? "Herunterfahren\nmit Updates" : "Shut down\nwith updates"
                return tile.control.text.replace(/&(.)/g, "$1")
            }
            color: tile.selected ? "#fff1cd" : "#f5ecdf"
            textFormat: Text.PlainText
            font.family: tile.control.font.family
            font.pixelSize: Math.min(16, tile.control.font.pixelSize)
            minimumPixelSize: 10
            fontSizeMode: Text.HorizontalFit
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
    }
    Rectangle {
        visible: tile.selected
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        width: parent.width - 16
        height: 3
        color: "#fbb954"
    }
}
