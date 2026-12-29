#!/usr/bin/env python3
"""Frame times while the filter changes, at 180 and 240 Hz."""
import statistics, subprocess, time
from nested import *
Q = str(ROOT / "tests/nested/qs.sh"); n = Nested()
def qs(*a): return subprocess.run([Q, *map(str, a)], capture_output=True, text=True, timeout=8).stdout.strip()
for mon, hz in (("T1", 180), ("T2", 240)):
    n.dispatch(f'hl.dsp.focus({{ monitor = "{mon}" }})'); qs("start"); time.sleep(1.4); n.down("lsuper"); n.tap("k"); n.up("lsuper"); time.sleep(.5); qs("call", "gaps"); time.sleep(.5); still = json.loads(qs("call", "gaps")); out = []
    for i in range(12):
        n.down("lsuper"); time.sleep(.12); n.up("lsuper"); time.sleep(.12)
    g = json.loads(qs("call", "gaps")); print(mon, f"{1000 / hz:.1f} ms per frame; at rest median {statistics.median(still)}, 24 filter changes: frames {len(g)}, median {statistics.median(g)}, longest {sorted(g)[-8:]}"); n.tap("esc"); time.sleep(.3)
qs("stop")
