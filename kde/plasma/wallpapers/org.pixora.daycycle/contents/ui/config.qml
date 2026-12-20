import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: form
    twinFormLayouts: typeof parentLayout === "undefined" ? [] : parentLayout
    property alias formLayout: form
    property alias cfg_Mode: phase.currentIndex
    property alias cfg_Panorama: panorama.checked
    property alias cfg_Animate: animate.checked
    property int cfg_LeftHeight: 1440
    property int cfg_Alignment: 1
    property int cfg_Adjustment: 0
    readonly property bool de: Qt.locale().name.startsWith("de")

    ComboBox {
        id: phase
        Kirigami.FormData.label: form.de ? "Tageszeit:" : "Time of day:"
        model: form.de ? ["Automatisch (Ortszeit)", "Morgen", "Tag", "Abend", "Nacht"]
                       : ["Automatic (local time)", "Dawn", "Day", "Dusk", "Night"]
    }
    Label {
        visible: phase.currentIndex === 0
        text: form.de ? "Wechsel um 05, 09, 17 und 21 Uhr" : "Changes at 05:00, 09:00, 17:00 and 21:00"
    }
    CheckBox {
        id: animate
        text: form.de ? "Wolken und Sterne animieren" : "Animate clouds and stars"
    }
    CheckBox {
        id: panorama
        text: form.de ? "Panorama über alle Monitore" : "Panorama across displays"
    }
    function loadOffsets() { layout.offsets = store.readOffsets(layout.key) }
    Component.onCompleted: loadOffsets()
    LayoutStore { id: store }
    PanoramaLayout {
        id: layout
        onKeyChanged: Qt.callLater(form.loadOffsets)
        fallbackHeight: form.cfg_LeftHeight
        alignment: form.cfg_Alignment
        adjustment: form.cfg_Adjustment
    }
    Label {
        visible: panorama.checked
        text: form.de ? "Monitore zum Ausrichten ziehen" : "Drag displays to align"
    }
    Label {
        visible: panorama.checked && layout.paired
        text: layout.measured ? (form.de ? "Linker Monitor · Automatische Skalierung" : "Left display · Automatic scaling")
                              : (form.de ? "Bildschirmmaße fehlen – Ersatzgröße aktiv" : "Display sizes unavailable – using fallback")
    }
    ComboBox {
        objectName: "alignmentControl"
        visible: panorama.checked && layout.paired
        Kirigami.FormData.label: form.de ? "Monitore ausrichten:" : "Align displays:"
        model: form.de ? ["Oberkante", "Mittig", "Unterkante"] : ["Top", "Center", "Bottom"]
        currentIndex: form.cfg_Alignment
        onActivated: {
            form.cfg_Alignment = currentIndex
            form.cfg_Adjustment = 0
        }
    }
    Item {
        id: preview
        visible: panorama.checked
        implicitWidth: 18 * Kirigami.Units.gridUnit
        implicitHeight: 10 * Kirigami.Units.gridUnit
        clip: true
        readonly property real unit: Math.min(width / layout.bounds.width, height / layout.bounds.height) * .85
        readonly property real ox: (width-layout.bounds.width*unit)/2-layout.bounds.x*unit
        readonly property real oy: (height-layout.bounds.height*unit)/2-layout.bounds.y*unit
        Repeater {
            model: layout.frames
            Item {
                id: tile
                objectName: "display-" + modelData.name
                required property var modelData
                readonly property rect crop: layout.viewport(modelData.name)
                readonly property var shift: layout.offsets[modelData.name] || [0,0]
                x: preview.ox + (modelData.x+shift[0])*preview.unit
                y: preview.oy + (modelData.y+shift[1])*preview.unit
                width: modelData.w*preview.unit
                height: modelData.h*preview.unit
                z: drag.pressed ? 2 : 0
                Daycycle {
                    anchors.fill: parent
                    panorama: true
                    viewport: tile.crop
                    animate: false
                    mode: form.cfg_Mode
                }
                Rectangle {
                    anchors.fill: parent
                    color: "transparent"
                    border.color: drag.containsMouse ? Kirigami.Theme.highlightColor : "#aaffffff"
                    border.width: drag.containsMouse ? 2 : 1
                }
                Label {
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, parent.width)
                    elide: Text.ElideRight
                    text: tile.modelData.name
                    color: "white"
                    padding: 3
                    background: Rectangle { color: "#aa151426"; radius: 3 }
                }
                MouseArea {
                    id: drag
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    property point start
                    property var initial
                    onPressed: mouse => {
                        start = mapToItem(preview, mouse.x, mouse.y)
                        initial = tile.shift
                    }
                    onPositionChanged: mouse => {
                        if (!pressed || !preview.unit) return
                        const pos = mapToItem(preview, mouse.x, mouse.y)
                        const delta = [initial[0]+(pos.x-start.x)/preview.unit,
                                       initial[1]+(pos.y-start.y)/preview.unit]
                        const next = Object.assign({}, layout.offsets)
                        const r = tile.modelData
                        delta[0] = Math.max(-540-r.x, Math.min(995-r.w-r.x, delta[0]))
                        delta[1] = Math.max(-240-r.y, Math.min(480-r.h-r.y, delta[1]))
                        next[tile.modelData.name] = delta.map(v => Math.round(v*8)/8)
                        layout.offsets = next
                    }
                }
            }
        }
        Rectangle {
            width: parent.width
            y: Math.round(preview.oy+155*preview.unit)
            height: 1
            color: "#bbffffff"
            z: 3
        }
    }
    Button {
        objectName: "saveLayout"
        visible: panorama.checked
        icon.name: "document-save"
        text: form.de ? "Anordnung für alle speichern" : "Save layout for all displays"
        onClicked: store.saveOffsets(layout.key, layout.offsets)
    }
    Row {
        visible: panorama.checked && layout.paired
        Kirigami.FormData.label: form.de ? "Bild links:" : "Left image:"
        spacing: Kirigami.Units.smallSpacing
        ToolButton {
            objectName: "moveUp"
            icon.name: "go-up"
            text: form.de ? "Höher" : "Up"
            display: AbstractButton.IconOnly
            autoRepeat: true
            enabled: layout.cropTop < layout.travel
            onClicked: form.cfg_Adjustment = layout.origin - layout.cropTop - 1
        }
        Slider {
            anchors.verticalCenter: parent.verticalCenter
            Accessible.name: form.de ? "Bild links verschieben" : "Move left image"
            from: layout.origin - layout.travel
            to: layout.origin
            stepSize: 1
            value: layout.origin - layout.cropTop
            onMoved: form.cfg_Adjustment = Math.round(value)
        }
        ToolButton {
            objectName: "moveDown"
            icon.name: "go-down"
            text: form.de ? "Tiefer" : "Down"
            display: AbstractButton.IconOnly
            autoRepeat: true
            enabled: layout.cropTop > 0
            onClicked: form.cfg_Adjustment = layout.origin - layout.cropTop + 1
        }
    }
    Button {
        visible: panorama.checked
        objectName: "resetAlignment"
        icon.name: "edit-undo"
        text: form.de ? "Ausrichtung zurücksetzen" : "Reset alignment"
        onClicked: {
            layout.offsets = ({})
            form.cfg_Alignment = 1
            form.cfg_Adjustment = 0
        }
    }
}
