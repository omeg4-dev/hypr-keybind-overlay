"""The reader, checked without a compositor: `hyprctl -j binds` is faked from what the recorder saw."""
import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reader"))
import read                                 # noqa: E402
from keyboard import Layout, board          # noqa: E402

EXAMPLE = ROOT / "keybindings.example.lua"


def live_from(rows):
    """What Hyprland would report for these recorded shortcuts: names, but no commands."""
    out = []
    for r in rows:
        mask, _ = read.combo(r["keys"])
        out.append(dict(modmask=mask, key=r["keys"].split("+")[-1].strip(), submap=r["submap"], release=r["release"], description=r["description"],
                        dispatcher="function: 0x1" if r["func"] else "HL.Dispatcher(x)", arg="7", keycode=0, catch_all=False))
    return out


def load(tmp_path, text, layout="de", settings=None, live=None):
    f = tmp_path / "hyprland.lua"; f.write_text(text); read._sources.clear()
    rows, error = read.record(f)
    return read.shortcuts(live_from(rows) if live is None else live, rows, Layout(layout), settings or {}), error


@pytest.fixture(scope="module")
def example():
    rows, error = read.record(EXAMPLE); assert error == ""
    return read.shortcuts(live_from(rows), rows, Layout("de"), {})


def find(binds, key, mods=("SUPER",), mode=""):
    return next(b for b in binds if b["key"] == key and set(b["mods"]) == set(mods) and b["mode"] == mode)


def test_every_shortcut_of_the_example(example):
    assert len(example) == 61 and all(b["label"] and (b["icon"] or b["big"] or b["app"]) for b in example)


def test_loops_sections_and_comments(example):
    assert find(example, "7")["big"] == "7" and find(example, "7")["section"] == "Workspaces"
    assert find(example, "Print")["note"] == "drag a region"


def test_modes_stay_apart_from_the_normal_shortcuts(example):
    assert find(example, "→", (), "resize")["label"] == "Make window wider"
    assert not [b for b in example if b["key"] == "→" and not b["mods"] and not b["mode"]]


def test_names(example):
    said = {(b["key"], *b["mods"]): b["label"] for b in example}
    assert said["Q", "SUPER"] == "Close window" and said["Enter", "SUPER"] == "Terminal" and said["L", "SUPER"] == "Lock screen"
    assert said["Volume + key",] == "Volume up" and said["Left button", "SUPER"] == "Drag window"
    assert [b["label"] for b in example if b["danger"]] == ["Force kill window", "Power off"]


def test_a_description_beats_own_names_beats_everything(tmp_path):
    text = 'hl.bind("SUPER + A", hl.dsp.exec_cmd("~/x/foo-bar.sh"), { description = "Mine" })\nhl.bind("SUPER + B", hl.dsp.exec_cmd("~/x/foo-bar.sh"))'
    binds, _ = load(tmp_path, text, settings={"names": {"foo-bar": "Second"}}); assert [b["label"] for b in binds] == ["Mine", "Second"]
    binds, _ = load(tmp_path, text); assert binds[1]["label"] == "Foo bar"


def test_functions_tell_what_they_run(tmp_path):
    binds, _ = load(tmp_path, 'hl.bind("SUPER + A", function()\n  local w = hl.get_active_window()\n  hl.exec_cmd("gamemode.sh " .. (w and "on" or "off"))\nend)')
    assert binds[0]["runs"] == "gamemode.sh on" and binds[0]["where"] == "hyprland.lua:1"


def test_switched_off_shortcuts_are_hidden(tmp_path):
    binds, _ = load(tmp_path, 'local b = hl.bind("Escape", function() end)\nb:set_enabled(false)\nhl.bind("SUPER + X", hl.dsp.window.close())')
    assert [b["key"] for b in binds] == ["X"]


def test_press_and_release_are_one_shortcut(tmp_path):
    binds, _ = load(tmp_path, 'hl.bind("Menu", hl.dsp.exec_cmd("talk start"))\nhl.bind("Menu", hl.dsp.exec_cmd("talk stop"), { release = true })')
    assert len(binds) == 1 and binds[0]["runs"] == "talk start"


def test_a_broken_config_loses_detail_but_no_shortcut(tmp_path):
    live = live_from([dict(keys="SUPER + X", submap="", release=False, description="Kept", func=False), dict(keys="SUPER + Y", submap="", release=False, description="", func=False)])
    binds, error = load(tmp_path, 'hl.bind("SUPER + X", hl.dsp.window.close())\nerror("boom")', live=live)
    assert "boom" in error and [(b["key"], b["label"]) for b in binds] == [("X", "Kept"), ("Y", "Custom action")]


def test_the_config_can_do_nothing(tmp_path):
    f = tmp_path / "made"
    text = f'os.execute("touch {f}1"); io.popen("touch {f}2"):read("*a"); local h = io.open("{f}3", "w"); h:write("x"); h:close(); print("noise")\nfor _ in ipairs(hl.get_monitors()) do end\nhl.bind("SUPER + X", hl.dsp.window.close())'
    binds, error = load(tmp_path, text); assert error == "" and len(binds) == 1 and not list(tmp_path.glob("made*"))


def test_an_endless_config_ends(tmp_path):
    assert "too long" in load(tmp_path, 'hl.bind("SUPER + X", hl.dsp.window.close())\nwhile true do end')[1]


def test_classic_conf_dispatchers():
    def b(d, arg, **kw): return dict(dict(modmask=64, key="A", submap="", release=False, description="", dispatcher=d, arg=arg, keycode=0, catch_all=False), **kw)
    live = [b("exec", "kitty -e btop"), b("workspace", "3", key="B"), b("movetoworkspacesilent", "special", key="C"), b("movefocus", "l", key="D"), b("killactive", "", key="", keycode=45)]
    got = read.shortcuts(live, [], Layout("us"), {})
    assert [g["label"] for g in got] == ["System monitor", "Go to workspace 3", "Send window to the scratchpad quietly", "Focus the window on the left", "Close window"]
    assert got[0]["runs"] == "kitty -e btop" and got[4]["codes"] == [45]


def caps(layout, form): return {k["id"]: k for k in board(Layout(layout), form, "full", ["XF86AudioMute"])[0]}


def test_german_keyboard():
    k = caps("de", "iso")
    assert [k[i]["cap"] for i in ("AD06", "AC10", "AE12", "LCTL", "DELE")] == ["Z", "Ö", "´", "Strg", "Entf"]
    assert (k["AE07"]["shift"], k["AE07"]["altgr"], k["AD03"]["altgr"], k["RALT"]["cap"], k["RALT"]["mod"]) == ("/", "{", "€", "AltGr", "")
    assert k["RTRN"]["iso"] and k["sym:XF86AudioMute"]["icon"] == "volume-off" and k["LSGT"]["cap"] == "<"


def test_american_keyboard():
    k = caps("us", "ansi")
    assert "LSGT" not in k and not k["RTRN"]["iso"] and k["AD06"]["cap"] == "Y" and k["RALT"]["mod"] == "ALT" and k["DELE"]["cap"] == "Del"


@pytest.mark.parametrize("form", ["iso", "ansi"])
def test_no_two_keys_overlap(form):
    keys, w, h = board(Layout("us"), form, "full", ["XF86AudioMute"] * 4)
    assert len(keys) == (109 if form == "iso" else 108) and all(k["x"] + k["w"] <= w and k["y"] + k["h"] <= h for k in keys)
    cells = {}
    for k in keys:
        for x in range(round(k["x"] * 4), round((k["x"] + k["w"]) * 4)):
            for y in range(round(k["y"] * 4), round((k["y"] + k["h"]) * 4)):
                if k["iso"] and x < 55 and y >= round(k["y"] * 4) + 4: continue       # the notch of the L
                assert (x, y) not in cells, (k["id"], cells[x, y]); cells[x, y] = k["id"]


def test_names_in_the_config_find_their_key():
    de, us = Layout("de"), Layout("us")
    assert de.codes("Z") == [29] and us.codes("Z") == [52] and de.codes("return") == [36] and de.codes("period") == [60]
    assert us.codes("question") == [61] and us.codes("code:24") == [24] and us.codes("mouse:272") == []


def test_the_whole_program(tmp_path):
    rows, _ = read.record(EXAMPLE)
    (tmp_path / "b.json").write_text(json.dumps(live_from(rows))); (tmp_path / "d.json").write_text('{"keyboards":[{"main":true,"layout":"us,de","active_layout_index":1}]}')
    (tmp_path / "s.toml").write_text('font = "Inter"\nmedia = ["XF86AudioMute"]\n[modes]\nresize = "Resizing"\n')
    out = subprocess.run([sys.executable, str(ROOT / "reader/read.py"), "--binds", tmp_path / "b.json", "--devices", tmp_path / "d.json", "--config", EXAMPLE,
                          "--settings", tmp_path / "s.toml"], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    assert d["font"] == "Inter" and d["problems"] == [] and d["modes"] == [{"id": "resize", "name": "Resizing"}] and len(d["binds"]) == 61
    assert next(k for k in d["keys"] if k["id"] == "AD06")["cap"] == "Z"


def test_every_icon_is_in_the_font():
    import names, re as _re
    have = set(json.loads((ROOT / "shell/icons.json").read_text()))
    used = {i for *_, i in names.COMMANDS} | {i for _, i in names.WORDS} | set(names.SIGNS.values())
    used |= set(_re.findall(r'"((?:arrow|chevron|stack|layout|player|device|square|picture|focus)-[a-z0-9-]+)"', (ROOT / "reader/names.py").read_text()))
    assert used <= have, used - have


def test_the_overlay_knows_its_own_shortcut(tmp_path):
    (tmp_path / "keybind-overlay.lua").write_text((ROOT / "hypr/keybind-overlay.lua").read_text())
    binds, error = load(tmp_path, 'hl.bind("SUPER + K", require("keybind-overlay"), { dont_inhibit = true, description = "Keyboard shortcuts" })')
    assert error == "" and "keybind-overlay" in binds[0]["runs"] and binds[0]["icon"] == "keyboard"


def test_long_names_lose_whole_words_on_the_key():
    from read import brief
    assert brief("Second screen on / off") == "Second screen"
    assert brief("Subway Surfers mode") == "Subway Surfers"
    assert brief("Shut down (press twice)") == "Shut down"
    assert brief("Hide file search") == "Hide file search"
    assert brief("Donaudampfschifffahrt") == "Donaudampfschifffahrt"


def test_own_keycaps(tmp_path):
    (tmp_path / "config.toml").write_text('media = ["XF86AudioMute"]\n[legends]\nXF86AudioMute = ""\nAC01 = "Fire"\n')
    (tmp_path / "hyprland.lua").write_text(""); (tmp_path / "binds.json").write_text("[]"); (tmp_path / "devices.json").write_text('{"keyboards": []}')
    out = json.loads(subprocess.run([sys.executable, ROOT / "reader/read.py", "--settings", tmp_path / "config.toml", "--binds", tmp_path / "binds.json", "--devices", tmp_path / "devices.json",
                                     "--config", tmp_path / "hyprland.lua"], capture_output=True, text=True, check=True).stdout)
    keys = {k["id"]: k for k in out["keys"]}
    assert keys["sym:XF86AudioMute"]["icon"] == "" and keys["AC01"]["cap"] == "Fire"
