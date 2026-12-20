import QtQuick
import QtQuick.Window
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC
import org.kde.plasma.extras as Extras
import org.kde.ksvg as KSvg

Window {
    id: win
    property bool desktop: false
    visible: true
    width: desktop ? 1160 : 928
    height: desktop ? 540 : 410
    component Glyph: Image {
        property string name
        source: "../../pixora/scalable/" + name + ".svg"
        width: 20
        height: width
        sourceSize: Qt.size(width, height)
        smooth: false
    }
    component Label: Text {
        font.family: "Noto Sans"
        font.pixelSize: 14
        color: "#f5ecdf"
        anchors.verticalCenter: parent.verticalCenter
    }
    component Head: Extras.PlasmoidHeading {
        leftInset: 0
        rightInset: 0
        topInset: 0
        bottomInset: 0
        enabledBorders: Qt.LeftEdge | Qt.TopEdge | Qt.RightEdge | Qt.BottomEdge
        width: parent.width
        height: 54
        padding: 0
        bottomPadding: 0
        topPadding: 0
    }
    component Surface: KSvg.FrameSvgItem {
        imagePath: "dialogs/background"
        KSvg.FrameSvgItem {
            imagePath: "dialogs/background"
            prefix: "shadow"
            anchors.fill: parent
            anchors.margins: -10
            z: -1
        }
    }
    Rectangle {
        Panel {
            z: 1
            visible: win.desktop
            x: 20
            y: win.height - 72
            width: win.width - 40
            height: 52
        }
        Image {
            z: 1
            visible: win.desktop
            source: win.desktop ? Qt.resolvedUrl(outputDir + "transfer.png") : ""
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.rightMargin: 20
            anchors.bottomMargin: 86
        }
        anchors.fill: parent
        color: "#1b1824"
        Image {
            source: "../../kde/wallpapers/PixoraDusk/contents/images/3840x2160.png"
            anchors.fill: parent
            fillMode: Image.PreserveAspectCrop
            opacity: win.desktop ? 1 : 0.32
            smooth: false
        }
        Surface {
            x: 20
            y: win.desktop ? win.height - height - 86 : 20
            width: 502
            height: 370
            Head {
                contentItem: Item {
                    Glyph {
                        x: 16
                        y: 13
                        name: "places/start-here-kde"
                        width: 28
                    }
                    Label {
                        x: 54
                        text: "Pixora"
                        font.bold: true
                        font.pixelSize: 16
                    }
                    Extras.SearchField {
                        x: 183
                        anchors.verticalCenter: parent.verticalCenter
                        width: 234
                        placeholderText: "Suchen …"
                    }
                    Glyph {
                        x: 433
                        y: 17
                        name: "actions/configure"
                    }
                    Glyph {
                        x: 466
                        y: 17
                        name: "actions/window-pin"
                    }
                }
            }
            Column {
                x: 10
                y: 66
                spacing: 2
                Repeater {
                    model: ["Favoriten", "Entwicklung", "Grafik", "Internet", "Büro", "Spiele", "Dienstprogramme"]
                    Item {
                        width: 158
                        height: 32
                        Extras.Highlight {
                            anchors.fill: parent
                            hovered: true
                            active: false
                            visible: index === 0
                        }
                        Glyph {
                            x: 8
                            y: 6
                            name: index === 0 ? "actions/emblem-favorite" : "apps/applications-" + ["", "development", "graphics", "internet", "office", "games", "utilities"][index]
                        }
                        Label {
                            x: 36
                            text: modelData
                        }
                    }
                }
            }
            KSvg.SvgItem {
                x: 174
                y: 62
                height: 240
                width: 2
                imagePath: "widgets/line"
                elementId: "vertical-line"
            }
            Grid {
                x: 186
                y: 78
                columns: 3
                columnSpacing: 4
                rowSpacing: 8
                Repeater {
                    model: ["Dolphin", "Firefox", "Kate", "Kitty", "Gwenview", "Konsole"]
                    Item {
                        width: 96
                        height: 98
                        Extras.Highlight {
                            anchors.fill: parent
                            hovered: true
                            visible: index === 0
                        }
                        Glyph {
                            x: 24
                            y: 12
                            width: 48
                            name: "apps/" + modelData.toLowerCase()
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: 66
                            text: modelData
                            color: "#f5ecdf"
                            font.pixelSize: 14
                        }
                    }
                }
            }
            Head {
                position: PC.ToolBar.Footer
                anchors.bottom: parent.bottom
                contentItem: Item {
                    PC.TabBar {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        width: 224
                        height: 44
                        position: PC.TabBar.Footer
                        PC.TabButton {
                            text: "Programme"
                            width: 132
                            icon.source: Qt.resolvedUrl("../../pixora/scalable/apps/applications-all.svg")
                        }
                        PC.TabButton {
                            text: "Orte"
                            width: 88
                            icon.source: Qt.resolvedUrl("../../pixora/scalable/actions/compass.svg")
                        }
                    }
                    Row {
                        x: 366
                        y: 15
                        spacing: 22
                        Repeater {
                            model: ["system-lock-screen", "system-log-out", "system-shutdown"]
                            Glyph {
                                width: 24
                                name: "actions/" + modelData
                            }
                        }
                    }
                }
            }
        }
        Surface {
            visible: !win.desktop
            x: 546
            y: 20
            width: 362
            height: 306
            Head {
                contentItem: Item {
                    Glyph {
                        x: 14
                        y: 17
                        name: "actions/go-previous"
                    }
                    Label {
                        x: 48
                        text: "Lautstärke"
                        font.bold: true
                        font.pixelSize: 17
                    }
                    Glyph {
                        x: 263
                        y: 17
                        name: "actions/application-menu"
                    }
                    Glyph {
                        x: 295
                        y: 17
                        name: "actions/configure"
                    }
                    Glyph {
                        x: 327
                        y: 17
                        name: "actions/window-pin"
                    }
                }
            }
            Column {
                x: 18
                y: 68
                spacing: 12
                Repeater {
                    model: ["Lautsprecher", "Kopfhörer"]
                    Item {
                        height: 72
                        width: 324
                        Glyph {
                            x: 0
                            y: 3
                            width: 24
                            name: index === 0 ? "devices/audio-speakers" : "devices/audio-headphones"
                        }
                        Text {
                            x: 36
                            y: 6
                            color: "#f5ecdf"
                            text: modelData
                            font.pixelSize: 15
                        }
                        Text {
                            anchors.right: parent.right
                            y: 6
                            color: "#e3c896"
                            text: Math.round(sl.value * 100) + " %"
                            font.pixelSize: 14
                        }
                        Glyph {
                            x: 2
                            y: 40
                            name: "status/audio-volume-" + (index === 0 ? "high" : "medium")
                        }
                        PC.Slider {
                            id: sl
                            x: 36
                            y: 38
                            width: 290
                            value: index === 0 ? 0.78 : 0.42
                        }
                    }
                }
            }
            Head {
                position: PC.ToolBar.Footer
                anchors.bottom: parent.bottom
                contentItem: Item {
                    Label {
                        x: 16
                        text: "Benachrichtigungstöne"
                    }
                    PC.Switch {
                        checked: true
                        anchors.right: parent.right
                        anchors.rightMargin: 16
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }
        }
        KSvg.FrameSvgItem {
            visible: !win.desktop
            x: 546
            y: 342
            width: 362
            height: 48
            imagePath: "widgets/panel-background"
            Row {
                x: 12
                y: 3
                spacing: 4
                Repeater {
                    model: ["actions/arrow-up-symbolic", "status/battery-full", "status/audio-volume-high", "actions/clock"]
                    Item {
                        width: 46
                        height: 42
                        KSvg.FrameSvgItem {
                            anchors.fill: parent
                            imagePath: "widgets/tabbar"
                            prefix: "south-active-tab"
                            visible: index === 2
                        }
                        Glyph {
                            name: modelData
                            width: 24
                            anchors.centerIn: parent
                        }
                    }
                }
            }
            Label {
                x: 283
                text: "18:42"
                font.pixelSize: 17
            }
        }
    }
}
