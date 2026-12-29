//@ pragma UseQApplication
//@ pragma Env QSG_RENDER_LOOP=basic
// The threaded loop spends 60 ms on starting its thread and graphics context for every new window. This one opens in half the time.
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import QtQuick

// keybind-overlay: the keyboard in front of you, with every shortcut on its key. It only shows: while it is open Hyprland hands
// every key to this window, so pressing a shortcut explains it instead of running it. reader/read.py supplies the data.
ShellRoot {
    id: root

    // ── Looks ──────────────────────────────────────────────────────────────
    property var pal: ({ primary: "#a8c7fa", on_primary: "#062e6f", surface: "#111318", surface_low: "#191c20", surface_high: "#282a2f", on_surface: "#e2e2e9", error: "#ffb4ab", on_error: "#690005" })
    readonly property bool light: Qt.color(pal.surface).hslLightness > 0.5
    readonly property string font: data.font || Qt.application.font.family
    readonly property string headFont: data.heading || font
    readonly property string mono: "monospace"
    readonly property bool glassy: (Quickshell.env("KEYBIND_OVERLAY_LOOK") || data.look) !== "panel"
    readonly property string configDir: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/keybind-overlay/"
    FileView {
        path: Quickshell.env("KEYBIND_OVERLAY_PALETTE") || root.configDir + "palette.json"
        watchChanges: true; onFileChanged: reload(); printErrors: false
        onLoaded: { try { root.pal = Object.assign({}, root.pal, JSON.parse(text())) } catch (e) { console.warn("palette.json unreadable:", e) } }
    }
    FileView { id: iconFile; path: Quickshell.shellPath("icons.json"); blockLoading: true }
    readonly property var icons: JSON.parse(iconFile.text())
    FontLoader { id: iconFont; source: "icons.ttf" }
    readonly property string iconFamily: iconFont.name
    Component.onCompleted: Quickshell.watchFiles = false

    // ── Data: read at start, and again whenever Hyprland or this program is set up differently ─────────────
    property var data: ({ keys: [], width: 22.5, height: 6.25, binds: [], modes: [], font: "", heading: "", look: "glass", problems: [] })
    property var onKey: ({})            // mode -> key code -> shortcuts, simplest first
    Process {
        id: reader
        running: true
        command: ["python3", Quickshell.shellPath("../reader/read.py")]
        stdout: StdioCollector { onStreamFinished: { try { root.take(JSON.parse(text)) } catch (e) { console.warn("reader:", e) } } }
        stderr: StdioCollector { onStreamFinished: if (text) console.warn("reader:", text) }
    }
    Timer { id: again; interval: 120; onTriggered: reader.running ? again.restart() : reader.running = true }
    FileView { path: Quickshell.env("KEYBIND_OVERLAY_SETTINGS") || root.configDir + "config.toml"; watchChanges: true; printErrors: false; onFileChanged: again.restart() }
    function take(d) {
        const by = {}
        d.binds.forEach((b, i) => {
            b.i = i
            b.text = [b.label, b.mods.join(" "), b.key, b.section, b.note, b.runs, b.also.join(" ")].join(" ").toLowerCase()
            for (const c of b.codes) ((by[b.mode] = by[b.mode] || {})[c] = by[b.mode][c] || []).push(b)
        })
        for (const m in by) for (const c in by[m]) by[m][c].sort((a, b) => a.mods.length - b.mods.length || a.mask - b.mask || a.i - b.i)
        cur = null; onKey = by; data = d
    }

    // ── What is on the board ───────────────────────────────────────────────
    readonly property var bits: ({ SUPER: 64, CTRL: 4, ALT: 8, SHIFT: 1 })
    property int held: 0                // modifiers that are really down
    property int pinned: -1             // a set chosen by click or Tab, while nothing is held; -1 = all
    readonly property int filter: held || pinned
    property string mode: ""            // a submap, "" = the normal shortcuts
    property string query: ""
    property var cur: null              // { code, name, b: shortcut or null }: what the bottom explains
    property int sink: 0                // the key that is down right now
    property int pick: 0                // the chosen search result
    readonly property var hits: query ? search(query) : []
    readonly property var faces: {      // per key: which shortcut it shows, how many more it has
        const by = onKey[mode] || {}, out = ({})
        if (query) {
            for (const b of hits) if (b.mode === mode || !mode) for (const c of b.codes) { if (out[c]) out[c].more++; else out[c] = { b: b, more: 0 } }
            return out
        }
        for (const c in by) {
            const fit = filter < 0 ? by[c] : by[c].filter(b => b.mask === filter)
            if (fit.length) out[c] = { b: fit[0], more: filter < 0 ? fit.length - 1 : 0 }
        }
        return out
    }
    readonly property var loose: {      // shortcuts without a key on this board: mouse, media
        const there = new Set(data.keys.map(k => k.code)), seen = new Set(), out = []
        for (const b of data.binds) {
            if (b.mode !== mode || (filter >= 0 && b.mask !== filter) || b.codes.some(c => there.has(c))) continue
            const same = b.mask + b.label
            if (!seen.has(same)) out.push(b); seen.add(same)
        }
        return out
    }
    readonly property int count: data.binds.filter(b => b.mode === mode && (filter < 0 || b.mask === filter)).length
    readonly property var sets: {       // what Tab goes through: all, then the sets of modifiers by size, then the modes
        const n = {}
        for (const b of data.binds) if (!b.mode && b.mask) n[b.mask] = (n[b.mask] || 0) + 1
        return [{ mode: "", mask: -1 }].concat(Object.keys(n).sort((a, b) => n[b] - n[a]).map(m => ({ mode: "", mask: +m })), data.modes.map(m => ({ mode: m.id, mask: -1 })))
    }
    function modNames(mask) { return ["SUPER", "CTRL", "ALT", "SHIFT"].filter(m => mask > 0 && mask & bits[m]).map(m => m[0] + m.slice(1).toLowerCase()) }
    function modeName(id) { const m = data.modes.find(x => x.id === id); return m ? m.name : id }

    function search(q) {
        const words = q.toLowerCase().split(/\s+/).filter(x => x), out = []
        for (const b of data.binds) {
            if (mode && b.mode !== mode || !words.every(w => b.text.includes(w))) continue
            const l = b.label.toLowerCase()
            out.push([l.startsWith(words[0]) ? 0 : l.includes(" " + words[0]) ? 1 : l.includes(words[0]) ? 2 : 3, b.mode ? 1 : 0, b.i, b])
        }
        return out.sort((x, y) => x[0] - y[0] || x[1] - y[1] || x[2] - y[2]).map(x => x[3])
    }
    onHitsChanged: pick = 0
    onFilterChanged: if (cur) cur = cur.b && (filter < 0 || cur.b.mask === filter) ? cur : at(cur.code)

    function keyAt(code) { return data.keys.find(k => k.code === code) || null }
    function keyName(k) { return k ? k.cap && k.cap !== "↵" ? k.cap : ({ RTRN: "Enter", KPEN: "Enter", SPCE: "Space" })[k.id] || k.id.replace(/^sym:XF86(Audio)?/, "") : "" }
    function at(code) {                 // looked up directly: `faces` may still show the set of a moment ago
        const k = keyAt(code), list = (onKey[mode] || {})[code] || []
        return k && !k.mod ? { code: code, name: keyName(k), b: (filter < 0 ? list[0] : list.find(b => b.mask === filter)) || null } : null
    }
    function siblings(b, code) { return ((onKey[b ? b.mode : mode] || {})[code] || []).filter(x => x !== b) }

    // ── Open and close ─────────────────────────────────────────────────────
    property bool open: false
    property bool mapped: false         // on screen, or still leaving it
    property bool ready: false          // the first frame is out: only now does the window take the keyboard
    property real t0: 0
    property int shownMs: -1

    function begin() {
        if (!panel.visible) panel.screen = Quickshell.screens.find(s => Hyprland.focusedMonitor && s.name === Hyprland.focusedMonitor.name) || Quickshell.screens[0]
        open = true                     // before the rest, so that the window is needed at every moment of a quick reopening
        leave.stop(); gone.stop(); clearing = false; ready = false          // still leaving: it just comes back
        t0 = Date.now(); shownMs = -1
        held = 64; pinned = -1; mode = ""; query = ""; cur = null; sink = 0
        ask()
        glassy ? late.restart() : Qt.callLater(reveal)
        keys.forceActiveFocus()
    }
    function reveal() { if (open && !mapped) mapped = true }
    function end() {
        if (!open) return
        late.stop(); pause.was = false
        if (mapped) leave.restart()
        else clear()
        open = false; ready = false
    }
    // The picture of the desktop has to be gone before the window is: Quickshell frees it with the window's graphics context, and by then
    // that would be too late (a crash). So the window stays for two more invisible frames.
    property bool clearing: false
    function clear() { frames = 0; clearing = glassy; mapped = false; gone.restart() }
    property int frames: 0
    Timer { id: gone; interval: 250; onTriggered: root.clearing = false }           // no frames come from a screen that is off
    Timer { id: late; interval: 60; onTriggered: root.reveal() }        // do not wait for the blurred picture for ever
    Timer { id: leave; interval: 130; onTriggered: { root.clear(); root.query = ""; root.cur = null } }

    GlobalShortcut { appid: "keybind-overlay"; name: "toggle"; description: "Show or hide the keyboard shortcuts"; onPressed: { root.heard(); root.open ? root.end() : root.begin() }
                     onReleased: root.heard() }
    function heard() { Hyprland.dispatch("(function() if keybind_overlay_heard then keybind_overlay_heard() end return hl.dsp.event('keybind-overlay:heard') end)()") }

    // Hyprland knows which modifiers are down before this window has the keyboard. Asked when opening and once more when the keyboard
    // arrives, so letting go in between cannot leave Super stuck.
    function ask() {
        Hyprland.dispatch("hl.dsp.event('keybind-overlay:held' .. (function() local o = '' for _, c in ipairs({ 133, 134, 37, 105, 64, 50, 62 }) do o = o .. (hl.is_key_down(c) and ',1' or ',0') end return o end)())")
    }
    Connections {
        target: Hyprland
        function onRawEvent(e) {
            if (e.name === "configreloaded") again.restart()
            else if (e.name === "custom" && root.open) {
                const p = e.data.split(",")
                if (p[0] === "keybind-overlay:held") { const d = p.slice(1).map(Number); root.held = (d[0] || d[1] ? 64 : 0) | (d[2] || d[3] ? 4 : 0) | (d[4] ? 8 : 0) | (d[5] || d[6] ? 1 : 0) }
                else if (p[0] === "keybind-overlay:pressed") root.pressedElsewhere(p.slice(1).join(","))
            }
        }
    }
    // A shortcut that ignores the pause (dont_inhibit) can report itself instead of running: "ALT + SHIFT + Tab"
    function pressedElsewhere(combo) {
        const p = combo.split("+").map(s => s.trim()), name = p.pop().toLowerCase()
        const mask = p.reduce((m, x) => m | (bits[x.toUpperCase().replace("CONTROL", "CTRL")] || 0), 0)
        const b = data.binds.find(x => !x.mode && x.mask === mask && x.key.toLowerCase() === name)
        if (b) { query = ""; cur = { code: b.codes[0], name: b.key, b: b } }
    }

    // ── Keys ───────────────────────────────────────────────────────────────
    function modOf(key) {
        switch (key) {
        case Qt.Key_Meta: case Qt.Key_Super_L: case Qt.Key_Super_R: return 64
        case Qt.Key_Control: return 4
        case Qt.Key_Alt: return 8
        case Qt.Key_Shift: return 1
        }
        return 0
    }
    function pressed(e) {
        const m = modOf(e.key), code = e.nativeScanCode
        sink = code
        if (m) { held |= m; return }
        const mask = (e.modifiers & Qt.MetaModifier ? 64 : 0) | (e.modifiers & Qt.ControlModifier ? 4 : 0) | (e.modifiers & Qt.AltModifier ? 8 : 0) | (e.modifiers & Qt.ShiftModifier ? 1 : 0)
        held = mask                     // the truth, should a release ever have been missed
        const list = (onKey[mode] || {})[code] || [], b = list.find(x => x.mask === mask)
        if (e.key === Qt.Key_Escape && (!mask || !b)) return end()
        if (b && /keybind-overlay/.test(b.runs)) return end()
        if (b) { query = ""; cur = { code: code, name: b.key, b: b }; return }
        if (!mask || mask === 1) {
            if (e.key === Qt.Key_Tab || e.key === Qt.Key_Backtab) return step(mask ? -1 : 1)
            if (e.key === Qt.Key_Backspace) { query = query.slice(0, -1); return }
            if (query && hits.length) {
                const rows = foot.rows, n = hits.length
                const d = ({ [Qt.Key_Left]: -rows, [Qt.Key_Right]: rows, [Qt.Key_Up]: -1, [Qt.Key_Down]: 1 })[e.key]
                if (d) { pick = Math.max(0, Math.min(n - 1, pick + d)); return }
            }
            if (/^[^\x00-\x1f\x7f]$/u.test(e.text) && (query || e.text !== " ")) { cur = null; if (query.length < 40) query += e.text; return }
        } else if (e.key === Qt.Key_Backspace && query) { query = ""; return }
        else if (e.modifiers & Qt.GroupSwitchModifier && e.text) { cur = null; query += e.text; return }
        const k = keyAt(code)
        if (k && !e.isAutoRepeat) { query = ""; cur = { code: code, name: keyName(k), b: null } }
    }
    function released(e) { if (sink === e.nativeScanCode) sink = 0; const m = modOf(e.key); if (m) held &= ~m }
    function step(d) {
        const i = Math.max(0, sets.findIndex(s => s.mode === mode && s.mask === pinned)), s = sets[(i + d + sets.length) % sets.length]
        query = ""; cur = null; mode = s.mode; pinned = s.mask
    }
    function flip(mod) { const now = Math.max(0, filter) ^ bits[mod]; query = ""; mode = ""; pinned = now || -1 }

    // ── Only for the test rig ──────────────────────────────────────────────
    IpcHandler {
        target: "keybind-overlay"
        enabled: Quickshell.env("KEYBIND_OVERLAY_TEST") === "1"
        function state(): string {
            return JSON.stringify({ open: root.open, mapped: root.mapped, ready: root.ready, active: pause.active, held: root.held, filter: root.filter, mode: root.mode, query: root.query, shown: root.shownMs,
                hits: root.hits.length, pick: root.pick, count: root.count, binds: root.data.binds.length, unit: stage.u, cur: root.cur ? { name: root.cur.name, label: root.cur.b ? root.cur.b.label : "" } : null, cut: board.cut().concat(foot.cut()) })
        }
        function set(mask: int, mode: string): void { root.held = 0; root.mode = mode; root.pinned = mask }
        function write(q: string): void { root.held = 0; root.query = q }
        function point(id: string): void { const k = root.data.keys.find(x => x.id === id); root.cur = k ? root.at(k.code) : null }
        function toggle(): void { root.open ? root.end() : root.begin() }
        function texts(): string {          // every visible text: where, how strong, which colour (tests/nested/check.py)
            const out = []
            function walk(i, a) {
                if (!i.visible || a * i.opacity < 0.02) return
                a *= i.opacity
                if (i.contentWidth > 0 && i.text) {
                    const p = i.mapToItem(stage, (i.width - i.contentWidth) / 2 * (i.horizontalAlignment === Text.AlignHCenter ? 1 : 0) + (i.leftPadding || 0), 0)
                    out.push([i.text, p.x, p.y, i.contentWidth, i.contentHeight, a, String(i.color), i.font.family === iconFont.name])
                }
                for (const c of i.children) walk(c, a)
            }
            walk(box, 1); return JSON.stringify(out)
        }
        function gaps(): string { const g = meter.gaps; meter.gaps = []; return JSON.stringify(g) }
    }

    // ── Window ─────────────────────────────────────────────────────────────
    property bool warm: true            // once at start: builds the pipelines and the text
    Timer { running: true; interval: 600; onTriggered: root.warm = false }

    PanelWindow {
        id: panel
        visible: root.open || root.mapped || root.warm || root.clearing
        color: "transparent"; exclusionMode: ExclusionMode.Ignore
        anchors { top: true; left: true; right: true; bottom: true }
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "keybind-overlay"
        WlrLayershell.keyboardFocus: root.open && root.ready ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
        mask: Region { item: root.mapped && root.open ? stage : null }

        // Hyprland's own shortcuts pause while this holds. It belongs to the window, so they come back even if the program dies.
        ShortcutInhibitor {
            id: pause
            property bool was: false
            window: panel; enabled: root.open
            // `was` belongs to this opening: after a quick reopening the end of the last pause still comes in, and must not close this one
            readonly property Timer sure: Timer { running: root.open; interval: 400; onTriggered: pause.was = pause.active }
            onActiveChanged: { if (active) { was = root.open; root.ask() } else { if (was && root.open) root.end(); was = false } }
        }

        Item {
            id: stage
            anchors.fill: parent
            readonly property bool there: root.mapped && root.open
            opacity: root.mapped ? 1 : 0.0015          // not 0: Qt would skip the work
            FrameAnimation { id: meter; property var gaps: []; running: root.ready && Quickshell.env("KEYBIND_OVERLAY_TEST") === "1"; onTriggered: gaps.push(Math.round(frameTime * 1000)) }
            FrameAnimation { running: root.clearing; onTriggered: if (++root.frames > 2) root.clearing = false }
            FrameAnimation { running: stage.there && !root.ready; onTriggered: { root.shownMs = Date.now() - root.t0; root.ready = true } }

            Loader {                    // the desktop behind the glass, taken while the panel is still invisible
                id: behind
                active: root.glassy && !root.clearing
                sourceComponent: Item {
                    readonly property bool has: frame.hasContent
                    readonly property var picture: frostTex
                    ScreencopyView {
                        id: frame
                        width: stage.width; height: stage.height
                        captureSource: root.open || root.mapped ? panel.screen : null
                        onHasContentChanged: if (hasContent) root.reveal()
                    }
                    ShaderEffectSource { id: frameTex; sourceItem: frame; hideSource: true; mipmap: true; smooth: true; width: 1; height: 1; visible: false }
                    ShaderEffect {
                        id: frost
                        property var frame: frameTex
                        property size screen: Qt.size(stage.width, stage.height)
                        property real blur: 46
                        property real sat: 1.5
                        width: Math.ceil(stage.width / 8); height: Math.ceil(stage.height / 8)
                        fragmentShader: "frost.frag.qsb"
                    }
                    ShaderEffectSource { id: frostTex; sourceItem: frost; hideSource: true; smooth: true; textureSize: Qt.size(frost.width, frost.height); width: 1; height: 1; visible: false }
                }
            }

            // ── Sizes ──────────────────────────────────────────────────────
            readonly property real side: 34
            readonly property real headH: 38
            readonly property real footH: 126
            readonly property real u: Math.floor(Math.min(78, (width * 0.94 - 2 * side) / root.data.width, (height * 0.94 - 2 * side - headH - footH - 44) / root.data.height))
            readonly property color ink: root.pal.on_surface

            Rectangle { anchors.fill: parent; color: "black"; opacity: stage.there ? 0.34 : 0; Behavior on opacity { NumberAnimation { duration: 130 } } }
            MouseArea { anchors.fill: parent; enabled: root.open; acceptedButtons: Qt.AllButtons; onClicked: root.end() }

            Loader {
                active: root.glassy
                sourceComponent: Glass {
                    frame: behind.item ? behind.item.picture : null; hasFrame: behind.item !== null && behind.item.has; screen: Qt.size(stage.width, stage.height)
                    x: box.x - pad; y: box.y - pad; width: box.width + 2 * pad; height: box.height + 2 * pad
                    tint: Qt.tint(root.pal.surface, Qt.alpha(root.light ? "white" : root.pal.primary, root.light ? 0.5 : 0.07)); tintA: root.light ? 0.70 : 0.64
                    accent: Qt.alpha(root.pal.primary, 0.22); light: root.light; radius: 38; edge: 0.26; shadow: 0.34
                    opacity: stage.there ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }
                }
            }
            Rectangle {                 // the plain look: one of the shell's own panels
                visible: !root.glassy; anchors.fill: box; radius: 24; color: root.pal.surface; border.width: 1; border.color: Qt.alpha(stage.ink, 0.12)
                opacity: stage.there ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 110; easing.type: Easing.OutQuad } }
            }

            Item {
                id: box
                width: board.width + 2 * stage.side
                height: stage.side + stage.headH + 20 + board.height + 24 + stage.footH + stage.side - 10
                x: Math.round((stage.width - width) / 2); y: Math.round((stage.height - height) / 2)
                opacity: stage.there ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 100 } }
                scale: root.mapped ? 1 : 0.98; Behavior on scale { enabled: root.mapped; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                MouseArea { anchors.fill: parent; enabled: root.open; acceptedButtons: Qt.AllButtons; onClicked: root.cur = null }      // the glass itself does nothing

                Head { id: head; app: root; x: stage.side; y: stage.side - 4; width: board.width; height: stage.headH }
                Board { id: board; app: root; u: stage.u; x: stage.side; y: head.y + head.height + 20 }
                Foot { id: foot; app: root; x: stage.side; y: board.y + board.height + 24; width: board.width; height: stage.footH }
            }

            Item { id: keys; focus: true; Keys.onPressed: e => { e.accepted = true; if (root.open) root.pressed(e) } Keys.onReleased: e => { e.accepted = true; root.released(e) } }
        }
    }
}
