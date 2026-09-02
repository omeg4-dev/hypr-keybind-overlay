-- An example keybindings.lua, in the shape keybind-overlay.py reads.
--
-- Section comments beginning with a box-drawing rule become the category a
-- binding is filed under in the overlay, so keep them.

local mainMod = "SUPER"

-- ── Windows ─────────────────────────────────────────────────────────────────
hl.bind(mainMod .. " + Q",            hl.dsp.window.close())
hl.bind(mainMod .. " + W",            hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + F",            hl.dsp.window.fullscreen({ mode = 0 }))
hl.bind(mainMod .. " + J",            hl.dsp.layout("togglesplit"))

-- ── Focus ───────────────────────────────────────────────────────────────────
hl.bind(mainMod .. " + Left",         hl.dsp.focus({ direction = "l" }))
hl.bind(mainMod .. " + Right",        hl.dsp.focus({ direction = "r" }))
hl.bind(mainMod .. " + Up",           hl.dsp.focus({ direction = "u" }))
hl.bind(mainMod .. " + Down",         hl.dsp.focus({ direction = "d" }))

-- ── Workspaces ──────────────────────────────────────────────────────────────
hl.bind(mainMod .. " + 1",            hl.dsp.workspace(1))
hl.bind(mainMod .. " + 2",            hl.dsp.workspace(2))
hl.bind(mainMod .. " + 3",            hl.dsp.workspace(3))
hl.bind(mainMod .. " + SHIFT + 1",    hl.dsp.movetoworkspace(1))
hl.bind(mainMod .. " + SHIFT + 2",    hl.dsp.movetoworkspace(2))

-- ── Launching ───────────────────────────────────────────────────────────────
hl.bind(mainMod .. " + Return",       hl.dsp.exec_cmd("kitty"))
hl.bind(mainMod .. " + E",            hl.dsp.exec_cmd("dolphin"))
hl.bind(mainMod .. " + B",            hl.dsp.exec_cmd("brave-origin"))
hl.bind(mainMod .. " + C",            hl.dsp.exec_cmd("qalculate-gtk"))
hl.bind(mainMod .. " + K",            hl.dsp.exec_cmd("~/.local/bin/keybind-overlay"))

-- ── Media ───────────────────────────────────────────────────────────────────
hl.bind("XF86AudioPlay",              hl.dsp.exec_cmd("playerctl play-pause"))
hl.bind("XF86AudioNext",              hl.dsp.exec_cmd("playerctl next"))
hl.bind("XF86AudioPrev",              hl.dsp.exec_cmd("playerctl previous"))

-- ── Session ─────────────────────────────────────────────────────────────────
hl.bind(mainMod .. " + CONTROL + Q",  hl.dsp.exec_cmd("kill -9 $(hyprctl activewindow -j | jq -r .pid)"))
hl.bind(mainMod .. " + SHIFT + P",    hl.dsp.exec_cmd("systemctl poweroff"))
