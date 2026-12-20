import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: form
    twinFormLayouts: parentLayout
    property alias formLayout: form
    property alias cfg_Twinkle: stars.checked
    property alias cfg_Panorama: panorama.checked
    readonly property bool de: Qt.locale().name.startsWith("de")

    CheckBox {
        id: stars
        text: form.de ? "Funkelnde Sterne" : "Twinkling stars"
    }
    CheckBox {
        id: panorama
        text: form.de ? "Panorama (Hochformat rechts)" : "Panorama (portrait on the right)"
    }
}
