import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: form
    twinFormLayouts: parentLayout
    property alias formLayout: form
    property alias cfg_Mode: phase.currentIndex
    property alias cfg_Panorama: panorama.checked
    property alias cfg_Animate: animate.checked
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
        text: form.de ? "Panorama (Hochformat rechts)" : "Panorama (portrait on the right)"
    }
}
