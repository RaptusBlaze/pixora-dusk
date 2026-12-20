import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.ksvg as KSvg
import "../../kde/kwin/tabbox/org.pixora.dusk/contents/ui" as Pixora

Window {
    visible: true
    width: grid.width + 20
    height: grid.height + 16
    color: "#15141b"
    KSvg.FrameSvgItem {
        anchors.fill: parent
        imagePath: "dialogs/background"
    }
    Pixora.WindowGrid {
        id: grid
        x: 10
        y: 8
        screenSize: Qt.size(1080, 1920)
        selected: 1
        onNavigate: i => selected = i
        windows: ListModel {
            ListElement {
                caption: "Persönlicher Ordner — Dolphin"
                icon: "system-file-manager"
            }
            ListElement {
                caption: "Pixora – Kate"
                icon: "kate"
            }
            ListElement {
                caption: "Firefox"
                icon: "firefox"
                minimized: true
            }
            ListElement {
                caption: "Konsole"
                icon: "utilities-terminal"
            }
            ListElement {
                caption: "Systemeinstellungen"
                icon: "preferences-system"
            }
        }
    }
}
