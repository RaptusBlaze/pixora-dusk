import QtQuick

QtObject {
    property var screens: Qt.application.screens
    property int alignment: 1
    property int adjustment: 0
    property int fallbackHeight: 1440
    readonly property int measured: measure()
    readonly property int span: measured || fallbackHeight
    readonly property int travel: 1920 - span
    readonly property int origin: Math.round(travel * alignment / 2)
    readonly property int cropTop: Math.max(0, Math.min(travel, origin - adjustment))

    // Qt averages the two axis densities. On Wayland a rotated output can
    // retain its unrotated EDID dimensions. Try both orientations and accept
    // only whole millimetres that reproduce the reported density.
    function heightMM(s) {
        const d = s.pixelDensity
        if (!(d > 0) || !s.width || !s.height) return 0
        for (const rotated of [false, true]) {
            const ratio = rotated ? s.height / s.width : s.width / s.height
            const estimate = (s.width + s.height * ratio) / (2 * d)
            for (let w = Math.max(1, Math.floor(estimate * .98)); w <= estimate * 1.02; ++w) {
                const h = Math.round(s.height / (2 * d - s.width / w))
                if (h > 0 && Math.abs(w / h / ratio - 1) < .02
                        && Math.abs((s.width / w + s.height / h) / 2 - d) < 1e-7)
                    return rotated ? w : h
            }
        }
        return 0
    }

    // Keep the calibrated two-screen composition when this pair is connected.
    readonly property var outputs: Array.from(screens).sort((a,b) =>
        a.virtualX - b.virtualX || a.virtualY - b.virtualY || String(a.name).localeCompare(String(b.name)))
    readonly property bool paired: outputs.length === 2 && outputs[0].width === 2560
        && outputs[0].height === 1440 && outputs[1].width === 1080 && outputs[1].height === 1920
        && outputs[1].virtualX === outputs[0].virtualX + 2560
        && Math.abs((outputs[0].virtualY ?? 247) - (outputs[1].virtualY ?? 0) - 240) < 40
    readonly property string key: "layout-" + outputs.map(s =>
        [s.name, s.virtualX, s.virtualY, s.width, s.height].join("_")).join("-")
    readonly property var frames: arrange(outputs)
    property var offsets: ({})
    readonly property var bounds: extent(frames)

    function measure() {
        if (!paired) return 0
        const a = heightMM(outputs[0])
        const b = heightMM(outputs[1])
        return a && b ? Math.max(960, Math.min(1440, Math.round(1920 * a / b))) : 0
    }

    function extent(items) {
        if (!items.length) return Qt.rect(0, 0, 455, 240)
        const x = Math.min(...items.map(r => r.x))
        const y = Math.min(...items.map(r => r.y))
        return Qt.rect(x, y, Math.max(...items.map(r => r.x+r.w))-x,
                       Math.max(...items.map(r => r.y+r.h))-y)
    }

    function separation(p, q, l, m, u, v, unit) {
        if (q >= p+l) return u+(q-p-l)*unit
        if (p >= q+m) return -v-(p-q-m)*unit
        if (p === q) return 0
        if (p+l === q+m) return u-v
        return (u-v)/2 + (q+m/2-p-l/2)*unit
    }

    function arrange(list) {
        if (!list.length) return []
        if (paired) {
            const h = span / 8, w = h * 16 / 9
            return [{name:list[0].name, x:320-w, y:origin/8, w:w, h:h},
                    {name:list[1].name, x:320, y:0, w:135, h:240}]
        }
        // Place nearest neighbours at their shared edge. Use logical units
        // for the whole group if any physical dimension is unavailable.
        const sizes = list.map(s => heightMM(s))
        const physical = sizes.every(h => h > 0)
        const pending = list.map((s,i) => {
            const h = physical ? sizes[i] : s.height
            return {name:s.name, sx:s.virtualX, sy:s.virtualY, sw:s.width, sh:s.height,
                    x:0, y:0, w:h*s.width/s.height, h:h}
        })
        const placed = [pending.shift()]
        while (pending.length) {
            let best = Infinity, parent, child
            for (const a of placed) for (const b of pending) {
                const dx = Math.max(a.sx-b.sx-b.sw, b.sx-a.sx-a.sw)
                const dy = Math.max(a.sy-b.sy-b.sh, b.sy-a.sy-a.sh)
                // Prefer a shared edge over corner-only contact.
                const distance = Math.max(0,dx)**2 + Math.max(0,dy)**2 + (Math.min(dx,dy) >= 0 ? 1 : 0)
                if (distance < best) {
                    best = distance
                    parent = a
                    child = b
                }
            }
            const a = parent, b = child
            const unit = Math.min(a.h/a.sh, b.h/b.sh)
            b.x = a.x + separation(a.sx,b.sx,a.sw,b.sw,a.w,b.w,unit)
            b.y = a.y + separation(a.sy,b.sy,a.sh,b.sh,a.h,b.h,unit)
            placed.push(b)
            pending.splice(pending.indexOf(b), 1)
        }
        const box = extent(placed)
        const scale = Math.min(240 / Math.max(...placed.map(r=>r.h)), 1350/box.width, 600/box.height)
        return placed.map(r => ({name:r.name, w:r.w*scale, h:r.h*scale,
            x:227.5+(r.x-box.x-box.width/2)*scale, y:120+(r.y-box.y-box.height/2)*scale}))
    }

    function viewport(name) {
        const r = frames.find(item => item.name === name)
        if (!r) return Qt.rect(0,0,0,0)
        const delta = offsets[name] || [0,0]
        const fine = paired && r === frames[0] ? (cropTop-origin)/8 : 0
        return Qt.rect(Math.max(-540, Math.min(995-r.w, r.x+delta[0])),
                       Math.max(-240, Math.min(480-r.h, r.y+delta[1]+fine)), r.w, r.h)
    }
}
