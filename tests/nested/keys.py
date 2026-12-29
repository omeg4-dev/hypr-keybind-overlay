#!/usr/bin/env python3
"""Presses every shortcut of the config while the overlay is open: nothing may run, and each one has to be explained correctly.
Then everything that could leave shortcuts dead or a modifier stuck. Real keys, nested desktop only."""
import subprocess, sys, time
from nested import *
sys.path.insert(0, str(ROOT / "reader"))
from keyboard import Layout
Q = str(ROOT / "tests/nested/qs.sh"); n = Nested(); bad = []
LAY = Layout("de"); MODS = [(64, "lsuper"), (4, "lctrl"), (8, "lalt"), (1, "lshift")]
KEY.update({f"x{c}": c - 8 for c in range(9, 256)})
def qs(*a): return subprocess.run([Q, *map(str, a)], capture_output=True, text=True, timeout=8).stdout.strip()
def state():
    try: return json.loads(qs("call", "state"))
    except ValueError: sys.exit("FAIL the overlay does not answer: " + (RUN / "qs.log").read_text()[-600:])
def mouse(*c):
    for x in c: n.kb.stdin.write(x + "\n"); time.sleep(.12)
def ran(since): return [d for d in n.custom(since) if d.startswith("RAN")]
def check(what, ok, more=""):
    print("ok  " if ok else "FAIL", what, more if not ok else ""); ok or bad.append(what)
def until(f, t=1.5):
    end = time.monotonic() + t
    while time.monotonic() < end:
        if f(): return True
        time.sleep(.02)
    return False
def superk(): n.down("lsuper"); n.tap("k"); n.up("lsuper")
def opened(): superk(); return until(lambda: state()["active"])
def closed(): superk(); return until(lambda: not state()["open"])
def works():          # shortcuts run again and no modifier sticks
    m = n.mark(); n.down("lsuper"); n.tap("q"); n.up("lsuper"); return until(lambda: len(ran(m)) == 1)

qs("start"); time.sleep(1.4)
env = dict(os.environ, HYPRLAND_INSTANCE_SIGNATURE=n.sig, KEYBIND_OVERLAY_SETTINGS=str(SET / "config.toml"), HYPRLAND_CONFIG=str(ROOT / "keybindings.example.lua"))
binds = json.loads(subprocess.run([sys.executable, ROOT / "reader/read.py"], env=env, capture_output=True, text=True, check=True).stdout)["binds"]
check("shortcuts run before", works())
if "all" in sys.argv or len(sys.argv) == 1:
    check("opens and holds the keyboard", opened()); m = n.mark(); wrong = []
    todo = [b for b in binds if not b["mode"] and b["codes"]]
    for b in todo:
        if "keybind-overlay" in b["runs"] or (b["key"] == "Esc" and not b["mask"]): continue
        mods = [k for bit, k in MODS if b["mask"] & bit]
        for k in mods: n.down(k)
        n.tap(f"x{b['codes'][0]}", 3); time.sleep(.012)
        c = state()["cur"]
        for k in reversed(mods): n.up(k)
        if not c or c["label"] != b["label"]: wrong.append((b["mods"], b["key"], b["label"], c))
    check(f"{len(todo)} shortcuts explained", not wrong, wrong); check("nothing ran", not ran(m), ran(m)); check("no modifier stuck", state()["held"] == 0)
    n.tap("w"); n.tap("i"); n.tap("n"); time.sleep(.05); s = state(); check("typing searches", s["query"] == "win" and s["hits"] > 5, s)
    n.tap("down"); n.tap("right"); time.sleep(.05); check("arrows move in the results", state()["pick"] == 3); n.tap("backspace"); time.sleep(.05); check("backspace", state()["query"] == "wi")
    n.tap("esc"); check("Esc closes", until(lambda: not state()["open"])); check("shortcuts run again", works())
if "edge" in sys.argv or len(sys.argv) == 1:
    n.down("lsuper"); n.tap("k", 2); n.up("lsuper"); time.sleep(.35); s = state(); check("quick tap: Super not stuck", s["held"] == 0 and s["open"], s)
    n.down("lsuper"); time.sleep(.05); check("holding filters", state()["filter"] == 64); n.down("lshift"); time.sleep(.05); check("second modifier", state()["filter"] == 65)
    n.up("lsuper"); time.sleep(.05); check("letting go", state()["filter"] == 1); n.up("lshift"); time.sleep(.05); check("all again", state()["filter"] == -1)
    n.tap("tab"); time.sleep(.05); check("Tab goes to the next set", state()["filter"] == 64); check("closes with Super+K", closed()); check("shortcuts run", works())
    pid = (RUN / "qs.pid").read_text(); n.down("lsuper"); n.down("k"); time.sleep(1); n.up("k"); n.up("lsuper"); time.sleep(.9)
    check("K held for a second: opens once, no restart", state()["open"] and (RUN / "qs.pid").read_text() == pid); closed()
    n.down("lsuper"); n.tap("k"); time.sleep(.3); check("Super still held after opening", state()["held"] == 64); n.up("lsuper"); time.sleep(.05); check("and released", state()["held"] == 0)
    closed(); n.dispatch('hl.dsp.focus({ monitor = "T2" })'); n.dispatch("hl.dsp.cursor.move({ x = 700, y = 560 })"); time.sleep(.2); check("opens under the pointer", opened()); time.sleep(.3)
    check("a resting pointer selects nothing", state()["cur"] is None, state()["cur"]); mouse("m 5 0"); check("nor does a tiny shake", state()["cur"] is None); mouse("m 60 0")
    check("a moving one does", state()["cur"] is not None); mouse("c"); check("a click on a key keeps it open", state()["open"]); mouse("m -690 -500", "c"); check("a click outside closes", not state()["open"]); opened()
    p = n.spawn(["quickshell", "--no-color", "-p", str(ROOT / "tests/nested/note")]); time.sleep(1.3)
    m = n.mark(); n.down("lsuper"); n.tap("q"); n.up("lsuper"); time.sleep(.15); s = state()
    check("a notification came and went: still nothing runs", not ran(m) and s["open"], (ran(m), s)); p.kill(); closed()
    opened(); n.req("reload"); time.sleep(.6); s = state(); check("config reload while open", s["open"] and s["binds"] > 50, s); m = n.mark(); n.down("lsuper"); n.tap("q"); n.up("lsuper"); time.sleep(.1); check("still nothing runs", not ran(m)); closed(); check("shortcuts run", works())
if "storm" in sys.argv or len(sys.argv) == 1:
    for i in range(50): superk(); time.sleep(.004 * (i % 12))
    time.sleep(.4); s = state(); check("50 fast presses: even number, closed", not s["open"] and not s["mapped"], s); check("shortcuts run", works())
    pid = int((RUN / "qs.pid").read_text()); opened(); superk(); time.sleep(.06); superk(); time.sleep(1.1); s = state()
    check("closed and reopened at once: same process, open", s["open"] and s["active"] and int((RUN / "qs.pid").read_text()) == pid and pathlib.Path(f"/proc/{pid}").exists(), s); closed()
    opened(); mon = n.req("output create headless T9"); time.sleep(.3); n.req("output remove T9"); time.sleep(.3); check("a screen came and went: still alive", pathlib.Path(f"/proc/{pid}").exists() and state()["open"]); closed()
    opened(); pid = int((RUN / "qs.pid").read_text()); os.kill(pid, 9); time.sleep(.2); check("killed while open: shortcuts run", works())
    qs("start"); time.sleep(1.4); opened(); pid = int((RUN / "qs.pid").read_text()); os.kill(pid, 19); time.sleep(.2)
    m = n.mark(); n.down("lsuper"); n.tap("q"); n.up("lsuper"); time.sleep(.2); print("     frozen while open:", "runs" if ran(m) else "paused, as expected"); t = time.monotonic(); superk()
    check("frozen, then Super+K: shortcuts run", until(works, 4)); print(f"     after {time.monotonic() - t:.1f} s"); time.sleep(1.4); check("and it opens again", opened() and closed())
if "has crashed" in (RUN / "qs.log").read_text(): bad.append("it crashed")
print("FAILED: " + "; ".join(bad) if bad else "all good"); sys.exit(bool(bad))
