#!/usr/bin/env python3
"""run/binds.lua: every shortcut of a config, for the nested desktop. There they run nothing but send an event "RAN,<number>"."""
import json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
q = json.dumps


def mirror(config):
    rows = [json.loads(l) for l in subprocess.run(["lua", ROOT / "reader/record.lua", config], capture_output=True, text=True).stdout.splitlines()][:-1]
    rows = [r for r in rows if not r["off"] and "keybind-overlay" not in str(r["does"])]
    def line(i, r):
        mouse = ", mouse = true" if "mouse:" in r["keys"] else ""
        glass = ", dont_inhibit = true" if "Tab" in r["keys"] else ""       # these ignore the pause, so they ask whether the overlay is open
        does = f'hl.dispatch(hl.dsp.event("RAN,{i}"))'
        if glass: does = f'if #hl.get_layers({{ namespace = "keybind-overlay" }}) > 0 then hl.dispatch(hl.dsp.event("keybind-overlay:pressed,{r["keys"]}")) else {does} end'
        action = "hl.dsp.window.drag()" if mouse else f"function() {does} end"
        return f'hl.bind({q(r["keys"])}, {action}, {{ description = {q(r["description"])}{mouse}{glass}{", release = true" if r["release"] else ""} }})'
    modes = dict.fromkeys(r["submap"] for r in rows)
    out = []
    for m in modes:
        body = [line(i, r) for i, r in enumerate(rows) if r["submap"] == m]
        out += [f"hl.define_submap({q(m)}, function()", *body, "end)"] if m else body
    (ROOT / "run").mkdir(exist_ok=True); (ROOT / "run/binds.lua").write_text("\n".join(out) + "\n")
    return rows


if __name__ == "__main__": print(len(mirror(pathlib.Path(sys.argv[1]).expanduser())), "shortcuts")
