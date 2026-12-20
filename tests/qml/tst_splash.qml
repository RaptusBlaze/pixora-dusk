import QtQuick
import QtTest
import "../../kde/plasma/look-and-feel/org.pixora.dusk/contents/splash" as Pixora

TestCase {
    name: "Splash"
    when: windowShown
    Pixora.Splash { id: splash; width: 480; height: 270; animated: false }

    function test_orientation() {
        for (const portrait of [false, true]) {
            splash.height = portrait ? 840 : 270
            compare(splash.portrait, portrait)
            tryCompare(splash, "ready", true)
            verify(splash.children[0].source.toString().endsWith(portrait ? "1080x1920.png" : "3840x2160.png"))
        }
    }

    function test_stages() {
        for (const stage of [-1, 0, 2, 3, 4, 5, 6, 7]) {
            splash.stage = stage
            compare(splash.completed, Math.min(6, Math.max(0, stage)))
        }
    }
}
