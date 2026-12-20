import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami
import org.kde.ksysguard.faces as Faces
import org.kde.ksysguard.sensors as Sensors
import org.kde.ksysguard.formatter as Formatter

Faces.SensorFace {
    id: root
    property bool compact: false
    Layout.minimumWidth: compact ? 0 : Kirigami.Units.gridUnit * 9

    contentItem: ColumnLayout {
        spacing: root.compact ? 1 : 8

        Kirigami.Heading {
            Layout.fillWidth: true
            visible: !root.compact && root.controller.showTitle && text.length > 0
            text: root.controller.title
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            level: 2
        }

        Repeater {
            model: root.controller.highPrioritySensorIds
            delegate: RowLayout {
                id: lane
                required property string modelData
                readonly property bool upload: modelData.endsWith("/upload")
                readonly property color tint: root.colorSource.map[modelData]
                    ?? (upload ? "#fbb954" : "#70dacf")
                readonly property string label: root.controller.sensorLabels[modelData]
                    || (modelData.startsWith("network/all/") ? (upload ? "Upload" : "Download") : sensor.name)
                readonly property bool narrow: width < 280
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: 1
                spacing: root.compact ? 0 : 6
                Accessible.role: Accessible.StaticText
                Accessible.name: label + " " + sensor.formattedValue

                Sensors.Sensor {
                    id: sensor
                    sensorId: lane.modelData
                    updateRateLimit: root.controller.updateRateLimit
                }

                ColumnLayout {
                    visible: !root.compact
                    Layout.preferredWidth: lane.narrow ? 86 : 94
                    Layout.maximumWidth: Layout.preferredWidth
                    spacing: 3

                    RowLayout {
                        Layout.fillWidth: true
                        visible: lane.height >= 44
                        spacing: 6

                        Item {
                            implicitWidth: 14
                            implicitHeight: 14
                            rotation: lane.upload ? 180 : 0
                            Rectangle { x: 5; width: 4; height: 13; color: lane.tint }
                            Repeater {
                                model: 3
                                Rectangle {
                                    required property int index
                                    x: 2 * index
                                    y: 5 + 2 * index
                                    width: 14 - 4 * index
                                    height: 2
                                    color: lane.tint
                                }
                            }
                        }

                        QQC.Label {
                            Layout.fillWidth: true
                            text: lane.label
                            color: lane.tint
                            font.bold: true
                            elide: Text.ElideRight
                        }
                    }

                    QQC.Label {
                        Layout.fillWidth: true
                        text: sensor.formattedValue
                        font.pixelSize: lane.narrow ? 14 : 18
                        fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: 9
                    }

                    QQC.Label {
                        Layout.fillWidth: true
                        visible: lane.height >= 64 && !lane.narrow
                        text: "Max. " + Formatter.Formatter.formatValue(plot.peak, sensor.unit)
                        color: "#c5b8ce"
                        font.pixelSize: 11
                        fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: 9
                    }
                }

                Canvas {
                    id: plot
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    antialiasing: false
                    smooth: false
                    property var samples: []
                    property real peak: 0
                    property double lastSampleMs: 0
                    readonly property color accent: lane.tint
                    onAccentChanged: requestPaint()
                    onWidthChanged: requestPaint()
                    onHeightChanged: requestPaint()

                    // One column per second. Leave gaps after a suspend or missing data.
                    function sample() {
                        const now = Date.now()
                        // Round the interval so timer jitter across a second boundary
                        // cannot create a spurious gap in a continuous transfer.
                        const elapsed = Math.round((now - lastSampleMs) / 1000)
                        if (elapsed < 0 || elapsed >= 60) samples = []
                        else if (elapsed === 0) samples.pop()
                        else for (let i = 1; i < elapsed; ++i) samples.push(0)
                        samples.push(Math.max(0, Number(sensor.value) || 0))
                        samples = samples.slice(-60)
                        lastSampleMs = now
                        peak = Math.max(...samples)
                        requestPaint()
                    }

                    Timer {
                        interval: 1000
                        running: plot.visible
                        repeat: true
                        triggeredOnStart: true
                        onTriggered: plot.sample()
                    }

                    onPaint: {
                        const ctx = getContext("2d")
                        ctx.clearRect(0, 0, width, height)
                        const columns = Math.min(60, Math.floor(width))
                        const rows = Math.max(1, Math.floor(height / (root.compact ? 2 : 5)))
                        const gap = width >= 2 * columns ? 1 : 0
                        const fill = Qt.tint("#292537", Qt.alpha(accent, 0.54))
                        for (let x = 0; x < columns; x++) {
                            // Combine adjacent seconds on narrow panels without losing peaks.
                            const first = samples.length - 60 + Math.floor(x * 60 / columns)
                            const end = samples.length - 60 + Math.floor((x + 1) * 60 / columns)
                            let value = 0
                            for (let i = Math.max(0, first); i < end; ++i)
                                value = Math.max(value, samples[i])
                            // Keep small transfers visible across three orders of magnitude.
                            const level = value > 0
                                ? Math.max(1, Math.round(rows * Math.log10(1 + 999 * value / peak) / 3)) : 0
                            const left = Math.floor(x * width / columns)
                            const right = Math.floor((x + 1) * width / columns)
                            for (let y = 0; y < rows; y++) {
                                const top = Math.floor(height * (rows - y - 1) / rows)
                                const bottom = Math.floor(height * (rows - y) / rows)
                                ctx.fillStyle = y === level - 1 ? accent : y < level ? fill
                                    : (x + 1) % 15 === 0 ? "#413a50" : "#332f43"
                                ctx.fillRect(left, top, right - left - gap, bottom - top - 1)
                            }
                        }
                    }
                }
            }
        }
    }
}
