import QtQuick
import QtTest
import "../../kde/plasma/wallpapers/org.pixora.twilight/contents/ui" as Pixora

TestCase {
    name: "Twilight"
    when: windowShown
    Pixora.Twilight { id: scene; width: 256; height: 144; twinkle: false }

    function test_wallpapers() {
        const image = scene.children[0]
        for (const panorama of [false, true]) {
            scene.panorama = panorama
            for (const portrait of [false, true]) {
                scene.height = portrait ? 455 : 144
                const suffix = panorama ? (portrait ? "PanoramaRight" : "PanoramaLeft")
                                        : (portrait ? "Portrait" : "")
                verify(image.source.toString().includes("/PixoraDusk" + suffix + "/"))
                tryCompare(image, "status", Image.Ready)
            }
        }
    }
}
