// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import org.kde.ksvg as KSvg
import "../../kde/kwin/tabbox/org.pixora.dusk/contents/ui" as Pixora

Rectangle {
    id: demo
    color: "#191621"
    clip: true
    property int page: -1
    property bool english: false
    property bool alternate: false
    property var paletteData: ({})
    property string family
    property int points: 11
    property string framePath
    property string breezePath
    property int selected: 1
    property int kittyTab: 0

    Loader {
        anchors.fill: parent
        sourceComponent: [null, breeze, colors, null, plasma, terminal, terminal, switcher][demo.page] ?? null
    }

    Component {
        id: breeze
        Rectangle {
            color: "black"
            Image {
                anchors.centerIn: parent
                width: 108; height: 108
                source: demo.breezePath + "/plasma.svgz"
            }
            Image {
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height - 56
                width: 30; height: 30
                source: demo.breezePath + "/busywidget.svgz"
                RotationAnimator on rotation { from: 0; to: 360; duration: 2000; loops: Animation.Infinite }
            }
        }
    }

    Component {
        id: colors
        Rectangle {
            color: demo.paletteData.window
            Text {
                x: 24; y: 20
                color: demo.paletteData.text
                font.pixelSize: 18; font.bold: true
                text: demo.english ? "Recent files" : "Letzte Dateien"
            }
            Column {
                x: 24; y: 60
                width: parent.width - 48
                Repeater {
                    model: ["Pixora Dusk.png", "Daycycle.qml", "README.md"]
                    Rectangle {
                        required property int index
                        required property string modelData
                        height: 54
                        width: parent.width
                        color: demo.selected === index ? demo.paletteData.highlight : demo.paletteData.view
                        border.color: hover.hovered ? demo.paletteData.focus : "transparent"
                        HoverHandler { id: hover }
                        TapHandler { onTapped: demo.selected = index }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            x: 18; font.pixelSize: 16
                            color: demo.selected === index ? demo.paletteData.selected : demo.paletteData.ink
                            text: modelData
                        }
                    }
                }
            }
        }
    }

    Component {
        id: plasma
        Image {
            source: "../../kde/wallpapers/PixoraDusk/contents/images/3840x2160.png"
            fillMode: Image.PreserveAspectCrop
            smooth: false
            KSvg.FrameSvgItem {
                anchors.centerIn: parent
                width: parent.width - 100
                height: 188
                imagePath: demo.framePath
                Column {
                    x: 16; y: 16
                    width: parent.width - 32
                    spacing: 6
                    Repeater {
                        model: ["Konsole", "Dolphin", "Kate"]
                        Rectangle {
                            required property int index
                            required property string modelData
                            height: 48
                            width: parent.width
                            color: demo.selected === index ? demo.paletteData.highlight : "transparent"
                            radius: demo.alternate ? 6 : 0
                            TapHandler { onTapped: demo.selected = index }
                            Text {
                                x: 16; anchors.verticalCenter: parent.verticalCenter
                                font.pixelSize: 16
                                color: demo.selected === index ? demo.paletteData.selected : demo.paletteData.ink
                                text: modelData
                            }
                        }
                    }
                }
            }
        }
    }

    component TerminalText: Text {
        font.family: demo.family
        font.pointSize: demo.points
        color: demo.paletteData.foreground
        textFormat: Text.PlainText
    }

    Component {
        id: terminal
        Rectangle {
            id: pane
            readonly property bool python: demo.page === 6 && demo.kittyTab === 1
            color: demo.paletteData.background
            Rectangle {
                visible: demo.page === 6
                width: parent.width; height: 32
                color: demo.paletteData.tab_bar_background || demo.paletteData.background
                Row {
                    Repeater {
                        model: demo.page === 6 ? ["Shell", "Python"] : []
                        Controls.TabButton {
                            id: tab
                            required property int index
                            required property string modelData
                            width: 140; height: 32
                            text: modelData
                            checked: demo.kittyTab === index
                            onClicked: demo.kittyTab = index
                            background: Rectangle {
                                color: tab.checked ? demo.paletteData.active_tab_background : demo.paletteData.inactive_tab_background
                                border.width: tab.visualFocus ? 2 : 0
                                border.color: demo.paletteData.cursor
                            }
                            contentItem: Text {
                                text: tab.text
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                color: tab.checked ? demo.paletteData.active_tab_foreground : demo.paletteData.inactive_tab_foreground
                            }
                        }
                    }
                }
            }
            Column {
                objectName: "pythonPreview"
                visible: pane.python
                x: 20; y: 54
                spacing: 12
                Row {
                    TerminalText { text: ">>> "; color: demo.paletteData.color6 }
                    TerminalText { text: "from "; color: demo.paletteData.color5 }
                    TerminalText { text: "pathlib " }
                    TerminalText { text: "import "; color: demo.paletteData.color5 }
                    TerminalText { text: "Path" }
                }
                Row {
                    TerminalText { text: ">>> "; color: demo.paletteData.color6 }
                    TerminalText { text: "icon = " }
                    TerminalText { text: "Path"; color: demo.paletteData.color4 }
                    TerminalText { text: "('" }
                    Rectangle {
                        width: filename.width; height: filename.height
                        color: demo.paletteData.selection_background || demo.paletteData.background
                        TerminalText {
                            id: filename
                            text: "favicon.svg"
                            color: demo.paletteData.selection_foreground || demo.paletteData.foreground
                        }
                    }
                    TerminalText { text: "')" }
                }
                Row {
                    TerminalText { text: ">>> "; color: demo.paletteData.color6 }
                    TerminalText { text: "icon.stem, icon.suffix" }
                }
                TerminalText { text: "('favicon', '.svg')"; color: demo.paletteData.color2 }
                Row {
                    TerminalText { text: ">>> "; color: demo.paletteData.color6 }
                    TerminalText { text: "█"; color: demo.paletteData.cursor || demo.paletteData.foreground }
                }
            }
            Column {
                objectName: "shellPreview"
                visible: !pane.python
                x: 20; y: demo.page === 6 ? 54 : 26
                width: parent.width - 40
                spacing: 14
                Text {
                    color: demo.paletteData.foreground
                    font.family: demo.family; font.pointSize: demo.points
                    text: demo.english ? "pixora  ~/Projects  ❯  ls --color" : "pixora  ~/Projekte  ❯  ls --color"
                }
                Text {
                    color: demo.paletteData.color4
                    font.family: demo.family; font.pointSize: demo.points
                    text: "kde/  pixora/  scripts/  tests/"
                }
                Grid {
                    columns: 8; spacing: 3
                    Repeater {
                        model: 16
                        Rectangle {
                            required property int index
                            width: (parent.parent.width - 21) / 8
                            height: 24
                            color: demo.paletteData["color" + index]
                        }
                    }
                }
                Text {
                    font.family: demo.family; font.pointSize: demo.points
                    color: demo.paletteData.cursor || demo.paletteData.foreground
                    text: "❯ █"
                }
            }
        }
    }

    Component {
        id: switcher
        Item {
            Pixora.WindowGrid {
                anchors.centerIn: parent
                visible: !demo.alternate
                screenSize: Qt.size(1080, 1920)
                selected: demo.selected
                onNavigate: index => demo.selected = index
                onActivate: index => demo.selected = index
                windows: ListModel {
                    ListElement { caption: "Dolphin"; icon: "system-file-manager" }
                    ListElement { caption: "Kate"; icon: "kate" }
                    ListElement { caption: "Konsole"; icon: "utilities-terminal" }
                }
            }
            Row {
                visible: demo.alternate
                anchors.centerIn: parent
                spacing: 10
                Repeater {
                    model: ["Dolphin", "Kate", "Konsole"]
                    Rectangle {
                        required property int index
                        required property string modelData
                        width: 156; height: 134
                        color: "#332e40"
                        border.color: demo.selected === index ? "#8fd3ff" : "#51485b"
                        Image {
                            x: 6; y: 6; width: 144; height: 90
                            fillMode: Image.PreserveAspectFit
                            source: "../../kde/" + ["controls", "desktop", "konsole"][index] + ".png"
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: 102; color: "#f5ecdf"; text: modelData
                        }
                        TapHandler { onTapped: demo.selected = index }
                    }
                }
            }
        }
    }
}
