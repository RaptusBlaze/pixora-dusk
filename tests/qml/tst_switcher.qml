import QtQuick
import QtTest
import "../../kde/kwin/tabbox/org.pixora.dusk/contents/ui" as Pixora

TestCase {
    name: "Switcher"
    width: 720
    height: 560
    visible: true
    when: windowShown

    ListModel { id: entries }
    Pixora.WindowGrid {
        id: grid
        windows: entries
        screenSize: Qt.size(720, 560)
        selected: 0
        onNavigate: index => selected = index
    }
    SignalSpy { id: activated; target: grid; signalName: "activate" }

    function init() {
        entries.clear()
        for (let i = 0; i < 7; ++i)
            entries.append({caption: "Window " + i, icon: "folder", minimized: i === 1})
        grid.screenSize = Qt.size(720, 560)
        grid.selected = 0
        grid.forceActiveFocus()
        activated.clear()
        waitForRendering(grid)
    }

    function test_arrows() {
        keyClick(Qt.Key_Left)
        compare(grid.selected, 6)
        keyClick(Qt.Key_Right)
        compare(grid.selected, 0)
        keyClick(Qt.Key_Down)
        compare(grid.selected, grid.columns)
        keyClick(Qt.Key_Up)
        compare(grid.selected, 0)
        grid.selected = grid.columns - 1
        keyClick(Qt.Key_Up)
        verify(grid.selected < entries.count)
        keyClick(Qt.Key_Down)
        compare(grid.selected, grid.columns - 1)
        keyClick(Qt.Key_Return)
        compare(activated.signalArguments[0][0], grid.selected)
    }

    function test_long_list() {
        for (let i = 7; i < 150; ++i)
            entries.append({caption: "Window " + i, icon: "folder", minimized: false})
        grid.screenSize = Qt.size(1080, 1920)
        verify(grid.width <= 1080)
        verify(grid.height <= 1920)
        verify(grid.rows > grid.maxRows)
        grid.selected = entries.count - 1
        tryVerify(() => grid.children[0].currentItem?.title === "Window 149")
        verify(grid.children[0].contentY > 0)
        grid.screenSize = Qt.size(2560, 1440)
        verify(grid.width <= 2560)
        verify(grid.height <= 1440)
    }

    function test_single() {
        entries.remove(1, 6)
        waitForRendering(grid)
        keyClick(Qt.Key_Up)
        compare(grid.selected, 0)
        mouseClick(grid, grid.width / 2, grid.height / 3)
        tryCompare(activated, "count", 1)
        compare(activated.signalArguments[0][0], 0)
    }
}
