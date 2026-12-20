import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    property alias cfg_showPercentages: percentages.checked

    CheckBox {
        id: percentages
        text: Qt.locale().name.startsWith("de") ? "Prozentwerte anzeigen" : "Show percentages"
    }
}
