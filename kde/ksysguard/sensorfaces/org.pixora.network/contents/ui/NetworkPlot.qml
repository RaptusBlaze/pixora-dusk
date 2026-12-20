import QtQuick

Canvas {
    required property color accent
    required property bool compact
    readonly property int intervalMs: 500
    property int windowIndex: 1
    property int density: 0
    readonly property int historyLimit: 300000 / intervalMs
    readonly property int capacity: ([30, 60, 120, 300][windowIndex] ?? 60) * 1000 / intervalMs
    readonly property int stride: [1, 2, 4][density] ?? 1
    readonly property int columns: Math.max(1, Math.min(Math.ceil(capacity / stride),
        Math.floor(width / ([1, 4, 7][density] ?? 1))))
    readonly property int rows: Math.max(1, Math.floor(height / ((compact ? 2 : 3) + 2 * density)))
    property var samples: []
    readonly property real peak: Math.max(0, ...samples.slice(-capacity))
    property double lastSampleMs: 0
    antialiasing: false
    smooth: false
    onAccentChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onRowsChanged: requestPaint()
    onColumnsChanged: requestPaint()
    onCapacityChanged: requestPaint()

    function sample(now, value) {
        // Ignore small timer jitter, but leave gaps after a suspend or missing data.
        const elapsed = Math.round((now - lastSampleMs) / intervalMs)
        if (!samples.length || elapsed < 0 || elapsed >= historyLimit) samples = []
        else if (elapsed === 0) samples.pop()
        else for (let i = 1; i < elapsed; ++i) samples.push(0)
        samples.push(Math.max(0, Number(value) || 0))
        // Retain the longest window so switching ranges also restores earlier peaks.
        samples = samples.slice(-historyLimit)
        lastSampleMs = now
        requestPaint()
    }

    function columnPeak(x) {
        // Keep the newest sample on the right and preserve bursts on narrow panels.
        const first = samples.length - capacity + Math.floor(x * capacity / columns)
        const end = samples.length - capacity + Math.floor((x + 1) * capacity / columns)
        let value = 0
        for (let i = Math.max(0, first); i < end; ++i)
            value = Math.max(value, samples[i])
        return value
    }

    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        const gap = width >= 2 * columns ? 1 : 0
        const fill = Qt.tint("#292537", Qt.alpha(accent, 0.54))
        for (let x = 0; x < columns; ++x) {
            const left = Math.floor(x * width / columns)
            const barWidth = Math.floor((x + 1) * width / columns) - left - gap
            // Mark quarters of the selected time range, independent of how many samples fit.
            const marker = Math.floor((x + 1) * 4 / columns) !== Math.floor(x * 4 / columns)
            ctx.fillStyle = marker ? "#413a50" : "#332f43"
            ctx.fillRect(left, 0, barWidth, height)
            const value = columnPeak(x)
            if (value <= 0) continue
            // Keep small transfers visible across three orders of magnitude.
            const level = Math.max(1, Math.round(rows * Math.log10(1 + 999 * value / peak) / 3))
            const top = Math.floor(height * (rows - level) / rows)
            const next = Math.floor(height * (rows - level + 1) / rows)
            ctx.fillStyle = fill
            ctx.fillRect(left, next, barWidth, height - next)
            ctx.fillStyle = accent
            ctx.fillRect(left, top, barWidth, next - top)
        }
        // Cut the gutters once per row instead of painting thousands of cells.
        for (let y = 1; y < rows; ++y)
            ctx.clearRect(0, Math.floor(y * height / rows) - 1, width, 1)
    }
}
