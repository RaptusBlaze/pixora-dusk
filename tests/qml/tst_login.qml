import QtQuick
import QtTest
import "../../kde/plasma/wallpapers/org.pixora.login/contents/ui" as Pixora

TestCase {
    name: "LoginBackground"
    when: windowShown

    Component {
        id: wallpaper
        Pixora.LoginBackground { width: 256; height: 144 }
    }

    QtObject {
        id: testClock
        property date dateTime: new Date(2026, 0, 1, 0, 0)
    }

    function test_wallpaperEntryPoint() {
        const component = Qt.createComponent("../../kde/plasma/wallpapers/org.pixora.login/contents/ui/main.qml")
        compare(component.status, Component.Ready, component.errorString())
    }

    function test_localTime() {
        const scene = createTemporaryObject(wallpaper, this)
        compare(scene.mode, 0)
        compare(scene.clock.trackSeconds, false)
        compare(scene.hour, new Date().getHours())
        verify(!scene.animate)
        scene.clock = testClock
        for (const [hour, minute, phase] of [[4, 59, 4], [5, 0, 1], [8, 59, 1], [9, 0, 2],
                [16, 59, 2], [17, 0, 3], [20, 59, 3], [21, 0, 4], [0, 0, 4]]) {
            testClock.dateTime = new Date(2026, 0, 1, hour, minute)
            compare(scene.phase, phase)
            tryCompare(scene, "ready", true)
        }
    }

    function test_framing() {
        const scene = createTemporaryObject(wallpaper, this)
        verify(scene.wide)
        // Keep the sun clear of the centered account controls.
        verify((203 - scene.viewport.x) / scene.viewport.width < 1 / 3)
        scene.width = 900
        verify(scene.viewport.left >= -540 && scene.viewport.right <= 995)
        scene.width = 81
        verify(scene.singlePortrait && !scene.wide)
        for (let mode = 1; mode <= 4; ++mode) {
            scene.mode = mode
            compare(scene.phase, mode)
            tryCompare(scene, "ready", true)
        }
    }
}
