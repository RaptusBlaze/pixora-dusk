import QtQuick

QtObject {
    required property int mode
    required property real raw
    readonly property real value: mode === 0 || mean < 0 ? raw : mean
    property real mean: -1
    property real total: 0
    property int count: 0

    onModeChanged: reset()

    function reset() {
        mean = -1
        total = 0
        count = 0
    }

    // Publish once per window. Every half-second reading contributes to the result.
    function sample() {
        if (mode === 0) return
        total += raw
        count++
        if (mean < 0) mean = raw
        if (count === (mode === 1 ? 2 : 4)) {
            mean = total / count
            total = 0
            count = 0
        }
    }
}
