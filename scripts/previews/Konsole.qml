// Read Konsole's actual ANSI palette. The example never starts a shell.
import QtQuick
import QtCore

Window {
    id: demo
    visible: true
    width: 840
    height: 292
    Settings {
        id: scheme
        location: Qt.resolvedUrl("../../kde/konsole/PixoraDusk.colorscheme")
    }
    property bool loaded: false
    Component.onCompleted: loaded = true
    function ink(section) {
        if (!loaded) return "transparent"
        const rgb = scheme.value(section + "/Color")
        return Qt.rgba(rgb[0]/255, rgb[1]/255, rgb[2]/255, 1)
    }
    color: ink("Background")
    component TerminalText: Text {
        font.family: "DepartureMono Nerd Font"
        font.pixelSize: 22
        color: demo.ink("Foreground")
        textFormat: Text.PlainText
    }
    Column {
        anchors.centerIn: parent
        spacing: 12
        Row {
            TerminalText { color: demo.ink("Color6"); text: "pixora " }
            TerminalText { color: demo.ink("Color4"); text: "~/Projekte " }
            TerminalText { color: demo.ink("Color3"); text: "❯ " }
            TerminalText { text: "ls --color" }
        }
        Row {
            TerminalText { color: demo.ink("Color4"); text: "kde/  pixora/  scripts/  tests/  " }
            TerminalText { color: demo.ink("Color2"); text: "install.sh  " }
            TerminalText { text: "README.md" }
        }
        Item { width: 1; height: 2 }
        Grid {
            columns: 8
            spacing: 4
            Repeater {
                model: 16
                Rectangle {
                    required property int index
                    width: 92
                    height: 38
                    color: demo.ink("Color" + (index % 8) + (index >= 8 ? "Intense" : ""))
                }
            }
        }
        Row {
            TerminalText { color: demo.ink("Color6"); text: "pixora " }
            TerminalText { color: demo.ink("Color4"); text: "~/Projekte " }
            TerminalText { color: demo.ink("Color3"); text: "❯ " }
            Rectangle { width: 12; height: 23; color: demo.ink("Foreground") }
        }
    }
}
