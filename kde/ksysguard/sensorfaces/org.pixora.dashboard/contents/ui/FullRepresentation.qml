import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC
import org.kde.ksysguard.faces as Faces

Faces.SensorFace {
    id: root
    property bool compact: false
    Layout.minimumWidth: compact ? 0 : 400
    Layout.minimumHeight: compact ? 0 : 368
    Layout.preferredWidth: 520
    Layout.preferredHeight: 440

    component Section: QQC.Control {
        id: section
        required property string face
        required property var ids
        property var paletteMap: ({})
        Layout.fillWidth: true
        Layout.fillHeight: true
        padding: 0
        background: null
        Faces.FaceLoader {
            id: loader
            parentController: root.controller
            groupName: "Pixora-" + section.face
            sensors: section.ids
            faceId: "org.pixora." + section.face
            colors: section.paletteMap
            labels: root.controller.sensorLabels
            updateRateLimit: root.controller.updateRateLimit
            readOnly: true
        }
        Component.onCompleted: {
            const child = loader.controller
            child.showTitle = false
            if (face === "cpupixels") {
                child.faceConfiguration.efficiencyCpus = Qt.binding(() => root.controller.faceConfiguration.efficiencyCpus)
                child.faceConfiguration.showPercentages = Qt.binding(() => root.controller.faceConfiguration.showPercentages)
            }
            contentItem = root.compact ? child.compactRepresentation : child.fullRepresentation
            if (face === "gpu") {
                contentItem.gpu = Qt.binding(() => section.ids[0] ?? "")
            }
        }
    }

    component Divider: Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: "#51485b"
        visible: !root.compact
    }

    contentItem: ColumnLayout {
        spacing: root.compact ? 1 : 5
        Section {
            face: "network"
            ids: ["network/all/download", "network/all/upload"]
            paletteMap: ({"network/all/download": "#70dacf", "network/all/upload": "#fbb954"})
            Layout.preferredHeight: 150
        }
        Divider {}
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredHeight: 212
            spacing: root.compact ? 1 : 10
            Section {
                face: "cpupixels"
                ids: root.controller.highPrioritySensorIds.filter(id => /^cpu\/cpu\d+\/usage$/.test(id))
                Layout.preferredWidth: 320
            }
            Rectangle {
                Layout.fillHeight: true
                implicitWidth: 1
                visible: !root.compact
                color: "#51485b"
            }
            Section {
                face: "memorygrid"
                Layout.minimumWidth: root.compact ? 0 : 170
                ids: ["memory/physical/used", "memory/swap/used"]
                paletteMap: ({"memory/physical/used": "#8fd3ff", "memory/swap/used": "#fbb954"})
                Layout.preferredWidth: 179
            }
        }
        Divider {}
        Section {
            face: "gpu"
            ids: root.controller.highPrioritySensorIds.filter(id => /^gpu\/gpu\d+\/usage$/.test(id))
            Layout.preferredHeight: 56
        }
    }
}
