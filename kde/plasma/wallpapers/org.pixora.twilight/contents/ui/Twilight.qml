// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import "../../../org.pixora.daycycle/contents/ui" as Pixora

Pixora.SessionBackground {
    // Older wallpaper settings and greeters call this option Twinkle.
    property bool twinkle: true
    animate: twinkle

    // The highest sun starts at y=37. Leave the top third clear for the
    // clock by framing more sky from the extended landscape in every phase.
    readonly property real skyWidth: Math.min(1535, 300 * width / Math.max(1, height))
    singleViewport: portrait ? Qt.rect(0, 0, 0, 0) : Qt.rect(227.5 - skyWidth / 2, -70, skyWidth, 300)

    Rectangle { anchors.fill: parent; color: "#4019162a" }
}
