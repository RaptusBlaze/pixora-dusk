// Static rows exercise KRunner's Milou delegate without starting any search providers.
import QtQuick
import QtQuick.Layouts
import org.kde.ksvg as KSvg
import org.kde.milou as Milou
import org.kde.plasma.components as Plasma
import org.kde.plasma.extras as Extras

Window {
    visible: true
    width: 850
    height: 292
    Image {
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        smooth: false
        source: "../../kde/wallpapers/PixoraDusk/contents/images/3840x2160.png"
    }
    KSvg.FrameSvgItem {
        anchors.centerIn: parent
        width: 730
        height: content.implicitHeight + 24
        imagePath: "dialogs/background"
        Column {
            id: content
            x: 12
            y: 12
            width: parent.width - 24
            spacing: 8
            RowLayout {
                width: parent.width
                Plasma.ToolButton { icon.name: "question" }
                Extras.SearchField {
                    Layout.fillWidth: true
                    text: "konsole"
                    readOnly: true
                    background: null
                }
                Plasma.ToolButton { icon.name: "configure" }
                Plasma.ToolButton { icon.name: "window-pin" }
            }
            ListView {
                width: parent.width
                height: contentHeight
                interactive: false
                currentIndex: 0
                section.property: "category"
                highlight: Extras.Highlight {}
                highlightMoveDuration: 0
                highlightResizeDuration: 0
                model: ListModel {
                    ListElement { category: "Anwendungen"; display: "Konsole"; decoration: "org.kde.konsole"; subtext: "Terminal" }
                    ListElement { category: "Dateien"; display: "Konsole – Tastenkürzel.pdf"; decoration: "application-pdf" }
                    ListElement { category: "Ordner"; display: "konsole"; decoration: "folder" }
                }
                delegate: Milou.ResultDelegate {
                    width: ListView.view.width
                    actions: []
                }
            }
        }
    }
}
