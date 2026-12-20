import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.ksysguard.faces as Faces
import "Dashboard.js" as Dashboard

Faces.SensorFace {
    id: root
    property bool compact: false
    readonly property var settings: controller.faceConfiguration
    readonly property int gap: compact ? 1 : Math.max(settings.showDividers ? 1 : 0, settings.moduleSpacing)
    readonly property bool lines: !compact && settings.showDividers
    readonly property var rows: Dashboard.rows(settings.moduleLayout).map(row =>
        row.map(key => key === "memory" && settings.memoryMode === 3 ? "ring" : key))
    readonly property var faces: ({
        cpu: "cpupixels", memory: "memorygrid", ring: "pixelring", network: "network", gpu: "gpu"
    })
    readonly property var widths: ({cpu: 320, memory: 179, ring: 179, network: 280, gpu: 240, load: 270})
    readonly property var minimums: ({cpu: 158, memory: 170, ring: 150, network: 174, gpu: 180, load: 180})

    function heightFor(key, paired) {
        switch (key) {
        case "network": return settings.networkMode === 0 ? 150 : 76
        case "load": return (paired || width < 410) && settings.loadMode === 0 ? 68 : 40
        case "gpu": return paired && settings.gpuMode === 0 ? 100 : 56
        case "ring": return 212
        case "memory": return 188
        default: return 212
        }
    }
    function sensorsFor(key) {
        switch (key) {
        case "network":
            return ["network/all/download", "network/all/upload"].filter((_, i) =>
                settings.networkMode === 0 || settings.networkMode === i + 1)
        case "cpu":
            return controller.highPrioritySensorIds.filter(id => /^cpu\/cpu\d+\/usage$/.test(id))
        case "gpu":
            return controller.highPrioritySensorIds.filter(id => /^gpu\/gpu\d+\/usage$/.test(id))
        default:
            return ["memory/physical/used", "memory/swap/used"].filter((_, i) =>
                key === "ring" || settings.memoryMode === 0 || settings.memoryMode === i + 1)
        }
    }

    Layout.minimumWidth: compact ? 0 : Math.max(...rows.map(row =>
        row.reduce((sum, key) => sum + minimums[key], 0) + (row.length - 1) * gap))
    Layout.minimumHeight: compact ? 0 : rows.reduce((sum, row) => sum + Math.max(...row.map(key =>
        Math.ceil(heightFor(key, row.length === 2) * 0.72))), 0) + gap * (rows.length - 1)
    Layout.preferredWidth: 520
    Layout.preferredHeight: 440

    component Section: QQC.Control {
        id: section
        required property string key
        readonly property string face: root.faces[key]
        readonly property var ids: root.sensorsFor(key)
        padding: 0
        background: null
        Faces.FaceLoader {
            id: loader
            parentController: root.controller
            groupName: "Pixora-" + section.face
            sensors: section.ids
            faceId: "org.pixora." + section.face
            colors: ({"network/all/download": "#70dacf", "network/all/upload": "#fbb954",
                      "memory/physical/used": "#8fd3ff", "memory/swap/used": "#fbb954"})
            labels: section.key === "ring"
                ? Object.assign({"memory/physical/used": "RAM", "memory/swap/used": "Swap"},
                                root.controller.sensorLabels)
                : root.controller.sensorLabels
            updateRateLimit: root.controller.updateRateLimit
            readOnly: true
        }
        Component.onCompleted: {
            const child = loader.controller
            child.showTitle = false
            if (key === "network") {
                child.faceConfiguration.networkWindow = Qt.binding(() => root.settings.networkWindow)
                child.faceConfiguration.networkDensity = Qt.binding(() => root.settings.networkDensity)
            }
            if (key === "cpu") {
                child.faceConfiguration.cpuMode = Qt.binding(() => root.settings.cpuMode)
                child.faceConfiguration.efficiencyCpus = Qt.binding(() => root.settings.efficiencyCpus)
                child.faceConfiguration.showPercentages = Qt.binding(() => root.settings.showPercentages)
            }
            if (key === "ring") child.totalSensors = ["memory/physical/usedPercent"]
            contentItem = root.compact ? child.compactRepresentation : child.fullRepresentation
            if (key === "gpu") {
                contentItem.gpu = Qt.binding(() => section.ids[0] ?? "")
                contentItem.displayMode = Qt.binding(() => root.settings.gpuMode)
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: root.gap
        Repeater {
            model: root.rows
            delegate: Item {
                id: line
                required property int index
                required property var modelData
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredHeight: Math.max(...modelData.map(key => root.heightFor(key, modelData.length === 2)))
                Rectangle {
                    visible: root.lines && line.index > 0
                    y: -Math.ceil(root.gap / 2)
                    width: parent.width
                    height: 1
                    color: "#51485b"
                }
                RowLayout {
                    anchors.fill: parent
                    spacing: root.gap
                    Repeater {
                        model: line.modelData
                        delegate: Loader {
                            id: slot
                            required property int index
                            required property string modelData
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.minimumWidth: root.compact ? 0 : root.minimums[modelData]
                            Layout.preferredWidth: root.widths[modelData]
                            sourceComponent: modelData === "load" ? loadView : faceView
                            Component {
                                id: faceView
                                Section { key: slot.modelData }
                            }
                            Component {
                                id: loadView
                                SystemLoad {
                                    mode: root.settings.loadMode
                                    compact: root.compact
                                    updateRateLimit: root.controller.updateRateLimit
                                }
                            }
                            Rectangle {
                                visible: root.lines && parent.index > 0
                                x: -Math.ceil(root.gap / 2)
                                width: 1
                                height: parent.height
                                color: "#51485b"
                            }
                        }
                    }
                }
            }
        }
    }
}
