"""What commands and dispatchers are called, and which icon they get. First match wins; config.toml comes before all of it."""

# (pattern in the command, name, icon)  icon names: https://tabler.io/icons
COMMANDS = [
    (r"kill\s+-9|forcekill", "Force kill window", "skull"),
    (r"systemctl\s+poweroff|shutdown\s+(now|-h)", "Power off", "power"),
    (r"systemctl\s+reboot|\breboot\b", "Restart", "rotate"),
    (r"systemctl\s+suspend", "Sleep", "moon"),
    (r"hyprctl\s+reload", "Reload Hyprland", "refresh"),
    (r"hyprpicker", "Colour picker", "color-picker"),
    (r"play-pause", "Play / pause", "player-play"),
    (r"playerctl\s+next", "Next track", "player-track-next"),
    (r"playerctl\s+prev", "Previous track", "player-track-prev"),
    (r"playerctl\s+stop", "Stop playback", "player-stop"),
    (r"set-mute\s+@DEFAULT_(AUDIO_)?SOURCE|mic-mute", "Mute microphone", "microphone-off"),
    (r"set-mute|volume-mute", "Mute", "volume-off"),
    (r"set-volume.*\+|volume-up", "Volume up", "volume"),
    (r"set-volume.*-|volume-down", "Volume down", "volume-2"),
    (r"brightnessctl.*\+|brightness-up", "Brighter", "sun-high"),
    (r"brightnessctl.*-|brightness-down", "Dimmer", "sun-low"),
    (r"grim.*slurp|hyprshot.*region|grimblast.*area", "Screenshot region", "screenshot"),
    (r"\bgrim\b|hyprshot|grimblast", "Screenshot", "screenshot"),
    (r"launcher /emo", "Emoji picker", "mood-smile"),
    (r"panel-toggle launcher|rofi|wofi|fuzzel|walker|tofi", "App launcher", "layout-grid"),
    (r"panel-toggle clipboard|cliphist", "Clipboard history", "clipboard"),
    (r"panel-toggle wallpaper", "Choose wallpaper", "photo"),
    (r"wallpaper-random", "Random wallpaper", "photo"),
    (r"notification-dnd-toggle|dunstctl set-paused", "Do not disturb", "bell-off"),
    (r"session lock|hyprlock|swaylock|loginctl lock-session", "Lock screen", "lock"),
    (r"wlogout", "Log out menu", "logout"),
    (r"keybind-overlay", "Keyboard shortcuts", "keyboard"),
    (r"\bbtop\b|\bhtop\b", "System monitor", "activity"),
]

# Icon by a word in the name or the command, for everything COMMANDS does not know.
WORDS = [
    (r"keyboard shortcut|keybind", "keyboard"),
    (r"screenshot", "screenshot"), (r"clipboard", "clipboard"), (r"emoji", "mood-smile"), (r"wallpaper", "photo"),
    (r"mic(rophone)?\b", "microphone-off"), (r"deafen", "headphones-off"), (r"headset|headphone|speaker|audio out", "headphones"),
    (r"lamp|light", "bulb"), (r"monitor|screen", "device-desktop"), (r"\btv\b", "device-tv"), (r"gam(e|ing)", "device-gamepad-2"),
    (r"translat", "language"), (r"calc", "calculator"), (r"note|jot", "notes"), (r"search|find", "search"), (r"lock", "lock"),
    (r"qr", "qrcode"), (r"dictat|voice", "microphone"), (r"away|afk|sleep", "moon"), (r"focus", "target"), (r"question|chat", "message-circle"),
    (r"radar|track", "radar-2"), (r"shut ?down|power", "power"), (r"kill", "skull"), (r"reload|restart", "refresh"), (r"wifi|network|vpn", "wifi"),
    (r"next window|previous window|switch", "app-window"), (r"next workspace|previous workspace", "layout-grid"),
    (r"jump", "arrow-big-up"), (r"roll", "arrow-big-down"), (r"board", "skateboard"), (r"pause", "player-pause"), (r"play", "player-play"),
    (r"\bleft", "arrow-left"), (r"\bright", "arrow-right"),
]

DANGER = r"poweroff|reboot|shut-?down|shutdown|kill\s+-9|kill-process|forcekill"

ARROW = {"l": "left", "r": "right", "u": "up", "d": "down", "left": "left", "right": "right", "up": "up", "down": "down"}


def dispatcher(call, args):
    """(name, name for the key itself, big sign, icon) of one Hyprland dispatcher, Lua or classic spelling."""
    first = args[0] if args else ""
    opt = first if isinstance(first, dict) else {}
    text = "" if isinstance(first, dict) else str(first)
    call = call.lower()

    def to_workspace(ws, sends, quiet):
        ws = str(ws)
        if ws.startswith("special"):
            name = "Send window to the scratchpad" if sends else "Scratchpad"
            return name + (" quietly" if quiet else ""), "Stash quietly" if quiet else "Stash" if sends else "Scratchpad", "", "stack-push" if sends else "stack-2"
        verb, short = ("Send window to", "Send to") if sends else ("Go to", "Workspace")
        if ws == "empty": return verb + " the first empty workspace", "Empty workspace", "", "square-plus"
        if ws == "previous": return verb + " the last workspace", "Last workspace", "", "arrow-back-up"
        step = ws.lstrip("rem~")
        if step[:1] in "+-" and step:
            n = "next" if step[0] == "+" else "previous"
            return f"{verb} the {n} workspace", f"{n.title()} workspace", "", "chevrons-right" if n == "next" else "chevrons-left"
        ws = ws.removeprefix("name:")
        return f"{verb} workspace {ws}" + (" and stay here" if quiet else ""), "Send, stay" if quiet else short, ws[:3], ""

    if call in ("window.close", "killactive", "closewindow", "window.kill"): return "Close window", "Close window", "", "x"
    if call in ("window.float", "togglefloating"): return "Float window", "Float", "", "picture-in-picture-top"
    if call in ("window.fullscreen", "fullscreen", "window.fullscreen_state", "fullscreenstate"):
        if str(opt.get("mode", text)) in ("1", "maximized"): return "Maximise window", "Maximise", "", "arrows-maximize"
        return "Fullscreen", "Fullscreen", "", "maximize"
    if call in ("window.pin", "pin"): return "Pin window on every workspace", "Pin", "", "pin"
    if call in ("window.center", "centerwindow"): return "Centre window", "Centre", "", "focus-centered"
    if call in ("window.drag", "movewindow") and not (opt or text): return "Drag window", "Drag window", "", "arrows-move"
    if call in ("window.resize", "resizeactive", "resizewindow"):
        x, y = opt.get("x"), opt.get("y")
        if text and len(text.split()) == 2: x, y = text.split()
        if x is None and y is None: return "Resize window", "Resize window", "", "resize"
        try: x, y = float(x or 0), float(y or 0)
        except ValueError: x = y = 0
        word = ("wider" if x > 0 else "narrower") if x else "shorter" if y < 0 else "taller"
        return f"Make window {word}", word.title(), "", {"wider": "arrow-bar-right", "narrower": "arrow-bar-left", "shorter": "arrow-bar-up", "taller": "arrow-bar-down"}[word]
    if call in ("window.move", "movewindow", "movetoworkspace", "movetoworkspacesilent", "window.swap", "swapwindow"):
        ws = opt.get("workspace") or (text if "workspace" in call else "")
        if ws: return to_workspace(ws, True, bool(opt.get("silent")) or call.endswith("silent"))
        if opt.get("monitor") or text.startswith("mon:"): return "Send window to the other monitor", "Other monitor", "", "device-desktop"
        way = ARROW.get(str(opt.get("direction", text)), "")
        return f"Move window {way}".strip(), f"Move {way}".strip(), "", f"arrow-big-{way}" if way else "arrows-move"
    if call in ("focus", "movefocus", "workspace", "focusmonitor", "cyclenext", "focuscurrentorlast"):
        ws = opt.get("workspace") or (text if call == "workspace" else "")
        if ws: return to_workspace(ws, False, False)
        if opt.get("last") or call == "focuscurrentorlast": return "Last window", "Last window", "", "arrow-back-up"
        if opt.get("monitor") or call == "focusmonitor": return "Go to the other monitor", "Other monitor", "", "device-desktop"
        way = ARROW.get(str(opt.get("direction", text)), "")
        return (f"Focus the window {'on the ' + way if way in ('left', 'right') else {'up': 'above', 'down': 'below'}[way]}", f"Focus {way}", "", f"arrow-{way}") if way \
            else ("Next window", "Next window", "", "app-window")
    if call in ("workspace.toggle_special", "togglespecialworkspace"):
        name = text or str(opt.get("workspace", "")); return (f"{name.title()} scratchpad", name.title(), "", "stack-2") if name else ("Scratchpad", "Scratchpad", "", "stack-2")
    if call in ("layout", "layoutmsg", "togglesplit"):
        return ("Switch split direction", "Switch split", "", "layout-columns") if "togglesplit" in (text, call) else (f"Layout: {text}", text, "", "layout-columns")
    if call in ("pseudo", "window.pseudo"): return "Pseudo-tile window", "Pseudo-tile", "", "layout-columns"
    if call == "submap":
        if text == "reset": return "Leave this mode", "Leave mode", "", "logout"
        return f"{text.replace('_', ' ').replace('-', ' ').capitalize()} mode", f"{text.capitalize()} mode", "", "device-gamepad-2" if "gam" in text else "keyboard"
    if call in ("send_shortcut", "sendshortcut"):
        key = " + ".join(x for x in (str(opt.get("mods", "")), str(opt.get("key", ""))) if x) or text
        return f"Presses {key}", f"Presses {key}", "", "keyboard"
    if call == "exit": return "Log out of Hyprland", "Log out", "", "logout"
    if call == "dpms": return "Screens on / off", "Screens", "", "device-desktop"
    if call in ("group.toggle", "togglegroup"): return "Group windows", "Group", "", "stack-2"
    if call in ("global", "event"): return text.split(":")[-1].split(",")[0].replace("-", " ").replace("_", " ").capitalize() or "Custom action", "", "", "bolt"
    words = call.replace(".", " ").replace("_", " ").strip()
    return words.capitalize() or "Custom action", "", "", "bolt"


# Printed on the keys. English, and German where German keyboards print German.
CAPS = dict(ESC="Esc", BKSP="⌫", TAB="Tab", RTRN="↵", CAPS="⇪", LFSH="⇧", RTSH="⇧", LCTL="Ctrl", RCTL="Ctrl", LWIN="Super", RWIN="Super", LALT="Alt",
            RALT="Alt", SPCE="", COMP="Menu", PRSC="Print", SCLK="Scroll", PAUS="Pause", INS="Ins", HOME="Home", PGUP="Pg↑", DELE="Del", END="End",
            PGDN="Pg↓", UP="↑", LEFT="←", DOWN="↓", RGHT="→", NMLK="Num", KPEN="↵")
CAPS_DE = dict(LCTL="Strg", RCTL="Strg", PRSC="Druck", SCLK="Rollen", INS="Einfg", HOME="Pos1", PGUP="Bild↑", DELE="Entf", END="Ende", PGDN="Bild↓")
DEAD = dict(dead_circumflex="^", dead_acute="´", dead_grave="`", dead_diaeresis="¨", dead_tilde="~", dead_cedilla="¸", dead_abovering="°", dead_caron="ˇ")
SIGNS = dict(XF86AudioMute="volume-off", XF86AudioLowerVolume="volume-2", XF86AudioRaiseVolume="volume", XF86Calculator="calculator",
             XF86AudioPlay="player-play", XF86AudioPause="player-pause", XF86AudioNext="player-track-next", XF86AudioPrev="player-track-prev",
             XF86AudioStop="player-stop", XF86AudioMicMute="microphone-off", XF86MonBrightnessUp="sun-high", XF86MonBrightnessDown="sun-low",
             XF86Mail="mail", XF86HomePage="home", XF86Search="search", XF86Tools="settings")

# How a key is called in a sentence like "Super + Enter".
SPOKEN = {
    "return": "Enter", "kp_enter": "Num Enter", "escape": "Esc", "print": "Print", "period": ".", "comma": ",", "minus": "-", "plus": "+", "slash": "/",
    "backslash": "\\", "space": "Space", "tab": "Tab", "delete": "Delete", "backspace": "Backspace", "prior": "Page up", "next": "Page down",
    "left": "←", "right": "→", "up": "↑", "down": "↓", "mouse:272": "Left button", "mouse:273": "Right button", "mouse:274": "Middle button",
    "mouse:275": "Back button", "mouse:276": "Forward button", "mouse_down": "Wheel down", "mouse_up": "Wheel up", "mouse_left": "Wheel left", "mouse_right": "Wheel right",
    "xf86audiomute": "Mute key", "xf86audiomicmute": "Mic mute key", "xf86audiolowervolume": "Volume − key", "xf86audioraisevolume": "Volume + key",
    "xf86calculator": "Calculator key", "xf86audioplay": "Play key", "xf86audiopause": "Pause key", "xf86audionext": "Next key", "xf86audioprev": "Previous key",
    "xf86audiostop": "Stop key", "xf86monbrightnessup": "Brightness + key", "xf86monbrightnessdown": "Brightness − key",
}
