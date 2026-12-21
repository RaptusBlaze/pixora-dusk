// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

ComboBox {
    readonly property bool de: Qt.locale().name.startsWith("de")
    Kirigami.FormData.label: de ? "Tageszeit:" : "Time of day:"
    model: de ? ["Automatisch (Ortszeit)", "Morgen", "Tag", "Abend", "Nacht"]
              : ["Automatic (local time)", "Dawn", "Day", "Dusk", "Night"]
    readonly property string scheduleHint: de ? "Wechsel um 05, 09, 17 und 21 Uhr"
                                              : "Changes at 05:00, 09:00, 17:00 and 21:00"
}
