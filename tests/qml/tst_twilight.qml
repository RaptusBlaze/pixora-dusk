import QtQuick
import QtTest
import "../../kde/plasma/wallpapers/org.pixora.twilight/contents/ui" as Pixora

TestCase {
    name: "Twilight"
    when: windowShown
    Component {
        id: wallpaper
        Pixora.Twilight {
            width: 256
            height: 144
            twinkle: false
        }
    }

    QtObject {
        id: testClock
        property date dateTime: new Date(2026, 0, 1, 0, 0)
    }

    function test_clock() {
        const scene = createTemporaryObject(wallpaper, this)
        compare(scene.mode, 0)
        compare(scene.clock.trackSeconds, false)
        compare(scene.hour, new Date().getHours())
        scene.clock = testClock
        for (const [hour, minute, phase] of [[4, 59, 4], [5, 0, 1], [8, 59, 1], [9, 0, 2],
                [16, 59, 2], [17, 0, 3], [20, 59, 3], [21, 0, 4], [0, 0, 4]]) {
            testClock.dateTime = new Date(2026, 0, 1, hour, minute)
            compare(scene.phase, phase)
            tryCompare(scene, "ready", true)
        }
        // A fixed evening preserves the old appearance across time changes.
        scene.mode = 3
        testClock.dateTime = new Date(2026, 0, 1, 11, 0)
        compare(scene.phase, 3)
        scene.mode = 0
        compare(scene.phase, 2)
        verify(!scene.animate)
        scene.twinkle = true
        verify(scene.animate)
    }

    function test_wallpapers() {
        const scene = createTemporaryObject(wallpaper, this, {screens: []})
        for (const panorama of [false, true]) {
            scene.panorama = panorama
            for (const portrait of [false, true]) {
                scene.height = portrait ? 455 : 144
                compare(scene.singlePortrait, portrait && !panorama)
                for (let phase = 1; phase <= 4; ++phase) {
                    scene.mode = phase
                    compare(scene.phase, phase)
                    tryCompare(scene, "ready", true)
                }
            }
        }
    }

    function test_panorama() {
        const screens = [{name: "right", width: 1080, height: 1920, virtualX: 2560, virtualY: 0},
                         {name: "left", width: 2560, height: 1440, virtualX: 0, virtualY: 247}]
        const scene = createTemporaryObject(wallpaper, this, {panorama: true, screens, outputName: "left"})
        verify(scene.mixedPair)
        verify(scene.wide)
        const edge = scene.viewport.right
        scene.outputName = "right"
        fuzzyCompare(edge, scene.viewport.left, 0.001)
        tryCompare(scene, "ready", true)
        scene.screens = [screens[0]]
        verify(!scene.mixedPair)
        scene.panorama = false
        verify(scene.wide)
        verify((37 - scene.viewport.y) / scene.viewport.height > 1 / 3)
        scene.height = 455
        verify(scene.singlePortrait && !scene.wide)
    }

    function test_controls() {
        const component = Qt.createComponent("../../kde/plasma/wallpapers/org.pixora.twilight/contents/ui/config.qml")
        compare(component.status, Component.Ready, component.errorString())
        const form = createTemporaryObject(component, this, {cfg_Twinkle: false, cfg_PixelClock: true, cfg_Panorama: true})
        verify(form)
        compare(form.cfg_Mode, 0)
        for (let mode = 4; mode >= 0; --mode) {
            form.cfg_Mode = mode
            compare(form.cfg_Mode, mode)
            verify(!form.cfg_Twinkle && form.cfg_PixelClock && form.cfg_Panorama)
        }
    }
}
