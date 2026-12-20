import QtQuick
import QtTest
import "../../kde/ksysguard/sensorfaces/org.pixora.dashboard/contents/ui/Dashboard.js" as Dashboard
import "../../kde/ksysguard/sensorfaces/org.pixora.dashboard/contents/ui" as Widget

TestCase {
    name: "Dashboard"
    width: 520
    height: 440
    when: windowShown
    visible: true

    Widget.Config { id: form; width: parent.width }

    function test_invalidLayout() {
        compare(Dashboard.encode(Dashboard.rows("unknown")), Dashboard.standard)
        compare(Dashboard.encode(Dashboard.rows("cpu+memory+gpu;cpu;bad")), "cpu+memory;gpu")
        compare(Dashboard.toggle("cpu", "cpu"), "cpu")
    }

    function test_customLayout() {
        let layout = Dashboard.togglePair(Dashboard.standard, "memory")
        compare(layout, "network;cpu;memory;gpu")
        layout = Dashboard.move(layout, 1, 1)
        compare(layout, "network;memory;cpu;gpu")
        layout = Dashboard.togglePair(layout, "memory")
        layout = Dashboard.togglePair(layout, "gpu")
        compare(layout, "network+memory;cpu+gpu")
        compare(Dashboard.move(layout, 2, -1), "network+cpu;memory+gpu")
        layout = Dashboard.toggle(layout, "cpu")
        compare(layout, "network+memory;gpu")
        compare(Dashboard.toggle(layout, "cpu"), "network+memory;gpu;cpu")
    }

    function button(item, icon) {
        if (item.icon?.name === icon && item.enabled) return item
        for (const child of item.children) {
            const match = button(child, icon)
            if (match) return match
        }
        return null
    }

    function test_buttons() {
        waitForPolish(form)
        mouseClick(button(form, "view-split-left-right"))
        tryCompare(form, "cfg_moduleLayout", "network;cpu;memory;gpu")
        waitForPolish(form)
        mouseClick(button(form, "go-down"))
        tryCompare(form, "cfg_moduleLayout", "cpu;network;memory;gpu")
        waitForPolish(form)
        mouseClick(button(form, "list-remove"))
        tryCompare(form, "cfg_moduleLayout", "network;memory;gpu")
        waitForPolish(form)
        mouseClick(button(form, "list-add"))
        keyClick(Qt.Key_Down)
        keyClick(Qt.Key_Return)
        tryCompare(form, "cfg_moduleLayout", "network;memory;gpu;cpu")
    }
}
