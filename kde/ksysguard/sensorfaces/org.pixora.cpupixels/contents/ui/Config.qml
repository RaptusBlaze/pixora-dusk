import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    property alias cfg_showPercentages: percentages.checked
    property alias cfg_efficiencyCpus: efficiencyCpus.text

    TextField {
        id: efficiencyCpus
        Kirigami.FormData.label: Qt.locale().name.startsWith("de") ? "E-Kern-IDs:" : "E-core IDs:"
        placeholderText: "16-19,24,26"
        validator: RegularExpressionValidator { regularExpression: /[0-9, -]*/ }
    }

    CheckBox {
        id: percentages
        text: Qt.locale().name.startsWith("de") ? "Prozentwerte anzeigen" : "Show percentages"
    }
}
