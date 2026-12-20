import QtQuick
import QtTest
import "../../kde/plasma/wallpapers/org.pixora.daycycle/contents/ui" as Pixora

TestCase {
    name: "Daycycle"
    when: windowShown
    Pixora.Daycycle { id: scene; width: 2560; height: 1440; animate: false }

    function test_automatic() {
        scene.mode = 0
        for (const [hour, phase] of [[0, 4], [4, 4], [5, 1], [8, 1], [9, 2],
                [16, 2], [17, 3], [20, 3], [21, 4], [23, 4]]) {
            scene.hour = hour
            compare(scene.phase, phase)
        }
    }

    function test_images() {
        for (const panorama of [true, false]) {
            scene.panorama = panorama
            for (const portrait of [true, false]) {
                scene.width = portrait ? 1080 : 2560
                scene.height = portrait ? 1920 : 1440
                compare(scene.singlePortrait, portrait && !panorama)
                for (let phase = 1; phase <= 4; ++phase) {
                    scene.mode = phase
                    compare(scene.phase, phase)
                    tryCompare(scene, "ready", true)
                }
            }
        }
    }

    function test_seam() {
        scene.panorama = true
        scene.width = 2560
        scene.height = 1440
        const world = scene.children[0]
        compare(world.scale, 8)
        compare(world.x, 0)
        compare(world.y, -247)
        scene.width = 1080
        scene.height = 1920
        compare(world.scale, 8)
        compare(world.x, -2560)
        compare(world.y, 0)
    }
}
