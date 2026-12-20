import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    property alias cfg_cpuMode: pace.currentIndex
    property alias cfg_showPercentages: percentages.checked
    property alias cfg_efficiencyCpus: efficiencyCpus.text

    ComboBox {
        id: pace
        Kirigami.FormData.label: Qt.locale().name.startsWith("de") ? "Anzeige:" : "Display:"
        model: Qt.locale().name.startsWith("de")
            ? ["Live", "Ausgewogen (1 s)", "Ruhig (2 s)"]
            : ["Live", "Balanced (1 s)", "Calm (2 s)"]
        currentIndex: 1
    }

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
