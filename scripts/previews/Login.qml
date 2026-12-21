// Documentation fixture only. Plasma Login owns the real form and its actions.
import QtQuick
import QtQuick.Layouts
import QtCore
import org.kde.breeze.components as Breeze
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as Plasma
import org.kde.plasma.extras as Extras

Window {
    width: 1440
    height: 810
    visible: true
    readonly property bool ready: backdrop.status === Loader.Ready && backdrop.item.ready
                                   && backdrop.item.hour === sampleClock.dateTime.getHours()
    QtObject {
        id: sampleClock
        readonly property date dateTime: new Date(2026, 5, 21, 6, 48)
    }
    Loader {
        id: backdrop
        anchors.fill: parent
        source: StandardPaths.writableLocation(StandardPaths.GenericDataLocation)
                + "/plasma/wallpapers/org.pixora.login/contents/ui/LoginBackground.qml"
        onLoaded: item.clock = sampleClock
    }
    Item {
        anchors.fill: parent
        Kirigami.Theme.inherit: false
        Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
        Breeze.Clock {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 32
            Component.onCompleted: {
                children[0].text = Qt.formatTime(sampleClock.dateTime, "hh:mm")
                children[1].text = Qt.formatDate(sampleClock.dateTime, Qt.locale(), Locale.LongFormat)
            }
        }
        Breeze.SessionManagementScreen {
            anchors.fill: parent
            userListModel: ListModel {
                ListElement { name: "pixora"; realName: "Pixora"; icon: "" }
            }
            RowLayout {
                Layout.fillWidth: true
                Extras.PasswordField {
                    id: field
                    readOnly: true
                    Layout.fillWidth: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize + 2
                    Component.onCompleted: forceActiveFocus()
                }
                Plasma.Button {
                    icon.name: "go-next"
                    Layout.preferredWidth: field.implicitHeight
                    Layout.preferredHeight: field.implicitHeight
                }
            }
            actionItems: [
                Breeze.ActionButton { icon.name: "system-user-prompt"; text: i18ndc("plasma_login", "For switching to a username and password prompt", "Other…") },
                Breeze.ActionButton { icon.name: "system-shutdown"; text: i18nd("plasma_login", "Shut Down") },
                Breeze.ActionButton { icon.name: "system-reboot"; text: i18nd("plasma_login", "Restart") },
                Breeze.ActionButton { icon.name: "system-suspend"; text: i18ndc("plasma_login", "Suspend to RAM", "Sleep") },
                Breeze.ActionButton { icon.name: "system-hibernate"; text: i18ndc("plasma_login", "Suspend to disk", "Hibernate") }
            ]
        }
    }
}
