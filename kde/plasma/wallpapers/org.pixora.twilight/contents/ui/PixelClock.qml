// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.clock as PlasmaClock

Item {
    id: dial
    // The documentation fixture supplies a fixed date without changing the system clock.
    property date instant: localTime.dateTime
    readonly property string family: Kirigami.Theme.fixedWidthFont.family
    readonly property bool portrait: height > width
    // Departure Mono's glyphs align to an 11 px grid.
    readonly property int step: Math.max(1, Math.floor(Math.min(width / 48, height / 74)))
    readonly property int pixel: Math.max(1, Math.round(step / 3))
    readonly property string timeText: Qt.formatTime(instant, Qt.locale(), Locale.ShortFormat)
    readonly property string dateText: Qt.formatDate(instant, Qt.locale(), Locale.LongFormat)

    PlasmaClock.Clock {
        id: localTime
        trackSeconds: Qt.locale().timeFormat(Locale.ShortFormat).includes("s")
    }

    component Readout: Text {
        textFormat: Text.PlainText
        color: "#fff1cd"
        font.family: dial.family
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 9
        horizontalAlignment: Text.AlignHCenter
        renderType: Text.NativeRendering
        style: Text.Outline
        styleColor: "#292036"
    }

    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(Math.max(0, dial.height * (dial.portrait ? 0.21 : 0.19) - height / 2))
        width: Math.round(dial.width * 0.92)
        spacing: dial.pixel * 2

        Item {
            width: parent.width
            height: time.height
            Readout {
                anchors.horizontalCenter: parent.horizontalCenter
                y: dial.pixel * 2
                width: parent.width
                font.pixelSize: dial.step * 11
                text: dial.timeText
                color: "#5e4059"
            }
            Readout {
                id: time
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                font.pixelSize: dial.step * 11
                text: dial.timeText
            }
        }

        Item {
            width: parent.width
            height: calendar.height
            Readout {
                id: calendar
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - dial.pixel * 18
                font.pixelSize: Math.max(11, Math.round(dial.step / 5) * 11)
                text: dial.dateText
                color: "#ffda92"
            }
            Repeater {
                model: 2
                Item {
                    required property int index
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.horizontalCenterOffset: (index ? 1 : -1) * Math.round(calendar.contentWidth / 2 + dial.pixel * 7)
                    width: dial.pixel * 5
                    height: width
                    Rectangle { anchors.centerIn: parent; width: parent.width; height: dial.pixel; color: "#ffbd65" }
                    Rectangle { anchors.centerIn: parent; width: dial.pixel; height: parent.height; color: "#ffbd65" }
                    Rectangle { anchors.centerIn: parent; width: dial.pixel; height: width; color: "#fff3b2" }
                }
            }
        }
    }
}
