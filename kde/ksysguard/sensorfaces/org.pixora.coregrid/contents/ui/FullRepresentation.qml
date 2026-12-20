import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.ksysguard.faces as Faces
import org.kde.ksysguard.sensors as Sensors

Faces.SensorFace {
    id: root
    property bool compact: false
    Layout.minimumWidth: compact ? 0 : Kirigami.Units.gridUnit * 8

    contentItem: ColumnLayout {
        spacing: root.compact ? 0 : 8

        Kirigami.Heading {
            Layout.fillWidth: true
            visible: !root.compact && root.controller.showTitle && text.length > 0
            text: root.controller.title
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            level: 2
        }

        GridLayout {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            uniformCellWidths: true
            uniformCellHeights: true
            columns: Math.max(1, Math.min(cores.count, Math.ceil(Math.sqrt(cores.count *
                (root.compact ? width / Math.max(1, height) : 1)))))
            rowSpacing: root.compact ? 1 : 5
            columnSpacing: rowSpacing

            Repeater {
                id: cores
                model: root.controller.highPrioritySensorIds

                Rectangle {
                    id: tile
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 0
                    Layout.preferredHeight: 0
                    readonly property real load: sensor.maximum > 0
                        ? Math.min(1, Math.max(0, sensor.value / sensor.maximum)) : 0
                    readonly property color accent: load >= 0.9 ? "#f68181"
                        : load >= 0.7 ? "#fbb954" : "#8fd3ff"
                    color: "#332e40"
                    border.width: root.compact ? 0 : 1
                    border.color: "#51485b"
                    Accessible.role: Accessible.StaticText
                    Accessible.name: sensor.name + " " + sensor.formattedValue

                    Sensors.Sensor {
                        id: sensor
                        sensorId: tile.modelData
                        updateRateLimit: root.controller.updateRateLimit
                    }

                    Text {
                        anchors.fill: parent
                        anchors.margins: 2
                        anchors.bottomMargin: meter.visible ? 9 : 2
                        visible: !root.compact
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        fontSizeMode: Text.Fit
                        minimumPixelSize: 8
                        text: sensor.formattedValue
                        color: "#fff1cd"
                    }

                    Row {
                        id: meter
                        visible: root.compact || (tile.width >= 30 && tile.height >= 26)
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: root.compact ? 0 : 5
                        spacing: root.compact ? 0 : 1
                        Repeater {
                            model: root.compact ? 1 : 10
                            Rectangle {
                                required property int index
                                width: root.compact ? tile.width : Math.floor((tile.width - 17) / 10)
                                height: root.compact ? tile.height : 4
                                color: root.compact ? Qt.tint("#332e40", Qt.alpha(tile.accent, tile.load))
                                    : index < Math.ceil(tile.load * 10) ? tile.accent : "#514b61"
                            }
                        }
                    }
                }
            }
        }
    }
}
