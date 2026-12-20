// Rows are separated by semicolons. A plus joins two modules in one row.
const modules = ["network", "cpu", "memory", "gpu", "load"]
const standard = "network;load;cpu+memory;gpu"

function rows(value) {
    const result = []
    const seen = new Set()
    for (const line of (value || standard).split(";")) {
        const row = []
        for (const id of line.split("+")) {
            if (!modules.includes(id) || seen.has(id)) continue
            seen.add(id)
            row.push(id)
            if (row.length === 2) result.push(row.splice(0))
        }
        if (row.length) result.push(row)
    }
    return result.length ? result : rows(standard)
}

function flatten(layout) {
    return layout.reduce((ids, row) => ids.concat(row), [])
}

function encode(layout) {
    return layout.filter(row => row.length).map(row => row.join("+")).join(";")
}

function move(value, index, delta) {
    const layout = rows(value)
    const ids = flatten(layout)
    const target = index + delta
    if (!ids[index] || !ids[target]) return value
    const tmp = ids[index]
    ids[index] = ids[target]
    ids[target] = tmp
    return encode(layout.map(row => ids.splice(0, row.length)))
}

function togglePair(value, id) {
    const layout = rows(value)
    const i = layout.findIndex(row => row.includes(id))
    if (i < 0) return value
    if (layout[i][1] === id) layout.splice(i + 1, 0, [layout[i].pop()])
    else if (i > 0 && layout[i - 1].length === 1 && layout[i].length === 1)
        layout[i - 1].push(layout[i].pop())
    return encode(layout)
}

function toggle(value, id) {
    const layout = rows(value)
    if (!modules.includes(id)) return value
    if (!flatten(layout).includes(id)) return encode([...layout, [id]])
    return encode(layout.map(row => row.filter(key => key !== id))) || value
}
