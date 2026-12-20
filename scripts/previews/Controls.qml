import QtQuick
import QtQuick.Window
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC
import org.kde.ksvg as KSvg

Window {
    visible: true
    width: 660
    height: 544
    component Caption: Text {
        color: "#e6dcf0"
        font.pixelSize: 14
        font.family: "Noto Sans"
    }
    Rectangle {
        anchors.fill: parent
        color: "#211e29"
        Panel {
            x: 20
            y: 18
            width: 620
            height: 60
        }
        Rectangle {
            x: 20
            y: 96
            width: 620
            height: 428
            color: "#2d2936"
            radius: 5
            Column {
                x: 24
                y: 22
                spacing: 20
                Row {
                    spacing: 14
                    PC.Button {
                        text: "Öffnen"
                    }
                    PC.Button {
                        text: "Aktiv"
                        down: true
                    }
                    PC.Button {
                        text: "Inaktiv"
                        enabled: false
                    }
                }
                Row {
                    spacing: 24
                    PC.CheckBox {
                        text: "Ausgewählt"
                        checked: true
                    }
                    PC.CheckBox {
                        text: "Leer"
                    }
                }
                Row {
                    spacing: 24
                    PC.RadioButton {
                        text: "Standard"
                        checked: true
                    }
                    PC.RadioButton {
                        text: "Alternativ"
                    }
                }
                Row {
                    spacing: 22
                    PC.Switch {
                        text: "Ein"
                        checked: true
                    }
                    PC.Switch {
                        text: "Aus"
                    }
                }
                KSvg.FrameSvgItem {
                    imagePath: "solid/widgets/tooltip"
                    width: 200
                    height: 36
                    Caption {
                        text: "Lautstärke erhöhen"
                        anchors.centerIn: parent
                    }
                }
            }
            Column {
                x: 342
                y: 26
                spacing: 16
                Caption {
                    text: "Lautstärke"
                }
                PC.Slider {
                    width: 220
                    value: 0.65
                }
                Caption {
                    text: "Fortschritt"
                }
                PC.ProgressBar {
                    width: 220
                    value: 0.68
                }
                PC.ProgressBar {
                    width: 220
                    value: 0.21
                }
                PC.ProgressBar {
                    width: 220
                    value: 1
                }
                PC.ScrollBar {
                    width: 220
                    orientation: Qt.Horizontal
                    size: 0.35
                    position: 0.25
                    active: true
                }
            }
            Row {
                x: 24
                y: 292
                spacing: 28
                Column {
                    spacing: 14
                    PC.TextField {
                        width: 230
                        placeholderText: "Suchen …"
                    }
                    PC.TextField {
                        width: 230
                        text: "Pixora Dusk"
                    }
                }
                Column {
                    PC.ItemDelegate {
                        width: 182
                        text: "Dateien"
                        highlighted: true
                    }
                    PC.ItemDelegate {
                        width: 182
                        text: "Bilder"
                    }
                }
                PC.Slider {
                    orientation: Qt.Vertical
                    height: 90
                    value: 0.58
                }
            }
            PC.ScrollBar {
                x: 594
                y: 18
                height: 378
                size: 0.4
                position: 0.1
                active: true
            }
        }
    }
}
