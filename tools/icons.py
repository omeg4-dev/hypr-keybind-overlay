#!/usr/bin/env python3
"""Cuts the icons the overlay uses out of the Tabler icon font: tools/icons.py tabler.ttf tabler.json   (needs fonttools)"""
import json, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reader"))
import names
font, table = sys.argv[1:3]
known = {k: int(v["codepoint"][2:], 16) for k, v in json.loads(pathlib.Path(table).read_text()).items()}
words = set(re.findall(r'"([a-z0-9]+(?:-[a-z0-9]+)*)"', (ROOT / "reader/names.py").read_text() + (ROOT / "reader/read.py").read_text())) | set(names.SIGNS.values())
words |= set(re.findall(r'icon: "([a-z0-9-]+)"', "".join(p.read_text() for p in (ROOT / "shell").glob("*.qml"))))
words |= {f"arrow-big-{d}" for d in ("left", "right", "up", "down")} | {f"arrow-{d}" for d in ("left", "right", "up", "down")}
icons = {w: chr(known[w]) for w in sorted(words) if w in known and w not in ("left", "right", "up", "down")}
need = {i for *_, i in names.COMMANDS} | {i for _, i in names.WORDS} | set(names.SIGNS.values())
assert not need - set(icons), f"not in this font: {need - set(icons)}"
subprocess.run(["pyftsubset", font, "--text=" + "".join(icons.values()), f"--output-file={ROOT}/shell/icons.ttf", "--no-layout-closure", "--name-IDs=1,2,13"], check=True)
from fontTools.ttLib import TTFont
f = TTFont(ROOT / "shell/icons.ttf")
for r in f["name"].names:
    if r.nameID == 1: r.string = "Keybind Overlay Icons"
f.save(ROOT / "shell/icons.ttf")
(ROOT / "shell/icons.json").write_text(json.dumps(icons, ensure_ascii=True, indent=0) + "\n")
print(len(icons), "icons,", (ROOT / "shell/icons.ttf").stat().st_size, "bytes")
