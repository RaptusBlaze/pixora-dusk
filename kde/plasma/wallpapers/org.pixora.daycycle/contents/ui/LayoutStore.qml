import QtQuick
import QtCore

// Plasma keeps wallpaper settings per containment. Only monitor placement
// belongs to the whole desktop, keyed by the connected output geometry.
Settings {
    location: StandardPaths.writableLocation(StandardPaths.ConfigLocation) + "/pixora-daycycle.ini"
    function readOffsets(key) {
        sync()
        try {
            const data = JSON.parse(value(key, "{}"))
            if (data && Object.values(data).every(v => Array.isArray(v)
                    && v.length === 2 && v.every(Number.isFinite))) return data
        } catch (error) {}
        return {}
    }
    function saveOffsets(key, offsets) {
        setValue(key, JSON.stringify(offsets))
        sync()
    }
}
