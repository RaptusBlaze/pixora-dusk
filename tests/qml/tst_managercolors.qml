// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtTest
import "../../scripts/previews" as Preview

TestCase {
    name: "ManagerColors"
    when: windowShown
    visible: true
    width: Math.ceil(sample.width * Screen.devicePixelRatio)
    height: Math.ceil(sample.height * Screen.devicePixelRatio)

    Preview.Manager {
        id: sample
        width: 665
        height: 235
        paletteData: ({window: "#2d2936", view: "#211e29", text: "#fff", ink: "#fff",
                       highlight: "#854539", selected: "#fff", focus: "#fbb954"})
        page: 2
    }

    function checkSelection(y, left, right, divided) {
        const shot = grabImage(this)
        const scale = Screen.devicePixelRatio
        const colorAt = x => shot.pixel(Math.floor((x + 0.5) * scale), Math.floor((y + 0.5) * scale))
        verify(Qt.colorEqual(colorAt(250), left))
        verify(Qt.colorEqual(colorAt(sample.width - 110), right))
        verify(Qt.colorEqual(colorAt(Math.round(sample.width / 2)), divided ? "#ffda92" : right))
    }

    function test_compare() {
        const after = sample.paletteData.highlight
        const before = "#365982"
        sample.comparePosition = 0.5
        checkSelection(135, after, after, false)
        sample.beforePalette = Object.assign({}, sample.paletteData, {highlight: before})
        checkSelection(135, before, after, true)
        mouseClick(sample, 80, 85)
        compare(sample.selected, 0)
        checkSelection(85, before, after, true)
        sample.width = 750
        mouseClick(sample, 540, 190)
        compare(sample.selected, 2)
        checkSelection(190, before, after, true)
        sample.comparePosition = 1
        checkSelection(190, before, before, false)
        sample.comparePosition = 0
        checkSelection(190, after, after, false)
    }
}
