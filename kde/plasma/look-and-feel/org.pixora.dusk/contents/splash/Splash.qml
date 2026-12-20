import QtQuick

Rectangle {
    id: root
    property int stage: 0
    color: "#211e29"

    Column {
        anchors.centerIn: parent
        spacing: 28
        Image {
            anchors.horizontalCenter: parent.horizontalCenter
            source: "mark.svg"
            sourceSize: Qt.size(96, 96)
            smooth: false
        }
        Row {
            spacing: 6
            Repeater {
                model: 6
                Rectangle {
                    required property int index
                    width: 18
                    height: 6
                    color: index < root.stage ? "#8fd3ff" : "#484a77"
                }
            }
        }
    }
}
