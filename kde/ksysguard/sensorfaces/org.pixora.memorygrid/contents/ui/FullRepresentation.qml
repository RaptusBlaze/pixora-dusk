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

        Canvas {
            id: grid
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: root.compact ? 0 : Kirigami.Units.gridUnit * 4
            antialiasing: false
            smooth: false
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()

            onPaint: {
                const ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                const pitch = Math.max(2, Math.round(Math.min(width, height) / 18))
                const columns = Math.floor(width / pitch)
                let rows = Math.floor(height / pitch)
                // Equal RAM and swap capacities should split on a row boundary.
                if (rows > 1 && legend.count === 2 && rows % 2 === 1) rows--
                const cells = columns * rows
                const left = Math.floor((width - columns * pitch + 1) / 2)
                const top = Math.floor((height - rows * pitch + 1) / 2)
                const pools = []
                let total = 0
                for (let i = 0; i < legend.count; ++i) {
                    const pool = legend.itemAt(i)
                    if (!pool || !(pool.capacity > 0)) continue
                    pools.push(pool)
                    total += pool.capacity
                }

                // Round cumulative boundaries so differently sized pools share
                // one scale and the last pool always ends at the last cell.
                let capacity = 0
                let start = 0
                for (const pool of pools) {
                    capacity += pool.capacity
                    const end = Math.round(cells * capacity / total)
                    const used = Math.round((end - start) * pool.fraction)
                    for (let i = start; i < end; ++i) {
                        ctx.fillStyle = i - start < used ? pool.tint : pool.emptyTint
                        ctx.fillRect(left + (i % columns) * pitch, top + Math.floor(i / columns) * pitch,
                                     pitch - 1, pitch - 1)
                    }
                    start = end
                }
            }
        }

        Repeater {
            id: legend
            model: root.controller.highPrioritySensorIds.filter(id =>
                id === "memory/physical/used" || id === "memory/swap/used")
            onCountChanged: grid.requestPaint()
            delegate: RowLayout {
                id: pool
                required property string modelData
                readonly property color tint: root.colorSource.map[modelData] ?? "#8fd3ff"
                readonly property color emptyTint: Qt.tint("#282538", Qt.alpha(tint, 0.19))
                readonly property real capacity: Number(total.value) || 0
                readonly property real fraction: capacity > 0
                    ? Math.max(0, Math.min(1, Number(used.value) / capacity || 0)) : 0
                onCapacityChanged: grid.requestPaint()
                onFractionChanged: grid.requestPaint()
                onTintChanged: grid.requestPaint()
                visible: !root.compact
                Layout.fillWidth: true
                spacing: 5

                Sensors.Sensor {
                    id: used
                    sensorId: pool.modelData
                    updateRateLimit: root.controller.updateRateLimit
                }
                Sensors.Sensor {
                    id: total
                    sensorId: pool.modelData.replace(/\/used$/, "/total")
                    updateRateLimit: root.controller.updateRateLimit
                }
                Rectangle {
                    implicitWidth: 8
                    implicitHeight: 8
                    color: pool.tint
                }
                QQC.Label {
                    text: root.controller.sensorLabels[pool.modelData] ||
                        (pool.modelData === "memory/physical/used" ? "RAM" : "Swap")
                }
                QQC.Label {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignRight
                    fontSizeMode: Text.HorizontalFit
                    minimumPixelSize: 9
                    text: used.formattedValue + " / " + total.formattedValue
                }
            }
        }
    }
}
