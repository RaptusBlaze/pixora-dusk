import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import "../../../org.pixora.daycycle/contents/ui" as Pixora

Kirigami.FormLayout {
    id: form
    twinFormLayouts: typeof parentLayout === "undefined" ? [] : parentLayout
    property alias formLayout: form
    property alias cfg_Mode: phase.currentIndex
    property alias cfg_Twinkle: animate.checked
    property alias cfg_Panorama: panorama.checked
    property alias cfg_PixelClock: clock.checked
    readonly property bool de: Qt.locale().name.startsWith("de")

    Pixora.PhaseSelector { id: phase }
    Label {
        visible: phase.currentIndex === 0
        text: phase.scheduleHint
    }
    CheckBox {
        id: animate
        text: form.de ? "Wolken und Sterne animieren" : "Animate clouds and stars"
    }
    CheckBox {
        id: panorama
        text: form.de ? "Panorama über alle Monitore" : "Panorama across displays"
    }
    CheckBox {
        id: clock
        text: form.de ? "Pixeluhr mit System-Festbreitenschrift" : "Pixel clock with system fixed-width font"
    }
    Label {
        visible: clock.checked
        wrapMode: Text.WordWrap
        text: form.de ? "Die Plasma-Uhr separat ausblenden, damit nur eine Uhr erscheint."
                      : "Hide the Plasma clock separately to avoid showing two clocks."
    }
}
