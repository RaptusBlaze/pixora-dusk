import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.ksysguard.faces as Faces
import org.kde.ksysguard.sensors as Sensors

Faces.SensorFace {
    id: root
    property bool compact: false
    property int displayMode: 0
    Layout.minimumWidth: compact ? 0 : 176
    Layout.minimumHeight: compact ? 0 : 86
    Layout.preferredWidth: 350
    Layout.preferredHeight: 128

    // Keep every reading on the same adapter, even with an integrated GPU.
    property string gpu: controller.highPrioritySensorIds.find(
        id => /^gpu\/gpu\d+\/usage$/.test(id)) ?? ""
    component Reading: Sensors.Sensor {
        required property string metric
        sensorId: root.gpu.replace(/usage$/, metric)
        updateRateLimit: root.controller.updateRateLimit
        readonly property bool valid: value !== undefined && value !== null && isFinite(value)
    }
    Reading { id: device; metric: "name" }
    Reading { id: activity; metric: "usage" }
    Reading { id: allocated; metric: "usedVram" }
    Reading { id: capacity; metric: "totalVram" }

    component Gauge: ColumnLayout {
        id: gauge
        required property string name
        required property string reading
        required property real ratio
        required property color tint
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: 3
        Accessible.role: Accessible.StaticText
        Accessible.name: name + " " + reading
        GridLayout {
            Layout.fillWidth: true
            visible: !root.compact
            QQC.Label { text: gauge.name; font.bold: true; color: gauge.tint }
            QQC.Label {
                Layout.fillWidth: true
                text: gauge.reading
                horizontalAlignment: Text.AlignRight
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 9
            }
        }
        Canvas {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredHeight: 20
            readonly property int filled: Math.max(0, Math.min(100, Math.round(gauge.ratio * 100)))
            onFilledChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            antialiasing: false
            smooth: false
            onPaint: {
                const ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                const cols = Math.max(1, Math.min(100, Math.floor(width / 4)))
                const rows = Math.max(1, Math.floor(height / 5))
                const active = Math.round(cols * filled / 100)
                for (let x = 0; x < cols; x++) {
                    const left = Math.floor(x * width / cols)
                    const right = Math.floor((x + 1) * width / cols)
                    for (let y = 0; y < rows; y++) {
                        const top = Math.floor(y * height / rows)
                        const bottom = Math.floor((y + 1) * height / rows)
                        ctx.fillStyle = x >= active ? "#443e55" : gauge.tint
                        ctx.fillRect(left, top, right - left - 1, bottom - top - 1)
                    }
                }
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: root.compact ? 2 : 7
        QQC.Label {
            Layout.fillWidth: true
            visible: !root.compact && root.height >= 114
            text: device.value || root.gpu.split("/")[1] || "GPU"
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            font.bold: true
        }
        GridLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            columnSpacing: root.compact ? 2 : 14
            rowSpacing: root.compact ? 2 : 6
            uniformCellWidths: true
            columns: root.width >= 360 && root.displayMode === 0 ? 2 : 1
            Gauge { visible: root.displayMode !== 2; name: "GPU"; tint: "#b598f4"; ratio: root.load; reading: root.loadText }
            Gauge { visible: root.displayMode !== 1; name: "VRAM"; tint: "#70dacf"; ratio: root.used; reading: root.usedText }
        }
    }
    readonly property real load: activity.valid ? activity.value / 100 : 0
    readonly property string loadText: activity.valid ? activity.formattedValue : "—"
    readonly property bool hasMemory: allocated.valid && capacity.value > 0
    readonly property real used: hasMemory ? allocated.value / capacity.value : 0
    readonly property string usedText: hasMemory ? allocated.formattedValue + " / " + capacity.formattedValue : "—"
}
