// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.plasma.clock as PlasmaClock

Daycycle {
    clock: PlasmaClock.Clock { trackSeconds: false }
    animate: false

    // Frame the sun and moon to the left of the account list and below
    // the clock. Keep the wide crop inside the artwork even on extra-wide displays.
    readonly property real span: Math.min(1535, 270 * width / Math.max(1, height))
    viewport: portrait ? Qt.rect(0, 0, 0, 0)
                       : Qt.rect(Math.min(203 - span / 4, 995 - span), -40, span, 270)

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#73151224" }
            GradientStop { position: 0.4; color: "#40151224" }
            GradientStop { position: 1; color: "#70151224" }
        }
    }
}
