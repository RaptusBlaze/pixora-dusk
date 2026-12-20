import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    id: form
    readonly property bool de: Qt.locale().name.startsWith("de")
    property alias cfg_networkWindow: period.currentIndex
    property alias cfg_networkDensity: density.currentIndex

    ComboBox {
        id: period
        Kirigami.FormData.label: form.de ? "Zeitraum:" : "Time range:"
        model: ["30 s", "1 min", "2 min", "5 min"]
        currentIndex: 1
    }
    ComboBox {
        id: density
        Kirigami.FormData.label: form.de ? "Pixeldichte:" : "Pixel density:"
        model: form.de ? ["Fein", "Mittel", "Grob"] : ["Fine", "Medium", "Coarse"]
    }
}
