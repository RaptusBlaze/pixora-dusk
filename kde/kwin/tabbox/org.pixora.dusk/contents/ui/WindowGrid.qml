import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC

FocusScope {
    id: root

    required property var windows
    required property size screenSize
    required property int selected
    signal navigate(int index)
    signal activate(int index)

    readonly property int unit: Kirigami.Units.gridUnit
    readonly property int padding: Math.round(unit * 0.6)
    readonly property int limit: Math.max(1, Math.floor(screenSize.width * 0.86 / grid.cellWidth))
    readonly property int rows: Math.max(1, Math.ceil(grid.count / limit))
    readonly property int columns: Math.max(1, Math.ceil(grid.count / rows))
    readonly property int maxRows: Math.max(1, Math.floor((screenSize.height * 0.8 - footer.height - padding * 2) / grid.cellHeight))

    width: Math.max(Math.min(3, limit), columns) * grid.cellWidth + padding * 2
    height: grid.height + footer.height + padding * 2
    focus: true

    GridView {
        id: grid
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.padding
        cellWidth: Math.round(root.unit * 7.5)
        cellHeight: root.unit * 6
        width: root.columns * cellWidth
        height: Math.min(root.rows, root.maxRows) * cellHeight
        model: root.windows
        currentIndex: root.selected
        highlightMoveDuration: 0
        keyNavigationEnabled: false
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        focus: true

        delegate: MouseArea {
            id: tile
            readonly property string title: model.caption
            readonly property bool chosen: GridView.isCurrentItem
            readonly property bool minimized: model.minimized ?? false
            width: grid.cellWidth
            height: grid.cellHeight
            hoverEnabled: true
            Accessible.role: Accessible.ListItem
            Accessible.name: title
            Accessible.selected: chosen
            onClicked: if (index >= 0) root.activate(index)
            Accessible.onPressAction: if (index >= 0) root.activate(index)

            // Three stepped bands keep the frame crisp at any tile size.
            Repeater {
                model: 3
                Rectangle {
                    anchors.centerIn: parent
                    width: tile.width - 8 - index * 4
                    height: tile.height - 8 - (2 - index) * 4
                    color: tile.chosen ? "#365982" : tile.containsMouse ? "#494054" : "#332e40"
                }
            }
            Kirigami.Icon {
                width: root.unit * 3
                height: width
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.verticalCenter: parent.verticalCenter
                anchors.verticalCenterOffset: -Math.round(root.unit * 0.65)
                source: model.icon
                fallback: "application-x-executable"
                smooth: false
                opacity: tile.minimized && !tile.chosen ? 0.62 : 1
            }
            PC.Label {
                anchors.bottom: parent.bottom
                anchors.bottomMargin: root.padding
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - root.padding * 2
                text: tile.title
                textFormat: Text.PlainText
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideMiddle
                color: tile.chosen ? "#fff1cd" : "#d1c7da"
            }
            Row {
                visible: tile.minimized
                x: 12
                y: 10
                spacing: 2
                Repeater {
                    model: 3
                    Rectangle { width: 4; height: 2; color: "#b6adc6" }
                }
            }
            Rectangle {
                visible: tile.chosen
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height - 6
                width: parent.width - 24
                height: 3
                color: "#fbb954"
                Rectangle {
                    anchors.centerIn: parent
                    width: 7
                    height: 5
                    color: "#fff1cd"
                }
            }
        }
    }

    Item {
        id: footer
        x: root.padding + 4
        y: grid.y + grid.height
        width: root.width - 2 * x
        height: root.unit * 2
        Rectangle { width: parent.width; height: 1; y: 4; color: "#51485b" }
        PC.Label {
            anchors.left: parent.left
            anchors.right: number.left
            anchors.rightMargin: root.padding
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: 3
            text: grid.currentItem?.title ?? ""
            textFormat: Text.PlainText
            color: "#fff1cd"
            font.bold: true
            elide: Text.ElideMiddle
        }
        PC.Label {
            id: number
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: 3
            text: grid.count ? (grid.currentIndex + 1) + " / " + grid.count : ""
            color: "#8fd3ff"
        }
    }

    Keys.onPressed: event => {
        const count = grid.count
        if (!count) return
        let next = root.selected
        switch (event.key) {
        case Qt.Key_Left: next--; break
        case Qt.Key_Right: next++; break
        case Qt.Key_Up:
            next -= columns
            if (next < 0) next += columns * Math.ceil((count - root.selected) / columns)
            break
        case Qt.Key_Down:
            next += columns
            if (next >= count) next %= columns
            break
        case Qt.Key_Return:
        case Qt.Key_Enter:
            root.activate(next)
            event.accepted = true
            return
        default: return
        }
        root.navigate((next + count) % count)
        event.accepted = true
    }
}
