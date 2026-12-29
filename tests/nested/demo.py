#!/usr/bin/env python3
"""The README pictures and the demo clip: the example config on the nested desktop.  demo.py WALLPAPER DARK.json LIGHT.json"""
import signal, subprocess, sys, time
from nested import *
from mirror import mirror
wall, dark, light = sys.argv[1:4]; Q = str(ROOT / "tests/nested/qs.sh"); OUT = ROOT / "run/demo"; mirror(ROOT / "keybindings.example.lua")
(OUT / "config.toml").write_text(f'layout = "us"\nfont = "Inter"\nheading = "Inter Display"\nconfig = "{ROOT}/keybindings.example.lua"\nmedia = ["XF86AudioMute", "XF86AudioLowerVolume", "XF86AudioRaiseVolume"]\n')
subprocess.run([str(ROOT / "tests/nested/up.sh")], check=True, stdout=subprocess.DEVNULL); n = Nested()
env = lambda pal, **m: dict(os.environ, KEYBIND_OVERLAY_SETTINGS=str(OUT / "config.toml"), KEYBIND_OVERLAY_PALETTE=pal, **m)
def qs(e, *a): return subprocess.run([Q, *map(str, a)], env=e, capture_output=True, text=True, timeout=9).stdout.strip()
def shot(name): qs(e, "shot", "T1", OUT / f"{name}.png"); print(name, json.loads(qs(e, "call", "state"))["cut"])
def corner(m): n.dispatch(f'hl.dsp.focus({{ monitor = "{m}" }})'); n.dispatch("hl.dsp.cursor.move({ x = %d, y = 3 })" % (1925 if m == "T1" else 3))
e = env(dark); qs(e, "wall", wall); time.sleep(.6); n.req("dismissnotify"); n.req("eval hl.config({ cursor = { invisible = true } })"); corner("T1")
for name, pal, more in (("glass", dark, {}), ("light", light, {}), ("panel", dark, {"KEYBIND_OVERLAY_LOOK": "panel"})):
    e = env(pal, **more); qs(e, "start"); time.sleep(1.3); qs(e, "call", "toggle"); time.sleep(.5)
    if name == "glass": shot("all"); qs(e, "call", "write", "window"); time.sleep(.3); shot("search"); qs(e, "call", "write", "")
    qs(e, "call", "set", 64, ""); time.sleep(.3); shot(name); qs(e, "call", "toggle"); time.sleep(.3)
e = env(dark); qs(e, "start"); time.sleep(1.3); corner("T2"); time.sleep(.2)
rec = subprocess.Popen(["wf-recorder", "-y", "-o", "T2", "-r", "60", "-c", "libx264", "-p", "crf=12", "-p", "preset=veryfast", "-x", "yuv420p", "-f", str(OUT / "demo.mp4")], env=n.env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2); w = time.sleep
n.down("lsuper"); w(.1); n.tap("k"); w(.1); n.up("lsuper"); w(1.5)                        # everything
n.down("lsuper"); w(1.1); n.down("lshift"); w(1.1); n.up("lshift"); w(.5); n.tap("f", 120); w(1.5); n.up("lsuper"); w(.5)      # hold, and ask for one
for c in "clip": n.tap(c, 40); w(.13)
w(1.3); n.tap("esc"); w(.9)
rec.send_signal(signal.SIGINT)
for _ in range(3): qs(e, "call", "toggle"); time.sleep(.3)          # it only stops with the next picture
rec.wait(5); qs(e, "stop"); qs(e, "nowall"); subprocess.run([str(ROOT / "tests/nested/up.sh"), "down"])
