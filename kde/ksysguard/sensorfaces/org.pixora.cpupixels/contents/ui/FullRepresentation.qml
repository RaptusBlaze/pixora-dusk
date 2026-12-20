import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.ksysguard.faces as Faces
import org.kde.ksysguard.sensors as Sensors

Faces.SensorFace {
    id: root
    property bool compact: false
    // Match Linux logical CPU numbers, independent of the sensor sort order.
    function cpuNumber(sensorId) {
        const cpu = /^cpu\/cpu(\d+)\/usage$/.exec(sensorId)
        return cpu ? Number(cpu[1]) : Number.MAX_SAFE_INTEGER
    }

    function isEfficiencyCpu(id, ranges) {
        if (!ranges) return false
        return ranges.split(",").some(part => {
            const range = /^(\d+)(?:\s*-\s*(\d+))?$/.exec(part.trim())
            return range && id >= Number(range[1]) && id <= Number(range[2] ?? range[1])
        })
    }
    Layout.minimumWidth: compact ? 0 : Kirigami.Units.gridUnit * 8

    contentItem: ColumnLayout {
        spacing: root.compact ? 0 : 5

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
            rowSpacing: root.compact ? 1 : 4
            columnSpacing: rowSpacing

            Repeater {
                id: cores
                model: root.controller.highPrioritySensorIds.slice().sort(
                    (a, b) => root.cpuNumber(a) - root.cpuNumber(b))

                Rectangle {
                    id: tile
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 0
                    Layout.preferredHeight: 0
                    readonly property real load: sensor.maximum > 0 && isFinite(sensor.value)
                        ? Math.min(1, Math.max(0, sensor.value / sensor.maximum)) : 0
                    readonly property bool efficiency: root.isEfficiencyCpu(root.cpuNumber(modelData),
                        root.controller.faceConfiguration.efficiencyCpus)
                    readonly property color accent: load >= 0.9 ? "#f68181"
                        : load >= 0.7 ? "#fbb954" : efficiency ? "#70dacf" : "#8fd3ff"
                    color: tiny ? Qt.tint("#332e40", Qt.alpha(accent, load)) : "#332e40"
                    border.width: tiny || root.compact ? 0 : 1
                    border.color: efficiency ? "#47827e" : "#51485b"
                    Accessible.role: Accessible.StaticText
                    Accessible.name: sensor.name + (efficiency ? " E-Core " : " ") + sensor.formattedValue

                    Text {
                        visible: tile.efficiency && meter.x >= width + 2
                        x: Math.floor((meter.x - width) / 2)
                        y: 2
                        text: "E"
                        font.pixelSize: 10
                        font.bold: true
                        color: "#70dacf"
                    }

                    Sensors.Sensor {
                        id: sensor
                        sensorId: tile.modelData
                        updateRateLimit: root.controller.updateRateLimit
                    }

                    readonly property bool tiny: Math.min(width, height) < 21
                    readonly property bool showValue: !root.compact && root.controller.faceConfiguration.showPercentages
                        && width >= 38 && height >= 38

                    Canvas {
                        id: meter
                        readonly property int filled: Math.round(tile.load * 100)
                        readonly property color accent: tile.accent
                        readonly property int pitch: Math.max(2, Math.floor(
                            Math.min(tile.width - 2, tile.height - (tile.showValue ? 17 : 2)) / 10))
                        visible: !tile.tiny
                        width: pitch * 10 - 1
                        height: width
                        x: Math.floor((tile.width - width) / 2)
                        y: Math.floor((tile.height - height - (tile.showValue ? 15 : 0)) / 2)
                        smooth: false
                        antialiasing: false
                        onFilledChanged: requestPaint()
                        onAccentChanged: requestPaint()
                        readonly property color emptyColor: tile.efficiency ? "#395356" : "#514b61"
                        onEmptyColorChanged: requestPaint()
                        onPitchChanged: requestPaint()
                        onVisibleChanged: if (visible) requestPaint()

                        onPaint: {
                            const ctx = getContext("2d")
                            ctx.clearRect(0, 0, width, height)
                            for (let i = 0; i < 100; ++i) {
                                ctx.fillStyle = i < filled ? accent : emptyColor
                                ctx.fillRect(i % 10 * pitch, (9 - Math.floor(i / 10)) * pitch,
                                             pitch - 1, pitch - 1)
                            }
                        }
                    }

                    Text {
                        visible: tile.showValue
                        anchors.top: meter.bottom
                        anchors.bottom: parent.bottom
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: parent.width - 4
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        fontSizeMode: Text.Fit
                        font.pixelSize: 12
                        minimumPixelSize: 8
                        text: sensor.formattedValue
                        color: "#fff1cd"
                    }
                }
            }
        }
    }
}
