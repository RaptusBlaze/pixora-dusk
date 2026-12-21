// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import "../../kde/kwin/tabbox/org.pixora.dusk/contents/ui" as Pixora

Pixora.WindowGrid {
    screenSize: Qt.size(1080, 1920)
    selected: 1
    windows: ListModel {
        ListElement { caption: "Dolphin"; icon: "" }
        ListElement { caption: "Kate"; icon: "" }
        ListElement { caption: "Konsole"; icon: "" }
        Component.onCompleted: {
            for (let i = 0; i < count; ++i) {
                const path = "../../pixora/scalable/apps/" + get(i).caption.toLowerCase() + ".svg"
                setProperty(i, "icon", Qt.resolvedUrl(path).toString())
            }
        }
    }
}
