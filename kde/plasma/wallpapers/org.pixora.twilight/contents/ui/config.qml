import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: form
    twinFormLayouts: parentLayout
    property alias formLayout: form
    property alias cfg_Twinkle: stars.checked
    property alias cfg_Panorama: panorama.checked
    property alias cfg_PixelClock: clock.checked
    readonly property bool de: Qt.locale().name.startsWith("de")

    CheckBox {
        id: stars
        text: form.de ? "Funkelnde Sterne" : "Twinkling stars"
    }
    CheckBox {
        id: panorama
        text: form.de ? "Panorama (Hochformat rechts)" : "Panorama (portrait on the right)"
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
