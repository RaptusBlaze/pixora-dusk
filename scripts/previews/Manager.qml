// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as Controls

Rectangle {
    id: demo
    color: "#191621"
    clip: true
    property int page: -1
    property bool english: false
    property bool alternate: false
    property var paletteData: ({})
    property var beforePalette: ({})
    property real comparePosition: 0
    property string family
    property int points: 11
    property string framePath
    property string breezePath
    property bool nativePreview: false
    property int selected: 1
    property int kittyTab: 0
    property string extra

    Loader {
        anchors.fill: parent
        sourceComponent: [null, demo.alternate ? breeze : dawn, colors, null, plasma, terminal, terminal, switcher,
                          demo.extra === "p10k" ? prompt : kittyTabs][demo.page] ?? null
    }

    Component {
        id: dawn
        Image {
            source: "../../kde/splash.png"
            fillMode: Image.PreserveAspectFit
            smooth: false
        }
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

    component FileList: Rectangle {
        id: list
        required property var shades
        required property int hovered
        readonly property int rowHeight: Math.max(1, Math.floor((height - fileRows.y - 16) / files.length))
        readonly property alias content: fileRows
        readonly property var files: [
            {name: "Pixora Dusk.webp", icon: "image-webp", size: demo.english ? "2.4 MB" : "2,4 MB"},
            {name: "Pixora Icons.zip", icon: "application-zip", size: demo.english ? "4.8 MB" : "4,8 MB"},
            {name: "README.txt", icon: "text-plain", size: "12 KB"}
        ]
        color: shades.window
        Image {
            x: 28; y: 12; width: 32; height: 32
            smooth: false
            source: "../../pixora/16/places/folder-recent.png"
        }
        Text {
            x: 72; height: 56
            verticalAlignment: Text.AlignVCenter
            color: list.shades.text
            font.pixelSize: 17; font.bold: true
            text: demo.english ? "Recent files" : "Zuletzt geöffnet"
        }
        Text {
            anchors.right: parent.right; anchors.rightMargin: 32
            height: 56; verticalAlignment: Text.AlignVCenter
            color: list.shades.text
            font.pixelSize: 14
            text: demo.english ? "Size" : "Größe"
        }
        Column {
            id: fileRows
            x: 16; y: 56
            width: parent.width - 32
            Repeater {
                model: list.files
                Rectangle {
                    id: row
                    required property int index
                    required property var modelData
                    readonly property bool active: demo.selected === index
                    width: parent.width
                    height: list.rowHeight
                    color: active ? list.shades.highlight : list.shades.view
                    border.color: list.hovered === index ? list.shades.focus : "transparent"
                    Image {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 12; width: 32; height: 32
                        smooth: false
                        source: "../../pixora/16/mimetypes/" + row.modelData.icon + ".png"
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 56; width: parent.width - 152
                        elide: Text.ElideRight
                        font.pixelSize: 16
                        color: row.active ? list.shades.selected : list.shades.ink
                        text: row.modelData.name
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.right: parent.right; anchors.rightMargin: 16
                        font.pixelSize: 14
                        color: row.active ? list.shades.selected : list.shades.ink
                        text: row.modelData.size
                    }
                }
            }
        }
    }

    Component {
        id: colors
        Item {
            id: preview
            readonly property int split: demo.beforePalette?.window
                ? Math.round(width * Math.max(0, Math.min(1, demo.comparePosition))) : 0

            // Both palettes paint the same full-size view. Only the clip moves.
            FileList {
                id: current
                anchors.fill: parent
                shades: demo.paletteData
                hovered: rows.hovered
            }
            Item {
                width: preview.split
                height: preview.height
                visible: width > 0
                clip: true
                FileList {
                    width: preview.width
                    height: preview.height
                    shades: preview.split > 0 ? demo.beforePalette : demo.paletteData
                    hovered: rows.hovered
                }
            }
            MouseArea {
                id: rows
                x: current.content.x; y: current.content.y
                width: current.content.width; height: current.content.height
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                readonly property int hovered: containsMouse ? Math.floor(mouseY / current.rowHeight) : -1
                onClicked: mouse => demo.selected = Math.floor(mouse.y / current.rowHeight)
            }
            Rectangle {
                visible: preview.split > 0 && preview.split < preview.width
                x: preview.split - 1
                width: 2; height: parent.height
                color: "#ffda92"
            }
        }
    }

    Component {
        id: plasma
        Image {
            source: "../../kde/wallpapers/PixoraDusk/contents/images/3840x2160.png"
            fillMode: Image.PreserveAspectCrop
            smooth: false
            Item {
                anchors.centerIn: parent
                width: parent.width - 100
                height: 188
                Loader {
                    anchors.fill: parent
                    source: demo.nativePreview ? "ManagerFrame.qml" : ""
                    onLoaded: item.imagePath = demo.framePath
                }
                Rectangle {
                    anchors.fill: parent
                    visible: !demo.nativePreview
                    color: demo.paletteData.window
                    opacity: 0.94
                    border.color: demo.alternate ? demo.paletteData.focus : "#867991"
                    radius: demo.alternate ? 8 : 5
                }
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
        id: prompt
        Rectangle {
            objectName: "promptPreview"
            color: demo.paletteData.background
            Column {
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 20 }
                spacing: 6
                Row {
                    TerminalText { text: "❯ "; color: demo.paletteData.color6 }
                    TerminalText { text: "git status --short --branch" }
                }
                TerminalText { text: "## main...origin/main [ahead 3]"; color: demo.paletteData.color2 }
                TerminalText { text: " M README.md"; color: demo.paletteData.color3 }
                TerminalText { text: "?? palette.lua"; color: demo.paletteData.color4 }
                Item { width: 1; height: 12 }
                Item {
                    width: parent.width; height: folder.height
                    Row {
                        id: folder
                        TerminalText { text: "╭─  ~/"; color: demo.paletteData.color8 }
                        TerminalText { text: "pixora-dusk"; color: demo.paletteData.color4 }
                    }
                    Rectangle {
                        anchors { left: folder.right; right: status.left; verticalCenter: parent.verticalCenter; margins: 10 }
                        height: 1; color: demo.paletteData.color8
                    }
                    Row {
                        id: status
                        anchors.right: parent.right
                        spacing: 9
                        TerminalText { text: "󰦝 CH#42"; color: demo.paletteData.color3 }
                        TerminalText { text: " "; color: demo.paletteData.color4 }
                        TerminalText { text: "  main"; color: demo.paletteData.color2 }
                        TerminalText { text: "⇡3"; color: demo.paletteData.color6 }
                        TerminalText { text: "!1"; color: demo.paletteData.color3 }
                        TerminalText { text: "?1"; color: demo.paletteData.color4 }
                    }
                }
                Row {
                    TerminalText { text: "╰─"; color: demo.paletteData.color8 }
                    TerminalText { text: "❯ "; color: demo.paletteData.color6 }
                    TerminalText { text: "▏"; color: demo.paletteData.cursor }
                }
            }
        }
    }

    Component {
        id: kittyTabs
        Rectangle {
            id: tabs
            objectName: "kittyTabsPreview"
            color: demo.paletteData.background
            property int current: 0
            readonly property var samples: [
                ["", "pixora-dusk", "color4", "ls", "kde/    pixora/    scripts/    tests/"],
                ["", "LazyVim", "color2", "nvim colorscheme.lua", "vim.cmd.colorscheme('pixora-dusk')"],
                ["", "nas", "color5", "ssh nas", "demo@nas  ~/backups  ❯"],
                ["", "src", "color3", "git fetch origin", "Receiving objects:  72%", "●"],
                ["", "docs", "color6", "moor README.md", "# Pixora Dusk"],
                ["", "api · just build", "#f5a063", "just build", "Build complete", "✓", "api"],
                ["", "web · just build", "#f5a063", "just build", "Build failed", "✗", "web"],
                ["", "app", "#ffcaaf", "npm install", "Installing packages…", "●"],
                ["", "db", "color12", "docker compose up", "Starting database…", "●"]
            ]
            Column {
                anchors { left: parent.left; top: parent.top; margins: 24 }
                spacing: 12
                TerminalText { text: "╭─  " + (tabs.samples[tabs.current][6] || tabs.samples[tabs.current][1]); color: demo.paletteData.color4 }
                TerminalText { text: "╰─❯ " + tabs.samples[tabs.current][3] }
                TerminalText {
                    text: tabs.samples[tabs.current][4]
                    color: tabs.samples[tabs.current][5] === "✗" ? demo.paletteData.color1 : demo.paletteData.color6
                }
            }
            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width; height: tabRow.implicitHeight
                color: demo.paletteData.tab_bar_background
                Flow {
                    id: tabRow
                    objectName: "kittyTabRow"
                    width: parent.width
                    Repeater {
                        model: tabs.samples
                        Controls.TabButton {
                            id: button
                            required property int index
                            required property var modelData
                            width: content.width + (tabs.width < 800 ? 12 : 26); height: 34
                            text: modelData[1]
                            checked: tabs.current === index
                            property string marker: modelData[5] || ""
                            onClicked: {
                                tabs.current = index
                                if (marker !== "●") marker = ""
                            }
                            background: Rectangle {
                                color: button.hovered ? demo.paletteData.color0 : "transparent"
                                border.width: button.visualFocus ? 1 : 0
                                border.color: demo.paletteData.color3
                            }
                            contentItem: Item {
                                Row {
                                    id: content
                                    anchors.centerIn: parent
                                    spacing: 4
                                    TerminalText {
                                        text: button.modelData[0]
                                        font.family: "DepartureMono Nerd Font"
                                        font.pixelSize: 14
                                        color: demo.paletteData[button.modelData[2]] || button.modelData[2]
                                    }
                                    TerminalText {
                                        text: button.text
                                        font.pixelSize: 14
                                        color: button.checked ? demo.paletteData.color3 : demo.paletteData.inactive_tab_foreground
                                    }
                                    TerminalText {
                                        visible: !!button.marker
                                        text: button.marker
                                        font.pixelSize: 12
                                        color: button.marker === "✗" ? demo.paletteData.color1 : demo.paletteData.color6
                                    }
                                }
                                Rectangle {
                                    anchors { top: content.bottom; horizontalCenter: content.horizontalCenter }
                                    visible: button.checked
                                    width: content.width; height: 2; color: demo.paletteData.color3
                                }
                            }
                            Rectangle {
                                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                                visible: button.index < tabs.samples.length - 1
                                width: 1; height: 16; color: demo.paletteData.color0
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: switcher
        Item {
            Loader {
                anchors.centerIn: parent
                source: !demo.alternate && demo.nativePreview ? "ManagerGrid.qml" : ""
                onLoaded: {
                    item.selected = Qt.binding(() => demo.selected)
                    item.navigate.connect(index => demo.selected = index)
                    item.activate.connect(index => demo.selected = index)
                }
            }
            Row {
                visible: demo.alternate || !demo.nativePreview
                anchors.centerIn: parent
                spacing: 10
                Repeater {
                    model: ["Dolphin", "Kate", "Konsole"]
                    Rectangle {
                        required property int index
                        required property string modelData
                        width: 156; height: 134
                        color: !demo.alternate && demo.selected === index ? "#365982" : "#332e40"
                        border.color: demo.selected === index ? "#8fd3ff" : "#51485b"
                        Image {
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: demo.alternate ? 6 : 22
                            width: demo.alternate ? 144 : 64
                            height: demo.alternate ? 90 : 64
                            smooth: demo.alternate
                            fillMode: Image.PreserveAspectFit
                            source: demo.alternate ? "../../kde/" + ["controls", "desktop", "konsole"][index] + ".png"
                                                   : "../../pixora/scalable/apps/" + modelData.toLowerCase() + ".svg"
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
