#!/usr/bin/env python3
"""Speed, frames, memory and idle load on the nested desktop."""
import statistics, subprocess, sys, time
from nested import *
Q = str(ROOT / "tests/nested/qs.sh"); n = Nested()
def qs(*a): return subprocess.run([Q, *map(str, a)], capture_output=True, text=True, timeout=8).stdout.strip()
def state(): return json.loads(qs("call", "state"))
def cpu(p): f = open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split(); return int(f[11]) + int(f[12])
def mem(p): return {l.split(":")[0]: int(l.split()[1]) // 1024 for l in open(f"/proc/{p}/smaps_rollup") if l.startswith(("Rss", "Pss:"))}
qs("start"); time.sleep(1.6); pid = int((RUN / "qs.pid").read_text())
for mon in ("T2", "T1"):
    n.dispatch(f'hl.dsp.focus({{ monitor = "{mon}" }})'); shown = []
    for i in range(16):
        n.down("lsuper"); n.tap("k"); n.up("lsuper"); time.sleep(.32); shown.append(state()["shown"]); n.tap("esc"); time.sleep(.2)
    print(mon, "key to first frame, ms: first", shown[0], "median", statistics.median(shown[1:]), "worst", max(shown[1:]))
time.sleep(.5); a = cpu(pid); time.sleep(5); print("closed: cpu ticks in 5 s:", cpu(pid) - a, " memory MB:", mem(pid))
