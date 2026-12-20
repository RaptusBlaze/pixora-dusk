import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Dashboard.js" as Dashboard

ColumnLayout {
    id: form
    property string cfg_moduleLayout: Dashboard.standard
    property int cfg_networkMode: 0
    property int cfg_cpuMode: 1
    property int cfg_loadMode: 0
    property alias cfg_networkWindow: period.currentIndex
    property alias cfg_networkDensity: density.currentIndex
    property int cfg_memoryMode: 0
    property int cfg_gpuMode: 0
    property alias cfg_moduleSpacing: gap.value
    property alias cfg_showDividers: dividers.checked
    property alias cfg_showPercentages: percentages.checked
    property alias cfg_efficiencyCpus: efficiencyCpus.text

    readonly property bool de: Qt.locale().name.startsWith("de")
    readonly property var rows: Dashboard.rows(cfg_moduleLayout)
    readonly property var active: Dashboard.flatten(rows)
    readonly property var names: ({
        network: de ? "Netzwerk" : "Network", cpu: "CPU",
        load: de ? "Systemlast" : "System load",
        memory: de ? "Speicher" : "Memory", gpu: "GPU"
    })
    readonly property var choices: ({
        network: ["Download + Upload", "Download", "Upload"],
        load: de ? ["CPU + Lastmittel", "CPU gesamt", "Lastmittel"]
                 : ["CPU + load averages", "Total CPU", "Load averages"],
        cpu: de ? ["Live", "Ausgewogen (1 s)", "Ruhig (2 s)"]
                : ["Live", "Balanced (1 s)", "Calm (2 s)"],
        memory: ["RAM + Swap", "RAM", "Swap", de ? "Pixelring" : "Pixel ring"],
        gpu: ["GPU + VRAM", "GPU", "VRAM"]
    })
    spacing: Kirigami.Units.smallSpacing

    Kirigami.Heading {
        level: 3
        text: form.de ? "Module und Reihenfolge" : "Modules and order"
    }

    component ActionButton: ToolButton {
        required property string hint
        Accessible.name: hint
        ToolTip.text: hint
        ToolTip.visible: hovered
        ToolTip.delay: 500
    }

    Repeater {
        model: form.active
        delegate: RowLayout {
            required property string modelData
            required property int index
            readonly property int line: form.rows.findIndex(row => row.includes(modelData))
            readonly property bool paired: form.rows[line]?.[1] === modelData
            Layout.fillWidth: true
            spacing: 2

            Label {
                Layout.preferredWidth: 100
                text: (line + 1) + ".  " + form.names[modelData]
            }
            ComboBox {
                objectName: modelData + "Mode"
                Layout.fillWidth: true
                Layout.minimumWidth: 110
                model: form.choices[modelData] ?? []
                currentIndex: form["cfg_" + modelData + "Mode"]
                onActivated: i => form["cfg_" + modelData + "Mode"] = i
            }
            ActionButton {
                icon.name: "go-up"
                hint: form.de ? "Nach oben" : "Move up"
                enabled: index > 0
                onClicked: form.cfg_moduleLayout = Dashboard.move(form.cfg_moduleLayout, index, -1)
            }
            ActionButton {
                icon.name: "go-down"
                hint: form.de ? "Nach unten" : "Move down"
                enabled: index < form.active.length - 1
                onClicked: form.cfg_moduleLayout = Dashboard.move(form.cfg_moduleLayout, index, 1)
            }
            ActionButton {
                icon.name: "view-split-left-right"
                hint: paired ? (form.de ? "Eigene Zeile" : "Separate row")
                             : (form.de ? "Neben das vorherige Modul" : "Pair with previous module")
                checked: paired
                enabled: paired || (line > 0 && form.rows[line]?.length === 1 && form.rows[line-1]?.length === 1)
                onClicked: form.cfg_moduleLayout = Dashboard.togglePair(form.cfg_moduleLayout, modelData)
            }
            ActionButton {
                icon.name: "list-remove"
                hint: form.de ? "Modul ausblenden" : "Hide module"
                enabled: form.active.length > 1
                onClicked: form.cfg_moduleLayout = Dashboard.toggle(form.cfg_moduleLayout, modelData)
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        Button {
            text: form.de ? "Modul hinzufügen" : "Add module"
            icon.name: "list-add"
            enabled: form.active.length < Dashboard.modules.length
            onClicked: addMenu.popup()
            Menu {
                id: addMenu
                Repeater {
                    model: Dashboard.modules
                    MenuItem {
                        required property string modelData
                        text: form.names[modelData]
                        enabled: !form.active.includes(modelData)
                        onTriggered: form.cfg_moduleLayout = Dashboard.toggle(form.cfg_moduleLayout, modelData)
                    }
                }
            }
        }
        Item { Layout.fillWidth: true }
        Button {
            text: form.de ? "Standardlayout" : "Default layout"
            onClicked: {
                form.cfg_moduleLayout = Dashboard.standard
                form.cfg_loadMode = form.cfg_networkMode = form.cfg_memoryMode = form.cfg_gpuMode = 0
                gap.value = 11
                dividers.checked = true
            }
        }
    }

    Kirigami.Separator { Layout.fillWidth: true }
    RowLayout {
        Label { text: form.de ? "Abstand (px)" : "Spacing (px)" }
        SpinBox { id: gap; from: 0; to: 24; value: 11 }
        CheckBox {
            id: dividers
            checked: true
            text: form.de ? "Trennlinien" : "Dividers"
        }
    }
    RowLayout {
        visible: form.active.includes("network")
        Label { text: form.de ? "Netzwerkverlauf" : "Network history" }
        ComboBox {
            id: period
            Layout.fillWidth: true
            Accessible.name: form.de ? "Zeitraum" : "Time range"
            model: ["30 s", "1 min", "2 min", "5 min"]
            currentIndex: 1
        }
        Label { text: form.de ? "Raster" : "Grid" }
        ComboBox {
            id: density
            Layout.fillWidth: true
            Accessible.name: form.de ? "Pixeldichte" : "Pixel density"
            model: form.de ? ["Fein", "Mittel", "Grob"] : ["Fine", "Medium", "Coarse"]
        }
    }
    RowLayout {
        visible: form.active.includes("cpu")
        Label { text: form.de ? "E-Kern-IDs" : "E-core IDs" }
        TextField {
            id: efficiencyCpus
            Layout.fillWidth: true
            placeholderText: "16-19,24,26"
            validator: RegularExpressionValidator { regularExpression: /[0-9, -]*/ }
        }
        CheckBox {
            id: percentages
            text: form.de ? "Prozentwerte anzeigen" : "Show percentages"
        }
    }
}
