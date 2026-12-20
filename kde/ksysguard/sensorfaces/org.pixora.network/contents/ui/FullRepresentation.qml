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
                    Layout.minimumWidth: Layout.preferredWidth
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

                NetworkPlot {
                    id: plot
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    accent: lane.tint
                    compact: root.compact
                    windowIndex: root.controller.faceConfiguration.networkWindow
                    density: root.controller.faceConfiguration.networkDensity

                    Timer {
                        interval: plot.intervalMs
                        running: plot.visible
                        repeat: true
                        triggeredOnStart: true
                        onTriggered: plot.sample(Date.now(), sensor.value)
                    }
                }
            }
        }
    }
}
