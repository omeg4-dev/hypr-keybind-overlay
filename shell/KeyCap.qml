import QtQuick
import QtQuick.Shapes
import Quickshell

// One key. It sinks while the real one is down.
Item {
    id: cap
    property var app
    property var k
    property real u
    property real gap
    readonly property var face: app.faces[k.code] || null
    readonly property var b: face ? face.b : null
    readonly property bool mine: app.cur !== null && app.cur.code === k.code && !k.mod || app.query !== "" && app.hits[app.pick] !== undefined && app.hits[app.pick] === b && b !== null
    readonly property bool holding: k.mod !== "" && app.filter > 0 && (app.filter & app.bits[k.mod]) !== 0
    readonly property bool strong: mine && b !== null || holding
    readonly property bool danger: b !== null && b.danger
    readonly property bool down: app.sink === k.code
    // a key without print has a picture of its own on it, most likely of what it does
    readonly property string sign: k.icon || (k.cap || k.mod || k.w > 1 ? "" : (((app.onKey[""] || {})[k.code] || [])[0] || { icon: "" }).icon)
    readonly property color ink: strong ? (danger ? app.pal.on_error : app.pal.on_primary) : app.pal.on_surface
    readonly property real quiet: app.light ? 0.76 : 0.68          // printed on the key, but no shortcut
    readonly property real faint: app.light ? 0.70 : 0.58
    readonly property color accent: danger ? app.pal.error : app.pal.primary
    readonly property bool cut: b !== null && (words.truncated || words.contentWidth > words.width + 0.5)
    readonly property real lip: Math.max(3, Math.round(u * 0.05))
    readonly property real r: Math.round(u * 0.15)

    x: Math.round(k.x * u); y: Math.round(k.y * u)
    width: Math.round((k.x + k.w) * u - gap) - x; height: Math.round((k.y + k.h) * u - gap) - y

    readonly property color base: strong ? accent : b ? Qt.alpha(accent, app.light ? 0.20 : 0.21) : mine ? Qt.alpha(app.pal.on_surface, 0.16)
        : app.light ? Qt.rgba(1, 1, 1, 0.42) : Qt.alpha(app.pal.on_surface, 0.055)
    readonly property color under: app.light ? Qt.rgba(0, 0, 0, strong ? 0.30 : 0.13) : Qt.rgba(0, 0, 0, strong ? 0.42 : 0.30)

    // The ISO Enter is an L, every other key a box
    function outline(w, h) {
        const n = 0.25 * u, m = u - gap, q = Math.min(r, n)
        return `M${r},0 H${w - r} A${r},${r} 0 0 1 ${w},${r} V${h - r} A${r},${r} 0 0 1 ${w - r},${h} H${n + r} A${r},${r} 0 0 1 ${n},${h - r} V${m + q} A${q},${q} 0 0 0 ${n - q},${m} H${r} A${r},${r} 0 0 1 0,${m - r} V${r} A${r},${r} 0 0 1 ${r},0 Z`
    }
    Loader { active: !cap.k.iso; anchors.fill: parent
        sourceComponent: Item {
            Rectangle { y: cap.lip; width: parent.width; height: parent.height - cap.lip; radius: cap.r; color: cap.under }
            Rectangle {
                y: cover.y; width: parent.width; height: parent.height - cap.lip; radius: cap.r; color: cap.base; Behavior on color { ColorAnimation { duration: 90 } }
                border.width: 1; border.color: cap.strong ? "transparent" : Qt.alpha(cap.b ? cap.accent : cap.app.pal.on_surface, cap.b ? 0.28 : cap.app.light ? 0.10 : 0.05)
            }
        } }
    Loader { active: cap.k.iso; anchors.fill: parent
        sourceComponent: Item {
            Shape { y: cap.lip; preferredRendererType: Shape.CurveRenderer; ShapePath { strokeWidth: -1; fillColor: cap.under; PathSvg { path: cap.outline(cap.width, cap.height - cap.lip) } } }
            Shape { y: cover.y; preferredRendererType: Shape.CurveRenderer
                ShapePath { strokeWidth: 1; strokeColor: cap.strong ? "transparent" : Qt.alpha(cap.b ? cap.accent : cap.app.pal.on_surface, cap.b ? 0.28 : cap.app.light ? 0.10 : 0.05); fillColor: cap.base; PathSvg { path: cap.outline(cap.width, cap.height - cap.lip) } } }
        } }

    Item {
        id: cover
        width: parent.width; height: (cap.k.iso ? cap.u - cap.gap : parent.height) - cap.lip
        y: cap.down ? cap.lip : 0; Behavior on y { NumberAnimation { duration: 60; easing.type: Easing.OutQuad } }

        // ── Nothing on it: just the key ────────────────────────────────────
        Text {
            visible: !cap.b && cap.sign === ""; anchors.centerIn: parent; textFormat: Text.PlainText; text: cap.k.cap
            anchors.horizontalCenterOffset: cap.k.shift && cap.k.altgr ? -cap.u * 0.03 : 0
            color: cap.ink; opacity: cap.holding ? 1 : cap.k.mod ? 0.88 : cap.quiet
            font.family: cap.app.font; font.weight: cap.k.mod ? 700 : 500; font.pixelSize: Math.round(cap.u * (cap.k.cap.length > 2 ? 0.19 : 0.25))
        }
        Text { visible: !cap.b; x: cap.u * 0.11; y: cap.u * 0.07; text: cap.k.shift; textFormat: Text.PlainText; color: cap.ink; opacity: cap.faint; font.family: cap.app.font; font.weight: 500; font.pixelSize: Math.round(cap.u * 0.165) }
        Text { visible: !cap.b; anchors { right: parent.right; bottom: parent.bottom; rightMargin: cap.u * 0.11; bottomMargin: cap.u * 0.06 } text: cap.k.altgr; textFormat: Text.PlainText; color: cap.ink; opacity: cap.faint; font.family: cap.app.font; font.weight: 500; font.pixelSize: Math.round(cap.u * 0.165) }
        Sign { app: cap.app; visible: !cap.b && cap.sign !== ""; icon: cap.sign; size: cap.u * 0.29; anchors.centerIn: parent; opacity: cap.quiet; color: cap.ink }

        // ── A shortcut: key name, picture, words ───────────────────────────
        Text {
            visible: cap.b !== null; x: cap.u * 0.11; y: cap.u * 0.065; textFormat: Text.PlainText; text: cap.k.cap; color: cap.ink; opacity: cap.strong ? 0.92 : 0.78
            font.family: cap.app.font; font.weight: 700; font.pixelSize: Math.round(cap.u * 0.165)
        }
        Sign { app: cap.app; visible: cap.b !== null && cap.k.icon !== ""; icon: cap.k.icon; x: cap.u * 0.09; y: cap.u * 0.07; size: cap.u * 0.20; color: cap.ink; opacity: 0.78 }
        Item {
            id: art
            readonly property bool aside: cap.k.w < 1.3 && cap.k.cap.length > 2          // a long key name needs the room
            readonly property real s: Math.round(cap.u * (aside ? 0.29 : 0.33))
            visible: cap.b !== null; width: s; height: s; y: Math.round(cap.u * (aside ? 0.215 : 0.155))
            x: Math.round(aside ? parent.width - s - cap.u * 0.10 : (parent.width - s) / 2 + (cap.k.w < 1.2 && cap.k.cap.length === 2 ? cap.u * 0.07 : 0))
            readonly property string path: cap.b && cap.b.app ? (cap.b.app[0] === "/" ? "file://" + cap.b.app : Quickshell.iconPath(cap.b.app, true)) : ""
            Image { id: img; anchors.fill: parent; source: art.path; visible: status === Image.Ready; asynchronous: true; smooth: true; mipmap: true; sourceSize: Qt.size(art.s * 2, art.s * 2) }
            Sign { app: cap.app; visible: !img.visible && !!cap.b && cap.b.big === ""; anchors.centerIn: parent; icon: cap.b ? cap.b.icon : ""; size: art.s; color: cap.strong || !cap.danger ? cap.ink : cap.app.light ? Qt.darker(cap.accent, 1.35) : cap.accent }
            Text { visible: !!cap.b && cap.b.big !== ""; anchors.centerIn: parent; text: cap.b ? cap.b.big : ""; textFormat: Text.PlainText; color: cap.ink; font.family: cap.app.headFont; font.weight: 600; font.pixelSize: Math.round(cap.u * (text.length > 1 ? 0.24 : 0.29)) }
        }
        Text {
            id: words
            visible: cap.b !== null; textFormat: Text.PlainText; text: cap.b ? cap.b.short : ""
            x: 3; width: parent.width - 6; anchors.verticalCenter: parent.bottom; anchors.verticalCenterOffset: -Math.round(cap.u * 0.235)
            readonly property bool one: text.indexOf(" ") < 0       // a single long word shrinks a little
            horizontalAlignment: Text.AlignHCenter; wrapMode: one ? Text.NoWrap : Text.WordWrap; fontSizeMode: one ? Text.HorizontalFit : Text.FixedSize; minimumPixelSize: 9; maximumLineCount: 2; elide: Text.ElideRight; lineHeight: 0.92
            color: cap.ink; font.family: cap.app.font; font.weight: 600; font.pixelSize: Math.max(11, Math.round(cap.u * 0.155))
        }
        Row {                           // one dot for every further shortcut on this key
            visible: cap.b !== null; spacing: 3; anchors { right: parent.right; top: parent.top; rightMargin: cap.u * 0.12; topMargin: cap.u * 0.13 }
            Repeater { model: cap.face ? Math.min(4, cap.face.more) : 0; delegate: Rectangle { width: 4; height: 4; radius: 2; color: cap.ink; opacity: 0.6 } }
        }
    }
}
