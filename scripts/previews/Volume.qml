import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.osd
import org.kde.ksvg as KSvg

Window {
    visible: true
    width: 332
    height: 80
    color: "#211e29"
    KSvg.FrameSvgItem {
        anchors.fill: parent
        anchors.margins: 6
        imagePath: "dialogs/background"
        OsdItem {
            anchors.fill: parent
            anchors.margins: 12
            icon: "audio-volume-high"
            osdValue: 68
            showingProgress: true
            function formatPercent(number) {
                return number + "%";
            }
        }
    }
}
