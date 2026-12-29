#!/usr/bin/env python3
"""Can everything be read? Every set, both screen sizes: no label cut off, contrast at least 4.5 (symbols 3).
check.py BACKGROUND(path or #colour) [--light]"""
import subprocess, sys, time
from nested import *
wall, light = sys.argv[1], "--light" in sys.argv; n = Nested(); Q = str(ROOT / "tests/nested/qs.sh")
env = dict(os.environ, **({"KEYBIND_OVERLAY_PALETTE": str(SET / "light.json")} if light else {}))
def qs(*a): return subprocess.run([Q, *map(str, a)], env=env, capture_output=True, text=True, timeout=9).stdout.strip()
def lum(c):
    r, g, b = ((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (x / 255 for x in c)); return .2126 * r + .7152 * g + .0722 * b
def ratio(a, b): hi, lo = sorted((lum(a), lum(b)), reverse=True); return (hi + .05) / (lo + .05)
qs("wall", wall); time.sleep(.6); bad, worst, total = [], {}, 0
SETS = dict(all=(-1, ""), super=(64, ""), supershift=(65, ""), superctrl=(68, ""), superalt=(72, ""), shift=(1, ""), ctrl=(4, ""), alt=(8, ""), mode=(-1, "subway"), search=(-1, ""), key=(-1, ""), free=(64, ""))
for mon, scale in (("T1", 1.25), ("T2", 1)):
    n.dispatch(f'hl.dsp.focus({{ monitor = "{mon}" }})'); n.dispatch("hl.dsp.cursor.move({ x = %d, y = 3 })" % (1925 if scale > 1 else 3))
    qs("start"); time.sleep(1.2); qs("call", "toggle"); time.sleep(.45)
    for name, (mask, mode) in SETS.items():
        qs("call", "write", ""); qs("call", "point", ""); qs("call", "set", mask, mode)
        if name == "search": qs("call", "write", "window")
        if name in ("key", "free"): qs("call", "point", "AC09" if name == "key" else "AD07")
        time.sleep(.2)
        raw = subprocess.run([Q, "raw", mon], env=env, capture_output=True, check=True).stdout; head = raw.split(b"\n", 3); W = int(head[1].split()[0]); raw = head[3]
        for l in json.loads(qs("call", "state"))["cut"]: bad.append(f"{mon} {name}: cut off: {l}")
        for text, x, y, w, h, a, colour, icon in json.loads(qs("call", "texts")):
            total += 1; x0, y0, x1, y1 = (int(v * scale) for v in (x - 1, y, x + w + 1, y + h))
            if x0 < 0 or x1 >= W: bad.append(f"{mon} {name}: outside: {text}"); continue
            edge = [raw[(yy * W + xx) * 3:(yy * W + xx) * 3 + 3] for yy in (y0, y1 - 1) for xx in range(x0, x1 + 1)] + [raw[(yy * W + xx) * 3:(yy * W + xx) * 3 + 3] for xx in (x0, x1) for yy in range(y0, y1)]
            back = sorted(edge, key=lum)[len(edge) // 2]; ink = bytes.fromhex(colour[-6:]); r = ratio([i * a + b * (1 - a) for i, b in zip(ink, back)], back)
            kind = "icon" if icon else "text"
            if r < worst.get(kind, (99,))[0]: worst[kind] = (round(r, 2), text if not icon else "symbol", mon, name)
            if r < (3 if icon else 4.5): bad.append(f"{r:.2f} {'symbol' if icon else text} {round(a, 2)} {colour} on {tuple(back)}")
    qs("call", "toggle"); time.sleep(.3)
qs("stop"); qs("nowall")
print(f"{pathlib.Path(wall).stem}{' light' if light else ''}: {total} texts, weakest {worst}")
from collections import Counter
for l, c in Counter(bad).most_common(14): print("  FAIL", l, f"x{c}")
sys.exit(bool(bad))
