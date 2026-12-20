import QtQuick

Canvas {
    required property real load
    required property color accent
    required property color emptyColor

    // Match the tile aspect ratio while keeping at least one step per percent.
    readonly property int maxRows: Math.max(1, Math.floor((height + 1) / 2))
    readonly property int columns: Math.max(Math.ceil(100 / maxRows),
        Math.round(Math.sqrt(100 * width / Math.max(1, height))))
    readonly property int rows: Math.ceil(100 / columns)
    readonly property int filled: Math.round(load * columns * rows)
    smooth: false
    antialiasing: false
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onFilledChanged: requestPaint()
    onAccentChanged: requestPaint()
    onEmptyColorChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()

    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        // Distribute leftover pixels across the grid, with a one-pixel gutter.
        for (let row = 0; row < rows; ++row) {
            const bottom = height - Math.round(row * (height + 1) / rows)
            const top = height + 1 - Math.round((row + 1) * (height + 1) / rows)
            for (let col = 0; col < columns; ++col) {
                const left = Math.round(col * (width + 1) / columns)
                const right = Math.round((col + 1) * (width + 1) / columns) - 1
                ctx.fillStyle = row * columns + col < filled ? accent : emptyColor
                ctx.fillRect(left, top, right - left, bottom - top)
            }
        }
    }
}
