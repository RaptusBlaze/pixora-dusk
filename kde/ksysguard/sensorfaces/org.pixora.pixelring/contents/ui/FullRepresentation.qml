import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami
import org.kde.ksysguard.faces as Faces
import org.kde.ksysguard.sensors as Sensors

Faces.SensorFace {
    id: root
    property bool compact: false
    Layout.minimumWidth: compact ? 0 : Kirigami.Units.gridUnit * 8

    Sensors.Sensor {
        id: total
        sensorId: root.controller.totalSensors[0] ?? ""
        updateRateLimit: root.controller.updateRateLimit
    }

    contentItem: ColumnLayout {
        spacing: root.compact ? 0 : 6

        Kirigami.Heading {
            Layout.fillWidth: true
            visible: !root.compact && root.controller.showTitle && text.length > 0
            text: root.controller.title
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            level: 2
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: root.compact ? 0 : Kirigami.Units.gridUnit * 4

            Canvas {
                id: ring
                anchors.centerIn: parent
                width: Math.floor(Math.min(parent.width, parent.height))
                height: width
                antialiasing: false
                smooth: false
                onWidthChanged: requestPaint()
                // Each series owns a clockwise arc starting at twelve o'clock.
                // Classify whole squares by their center to keep hard pixel edges.
                onPaint: {
                    const ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    const cell = Math.max(1, Math.round(width / 38))
                    const count = Math.floor(width / cell)
                    const offset = Math.floor((width - cell * count) / 2)
                    const radius = count / 2
                    const inner = radius - Math.max(1, Math.round(count / 13))
                    const arcs = []
                    let sum = 0
                    for (let i = 0; i < series.count; ++i) {
                        const row = series.itemAt(i)
                        if (!row || !(row.amount > 0)) continue
                        sum += row.amount
                        arcs.push({end: sum, color: row.tint})
                    }
                    for (let y = 0; y < count; ++y) {
                        for (let x = 0; x < count; ++x) {
                            const dx = x + 0.5 - radius
                            const dy = y + 0.5 - radius
                            const d = dx * dx + dy * dy
                            if (d < inner * inner || d >= radius * radius) continue
                            const turn = (Math.atan2(dx, -dy) / (2 * Math.PI) + 1) % 1
                            const arc = arcs.find(a => turn * sum < a.end)
                            ctx.fillStyle = arc ? arc.color : "#514b61"
                            ctx.fillRect(offset + x * cell, offset + y * cell, cell, cell)
                        }
                    }
                }
            }

            QQC.Label {
                anchors.centerIn: parent
                width: ring.width * 0.72
                horizontalAlignment: Text.AlignHCenter
                visible: ring.width >= 48 && total.sensorId.length > 0
                text: total.formattedValue
                font.bold: true
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 8
            }
        }

        Repeater {
            id: series
            model: root.controller.highPrioritySensorIds
            onCountChanged: ring.requestPaint()

            RowLayout {
                id: row
                required property string modelData
                readonly property real amount: sensor.value || 0
                readonly property color tint: root.colorSource.map[modelData] ?? "#8fd3ff"
                onAmountChanged: ring.requestPaint()
                onTintChanged: ring.requestPaint()
                visible: !root.compact
                Layout.fillWidth: true
                spacing: 6

                Sensors.Sensor {
                    id: sensor
                    sensorId: row.modelData
                    updateRateLimit: root.controller.updateRateLimit
                }
                Rectangle {
                    implicitWidth: 8
                    implicitHeight: 8
                    color: row.tint
                }
                QQC.Label {
                    Layout.fillWidth: true
                    text: root.controller.sensorLabels[row.modelData] || sensor.shortName || sensor.name
                    elide: Text.ElideRight
                }
                QQC.Label { text: sensor.formattedValue }
            }
        }
    }
}
