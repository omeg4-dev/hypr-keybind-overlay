import QtQuick

// The keyboard. One mouse area for all keys, so moving across them costs nothing.
Item {
    id: board
    property var app
    property real u: 74
    width: Math.round(app.data.width * u - gap); height: Math.round(app.data.height * u - gap)
    readonly property real gap: Math.round(u * 0.07)

    Repeater { id: caps; model: board.app.data.keys; delegate: KeyCap { required property var modelData; app: board.app; k: modelData; u: board.u; gap: board.gap } }
    function cut() { const o = []; for (let i = 0; i < caps.count; i++) { const c = caps.itemAt(i); if (c && c.cut) o.push(c.k.id + ": " + c.b.short) } return o }

    function under(x, y) {
        for (const k of app.data.keys) {
            const kx = k.x * u, ky = k.y * u
            if (x >= kx && x < kx + k.w * u && y >= ky && y < ky + k.h * u && !(k.iso && x < (k.x + 0.25) * u && y > (k.y + 1) * u)) return k
        }
        return null
    }
    MouseArea {
        id: hover
        anchors.fill: parent; hoverEnabled: true; enabled: board.app.open
        property string last: ""
        property var from: null         // where the pointer was when the window opened under it: only a real movement counts
        property bool moved: false
        Connections { target: board.app; function onOpenChanged() { hover.from = null; hover.moved = false; hover.last = "" } }
        onPositionChanged: e => {
            if (!moved) {
                if (!from) from = Qt.point(e.x, e.y)
                if (Math.abs(e.x - from.x) + Math.abs(e.y - from.y) < 8) return
                moved = true
            }
            const k = board.under(e.x, e.y), id = k ? k.id : ""
            if (id === last) return
            last = id
            if (!k || k.mod) return
            if (!board.app.query) board.app.cur = board.app.at(k.code)
            else { const f = board.app.faces[k.code], i = f ? board.app.hits.indexOf(f.b) : -1; if (i >= 0) board.app.pick = i }
        }
        onEntered: if (!from) from = Qt.point(mouseX, mouseY)
        onExited: last = ""
        onPressed: e => { const k = board.under(e.x, e.y); if (k) board.app.sink = k.code }
        onReleased: board.app.sink = 0
        onClicked: e => { const k = board.under(e.x, e.y); if (k && k.mod) board.app.flip(k.mod); else if (k) board.app.cur = board.app.at(k.code) }
    }
}
