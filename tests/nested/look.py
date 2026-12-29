#!/usr/bin/env python3
"""Pictures of the overlay on the nested desktop: look.py NAME [--light] [--panel] [--small] [--wall PATH|#colour] state ...
states: all super shift ctrl alt mode search key free     -> run/look-NAME-STATE.png"""
import os, subprocess, sys, time
from nested import *
args = sys.argv[1:]; opt = lambda f: f in args and (args.remove(f) or True)
light, panel, small = opt("--light"), opt("--panel"), opt("--small")
wall = args.pop(args.index("--wall") + 1) if "--wall" in args else None
if wall: args.remove("--wall")
name, states = args[0], args[1:]
Q = str(ROOT / "tests/nested/qs.sh"); n = Nested()
env = dict(os.environ, **({"KEYBIND_OVERLAY_PALETTE": str(SET / "light.json")} if light else {}), **({"KEYBIND_OVERLAY_LOOK": "panel"} if panel else {}))
def qs(*a): return subprocess.run([Q, *map(str, a)], env=env, capture_output=True, text=True).stdout.strip()
if wall: qs("wall", wall); time.sleep(.7)
mon = "T2" if small else "T1"
n.dispatch(f'hl.dsp.focus({{ monitor = "{mon}" }})'); n.dispatch("hl.dsp.cursor.move({ x = %d, y = 3 })" % (3 if small else 1925))
qs("start"); time.sleep(1.4)
sets = dict(all=(-1, ""), super=(64, ""), shift=(65, ""), ctrl=(68, ""), alt=(72, ""), mode=(-1, "subway"))
qs("call", "toggle"); time.sleep(.5)
for s in states:
    qs("call", "write", ""); qs("call", "point", ""); qs("call", "set", *sets.get(s, (-1, "") if s != "free" else (64, "")))
    if s == "search": qs("call", "write", "window")
    if s == "key": qs("call", "point", "AC09")
    if s == "free": qs("call", "point", "AD07")
    time.sleep(.35); qs("shot", mon, ROOT / f"run/look-{name}-{s}.png")
    print(s, json.loads(qs("call", "state"))["cut"])
qs("call", "toggle")
print("\n".join(l for l in (RUN / "qs.log").read_text().splitlines() if "INFO" not in l and "Qt 6.12" not in l and l.strip())[:600])
