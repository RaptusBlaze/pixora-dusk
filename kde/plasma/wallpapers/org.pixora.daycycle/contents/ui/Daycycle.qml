// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick

Rectangle {
    id: scene
    color: "#141426"
    clip: true
    property int mode: 0
    property bool panorama: false
    property bool animate: true
    property QtObject clock: null
    property int hour: clock ? clock.dateTime.getHours() : previewClock.hour
    readonly property int phase: mode >= 1 && mode <= 4 ? mode
        : hour < 5 ? 4 : hour < 9 ? 1 : hour < 17 ? 2 : hour < 21 ? 3 : 4
    readonly property bool portrait: height > width
    readonly property bool singlePortrait: portrait && !panorama
    readonly property bool ready: field.status === Image.Ready
    // The manager can preview this scene with just Qt Quick.
    Timer {
        id: previewClock
        property int hour: new Date().getHours()
        running: !scene.clock && scene.visible && scene.mode === 0
        repeat: true
        triggeredOnStart: true
        interval: 60000
        onTriggered: previewClock.hour = new Date().getHours()
    }

    property rect viewport: Qt.rect(0,0,0,0)
    readonly property bool wide: panorama && viewport.width > 0 && viewport.height > 0
    // Measure the left viewport in pixels of the 1920px tall right display.
    property int leftHeight: 1440
    property int leftTop: 247
    readonly property bool leftDisplay: panorama && !portrait
    readonly property real cropHeight: leftDisplay ? leftHeight / 8 : world.height
    readonly property real cropWidth: leftDisplay ? cropHeight * 16 / 9 : panorama ? 135 : world.width
    readonly property real zoom: wide ? Math.max(width/viewport.width, height/viewport.height) : Math.max(width / cropWidth, height / cropHeight)
    Item {
        id: world
        width: scene.singlePortrait ? 216 : 455
        height: scene.singlePortrait ? 384 : 240
        // Keep the join at column 320 even when compensating for pixel density.
        x: scene.wide ? -scene.viewport.x * scale : scene.panorama ? (scene.leftDisplay ? scene.width : 0) - 320 * scale
                          : (scene.width - width * scale) / 2
        y: scene.wide ? -scene.viewport.y * scale : scene.leftDisplay ? -Math.min(scene.leftTop, 1920 - scene.leftHeight) / 8 * scale
                      : (scene.height - height * scale) / 2
        transformOrigin: Item.TopLeft
        scale: scene.zoom

        Image {
            id: previous
            x: scene.wide ? -540 : 0
            y: scene.wide ? -240 : 0
            width: scene.wide ? 1535 : world.width
            height: scene.wide ? 720 : world.height
            smooth: false
            visible: transition.running
        }
        Image {
            id: field
            x: scene.wide ? -540 : 0
            y: scene.wide ? -240 : 0
            width: scene.wide ? 1535 : world.width
            height: scene.wide ? 720 : world.height
            smooth: false
            source: "../images/" + (scene.wide ? "wide-" : scene.singlePortrait ? "portrait-" : "panorama-")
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
            model: scene.animate && scene.phase <= 2 ? (scene.wide ? 13 : 4) : 0
            Item {
                required property int index
                x: (Math.floor(pulse.tick / 6) + index * 119) % (field.width + 45) - 45 + field.x
                y: 12 + (index % 4) * 9
                opacity: 0.56
                Rectangle { y: 4; width: 39; height: 1; color: "#ffeac9" }
                Rectangle { x: 5; y: 2; width: 27; height: 2; color: "#fff3ed" }
                Rectangle { x: 11; width: 9; height: 2; color: "#fff3ed" }
            }
        }
        Repeater {
            model: scene.animate && scene.phase >= 3 ? (scene.wide ? 80 : 24) : 0
            Item {
                required property int index
                readonly property int step: (pulse.tick + index * 9) % 32
                x: (index * 137 + 14) % field.width + field.x
                y: (index * 29 + 8) % (scene.singlePortrait ? 148 : 64)
                visible: step < 5
                opacity: [0.3, 0.65, 1, 0.65, 0.3][step] ?? 0
                Rectangle { x: parent.step === 2 ? -1 : 0; width: 1 - x * 2; height: 1; color: "#fff1cd" }
                Rectangle { y: parent.step === 2 ? -1 : 0; width: 1; height: 1 - y * 2; color: "#fff1cd" }
            }
        }
    }
}
