// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import "file:///usr/share/plasma/shells/org.kde.plasma.desktop/contents/logout" as Plasma
import "../../../../wallpapers/org.pixora.twilight/contents/ui" as Pixora

// Inherit the installed greeter's signals, countdown, input and multi-screen
// ownership. Never create a second set of actions or dispatch session commands.
Plasma.Logout {
    id: screen
    property bool preview: false

    Pixora.Twilight {
        anchors.fill: parent
        panorama: screen.preview ? false : Qt.application.screens.length === 2
                  && (Qt.application.screens[0].width < Qt.application.screens[0].height)
                     !== (Qt.application.screens[1].width < Qt.application.screens[1].height)
        twinkle: !screen.preview
        Rectangle { anchors.fill: parent; color: "#52151224" }
    }

    Component { id: styling; SessionPanel {} }

    // Plasma 6.8 reparents a single LogoutControls between screens. Attach
    // the decoration to that item so it travels with the native controls.
    function decorate() {
        for (const controls of screen.children) {
            if (!controls.hasOwnProperty("hostRoot") || controls.children.some(item => item instanceof SessionPanel))
                continue
            for (const column of controls.children) {
                const grid = column.children.find(item => item.children.some(child => child.objectName === "cancelButton"))
                if (!grid) continue
                const profile = controls.children.find(item => item.children.some(child => child.hasOwnProperty("avatarPath")))
                if (!profile || !grid.children.every(button => button.hasOwnProperty("icon"))) return
                styling.createObject(controls, {column, grid, profile, preview: screen.preview})
                return
            }
        }
    }

    onChildrenChanged: Qt.callLater(decorate)
    Component.onCompleted: Qt.callLater(decorate)
}
