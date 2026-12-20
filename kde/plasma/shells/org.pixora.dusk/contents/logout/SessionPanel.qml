// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg

Item {
    id: panel
    objectName: "pixoraSessionPanel"
    required property Item column
    required property Item grid
    required property Item profile
    required property bool preview
    readonly property int unit: Kirigami.Units.gridUnit
    readonly property bool compact: height < 620 || width < 720
    readonly property int gap: compact ? 6 : 10
    readonly property int tileWidth: Math.min(unit * 8, Math.floor((width - 4 * unit) / Math.max(1, grid.columns)) - gap)
    readonly property int tileHeight: compact ? 96 : 120
    readonly property bool de: Qt.locale().name.startsWith("de")
    anchors.fill: parent
    z: -1

    Component {
        id: tile
        SessionTile {}
    }

    Component.onCompleted: {
        const user = profile.children.find(child => child.hasOwnProperty("avatarPath"))
        // The preview must never include a real name or profile picture.
        identity.text = preview ? "Pixora" : user.name || ""
        profile.visible = false
        column.anchors.top = undefined
        column.anchors.verticalCenter = parent.verticalCenter
        column.spacing = Qt.binding(() => panel.compact ? 4 : 8)
        column.anchors.verticalCenterOffset = Qt.binding(() => Math.min(
            panel.height * 0.25, (panel.height - column.height) / 2 - panel.unit * 2))
        // Only the all-actions view has no countdown. Keep the countdown
        // slot on direct prompts so keyboard input cannot shift the buttons.
        if (column.children[0].hasOwnProperty("text")) {
            const countdown = column.children[0]
            countdown.visible = !parent.showAllOptions
            countdown.wrapMode = Text.WordWrap
            countdown.horizontalAlignment = Text.AlignHCenter
            countdown.Layout.maximumWidth = Qt.binding(() => panel.width - panel.unit * 4)
        }
        column.height = Qt.binding(() => column.implicitHeight)
        grid.Layout.topMargin = 4
        grid.rowSpacing = Qt.binding(() => panel.gap)
        grid.columnSpacing = Qt.binding(() => panel.gap)
        grid.columns = Qt.binding(() => {
            const count = Math.max(1, grid.buttonCount)
            const limit = Math.max(1, Math.floor((panel.width - 4 * panel.unit) / (panel.unit * 7.5 + panel.gap)))
            return Math.ceil(count / Math.ceil(count / limit))
        })
        for (const button of grid.children) {
            button.leftInset = button.rightInset = 0
            button.padding = 0
            button.implicitWidth = Qt.binding(() => panel.tileWidth)
            button.implicitHeight = Qt.binding(() => panel.tileHeight)
            button.opacity = 1
            button.background = null
            button.contentItem = tile.createObject(button, {control: button})
        }
    }

    KSvg.FrameSvgItem {
        id: frame
        imagePath: "dialogs/background"
        x: Math.round((parent.width - width) / 2)
        width: Math.max(panel.column.width, panel.unit * 16) + panel.unit * 2
        y: panel.column.y - heading.height - 12
        height: heading.height + 12 + panel.column.height + panel.unit
        Item {
            id: heading
            width: parent.width
            height: panel.compact ? 46 : 68
            Kirigami.Icon {
                id: logo
                source: "start-here-kde"
                x: panel.unit
                anchors.verticalCenter: parent.verticalCenter
                width: panel.compact ? 24 : 32
                height: width
                smooth: false
            }
            Text {
                anchors.left: logo.right
                anchors.leftMargin: 12
                anchors.right: identity.left
                anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                text: panel.de ? "Sitzung beenden" : "End session"
                color: "#fff1cd"
                font.bold: true
                font.pixelSize: panel.compact ? 16 : 20
                elide: Text.ElideRight
            }
            Text {
                id: identity
                anchors.right: parent.right
                anchors.rightMargin: panel.unit
                anchors.verticalCenter: parent.verticalCenter
                width: Math.min(implicitWidth, parent.width / 3)
                textFormat: Text.PlainText
                color: "#e3c896"
                elide: Text.ElideRight
            }
            Rectangle {
                anchors.bottom: parent.bottom
                x: panel.unit
                width: parent.width - x * 2
                height: 1
                color: "#625565"
            }
        }
    }
}
