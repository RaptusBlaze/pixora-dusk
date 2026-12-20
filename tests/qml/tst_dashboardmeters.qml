import QtQuick
import QtTest
import "../../kde/ksysguard/sensorfaces/org.pixora.cpupixels/contents/ui" as Cpu
import "../../kde/ksysguard/sensorfaces/org.pixora.network/contents/ui" as Network

TestCase {
    name: "DashboardMeters"
    when: windowShown
    width: 580
    height: 150
    visible: true

    Cpu.CpuLoad {
        id: reading
        mode: 2
        raw: 0
    }

    Cpu.CpuMeter {
        id: meter
        load: 0
        accent: "#8fd3ff"
        emptyColor: "#514b61"
    }

    Network.NetworkPlot {
        id: plot
        y: 90
        height: 53
        accent: "#70dacf"
        compact: false
    }

    function init() {
        plot.width = 571
        plot.samples = []
        plot.windowIndex = 1
        plot.density = 0
        plot.lastSampleMs = 0
    }

    function test_calmLoad() {
        reading.mode = 2
        reading.reset()
        for (const raw of [0, 1, 0]) {
            reading.raw = raw
            reading.sample()
            compare(reading.value, 0)
        }
        reading.sample()
        compare(reading.value, 0.25)
        for (let i = 0; i < 4; ++i) {
            reading.raw = 1
            reading.sample()
            compare(reading.value, i === 3 ? 1 : 0.25)
        }
    }

    function test_changePace() {
        reading.mode = 2
        reading.reset()
        reading.raw = 1
        reading.sample()
        reading.mode = 1
        reading.raw = 0.2
        reading.sample()
        reading.raw = 0.8
        compare(reading.value, 0.2)
        reading.sample()
        compare(reading.value, 0.5)
        reading.mode = 0
        compare(reading.value, 0.8)
        reading.raw = 0.1
        compare(reading.value, 0.1)
    }

    function test_tileSizes() {
        for (const [w, h] of [[72, 30], [62, 30], [30, 72], [19, 19], [19, 22], [60, 19]]) {
            meter.width = w
            meter.height = h
            verify(meter.columns * meter.rows >= 100)
            verify(meter.columns * 2 - 1 <= w)
            verify(meter.rows * 2 - 1 <= h)
            if (w >= 2 * h) verify(meter.columns > meter.rows)
            if (h >= 2 * w) verify(meter.rows > meter.columns)
            for (const load of [0, 0.01, 0.37, 0.90, 1]) {
                meter.load = load
                fuzzyCompare(meter.filled / (meter.rows * meter.columns), load, 0.005)
            }
        }
    }

    function test_minuteWindow() {
        compare(plot.intervalMs, 500)
        compare(plot.columns, 120)
        compare(plot.rows, 17)
        plot.sample(0, 900)
        for (let i = 1; i < 120; ++i) plot.sample(500 * i, i)
        compare(plot.columnPeak(0), 900)
        compare(plot.columnPeak(119), 119)
        plot.sample(60000, 0)
        compare(plot.peak, 119)
        compare(plot.columnPeak(0), 1)
        compare(plot.columnPeak(119), 0)
        plot.width = 40
        compare(plot.columnPeak(39), 119)
    }

    function test_rangesAndPeaks() {
        for (let i = 0; i <= 600; ++i)
            plot.sample(i * 500, i === 0 ? 900 : 601 - i)
        compare(plot.samples.length, 600)
        const counts = [60, 120, 240, 600]
        for (const index of [3, 0, 1, 2, 3]) {
            plot.windowIndex = index
            compare(plot.capacity, counts[index])
            compare(plot.peak, counts[index])
            for (const density of [0, 1, 2]) {
                plot.density = density
                compare(plot.columnPeak(0), counts[index])
                verify(plot.columnPeak(plot.columns - 1) >= 1)
                verify(plot.columns <= plot.width)
            }
        }
        plot.sample(300500, 999)
        compare(plot.columnPeak(plot.columns - 1), 999)
        compare(plot.peak, 999)
    }

    function test_density() {
        plot.width = 400
        for (const [density, columns, rows] of [[0, 120, 17], [1, 60, 10], [2, 30, 7]]) {
            plot.density = density
            compare(plot.columns, columns)
            compare(plot.rows, rows)
        }
    }

    function test_gapsAndJitter() {
        plot.sample(1000, 10)
        plot.sample(1490, 20)
        plot.sample(1520, 30)
        plot.sample(2510, 40)
        compare(plot.samples, [10, 30, 0, 40])
        plot.sample(302510, 5)
        compare(plot.samples, [5])
        compare(plot.peak, 5)
        compare(plot.columnPeak(118), 0)
        compare(plot.columnPeak(119), 5)
    }
}
