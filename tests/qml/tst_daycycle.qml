import QtQuick
import QtTest
import "../../kde/plasma/wallpapers/org.pixora.daycycle/contents/ui" as Pixora

TestCase {
    name: "Daycycle"
    when: windowShown
    Pixora.Daycycle { id: scene; width: 2560; height: 1440; animate: false }

    Pixora.PanoramaLayout { id: layout }
    Component {
        id: automaticScene
        Pixora.Daycycle {
            animate: false
            clock: QtObject { property date dateTime: new Date(2026, 0, 1, 8, 59) }
        }
    }

    function test_wallpaper_clock_and_standalone_preview() {
        const wallpaper = createTemporaryObject(automaticScene, this)
        compare(wallpaper.phase, 1)
        wallpaper.clock.dateTime = new Date(2026, 0, 1, 9, 0)
        compare(wallpaper.phase, 2)
        wallpaper.clock = null
        compare(wallpaper.hour, new Date().getHours())
    }

    function test_monitors() {
        layout.screens = [
            {width: 1080, height: 1920, virtualX: 2560, pixelDensity: (1080/531 + 1920/298)/2},
            {width: 2560, height: 1440, virtualX: 0, pixelDensity: (2560/597 + 1440/336)/2}
        ]
        compare(layout.span, 1215)
        compare(layout.cropTop, 353)
        layout.alignment = 0
        compare(layout.cropTop, 0)
        layout.alignment = 2
        compare(layout.cropTop, 705)
        layout.adjustment = 15
        compare(layout.cropTop, 690)
        layout.screens = []
        compare(layout.span, 1440)
        compare(layout.cropTop, 465)
    }

    function screenAt(name,x,y,width,height) {
        return {name:name, virtualX:x, virtualY:y, width:width, height:height}
    }

    function test_layouts() {
        const a = screenAt("A",0,0,1920,1080)
        const b = screenAt("B",1920,0,1920,1080)
        const c = screenAt("C",3840,0,3440,1440)
        const p = screenAt("P",-1080,-420,1080,1920)
        const top = screenAt("T",0,-1080,1920,1080)
        for (const screens of [[b,a], [c,a,b], [p,a], [top,a], [top,b,p,a], [c]]) {
            layout.screens = screens
            compare(layout.frames.length, screens.length)
            for (const s of screens) {
                const r = layout.viewport(s.name)
                fuzzyCompare(r.width/r.height, s.width/s.height, .0001)
                verify(r.x >= -540 && r.x+r.width <= 995)
                verify(r.y >= -240 && r.y+r.height <= 480)
            }
            const left = layout.viewport("A")
            if (screens.includes(b)) fuzzyCompare(left.right, layout.viewport("B").left, .001)
            if (screens.includes(p)) fuzzyCompare(layout.viewport("P").right, left.left, .001)
            if (screens.includes(top)) fuzzyCompare(layout.viewport("T").bottom, left.top, .001)
        }
        layout.screens = [a,b]
        const original = layout.viewport("A")
        layout.offsets = {A:[1.5,-4]}
        compare(layout.viewport("A").x, original.x+1.5)
        compare(layout.viewport("A").y, original.y-4)
        compare(layout.viewport("B").x, original.right)
        layout.offsets = ({})
    }

    function test_wide() {
        scene.panorama = true
        scene.viewport = Qt.rect(-200,-120,640,360)
        scene.width = 2560
        scene.height = 1440
        for (let phase = 1; phase <= 4; ++phase) {
            scene.mode = phase
            tryCompare(scene, "ready", true)
            compare(scene.children[0].x, 800)
            compare(scene.children[0].y, 480)
        }
        scene.viewport = Qt.rect(0,0,0,0)
    }

    function test_controls() {
        const component = Qt.createComponent("../../kde/plasma/wallpapers/org.pixora.daycycle/contents/ui/config.qml")
        compare(component.status, Component.Ready, component.errorString())
        const form = createTemporaryObject(component, this, {cfg_Panorama: true})
        verify(form)
        compare(form.cfg_Alignment, 1)
        compare(form.cfg_Adjustment, 0)
        findChild(form, "moveUp").clicked()
        compare(form.cfg_Adjustment, -1)
        findChild(form, "moveDown").clicked()
        compare(form.cfg_Adjustment, 0)
        const alignment = findChild(form, "alignmentControl")
        alignment.currentIndex = 2
        alignment.activated(2)
        compare(form.cfg_Alignment, 2)
        findChild(form, "moveDown").clicked()
        compare(form.cfg_Adjustment, 1)
        findChild(form, "resetAlignment").clicked()
        compare(form.cfg_Alignment, 1)
        compare(form.cfg_Adjustment, 0)
    }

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

    function test_density() {
        scene.panorama = true
        scene.width = 2560
        scene.height = 1440
        scene.leftHeight = 1215
        scene.leftTop = 353
        const world = scene.children[0]
        fuzzyCompare(world.x + 320 * world.scale, 2560, 0.001)
        fuzzyCompare(world.y + 353 / 8 * world.scale, 0, 0.001)
        fuzzyCompare(world.y + (353 + 1215) / 8 * world.scale, 1440, 0.001)
        scene.leftHeight = 1440
        scene.leftTop = 247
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
