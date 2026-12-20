import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.ksysguard.sensors as Sensors

GridLayout {
    id: root
    required property int mode
    required property bool compact
    required property int updateRateLimit
    readonly property bool de: Qt.locale().name.startsWith("de")
    readonly property bool stacked: width < 410 && height >= 38
    columns: stacked ? 1 : 2
    columnSpacing: compact ? 2 : 16
    rowSpacing: 2

    RowLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredWidth: 200
        visible: root.mode !== 2
        spacing: root.compact ? 0 : 7
        Accessible.role: Accessible.StaticText
        Accessible.name: (root.de ? "CPU gesamt " : "Total CPU ") + valueLabel.text

        Sensors.Sensor {
            id: cpu
            sensorId: "cpu/all/usage"
            enabled: root.mode !== 2
            updateRateLimit: Math.max(1000, root.updateRateLimit)
            readonly property bool valid: value != null && isFinite(value)
            readonly property int percent: valid ? Math.round(Math.max(0, Math.min(100, value))) : 0
        }
        QQC.Label {
            visible: !root.compact
            text: "CPU"
            color: "#8fd3ff"
            font.bold: true
        }
        QQC.Label {
            id: valueLabel
            visible: !root.compact
            Layout.preferredWidth: 48
            horizontalAlignment: Text.AlignRight
            color: "#fff1cd"
            text: cpu.valid ? cpu.percent + " %" : "—"
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 9
        }
        Canvas {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.maximumHeight: 14
            readonly property int percent: cpu.percent
            antialiasing: false
            smooth: false
            onPercentChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                const ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                const count = Math.max(1, Math.floor(width / 5))
                const active = Math.round(count * percent / 100)
                const tint = percent >= 90 ? "#f68181" : percent >= 70 ? "#fbb954" : "#8fd3ff"
                for (let i = 0; i < count; ++i) {
                    const x = Math.floor(i * width / count)
                    ctx.fillStyle = i < active ? tint : "#514b61"
                    ctx.fillRect(x, 0, Math.floor((i + 1) * width / count) - x - 1, height)
                }
            }
        }
    }

    RowLayout {
        id: averages
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredWidth: 282
        visible: root.mode !== 1
        spacing: width < 230 ? 3 : 9
        QQC.Label {
            visible: averages.width >= 250
            text: root.de ? "Last Ø" : "Load"
            color: "#b598f4"
            font.bold: true
        }
        Repeater {
            model: [1, 5, 15]
            delegate: QQC.Label {
                id: average
                required property int modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 72
                horizontalAlignment: Text.AlignRight
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 8
                color: "#fff1cd"
                textFormat: Text.StyledText
                readonly property string reading: load.value != null && isFinite(load.value)
                    ? Number(load.value).toLocaleString(Qt.locale(), "f", 2) : "—"
                text: '<font color="#b598f4">' + modelData
                    + (averages.width >= 280 ? ' min' : 'm') + '</font> ' + reading
                Accessible.name: (root.de ? "Lastmittel " : "Load average ") + modelData + " min " + reading
                Sensors.Sensor {
                    id: load
                    sensorId: "cpu/loadaverages/loadaverage" + average.modelData
                    enabled: root.mode !== 1
                    updateRateLimit: root.updateRateLimit
                }
            }
        }
    }
}
