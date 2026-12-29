#!/usr/bin/env python3
"""Reads every keyboard shortcut Hyprland has right now and prints one JSON object for the window.

Hyprland itself says which shortcuts exist (`hyprctl -j binds`). record.lua runs the Lua config against a stand-in and adds what
Hyprland does not tell: the command behind each one, its section and its line. If that fails the list stays complete, only less detailed.
"""
import argparse
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from keyboard import Layout, board                                   # noqa: E402
from names import COMMANDS, DANGER, SPOKEN, WORDS, dispatcher        # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
HOME = str(pathlib.Path.home())
MASK = {"SUPER": 64, "CTRL": 4, "ALT": 8, "SHIFT": 1}
ALIAS = {"CONTROL": "CTRL", "WIN": "SUPER", "LOGO": "SUPER", "MOD4": "SUPER", "META": "SUPER", "MOD1": "ALT"}
WRAPPERS = {"env", "setsid", "nohup", "exec", "uwsm", "app", "uwsm-app", "bash", "sh", "zsh", "python3", "python", "systemd-run", "--user", "--scope", "--", "-c"}
REMOTES = {"noctalia", "qs", "quickshell", "hyprctl", "playerctl", "dms"}        # these only pass a message on, their name says nothing


def hyprctl(what):
    try: return json.loads(subprocess.run(["hyprctl", "-j", what], capture_output=True, text=True, timeout=4).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired): return None


def record(entry):
    """The shortcuts a Lua config sets, with everything it says about them; and what went wrong."""
    if not entry or not str(entry).endswith(".lua") or not os.path.exists(entry): return [], ""
    try: out = subprocess.run(["lua", str(HERE / "record.lua"), str(entry)], capture_output=True, timeout=4, stdin=subprocess.DEVNULL)
    except FileNotFoundError: return [], "lua is not installed, so commands are missing"
    except subprocess.TimeoutExpired: return [], "the config did not finish"
    rows = []
    for line in out.stdout.decode("utf-8", "replace").splitlines():
        try: rows.append(json.loads(line))
        except ValueError: pass
    end = rows.pop() if rows and rows[-1].get("done") else {"error": out.stderr.decode("utf-8", "replace").strip()[-200:] or "the config could not be read"}
    return rows, end["error"]


def combo(keys):
    """"SUPER + SHIFT + Left" -> (65, "left")"""
    parts = [p.strip() for p in re.split(r"\s*\+\s*|\s+", keys.strip()) if p.strip()] or [""]
    mask = 0
    for p in parts[:-1]: mask |= MASK.get(ALIAS.get(p.upper(), p.upper()), 0)
    return mask, parts[-1].lower()


_sources = {}


def around(path, line):
    """The section a line of the config stands in, and the comment at its end."""
    if path not in _sources:
        try: _sources[path] = pathlib.Path(path).read_text("utf-8", "replace").splitlines()
        except OSError: _sources[path] = []
    src = _sources[path]
    section = ""
    for text in reversed(src[:max(0, line - 1)]):
        m = re.match(r"^\s*(?:--|#)\s*[─═━\-=]{2,}\s*(\S.*?)\s*[─═━\-=]{2,}\s*$", text)
        if m: section = m.group(1); break
    m = re.search(r"\)\s*--\s*(.+?)\s*$", src[line - 1]) if 0 < line <= len(src) else None
    return section, m.group(1) if m else ""


_apps = None


def app(program):
    """(name, icon) of the installed application that starts this program."""
    global _apps
    if _apps is None:
        _apps = {}
        dirs = [os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share"] + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
        for f in (f for d in dirs for f in sorted(pathlib.Path(d, "applications").glob("*.desktop"))):
            try: text = f.read_text("utf-8", "replace").split("\n[", 1)[0]
            except OSError: continue
            e = dict(re.findall(r"^(Name|Exec|Icon|NoDisplay)=(.*)$", text, re.M))
            words = [w for w in e.get("Exec", "").replace('"', "").split() if "=" not in w and w not in WRAPPERS]
            if not words: continue
            exe = os.path.basename(words[0])
            better = 2 * (f.stem.lower() == exe.lower()) + (e.get("NoDisplay") != "true") + (len(words) == 1 or words[1].startswith("%"))
            if better > _apps.get(exe, (0,))[0]: _apps[exe] = (better, e.get("Name", exe), e.get("Icon", ""))
    return _apps.get(program, (0, "", ""))[1:]


def program(command):
    """The program a shell command really starts."""
    try: words = shlex.split(command)
    except ValueError: words = command.split()
    words = [w for w in words if not re.match(r"^\w+=", w) and w not in WRAPPERS]
    if len(words) > 2 and words[1] in ("-e", "--"): words = words[2:]
    return os.path.expanduser(words[0]) if words else ""


def brief(label, line=11):
    """The words that fit on a key, two lines: "Second screen on / off" -> "Second screen"."""
    words = re.sub(r"\s*\(.*?\)", "", label).split()
    def lines(ws):
        n, room = 1, line
        for w in ws:
            if room < line and len(w) + 1 > room: n, room = n + 1, line
            room -= len(w) + (room < line)
        return n
    if lines(words) > 2:
        while len(words) > 1 and (lines(words) > 2 or words[-1].lower() in ("/", "-", "&", "on", "off", "the", "a", "to", "of", "and", "or", "in", "with")): words.pop()
    return " ".join(words)


def name(does, description, own, icons):
    """What a shortcut is called and which picture it gets."""
    command = next((str(d["args"][0]) for d in does if d["call"] in ("exec_cmd", "exec", "execr", "exec_raw") and d.get("args")), "")
    label = short = big = icon = picture = ""
    if command:
        exe = os.path.basename(program(command))
        title, picture = app(exe) if exe not in REMOTES else ("", "")
        known = next(((n, i) for p, n, i in COMMANDS if re.search(p, command)), None)
        if known: label, icon, picture = *known, "" if known[1] != "activity" else picture
        elif title: label = title
        elif m := re.search(r"(?:panel-toggle|plugin|ipc call)\s+(?:[\w-]+/)?([\w-]+)", command): label = m.group(1).replace("-", " ").capitalize()
        else: label = re.sub(r"\.(sh|py|lua|pl|js)$", "", exe).replace("-", " ").replace("_", " ").strip().capitalize() or "Custom action"
    elif does:
        d = does[0]; label, short, big, icon = dispatcher(d["call"], d.get("args") or [])
    else: label = "Custom action"
    mine = next((v for k, v in own.items() if k in command), "") if command else ""
    label, short = (description, "") if description else (mine, "") if mine else (label, short)
    text = f"{label} {command}".lower()
    if icon == "bolt": icon = ""                            # only when nothing says more
    if description: icon = next((i for p, i in WORDS if re.search(p, label.lower())), "") or icon       # the words of the person who wrote it
    icon = next((v for k, v in icons.items() if k in text), "") or icon or (not big and next((i for p, i in WORDS if re.search(p, label.lower())), "")) \
        or (not big and next((i for p, i in WORDS if re.search(p, text)), "")) or ("" if big else "terminal-2" if command else "bolt")
    return dict(label=label, short=short or brief(label), big=big, icon=icon, app=picture)


def runs(does):
    """The command as a person would type it."""
    for d in does:
        if d["call"] in ("exec_cmd", "exec", "execr", "exec_raw") and d.get("args"): return str(d["args"][0]).replace(HOME, "~").strip()
    if not does: return ""
    def lua(v):
        if isinstance(v, dict): return "{ " + ", ".join(f"{k} = {lua(x)}" for k, x in v.items()) + " }"
        return json.dumps(v, ensure_ascii=False)
    d = does[0]
    return f"{d['call']}({', '.join(lua(a) for a in d.get('args') or [])})" if d.get("lua") else f"{d['call']} {' '.join(map(str, d.get('args') or []))}".strip()


def shortcuts(live, recorded, layout, settings):
    """One entry per combination, in the order of the config."""
    waiting = {}
    for r in recorded: waiting.setdefault((*combo(r["keys"]), r["submap"], r["release"]), []).append(r)
    out, seen = [], {}
    for b in live:
        key = b["key"] or (f"code:{b['keycode']}" if b.get("keycode") else "")
        if not key or b.get("catch_all"): continue
        mask = b["modmask"] & 77
        found = waiting.get((mask, key.lower(), b["submap"], b["release"]))
        r = found.pop(0) if found else None
        if r and r["off"]: continue
        section = note = where = ""
        if r:
            does = [dict(d, lua=True) for d in r["does"] if isinstance(d, dict) and d.get("call")]
            section, note = around(r["file"], r["line"]); where = f"{os.path.basename(r['file'])}:{r['line']}"
        elif "(" in b["dispatcher"] or b["dispatcher"].startswith("function"): does = []
        else: does = [dict(call=b["dispatcher"], args=[b["arg"]] if b.get("arg") else [])]
        n = name(does, b.get("description") or "", settings.get("names", {}), settings.get("icons", {}))
        command = runs(does)
        if r and r["func"]: command = re.sub(r"\s+\d+-\d+$", "", command)          # a function's own counter, different every time
        e = dict(mods=[m for m in MASK if mask & MASK[m]], mask=mask, key=SPOKEN.get(key.lower(), key.upper() if len(key) == 1 else key[:1].upper() + key[1:]),
                 codes=layout.codes(key), mouse=key.lower().startswith("mouse"), mode=b["submap"], runs=command, note=note, section=section, where=where,
                 danger=bool(re.search(DANGER, command)), also=[], **n)
        if e["mouse"] and not e["icon"]: e["icon"] = "mouse"
        same = seen.get((mask, key.lower(), b["submap"]))
        if same:                                    # Hyprland runs them all; press and release of one key are one thing
            if not b["release"] and e["label"] != same["label"]: same["also"].append(e["label"])
            continue
        seen[(mask, key.lower(), b["submap"])] = e
        out.append(e)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--settings", default=os.environ.get("KEYBIND_OVERLAY_SETTINGS") or (os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config") + "/keybind-overlay/config.toml")
    ap.add_argument("--binds", help="read `hyprctl -j binds` from this file instead")
    ap.add_argument("--devices", help="read `hyprctl -j devices` from this file instead")
    ap.add_argument("--config", help="the Hyprland config to look into (default: hyprland.lua)")
    a = ap.parse_args()
    problems = []
    try: settings = tomllib.loads(pathlib.Path(a.settings).read_text("utf-8"))
    except FileNotFoundError: settings = {}
    except (OSError, ValueError) as e: settings = {}; problems.append(f"config.toml: {e}")
    live = json.loads(pathlib.Path(a.binds).read_text()) if a.binds else hyprctl("binds")
    devices = json.loads(pathlib.Path(a.devices).read_text()) if a.devices else hyprctl("devices")
    if live is None: live = []; problems.append("Hyprland does not answer")
    recorded, trouble = record(os.path.expanduser(a.config or settings.get("config") or os.environ.get("HYPRLAND_CONFIG") or "~/.config/hypr/hyprland.lua"))
    if trouble: problems.append(trouble)
    main_kb = next((k for k in (devices or {}).get("keyboards", []) if k.get("main")), {})
    lay = Layout(*(settings.get(f) or main_kb.get(f, "") for f in ("layout", "variant", "options", "model")), group=main_kb.get("active_layout_index", 0) or 0)
    form = settings.get("form") or ("ansi" if lay.name == "us" else "iso")
    keys, w, h = board(lay, form, settings.get("size", "full"), settings.get("media", []))
    for k in keys:                                          # keycaps with something else on them
        own = settings.get("legends", {}).get(k["id"].removeprefix("sym:"))
        if own is not None: k.update(cap=own, shift="", altgr="", icon="")
    binds = shortcuts(live, recorded, lay, settings)
    modes = [dict(id=m, name=settings.get("modes", {}).get(m) or m.replace("_", " ").replace("-", " ").capitalize()) for m in dict.fromkeys(b["mode"] for b in binds) if m]
    json.dump(dict(keys=keys, width=w, height=h, binds=binds, modes=modes, font=settings.get("font", ""), heading=settings.get("heading", ""),
                   look=settings.get("look", "glass"), problems=problems), sys.stdout, ensure_ascii=False)


if __name__ == "__main__": main()
