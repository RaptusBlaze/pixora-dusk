// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.plasma.clock as PlasmaClock

Rectangle {
    id: scene
    color: "#141426"
    clip: true
    property int mode: 0
    property bool panorama: false
    property bool animate: true
    property int hour: clock.dateTime.getHours()
    readonly property int phase: mode >= 1 && mode <= 4 ? mode
        : hour < 5 ? 4 : hour < 9 ? 1 : hour < 17 ? 2 : hour < 21 ? 3 : 4
    readonly property bool portrait: height > width
    readonly property bool singlePortrait: portrait && !panorama
    readonly property bool ready: field.status === Image.Ready
    PlasmaClock.Clock { id: clock; trackSeconds: false }

    // One 455 × 240 canvas. The left monitor starts 247 physical pixels
    // below the top of the portrait monitor, at 8 physical pixels per cell.
    readonly property real cropWidth: panorama ? (portrait ? 135 : 320) : world.width
    readonly property real cropHeight: panorama && !portrait ? 180 : world.height
    readonly property real zoom: Math.max(width / cropWidth, height / cropHeight)
    Item {
        id: world
        width: scene.singlePortrait ? 216 : 455
        height: scene.singlePortrait ? 384 : 240
        x: (scene.width - scene.cropWidth * scale) / 2 - (scene.panorama && scene.portrait ? 320 * scale : 0)
        y: (scene.height - scene.cropHeight * scale) / 2 - (scene.panorama && !scene.portrait ? 247 / 8 * scale : 0)
        transformOrigin: Item.TopLeft
        scale: scene.zoom

        Image {
            id: previous
            anchors.fill: parent
            smooth: false
            visible: transition.running
        }
        Image {
            id: field
            anchors.fill: parent
            smooth: false
            source: "../images/" + (scene.singlePortrait ? "portrait-" : "panorama-")
                    + ["", "dawn", "day", "dusk", "night"][scene.phase] + ".png"
            property url last
            onSourceChanged: {
                if (last.toString() && scene.animate) {
                    previous.source = last
                    transition.restart()
                }
                last = source
            }
            NumberAnimation on opacity {
                id: transition
                running: false
                from: 0
                to: 1
                duration: scene.mode === 0 ? 3000 : 450
            }
        }

        // World coordinates and wall time keep both sides in step after sleep.
        Timer {
            id: pulse
            property int tick: 0
            running: scene.animate && scene.visible
            triggeredOnStart: true
            repeat: true
            interval: 500
            onTriggered: tick = Math.floor(Date.now() / 500) % 86400
        }
        Repeater {
            model: scene.animate && scene.phase <= 2 ? 4 : 0
            Item {
                required property int index
                x: (Math.floor(pulse.tick / 6) + index * 119) % (world.width + 45) - 45
                y: 12 + index * 9
                opacity: 0.56
                Rectangle { y: 4; width: 39; height: 1; color: "#ffeac9" }
                Rectangle { x: 5; y: 2; width: 27; height: 2; color: "#fff3ed" }
                Rectangle { x: 11; width: 9; height: 2; color: "#fff3ed" }
            }
        }
        Repeater {
            model: scene.animate && scene.phase >= 3 ? 24 : 0
            Item {
                required property int index
                readonly property int step: (pulse.tick + index * 9) % 32
                x: (index * 137 + 14) % world.width
                y: (index * 29 + 8) % (scene.singlePortrait ? 148 : 64)
                visible: step < 5
                opacity: [0.3, 0.65, 1, 0.65, 0.3][step] ?? 0
                Rectangle { x: parent.step === 2 ? -1 : 0; width: 1 - x * 2; height: 1; color: "#fff1cd" }
                Rectangle { y: parent.step === 2 ? -1 : 0; width: 1; height: 1 - y * 2; color: "#fff1cd" }
            }
        }
    }
}
