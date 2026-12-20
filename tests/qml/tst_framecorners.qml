import QtQuick
import QtTest
import org.kde.ksvg as KSvg

TestCase {
    name: "FrameCorners"
    when: windowShown
    // QtTest crops software captures at the item's logical size, even on HiDPI.
    width: Math.ceil(backdrop.width * Screen.devicePixelRatio)
    height: Math.ceil(backdrop.height * Screen.devicePixelRatio)
    visible: true

    Rectangle {
        id: backdrop
        width: 140
        height: 96
        color: "#3788b3"
        KSvg.FrameSvgItem {
            id: shadow
            imagePath: frame.imagePath
            anchors.fill: frame
            prefix: "shadow"
        }
        KSvg.FrameSvgItem {
            id: frame
            anchors.fill: parent
            anchors.margins: 12
        }
    }

    function test_outline_data() {
        const cases = []
        const small = [4, 2, 1, 1]
        const large = [7, 4, 4, 4, 1, 1, 1]
        for (const dir of ["", "solid/", "translucent/", "opaque/"]) {
            for (const [file, steps, gutter, prefix] of [
                ["widgets/tooltip", small, 6, ""],
                ["widgets/panel-background", small, 6, ""],
                ["dialogs/background", large, 10, ""],
                ["widgets/background", large, 0, ""],
                ["widgets/background", large, 0, "blurred"]
            ]) {
                const path = "plasma/desktoptheme/pixora-dusk/" + dir + file
                const inset = gutter ? 0 : 8
                const tag = dir + file + (prefix ? "-" + prefix : "")
                cases.push({tag, path, steps, gutter, prefix, inset})
                cases.push({tag: tag + "-mask", path, steps, gutter: 0, inset,
                            prefix: prefix ? prefix + "-mask" : "mask"})
            }
        }
        for (const prefix of ["decoration", "decoration-inactive"])
            cases.push({tag: prefix, path: "aurorae/themes/Pixora/decoration",
                        steps: [], gutter: 0, prefix, inset: 0})
        return cases
    }

    function test_outline(row) {
        shadow.visible = row.gutter > 0
        shadow.anchors.margins = -row.gutter
        frame.imagePath = decodeURIComponent(Qt.resolvedUrl("../../kde/" + row.path + ".svg")
                                            .toString().replace(/^file:\/\//, ""))
        frame.prefix = row.prefix
        waitForPolish(frame)
        const shot = grabImage(this)
        const offset = frame.x + row.inset
        // grabImage uses device pixels. Sample the center of each logical pixel.
        const scale = Screen.devicePixelRatio
        const pixel = (x, y) => shot.pixel(Math.floor((x + 0.5) * scale), Math.floor((y + 0.5) * scale))
        const rim = pixel(backdrop.width / 2, offset)
        verify(!Qt.colorEqual(rim, backdrop.color))
        // Every step meets its neighbour edge to edge. Everything outside,
        // including the compositor's shadow gutter, must show the backdrop.
        for (const right of [false, true]) {
            for (const bottom of [false, true]) {
                for (let y = -offset; y <= row.steps.length; ++y) {
                    const start = row.steps[y] ?? 0
                    const end = y <= 0 ? row.steps.length + 1 : row.steps[y - 1]
                    for (let x = -offset; x <= end; ++x) {
                        const px = right ? backdrop.width - 1 - offset - x : offset + x
                        const py = bottom ? backdrop.height - 1 - offset - y : offset + y
                        const outside = x < start || y < 0
                        const actual = pixel(px, py)
                        const message = "corner pixel " + px + ", " + py
                        if (Number.isInteger(scale)) {
                            compare(actual, outside ? backdrop.color : rim, message)
                        } else if (!outside) {
                            // At fractional scales Qt blends the rim with adjacent pixels.
                            verify(!Qt.colorEqual(actual, backdrop.color), message)
                        } else if (x < 0 || y < 0 || x + 1 < (row.steps[y + 1] ?? 0)) {
                            compare(actual, backdrop.color, message)
                        }
                    }
                }
            }
        }
    }
}
