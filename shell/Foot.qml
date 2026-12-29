import QtQuick

// Below the keyboard: the shortcut in question, the search results, or what has no key on the board.
Item {
    id: foot
    property var app
    readonly property color ink: app.pal.on_surface
    readonly property int rows: 2
    readonly property int cols: 4
    readonly property int cells: rows * cols
    readonly property var cur: app.query ? null : app.cur
    readonly property var also: cur ? app.siblings(cur.b, cur.code) : []
    function full(b) { return app.modNames(b.mask).concat([b.key]) }
    readonly property int page: Math.floor(app.pick / cells) * cells
    function cut() { const o = []; for (let i = 0; i < found.count; i++) { const c = found.itemAt(i); if (c && c.cut) o.push("result: " + c.modelData.label) } return o }

    component Words: Text { textFormat: Text.PlainText; color: foot.ink; font.family: foot.app.font; font.weight: 500; font.pixelSize: 14; elide: Text.ElideRight }

    // ── One shortcut ───────────────────────────────────────────────────────
    Item {
        visible: foot.cur !== null; anchors.fill: parent
        readonly property var b: foot.cur ? foot.cur.b : null
        Item {
            id: left
            width: foot.also.length ? parent.width * 0.60 : parent.width; height: parent.height
            Row {
                id: line; spacing: 18; y: 6; height: 40
                Caps { app: foot.app; names: left.parent.b ? foot.full(left.parent.b) : foot.cur ? foot.app.modNames(foot.app.filter).concat([foot.cur.name]) : []; h: 40; strong: left.parent.b !== null; anchors.verticalCenter: parent.verticalCenter }
                Text { anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText
                    text: left.parent.b ? [left.parent.b.label].concat(left.parent.b.also).join(" + ") : foot.app.filter < 0 ? "has no shortcut" : "is free"
                    color: foot.ink; opacity: left.parent.b ? 1 : 0.75; font.family: foot.app.headFont; font.weight: 500; font.pixelSize: 21; font.letterSpacing: -0.3 }
            }
            Words { y: 60; width: parent.width - 30; visible: text !== ""; text: left.parent.b ? left.parent.b.runs : ""; font.family: foot.app.mono; font.pixelSize: 14; opacity: 0.85 }
            Words { y: 86; width: parent.width - 30; opacity: 0.70
                text: left.parent.b ? [left.parent.b.note, left.parent.b.mode ? foot.app.modeName(left.parent.b.mode) : left.parent.b.section, left.parent.b.where].filter(x => x).join("  ·  ") : "" }
        }
        Item {
            visible: foot.also.length > 0; x: left.width; width: parent.width - x; height: parent.height
            Words { y: 4; text: "Also on this key"; opacity: 0.70; font.pixelSize: 13 }
            Column {
                y: 30; spacing: 6; width: parent.width
                Repeater { model: foot.also.slice(0, 3)
                    delegate: Row { required property var modelData; spacing: 12; Caps { app: foot.app; names: foot.full(modelData); h: 26 } Words { text: modelData.label; font.weight: 600; height: 26; verticalAlignment: Text.AlignVCenter } } }
            }
        }
    }

    // ── Search results ─────────────────────────────────────────────────────
    Grid {
        visible: foot.app.query !== ""; columns: foot.cols; rows: foot.rows; flow: Grid.TopToBottom; columnSpacing: 10; rowSpacing: 10; y: 4
        Repeater {
            id: found
            model: foot.app.query ? foot.app.hits.slice(foot.page, foot.page + foot.cells) : []
            delegate: Rectangle {
                id: hit
                required property var modelData
                required property int index
                readonly property bool on: foot.app.pick === foot.page + index
                readonly property bool cut: words.truncated
                width: (foot.width - 30) / 4; height: 54; radius: 15; color: on ? Qt.alpha(foot.app.pal.primary, 0.24) : Qt.alpha(foot.ink, 0.06)
                border.width: 1.5; border.color: on ? foot.app.pal.primary : "transparent"
                Caps { id: c; app: foot.app; names: foot.full(hit.modelData); h: 26; x: 14; anchors.verticalCenter: parent.verticalCenter }
                Words { id: words; x: c.x + c.width + 12; width: parent.width - x - 12; anchors.verticalCenter: parent.verticalCenter; font.weight: 600; text: hit.modelData.label + (hit.modelData.mode && !foot.app.mode ? "  (" + foot.app.modeName(hit.modelData.mode) + ")" : "") }
                MouseArea { anchors.fill: parent; hoverEnabled: true; onPositionChanged: foot.app.pick = foot.page + hit.index }
            }
        }
    }

    // ── Everything without a key here, and how this works ──────────────────
    Item {
        visible: foot.cur === null && foot.app.query === ""; anchors.fill: parent
        Flow {
            y: 4; width: parent.width; height: 84; spacing: 8; clip: true
            Repeater {
                model: foot.app.loose
                delegate: Rectangle {
                    id: chip
                    required property var modelData
                    width: row.width + 26; height: 38; radius: 19; color: Qt.alpha(foot.ink, 0.07)
                    Row { id: row; x: 13; height: parent.height; spacing: 8
                        Caps { app: foot.app; names: foot.app.filter < 0 ? foot.full(chip.modelData) : [chip.modelData.key]; h: 23; anchors.verticalCenter: parent.verticalCenter }
                        Words { text: chip.modelData.label; font.weight: 600; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter } }
                }
            }
        }
        Words {
            anchors.bottom: parent.bottom; width: parent.width; font.pixelSize: 13; opacity: 0.72
            text: foot.app.data.problems.length ? "Some details are missing: " + foot.app.data.problems[0]
                : "Type to search.   Hold Super, Ctrl, Alt or Shift to see only those.   Press any shortcut to see what it does, nothing will run.   Esc closes."
        }
    }
}
