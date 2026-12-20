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

    function init() {
        form.cfg_moduleLayout = Dashboard.standard
        form.cfg_cpuMode = 1
        form.cfg_networkWindow = 1
        form.cfg_networkDensity = 0
    }

    function test_systemLoad() {
        compare(Dashboard.standard, "network;load;cpu+memory;gpu")
        compare(Dashboard.toggle(Dashboard.standard, "load"), "network;cpu+memory;gpu")
        compare(Dashboard.togglePair(Dashboard.standard, "load"), "network+load;cpu+memory;gpu")
        waitForPolish(form)
        const load = findChild(form, "loadMode")
        verify(!!load)
        compare(load.count, 3)
        load.forceActiveFocus()
        keyClick(Qt.Key_Down)
        tryCompare(form, "cfg_loadMode", 1)
        form.cfg_loadMode = 0
    }

    function test_networkOptions() {
        form.cfg_networkWindow = 3
        form.cfg_networkDensity = 2
        form.cfg_moduleLayout = Dashboard.toggle(form.cfg_moduleLayout, "network")
        waitForPolish(form)
        form.cfg_moduleLayout = Dashboard.toggle(form.cfg_moduleLayout, "network")
        waitForPolish(form)
        compare(form.cfg_networkWindow, 3)
        compare(form.cfg_networkDensity, 2)
    }

    function test_invalidLayout() {
        compare(Dashboard.encode(Dashboard.rows("unknown")), Dashboard.standard)
        compare(Dashboard.encode(Dashboard.rows("cpu+memory+gpu;cpu;bad")), "cpu+memory;gpu")
        compare(Dashboard.toggle("cpu", "cpu"), "cpu")
    }

    function test_customLayout() {
        let layout = Dashboard.togglePair("network;cpu+memory;gpu", "memory")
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

    function test_cpuPace() {
        waitForPolish(form)
        const pace = findChild(form, "cpuMode")
        verify(!!pace)
        compare(pace.currentIndex, 1)
        pace.forceActiveFocus()
        keyClick(Qt.Key_Down)
        tryCompare(form, "cfg_cpuMode", 2)
        form.cfg_cpuMode = 0
        tryCompare(pace, "currentIndex", 0)
        form.cfg_cpuMode = 1
    }

    function test_buttons() {
        // Existing custom layouts must still work without the optional load row.
        form.cfg_moduleLayout = "network;cpu+memory;gpu"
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
