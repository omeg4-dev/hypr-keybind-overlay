#!/usr/bin/env python3
"""
keybind-overlay.py — a full German ISO keyboard, floating in glass.

Draws your actual keyboard as a layer-shell overlay and lights up every key that
has a binding. Hold a modifier and the board re-filters live to just that
combination.

    Super+K       open / close
    Super / Shift / Ctrl / Alt   hold to filter to that combination
    Tab           cycle modifier filters without holding anything
    Escape, click, Super+K       close

Bindings are read from ~/.config/hypr/keybindings.lua — the live config. The
previous version of this script parsed keybindings.conf, which stopped being
the source of truth at the Lua migration and had drifted 14 binds out of date.

The glass is real, not painted: the surface asks Hyprland to blur what is behind
it via a layerrule on the `keybind-glass` namespace, so the desktop genuinely
shows through.

Dependencies: python-gobject, gtk4, gtk4-layer-shell
"""

import argparse
import math
import os
import re
import signal
import subprocess
import sys

# gtk4-layer-shell has to be loaded before libwayland-client, which Python's gi
# does not arrange on its own — without this the window silently degrades to an
# ordinary floating window instead of a layer surface. (That is what the
# previous version of this script did, which is why it never actually behaved
# like an overlay.) Re-exec ourselves once with the preload in place.
_PRELOAD = "/usr/lib/libgtk4-layer-shell.so"
if (__name__ == "__main__"                      # never re-exec when imported
        and os.path.exists(_PRELOAD)
        and _PRELOAD not in os.environ.get("LD_PRELOAD", "")):
    env = dict(os.environ)
    existing = env.get("LD_PRELOAD", "")
    env["LD_PRELOAD"] = _PRELOAD + (":" + existing if existing else "")
    os.execve(sys.executable, [sys.executable, os.path.abspath(__file__)]
              + sys.argv[1:], env)

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, PangoCairo  # noqa: E402
from gi.repository import Gtk4LayerShell as LayerShell  # noqa: E402

KEYBINDINGS = os.environ.get(
    "KEYBIND_OVERLAY_CONFIG",
    os.path.expanduser("~/.config/hypr/keybindings.lua"))
NOCTALIA_CONF = os.path.expanduser("~/.config/hypr/noctalia.conf")
PID_FILE = os.path.expanduser("~/.cache/keybind-overlay.pid")
NAMESPACE = "keybind-glass"

FONT = "Adwaita Sans"
MONO = "FiraCode Nerd Font"


# ══ Palette ═══════════════════════════════════════════════════════════════════

FALLBACK = {
    "primary": "98ccf9", "surface": "101417", "secondary": "b8c8d9",
    "error": "ffb4ab", "tertiary": "d0bfe7", "surface_lowest": "0b0f12",
}


def load_palette():
    """Noctalia's wallpaper-derived colours, so this matches the rest of the shell."""
    colours = dict(FALLBACK)
    try:
        with open(NOCTALIA_CONF) as f:
            for line in f:
                m = re.match(r"^\$(\w+)\s*=\s*rgb\(([0-9a-fA-F]{6})\)", line.strip())
                if m and m.group(1) in colours:
                    colours[m.group(1)] = m.group(2)
    except OSError:
        pass
    return colours


def rgba(hexstr, alpha=1.0):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255,
            int(h[4:6], 16) / 255, alpha)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


# ══ Keyboard geometry ═════════════════════════════════════════════════════════
#
# Positions are in key units (1u = one alphanumeric key). A German ISO 105-key
# board: 15u main block, a 3u navigation cluster, a 4u numpad. The Enter key is
# the ISO L-shape, drawn as one polygon across two rows rather than faked as two
# separate keys.

class Key:
    __slots__ = ("x", "y", "w", "h", "label", "shift", "altgr", "names", "iso")

    def __init__(self, x, y, label, names, w=1.0, h=1.0, shift="", altgr="",
                 iso=False):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.label = label
        self.shift = shift
        self.altgr = altgr
        self.iso = iso
        # Every spelling Hyprland might use for this key, lower-cased.
        self.names = {n.lower() for n in names}


def build_keyboard(full=True):
    K = []
    add = K.append

    # ── Function row ────────────────────────────────────────────────────────
    add(Key(0, 0, "Esc", ["escape", "esc"]))
    for i, f in enumerate(["F1", "F2", "F3", "F4"]):
        add(Key(2 + i, 0, f, [f]))
    for i, f in enumerate(["F5", "F6", "F7", "F8"]):
        add(Key(6.5 + i, 0, f, [f]))
    for i, f in enumerate(["F9", "F10", "F11", "F12"]):
        add(Key(11 + i, 0, f, [f]))
    if full:
        add(Key(15.25, 0, "Druck", ["print", "printscreen", "sysrq"]))
        add(Key(16.25, 0, "Rollen", ["scroll_lock", "scrolllock"]))
        add(Key(17.25, 0, "Pause", ["pause", "break"]))

    # ── Number row (German legends) ─────────────────────────────────────────
    add(Key(0, 1.5, "^", ["dead_circumflex", "circumflex", "asciicircum"],
            shift="°"))
    digits = [("1", "!", ""), ("2", '"', "²"), ("3", "§", "³"), ("4", "$", ""),
              ("5", "%", ""), ("6", "&", ""), ("7", "/", "{"), ("8", "(", "["),
              ("9", ")", "]"), ("0", "=", "}")]
    for i, (d, sh, ag) in enumerate(digits):
        add(Key(1 + i, 1.5, d, [d], shift=sh, altgr=ag))
    add(Key(11, 1.5, "ß", ["ssharp", "eszett", "sharps"], shift="?", altgr="\\"))
    add(Key(12, 1.5, "´", ["dead_acute", "acute"], shift="`"))
    add(Key(13, 1.5, "⌫", ["backspace"], w=2))

    # ── QWERTZ ──────────────────────────────────────────────────────────────
    add(Key(0, 2.5, "Tab", ["tab"], w=1.5))
    top = [("Q", "@"), ("W", ""), ("E", "€"), ("R", ""), ("T", ""), ("Z", ""),
           ("U", ""), ("I", ""), ("O", ""), ("P", "")]
    for i, (c, ag) in enumerate(top):
        add(Key(1.5 + i, 2.5, c, [c], altgr=ag))
    add(Key(11.5, 2.5, "Ü", ["udiaeresis", "uumlaut"]))
    add(Key(12.5, 2.5, "+", ["plus"], shift="*", altgr="~"))
    # ISO Enter: 1.5u on this row, 1.25u on the row below, one shape.
    add(Key(13.5, 2.5, "↵", ["return", "enter"], w=1.5, h=2,
            iso=True))

    # ── Home row ────────────────────────────────────────────────────────────
    add(Key(0, 3.5, "⇪", ["caps_lock", "capslock"], w=1.75))
    for i, c in enumerate("ASDFGHJKL"):
        add(Key(1.75 + i, 3.5, c, [c]))
    add(Key(10.75, 3.5, "Ö", ["odiaeresis", "oumlaut"]))
    add(Key(11.75, 3.5, "Ä", ["adiaeresis", "aumlaut"]))
    add(Key(12.75, 3.5, "#", ["numbersign", "hash"], shift="'"))

    # ── Bottom row ──────────────────────────────────────────────────────────
    add(Key(0, 4.5, "⇧", ["shift_l", "shift"], w=1.25))
    add(Key(1.25, 4.5, "<", ["less"], shift=">", altgr="|"))
    for i, c in enumerate("YXCVBN"):
        add(Key(2.25 + i, 4.5, c, [c]))
    add(Key(8.25, 4.5, "M", ["M"], altgr="µ"))
    add(Key(9.25, 4.5, ",", ["comma"], shift=";"))
    add(Key(10.25, 4.5, ".", ["period"], shift=":"))
    add(Key(11.25, 4.5, "-", ["minus"], shift="_"))
    add(Key(12.25, 4.5, "⇧", ["shift_r"], w=2.75))

    # ── Space row ───────────────────────────────────────────────────────────
    add(Key(0, 5.5, "Strg", ["control_l", "control", "ctrl"], w=1.25))
    add(Key(1.25, 5.5, "❖", ["super_l", "super", "mod4"], w=1.25))
    add(Key(2.5, 5.5, "Alt", ["alt_l", "alt"], w=1.25))
    add(Key(3.75, 5.5, "", ["space"], w=6.25))
    add(Key(10, 5.5, "AltGr", ["iso_level3_shift", "altgr"], w=1.25))
    add(Key(11.25, 5.5, "❖", ["super_r"], w=1.25))
    add(Key(12.5, 5.5, "☰", ["menu"], w=1.25))
    add(Key(13.75, 5.5, "Strg", ["control_r"], w=1.25))

    if not full:
        return K, 15.0

    # ── Navigation cluster ──────────────────────────────────────────────────
    for i, (lbl, names) in enumerate(
            [("Einfg", ["insert"]), ("Pos1", ["home"]),
             ("Bild↑", ["prior", "page_up", "pageup"])]):
        add(Key(15.25 + i, 1.5, lbl, names))
    for i, (lbl, names) in enumerate(
            [("Entf", ["delete", "del"]), ("Ende", ["end"]),
             ("Bild↓", ["next", "page_down", "pagedown"])]):
        add(Key(15.25 + i, 2.5, lbl, names))
    add(Key(16.25, 4.5, "↑", ["up"]))
    add(Key(15.25, 5.5, "←", ["left"]))
    add(Key(16.25, 5.5, "↓", ["down"]))
    add(Key(17.25, 5.5, "→", ["right"]))

    # ── Numpad ──────────────────────────────────────────────────────────────
    add(Key(18.5, 1.5, "Num", ["num_lock", "numlock"]))
    add(Key(19.5, 1.5, "/", ["kp_divide"]))
    add(Key(20.5, 1.5, "*", ["kp_multiply"]))
    add(Key(21.5, 1.5, "−", ["kp_subtract"]))
    for i, n in enumerate("789"):
        add(Key(18.5 + i, 2.5, n, ["kp_%s" % n, "kp_" + {
            "7": "home", "8": "up", "9": "prior"}[n]]))
    add(Key(21.5, 2.5, "+", ["kp_add"], h=2))
    for i, n in enumerate("456"):
        add(Key(18.5 + i, 3.5, n, ["kp_%s" % n, "kp_" + {
            "4": "left", "5": "begin", "6": "right"}[n]]))
    for i, n in enumerate("123"):
        add(Key(18.5 + i, 4.5, n, ["kp_%s" % n, "kp_" + {
            "1": "end", "2": "down", "3": "next"}[n]]))
    add(Key(21.5, 4.5, "↵", ["kp_enter"], h=2))
    add(Key(18.5, 5.5, "0", ["kp_0", "kp_insert"], w=2))
    add(Key(20.5, 5.5, ",", ["kp_decimal", "kp_delete", "kp_separator"]))

    return K, 22.5


# ══ Bindings ══════════════════════════════════════════════════════════════════

MOD_ORDER = ["SUPER", "CONTROL", "ALT", "SHIFT"]
MOD_ALIASES = {"CTRL": "CONTROL", "MOD4": "SUPER", "WIN": "SUPER",
               "META": "SUPER", "ALTGR": "ALT"}

# Colour per modifier combination, keyed by the frozenset of modifiers. Filled
# in from the palette at draw time.
COMBO_COLOURS = [
    (frozenset(["SUPER"]), "primary"),
    (frozenset(["SUPER", "SHIFT"]), "tertiary"),
    (frozenset(["SUPER", "CONTROL"]), "secondary"),
    (frozenset(["SUPER", "ALT"]), "accentC"),
    (frozenset(["SUPER", "CONTROL", "SHIFT"]), "accentD"),
    (frozenset(["SUPER", "CONTROL", "ALT", "SHIFT"]), "error"),
    (frozenset(["CONTROL"]), "accentE"),
    (frozenset(["CONTROL", "SHIFT"]), "accentF"),
    (frozenset(["ALT"]), "accentG"),
    (frozenset(["ALT", "SHIFT"]), "accentG"),
    (frozenset(), "accentH"),
]


class Bind:
    __slots__ = ("mods", "key", "label", "detail", "category", "mouse")

    def __init__(self, mods, key, label, detail, category, mouse=False):
        self.mods = frozenset(mods)
        self.key = key
        self.label = label
        self.detail = detail
        self.category = category
        self.mouse = mouse

    @property
    def combo(self):
        ordered = [m for m in MOD_ORDER if m in self.mods]
        return " + ".join(ordered + [self.key])


def split_args(text):
    """Split a Lua argument list on top-level commas."""
    out, depth, cur, quote = [], 0, [], None
    for ch in text:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            cur.append(ch)
        elif ch == "," and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if cur:
        out.append("".join(cur).strip())
    return out


def parse_combo(expr):
    """`mainMod .. " + SHIFT + Left"` -> (["SUPER","SHIFT"], "left")."""
    expr = expr.replace("mainMod", '"SUPER"').replace("..", " ")
    expr = re.sub(r'["\']', " ", expr)
    parts = [p.strip() for p in expr.split("+") if p.strip()]
    if not parts:
        return [], ""
    mods, key = [], parts[-1]
    for p in parts[:-1]:
        u = p.upper()
        u = MOD_ALIASES.get(u, u)
        if u in MOD_ORDER:
            mods.append(u)
    return mods, key.strip()


EXEC_NAMES = {
    # Checked in order, first substring match wins, so the specific ones
    # (a kill pipeline that happens to start with hyprctl) come first.
    "kill -9": "Force kill window",
    "kitty -e btop": "System monitor",
    "kitty": "Terminal", "dolphin": "Files", "brave-origin": "Browser",
    "qalculate-gtk": "Calculator", "hyprpicker": "Colour picker",
    "systemctl poweroff": "Power off", "hyprctl reload": "Reload config",
    "playerctl play-pause": "Play / pause", "playerctl next": "Next track",
    "playerctl previous": "Previous track",
    "keybind-overlay": "This overlay", "kill-process": "Kill a window",
    "tv-mode": "TV mode", "gamemode": "Game mode", "afk-mode": "AFK / screens off",
    "translate": "Translate", "cliphist": "Clipboard history", "qr": "QR code",
    "reload-desktop": "Reload desktop", "soundswitch": "Switch audio out",
    "btop": "System monitor",
    "notification-config": "Notification sounds",
}

NOCTALIA_NAMES = {
    "panel-toggle launcher /emo": "Emoji picker",
    "panel-toggle launcher": "App launcher",
    "panel-toggle clipboard": "Clipboard",
    "panel-toggle wallpaper": "Wallpaper picker",
    "notification-dnd-toggle": "Do not disturb",
    "wallpaper-random": "Random wallpaper",
    "session lock": "Lock screen",
    "volume-up": "Volume up", "volume-down": "Volume down",
    "volume-mute": "Mute", "mic-mute": "Mute mic",
    "brightness-up": "Brighter", "brightness-down": "Dimmer",
}

DIRECTIONS = {"l": "left", "r": "right", "u": "up", "d": "down"}


def describe(dispatch):
    """A short human label plus a longer detail string for one dispatcher."""
    d = dispatch.strip()

    m = re.match(r'hl\.dsp\.exec_cmd\(\s*["\'](.+?)["\']\s*\)', d, re.S)
    if m:
        cmd = m.group(1)
        for needle, name in NOCTALIA_NAMES.items():
            if needle in cmd:
                return name, cmd
        for needle, name in EXEC_NAMES.items():
            if needle in cmd:
                return name, cmd
        if "snappy-switcher" in cmd:
            which = "Next" if "next" in cmd else "Previous"
            scope = " in workspace" if "--workspace" in cmd else ""
            return "%s window%s" % (which, scope), cmd
        if "soundswitch" in cmd:
            return ("Audio → headset" if "headset" in cmd
                    else "Audio → speakers"), cmd
        if "screenshot.sh" in cmd:
            return ("Screenshot region" if "region" in cmd
                    else "Screenshot screen"), cmd
        base = os.path.basename(cmd.split()[0])
        base = re.sub(r"\.(sh|py)$", "", base)
        return base.replace("-", " ").replace("_", " ").capitalize(), cmd

    def arg(name):
        m2 = re.search(r'%s\s*=\s*["\']?([^"\',}]+)' % name, d)
        return m2.group(1).strip() if m2 else None

    if "window.close" in d:
        return "Close window", d
    if "window.float" in d:
        return "Float", d
    if "window.fullscreen" in d:
        return "Maximise" if arg("mode") == "1" else "Fullscreen", d
    if "window.drag" in d:
        return "Drag window", d
    if "window.resize" in d:
        if arg("direction"):
            return "Resize", d
        x, y = arg("x"), arg("y")
        if x is None and y is None:
            return "Resize window", d   # the mouse bind, which takes no offsets
        x, y = x or "0", y or "0"
        which = ("wider" if x.lstrip("-").isdigit() and not x.startswith("-")
                 else "narrower") if x != "0" else (
            "shorter" if y.startswith("-") else "taller")
        return "Resize %s" % which, d
    if "window.move" in d:
        ws = arg("workspace")
        if ws:
            silent = "silent = true" in d
            if ws == "special":
                return ("→ Stash quiet" if silent else "→ Scratchpad"), d
            # Kept short on purpose: these have to fit a 1u key face.
            return ("→ WS %s quiet" % ws if silent
                    else "→ Workspace %s" % ws), d
        return "Move %s" % DIRECTIONS.get(arg("direction"), ""), d
    if "workspace.toggle_special" in d:
        return "Scratchpad", d
    if "hl.dsp.focus" in d:
        ws = arg("workspace")
        if ws:
            if ws == "empty":
                return "First empty workspace", d
            if ws.startswith(("r", "e")):
                return "Workspace %s" % ("next" if "+" in ws else "previous"), d
            return "Workspace %s" % ws, d
        return "Focus %s" % DIRECTIONS.get(arg("direction"), ""), d
    if "hl.dsp.layout" in d:
        return "Toggle split", d

    return re.sub(r"^hl\.dsp\.", "", d)[:24], d


def parse_bindings(path=None):
    """Every hl.bind() in the live Lua config, with its section heading."""
    path = path or KEYBINDINGS
    binds = []
    category = "General"
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return binds

    for raw in text.splitlines():
        line = raw.strip()
        head = re.match(r"^--\s*[─═━-]+\s*(.+?)\s*[─═━-]+\s*$", line)
        if head:
            category = head.group(1).strip()
            continue
        if line.startswith("--") or "hl.bind(" not in line:
            continue

        inner = line[line.index("hl.bind(") + len("hl.bind("):]
        depth = 1
        for i, ch in enumerate(inner):
            depth += (ch == "(") - (ch == ")")
            if depth == 0:
                inner = inner[:i]
                break
        args = split_args(inner)
        if len(args) < 2:
            continue

        mods, key = parse_combo(args[0])
        label, detail = describe(args[1])
        if len(args) > 2:
            desc = re.search(r'description\s*=\s*["\'](.+?)["\']', args[2])
            if desc:
                label = desc.group(1)
        mouse = key.lower().startswith("mouse")
        binds.append(Bind(mods, key, label, detail, category, mouse))
    return binds


# ══ Drawing helpers ═══════════════════════════════════════════════════════════

def rounded(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def iso_enter_path(cr, x, y, w, h, r, notch_x, notch_w):
    """The ISO Enter L: full width on top, inset on the bottom row."""
    top_h = h / 2
    cr.new_sub_path()
    cr.move_to(x + r, y)
    cr.line_to(x + w - r, y)
    cr.curve_to(x + w, y, x + w, y, x + w, y + r)
    cr.line_to(x + w, y + h - r)
    cr.curve_to(x + w, y + h, x + w, y + h, x + w - r, y + h)
    cr.line_to(x + notch_x + r, y + h)
    cr.curve_to(x + notch_x, y + h, x + notch_x, y + h, x + notch_x, y + h - r)
    cr.line_to(x + notch_x, y + top_h + r)
    cr.curve_to(x + notch_x, y + top_h, x + notch_x, y + top_h,
                x + notch_x - r, y + top_h)
    cr.line_to(x + r, y + top_h)
    cr.curve_to(x, y + top_h, x, y + top_h, x, y + top_h - r)
    cr.line_to(x, y + r)
    cr.curve_to(x, y, x, y, x + r, y)
    cr.close_path()
    _ = notch_w


_FONT_CACHE = {}


def _font(family, px, weight):
    """FontDescriptions are not free and there are ~250 text runs per frame."""
    key = (family, px, weight)
    fd = _FONT_CACHE.get(key)
    if fd is None:
        fd = Pango.FontDescription()
        fd.set_family(family)
        fd.set_weight(weight)
        fd.set_absolute_size(px * Pango.SCALE)
        _FONT_CACHE[key] = fd
    return fd


def draw_text(cr, x, y, text, px, colour, weight=Pango.Weight.NORMAL,
              align="center", width=None, family=FONT, lines=1):
    if not text:
        return 0
    layout = PangoCairo.create_layout(cr)
    layout.set_font_description(_font(family, px, weight))
    layout.set_text(text, -1)
    if width:
        layout.set_width(int(width * Pango.SCALE))
        layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        if lines > 1:
            layout.set_height(-lines)
        layout.set_alignment({"center": Pango.Alignment.CENTER,
                              "left": Pango.Alignment.LEFT,
                              "right": Pango.Alignment.RIGHT}[align])
    tw, th = layout.get_pixel_size()
    ox = x if width else {"center": x - tw / 2, "left": x,
                          "right": x - tw}[align]
    cr.set_source_rgba(*colour)
    cr.move_to(ox, y - th / 2)
    PangoCairo.show_layout(cr, layout)
    return th


# ══ Overlay ═══════════════════════════════════════════════════════════════════

class Overlay(Gtk.Application):
    def __init__(self, full=True, unit=62, legend=False):
        # NON_UNIQUE: toggling is handled by the pid file. With the default
        # single-instance behaviour a second launch would register as a remote,
        # activate the running one and exit 0, which fights the toggle.
        super().__init__(application_id="dev.noctalia.KeybindOverlay",
                         flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.full = full
        self.unit = unit
        self.legend = legend
        self.keys, self.board_w = build_keyboard(full)
        self.binds = parse_bindings()
        self.palette = load_palette()
        self.held = frozenset()
        self._bg = None          # cached scrim + panel
        self._bg_size = None
        self._kb_cache = {}      # rendered board, keyed by active filter
        self._down = set()      # modifier keyvals currently physically down
        self.sticky = None          # Tab-cycled filter, used when nothing held
        self.window = None

        self.pad = 34
        self.header = 76
        # The modifier legend and the mouse/media chips are off by default: the
        # header already names the active filter in its own colour, so the
        # strips were repeating information and crowding the board.
        self.footer = 104 if legend else 10
        self.width = int(self.board_w * unit + self.pad * 2)
        self.height = int(6.5 * unit + self.pad * 2 + self.header + self.footer)

        # Which combinations actually exist, most common first — that is what
        # Tab cycles through and what the footer legend lists.
        seen = {}
        for b in self.binds:
            seen[b.mods] = seen.get(b.mods, 0) + 1
        self.combos = sorted(seen, key=lambda m: (-seen[m], len(m)))
        self.combo_counts = seen

    # ── colours ─────────────────────────────────────────────────────────────
    # Fixed hues rather than the Noctalia palette. The wallpaper-derived theme
    # is frequently near-greyscale (primary and secondary currently differ by
    # about four percent), which would make every modifier group look identical
    # — and telling the groups apart at a glance is the entire point of the
    # board. The panel and text still come from the theme, so it stays of a
    # piece with the shell; only the accents are pinned.
    ACCENTS = {
        frozenset(["SUPER"]): "6db3f2",                              # blue
        frozenset(["SUPER", "SHIFT"]): "b18cf5",                     # violet
        frozenset(["SUPER", "CONTROL"]): "3fc7a8",                   # teal
        frozenset(["SUPER", "ALT"]): "f2b03f",                       # amber
        frozenset(["SUPER", "CONTROL", "SHIFT"]): "f27ab8",          # pink
        frozenset(["SUPER", "CONTROL", "ALT"]): "f28f5c",            # orange
        frozenset(["SUPER", "CONTROL", "ALT", "SHIFT"]): "f2615c",   # red
        frozenset(["CONTROL"]): "7fd3ff",                            # cyan
        frozenset(["CONTROL", "SHIFT"]): "c8b8f5",                   # lilac
        frozenset(["ALT"]): "7ad46b",                                # green
        frozenset(["ALT", "SHIFT"]): "a8e08f",                       # pale green
        frozenset(): "d8dce6",                                       # bare key
    }

    def accent(self, mods):
        """A stable colour per modifier combination."""
        base = self.ACCENTS.get(mods)
        if base:
            return base
        # Anything unlisted gets a hue derived from its name, so it is at least
        # consistent between runs rather than randomly reassigned.
        h = (abs(hash(tuple(sorted(mods)))) % 360) / 360.0
        r, g, b = _hsv(h, 0.45, 0.95)
        return "%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))

    # ── bind lookup ─────────────────────────────────────────────────────────
    def filter_mods(self):
        if self.held:
            return self.held
        return self.sticky

    def binds_for(self, key):
        out = [b for b in self.binds if b.key.lower() in key.names]
        return out

    def visible_bind(self, key):
        """Which bind, if any, this key should show right now."""
        matches = self.binds_for(key)
        if not matches:
            return None
        wanted = self.filter_mods()
        if wanted is not None:
            exact = [b for b in matches if b.mods == wanted]
            return exact[0] if exact else None
        return sorted(matches, key=lambda b: (len(b.mods), b.combo))[0]

    # ── lifecycle ───────────────────────────────────────────────────────────
    def do_activate(self):
        if self.window:
            self.window.present()
            return
        win = Gtk.ApplicationWindow(application=self)
        self.window = win
        win.set_default_size(self.width, self.height)

        LayerShell.init_for_window(win)
        LayerShell.set_layer(win, LayerShell.Layer.OVERLAY)
        LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.EXCLUSIVE)
        LayerShell.set_namespace(win, NAMESPACE)
        # Cover the focused monitor: the scrim dims and (via the layerrule)
        # blurs the whole desktop, and the panel floats in the middle of it.
        for edge in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM,
                     LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT):
            LayerShell.set_anchor(win, edge, True)
        mon = focused_monitor()
        if mon:
            LayerShell.set_monitor(win, mon)

        area = Gtk.DrawingArea()
        area.set_draw_func(self._draw)
        win.set_child(area)
        self.area = area

        css = Gtk.CssProvider()
        css.load_from_string("window { background-color: transparent; }")
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key_press)
        keys.connect("key-released", self._on_key_release)
        keys.connect("modifiers", self._on_modifiers)
        win.add_controller(keys)

        focus = Gtk.EventControllerFocus()
        focus.connect("leave", lambda *_: self._clear_held())
        win.add_controller(focus)

        click = Gtk.GestureClick()
        click.connect("released", lambda *_: self.quit())
        win.add_controller(click)

        win.present()
        # Super is still down when Super+K opens this; show that immediately
        # instead of waiting for the next keystroke.
        GLib.idle_add(self._seed_held)
        # Render the filters you are most likely to reach before you reach
        # them, one per idle tick, so the first press is as instant as the rest.
        self._prewarm = [None] + self.combos[:8]
        GLib.idle_add(self._prewarm_step)

    # ── input ───────────────────────────────────────────────────────────────
    # Which physical key means which modifier. Tracking these directly is the
    # only way to get this right: the `state` GTK hands to key-pressed is the
    # state *before* the event, so pressing Super reports no Super and releasing
    # it still reports Super. Deriving the filter from `state` therefore lagged
    # one keystroke behind in both directions, which is what made it feel broken.
    MOD_KEYVALS = {
        Gdk.KEY_Super_L: "SUPER", Gdk.KEY_Super_R: "SUPER",
        Gdk.KEY_Meta_L: "SUPER", Gdk.KEY_Meta_R: "SUPER",
        Gdk.KEY_Shift_L: "SHIFT", Gdk.KEY_Shift_R: "SHIFT",
        Gdk.KEY_Control_L: "CONTROL", Gdk.KEY_Control_R: "CONTROL",
        Gdk.KEY_Alt_L: "ALT", Gdk.KEY_Alt_R: "ALT",
    }

    def _mods_from_state(self, state):
        mods = set()
        if state & Gdk.ModifierType.SUPER_MASK:
            mods.add("SUPER")
        if state & Gdk.ModifierType.CONTROL_MASK:
            mods.add("CONTROL")
        if state & Gdk.ModifierType.ALT_MASK:
            mods.add("ALT")
        if state & Gdk.ModifierType.SHIFT_MASK:
            mods.add("SHIFT")
        return frozenset(mods)

    def _set_held(self, held):
        held = frozenset(held)
        if held == self.held:
            return
        self.held = held
        if held:
            self.sticky = None
        self.area.queue_draw()

    def _prewarm_step(self):
        """Render one not-yet-cached filter state per idle tick."""
        import cairo
        while self._prewarm:
            key = self._prewarm.pop(0)
            if key in self._kb_cache:
                continue
            w = int(self.board_w * self.unit) + 2
            h = int(6.5 * self.unit) + 2
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            saved = self.sticky, self.held
            self.sticky, self.held = key, frozenset()
            try:
                self._draw_keys(cairo.Context(surf), 0, 0)
                self._kb_cache[key] = surf
            finally:
                self.sticky, self.held = saved
            return True          # come back for the next one
        return False

    def _clear_held(self):
        self._down.clear()
        self._set_held(frozenset())

    def _seed_held(self):
        """Pick up modifiers already down when the overlay opened.

        Super+K opens this with Super still held, so the very first frame should
        already be filtered to Super rather than waiting for a fresh press.
        """
        try:
            seat = Gdk.Display.get_default().get_default_seat()
            kb = seat.get_keyboard() if seat else None
            if kb is not None:
                self._set_held(self._mods_from_state(kb.get_modifier_state()))
        except Exception:
            pass
        return False

    def _on_modifiers(self, controller, state):
        # Reconciliation only. Our keyval tracking is authoritative for the
        # modifiers we know about; this catches anything released while we were
        # not focused, so the board can never latch a modifier on for ever.
        reported = self._mods_from_state(state)
        if self.held - reported:
            self._set_held(self.held & reported)
        return False

    def _on_key_press(self, controller, keyval, keycode, state):
        mod = self.MOD_KEYVALS.get(keyval)
        if mod:
            self._down.add(keyval)
            self._set_held(self.held | {mod})
            return True
        # Escape and Super+K only. `q` used to close too, but Super+Q is a real
        # binding and you cannot explore it if pressing Q shuts the window.
        if keyval == Gdk.KEY_Escape:
            self.quit()
            return True
        if keyval in (Gdk.KEY_k, Gdk.KEY_K) and (
                state & Gdk.ModifierType.SUPER_MASK):
            self.quit()
            return True
        if keyval in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab):
            back = bool(state & Gdk.ModifierType.SHIFT_MASK)
            options = [None] + self.combos
            try:
                i = options.index(self.sticky)
            except ValueError:
                i = 0
            self.sticky = options[(i + (-1 if back else 1)) % len(options)]
            self.area.queue_draw()
            return True
        return False

    def _on_key_release(self, controller, keyval, keycode, state):
        mod = self.MOD_KEYVALS.get(keyval)
        if mod:
            # A modifier is only really up once no key that produces it is down.
            still = {m for kv, m in self.MOD_KEYVALS.items()
                     if m == mod and kv != keyval and kv in self._down}
            self._down.discard(keyval)
            if not still:
                self._set_held(self.held - {mod})
            return True
        return False

    # ── painting ────────────────────────────────────────────────────────────
    def _draw(self, area, cr, width, height):
        p = self.palette
        surface = rgba(p["surface"], 1.0)
        lowest = rgba(p["surface_lowest"], 1.0)
        fg = rgba(p["secondary"], 1.0)

        px = (width - self.width) / 2
        py = (height - self.height) / 2

        # The scrim and the panel never change while the overlay is open, but
        # they are the most expensive thing drawn (a full-surface paint plus a
        # multi-pass shadow). Render them once and blit thereafter, so a
        # modifier press only costs the keys.
        if self._bg is None or self._bg_size != (width, height):
            import cairo
            bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(width), int(height))
            bcr = cairo.Context(bg)
            bcr.set_source_rgba(lowest[0], lowest[1], lowest[2], 0.62)
            bcr.paint()
            self._panel(bcr, px, py, self.width, self.height, surface)
            self._bg = bg
            self._bg_size = (width, height)

        cr.set_source_surface(self._bg, 0, 0)
        cr.paint()

        bx = px + self.pad
        by = py + self.pad + self.header
        self._header(cr, px, py, self.width, fg)
        self._keyboard(cr, bx, by)
        if self.legend:
            self._footer(cr, px, py + self.height - self.footer, self.width, fg)

    def _panel(self, cr, x, y, w, h, surface):
        # Drop shadow: a few offset, fading passes. Cheap and soft enough.
        for i in range(14, 0, -1):
            a = 0.020 * (1 - i / 15.0)
            cr.set_source_rgba(0, 0, 0, a)
            rounded(cr, x - i, y - i + 5, w + 2 * i, h + 2 * i, 34 + i)
            cr.fill()

        rounded(cr, x, y, w, h, 34)
        cr.set_source_rgba(surface[0], surface[1], surface[2], 0.90)
        cr.fill_preserve()

        # Sheen down the glass, brightest along the top edge.
        g = cairo_gradient(cr, x, y, x, y + h,
                           [(0.0, (1, 1, 1, 0.10)),
                            (0.35, (1, 1, 1, 0.028)),
                            (1.0, (1, 1, 1, 0.012))])
        cr.set_source(g)
        cr.fill_preserve()

        # A light source off the top-left corner, which is what stops a large
        # flat panel from reading as a plain rectangle.
        cr.save()
        cr.clip()
        rg = radial_gradient(cr, x + w * 0.22, y - h * 0.15, w * 0.75,
                             [(0.0, (1, 1, 1, 0.055)), (1.0, (1, 1, 1, 0.0))])
        cr.set_source(rg)
        cr.paint()
        cr.restore()

        # The edge, drawn as three hairlines rather than one: a soft halo just
        # outside, the crisp rim itself, and a dim inner line a couple of pixels
        # in. That reads as a bevelled sheet of glass with a definite edge,
        # where a single stroke reads as a rectangle someone outlined.
        rounded(cr, x - 1, y - 1, w + 2, h + 2, 35)
        cr.set_source_rgba(1, 1, 1, 0.05)
        cr.set_line_width(1.5)
        cr.stroke()

        rounded(cr, x + 0.75, y + 0.75, w - 1.5, h - 1.5, 34)
        cr.set_source_rgba(1, 1, 1, 0.26)
        cr.set_line_width(1.5)
        cr.stroke()

        rounded(cr, x + 3.5, y + 3.5, w - 7, h - 7, 31)
        cr.set_source_rgba(1, 1, 1, 0.055)
        cr.set_line_width(1)
        cr.stroke()

        # A brighter arc along the very top, the way light catches a bevel.
        cr.save()
        cr.rectangle(x, y, w, h * 0.45)
        cr.clip()
        rounded(cr, x + 0.75, y + 0.75, w - 1.5, h - 1.5, 34)
        cr.set_source_rgba(1, 1, 1, 0.30)
        cr.set_line_width(1.5)
        cr.stroke()
        cr.restore()

    def _header(self, cr, x, y, w, fg):
        cx = x + self.pad
        top = y + self.pad + 12
        draw_text(cr, cx, top, "Keybinds", 25, mix(fg, (1, 1, 1, 1), 0.55),
                  Pango.Weight.BOLD, align="left")

        wanted = self.filter_mods()
        if wanted is None:
            sub = "%d bindings · hold a modifier to filter, Tab to cycle" % len(
                self.binds)
            col = (fg[0], fg[1], fg[2], 0.55)
        else:
            name = " + ".join([m.title() for m in MOD_ORDER if m in wanted]) \
                or "no modifier"
            n = self.combo_counts.get(wanted, 0)
            sub = "%s · %d binding%s" % (name, n, "" if n == 1 else "s")
            col = rgba(self.accent(wanted), 0.95)
        draw_text(cr, cx, top + 26, sub, 13.5, col, align="left")

        hint = "Esc  close"
        draw_text(cr, x + w - self.pad, top + 4, hint, 12.5,
                  (fg[0], fg[1], fg[2], 0.40), align="right")

    def _keyboard(self, cr, ox, oy):
        """Blit the board for the current filter, rendering it only once.

        There are only about a dozen reachable filter states, and each costs the
        same ~15 ms of Pango shaping every time. Caching them keyed by filter
        means holding and releasing a modifier repeatedly is a memcpy after the
        first time, which is what makes it feel immediate.
        """
        key = self.filter_mods()
        cached = self._kb_cache.get(key)
        if cached is None:
            import cairo
            w = int(self.board_w * self.unit) + 2
            h = int(6.5 * self.unit) + 2
            cached = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            self._draw_keys(cairo.Context(cached), 0, 0)
            if len(self._kb_cache) > 16:
                self._kb_cache.clear()
            self._kb_cache[key] = cached
        cr.set_source_surface(cached, ox, oy)
        cr.paint()

        if self.legend:
            self._offboard(cr, ox, oy + 6.5 * self.unit + 14)

    def _draw_keys(self, cr, ox, oy):
        u = self.unit
        gap = 3.0
        fg = rgba(self.palette["secondary"], 1.0)
        wanted = self.filter_mods()

        for key in self.keys:
            kx = ox + key.x * u
            ky = oy + key.y * u
            kw = key.w * u - gap
            kh = key.h * u - gap

            bind = self.visible_bind(key)
            has_any = bool(self.binds_for(key))
            is_mod = bool(key.names & {"super_l", "super_r", "shift_l",
                                       "shift_r", "control_l", "control_r",
                                       "alt_l", "iso_level3_shift"})
            mod_lit = is_mod and self._modifier_is_active(key)

            if bind:
                accent = rgba(self.accent(bind.mods), 1.0)
                fill_a, edge_a, glow = 0.38, 0.80, True
            elif mod_lit:
                accent = rgba(self.accent(wanted or frozenset()), 1.0)
                fill_a, edge_a, glow = 0.34, 0.74, True
            elif has_any and wanted is not None:
                # Bound, but not under the current filter: present, receded.
                accent = (1, 1, 1, 1)
                fill_a, edge_a, glow = 0.055, 0.10, False
            else:
                accent = (1, 1, 1, 1)
                fill_a, edge_a, glow = 0.10, 0.16, False

            if glow:
                for i in range(8, 0, -2):
                    cr.set_source_rgba(accent[0], accent[1], accent[2],
                                       0.085 * (1 - i / 9.0))
                    self._key_path(cr, kx - i, ky - i, kw + 2 * i, kh + 2 * i,
                                   10 + i, key, u, gap)
                    cr.fill()

            self._key_path(cr, kx, ky, kw, kh, 10, key, u, gap)
            cr.set_source_rgba(accent[0], accent[1], accent[2], fill_a)
            cr.fill_preserve()
            g = cairo_gradient(cr, kx, ky, kx, ky + kh,
                               [(0.0, (1, 1, 1, 0.13)),
                                (0.45, (1, 1, 1, 0.02)),
                                (1.0, (0, 0, 0, 0.10))])
            cr.set_source(g)
            cr.fill()

            self._key_path(cr, kx + 0.5, ky + 0.5, kw - 1, kh - 1, 10, key,
                           u, gap)
            cr.set_source_rgba(accent[0], accent[1], accent[2], edge_a)
            cr.set_line_width(1)
            cr.stroke()

            self._key_face(cr, kx, ky, kw, kh, key, bind, accent, fg, glow)


    def _key_path(self, cr, x, y, w, h, r, key, u, gap):
        if key.iso:
            iso_enter_path(cr, x, y, w, h, r, (key.w - 1.25) * u, 1.25 * u)
        else:
            rounded(cr, x, y, w, h, r)

    def _modifier_is_active(self, key):
        wanted = self.filter_mods()
        if not wanted:
            return False
        pairs = [({"super_l", "super_r"}, "SUPER"),
                 ({"shift_l", "shift_r"}, "SHIFT"),
                 ({"control_l", "control_r"}, "CONTROL"),
                 ({"alt_l", "iso_level3_shift"}, "ALT")]
        return any((key.names & names) and (mod in wanted)
                   for names, mod in pairs)

    def _key_face(self, cr, x, y, w, h, key, bind, accent, fg, lit):
        # The ISO Enter is an L; its top half is the only full-width part, so
        # centre the legend there instead of over the notch.
        if key.iso:
            h = h / 2
        cx = x + w / 2
        label_col = (mix(accent, (1, 1, 1, 1), 0.62) if lit
                     else (fg[0], fg[1], fg[2], 0.72))

        if bind:
            # Legend small at the top, the action underneath in the accent.
            draw_text(cr, x + 7, y + 12, key.label, 12.5, label_col,
                      Pango.Weight.BOLD, align="left")
            draw_text(cr, x + 3, y + h / 2 + 11, bind.label, 9.5,
                      mix(accent, (1, 1, 1, 1), 0.42), align="center",
                      width=w - 6, lines=3)
            return

        size = 17 if len(key.label) <= 2 else 12
        if key.shift or key.altgr:
            draw_text(cr, x + 8, y + 13, key.shift, 10.5,
                      (fg[0], fg[1], fg[2], 0.42), align="left")
            draw_text(cr, cx + 2, y + h - 15, key.label, size, label_col,
                      Pango.Weight.MEDIUM)
            if key.altgr:
                draw_text(cr, x + w - 8, y + h - 13, key.altgr, 10.5,
                          (fg[0], fg[1], fg[2], 0.36), align="right")
        else:
            draw_text(cr, cx, y + h / 2, key.label, size, label_col,
                      Pango.Weight.MEDIUM)

    def _offboard(self, cr, x, y):
        """Bindings with no key on this board — mouse and media."""
        fg = rgba(self.palette["secondary"], 1.0)
        board_keys = set()
        for k in self.keys:
            board_keys |= k.names
        extra = [b for b in self.binds if b.key.lower() not in board_keys]
        if not extra:
            return
        wanted = self.filter_mods()
        shown = [b for b in extra if wanted is None or b.mods == wanted][:6]
        if not shown:
            return
        cur = x
        for b in shown:
            name = pretty_key(b.key)
            # "Mute  Mute" reads as a stutter; when the key already says what it
            # does, the key name alone is the whole chip.
            text = name if name.lower() == b.label.lower() \
                else "%s  %s" % (name, b.label)
            wpx = 14 + 7.0 * len(text)
            accent = rgba(self.accent(b.mods), 1.0)
            rounded(cr, cur, y, wpx, 24, 12)
            cr.set_source_rgba(accent[0], accent[1], accent[2], 0.16)
            cr.fill_preserve()
            cr.set_source_rgba(accent[0], accent[1], accent[2], 0.42)
            cr.set_line_width(1)
            cr.stroke()
            draw_text(cr, cur + wpx / 2, y + 12, text, 11,
                      mix(accent, (1, 1, 1, 1), 0.35))
            cur += wpx + 8
        _ = fg

    def _footer(self, cr, x, y, w, fg):
        cur = x + self.pad
        top = y + 26
        right = x + w - self.pad
        for mods in self.combos:
            name = " + ".join(m.title() for m in MOD_ORDER if m in mods) or "Plain"
            n = self.combo_counts[mods]
            accent = rgba(self.accent(mods), 1.0)
            active = self.filter_mods() == mods
            text = "%s  %d" % (name, n)
            wpx = 30 + 7.1 * len(text)
            # Wrap to a second row rather than dropping the rarer combinations —
            # a legend that hides entries is worse than one that is two lines.
            if cur + wpx > right:
                cur = x + self.pad
                top += 32

            rounded(cr, cur, top - 13, wpx, 26, 13)
            cr.set_source_rgba(accent[0], accent[1], accent[2],
                               0.30 if active else 0.13)
            cr.fill_preserve()
            cr.set_source_rgba(accent[0], accent[1], accent[2],
                               0.85 if active else 0.32)
            cr.set_line_width(1.2 if active else 1)
            cr.stroke()

            cr.arc(cur + 14, top, 4.5, 0, 2 * math.pi)
            cr.set_source_rgba(*accent)
            cr.fill()
            draw_text(cr, cur + 24, top, text, 11.5,
                      mix(accent, (1, 1, 1, 1), 0.45 if active else 0.15),
                      Pango.Weight.MEDIUM, align="left")
            cur += wpx + 9
        _ = fg, w


def _hsv(h, s, v):
    i = int(h * 6)
    f = h * 6 - i
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t),
            (p, q, v), (t, p, v), (v, p, q)][i % 6]


def cairo_gradient(cr, x0, y0, x1, y1, stops):
    import cairo
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for offset, colour in stops:
        g.add_color_stop_rgba(offset, *colour)
    return g


def radial_gradient(cr, cx, cy, radius, stops):
    import cairo
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, radius)
    for offset, colour in stops:
        g.add_color_stop_rgba(offset, *colour)
    return g


def pretty_key(key):
    k = key.lower()
    table = {
        "mouse:272": "LMB", "mouse:273": "RMB",
        "mouse_down": "Wheel ↓", "mouse_up": "Wheel ↑",
        "xf86audiomute": "Mute", "xf86audiomicmute": "Mic mute",
        "xf86audioraisevolume": "Vol +", "xf86audiolowervolume": "Vol −",
        "xf86audioplay": "Play", "xf86audiopause": "Pause",
        "xf86audionext": "Next", "xf86audioprev": "Prev",
        "xf86monbrightnessup": "Bright +",
        "xf86monbrightnessdown": "Bright −",
    }
    return table.get(k, key)


def focused_monitor():
    """The Gdk monitor Hyprland currently has focus on."""
    try:
        import json
        out = subprocess.run(["hyprctl", "-j", "monitors"],
                             capture_output=True, text=True, timeout=3).stdout
        name = next((m["name"] for m in json.loads(out) if m.get("focused")),
                    None)
    except Exception:
        name = None
    display = Gdk.Display.get_default()
    monitors = display.get_monitors()
    for i in range(monitors.get_n_items()):
        m = monitors.get_item(i)
        if name and m.get_connector() == name:
            return m
    return monitors.get_item(0) if monitors.get_n_items() else None


def toggle_existing():
    """If an instance is up, ask it to quit and report that we are done."""
    try:
        pid = int(open(PID_FILE).read().strip())
    except (OSError, ValueError):
        return False
    if pid == os.getpid():
        return False
    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--layout", choices=["full", "tkl"], default="full",
                    help="full 105-key ISO board (default) or tenkeyless")
    ap.add_argument("--unit", type=int, default=62,
                    help="key size in pixels (default 62)")
    ap.add_argument("--no-toggle", action="store_true",
                    help="always open, even if an instance is running")
    ap.add_argument("--legend", action="store_true",
                    help="show the modifier colour key and the mouse/media "
                         "chips along the bottom")
    ap.add_argument("--bindings", metavar="PATH", default=KEYBINDINGS,
                    help="keybindings.lua to read (default: %(default)s)")
    ap.add_argument("--filter", metavar="MODS",
                    help="open already filtered to a combination, "
                         'e.g. --filter "SUPER+SHIFT" (Tab still cycles)')
    args = ap.parse_args()
    globals()['KEYBINDINGS'] = args.bindings

    if not args.no_toggle and toggle_existing():
        return 0

    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except OSError:
        pass

    app = Overlay(full=(args.layout == "full"), unit=args.unit,
                  legend=args.legend)
    if args.filter:
        mods = {MOD_ALIASES.get(m.strip().upper(), m.strip().upper())
                for m in args.filter.replace("+", " ").split() if m.strip()}
        unknown = mods - set(MOD_ORDER)
        if unknown:
            sys.exit("unknown modifier(s): %s (use %s)"
                     % (", ".join(sorted(unknown)), "/".join(MOD_ORDER)))
        app.sticky = frozenset(mods)
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: app.quit())
    try:
        return app.run([])
    finally:
        try:
            if int(open(PID_FILE).read().strip()) == os.getpid():
                os.unlink(PID_FILE)
        except (OSError, ValueError):
            pass


if __name__ == "__main__":
    sys.exit(main())
