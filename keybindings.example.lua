-- A small config to try the overlay with; the demo and the tests use it too.
local mod = "SUPER"

-- ── Windows ─────────────────────────────────────────────────────────────────
hl.bind(mod .. " + Q", hl.dsp.window.close())
hl.bind(mod .. " + SHIFT + Q", hl.dsp.exec_cmd("hyprctl activewindow -j | jq .pid | xargs kill -9"))
hl.bind(mod .. " + F", hl.dsp.window.fullscreen({ mode = 0 }))
hl.bind(mod .. " + M", hl.dsp.window.fullscreen({ mode = 1 }))
hl.bind(mod .. " + W", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mod .. " + J", hl.dsp.layout("togglesplit"))
hl.bind(mod .. " + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind(mod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- ── Focus ───────────────────────────────────────────────────────────────────
for key, way in pairs({ Left = "l", Right = "r", Up = "u", Down = "d" }) do
    hl.bind(mod .. " + " .. key, hl.dsp.focus({ direction = way }))
    hl.bind(mod .. " + SHIFT + " .. key, hl.dsp.window.move({ direction = way }))
end
hl.bind(mod .. " + CTRL + Right", hl.dsp.window.resize({ x = 30, y = 0, relative = true }))
hl.bind(mod .. " + CTRL + Left", hl.dsp.window.resize({ x = -30, y = 0, relative = true }))

-- ── Workspaces ──────────────────────────────────────────────────────────────
for i = 1, 9 do
    hl.bind(mod .. " + " .. i, hl.dsp.focus({ workspace = tostring(i) }))
    hl.bind(mod .. " + SHIFT + " .. i, hl.dsp.window.move({ workspace = tostring(i) }))
end
hl.bind(mod .. " + S", hl.dsp.workspace.toggle_special())
hl.bind(mod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mod .. " + mouse_up", hl.dsp.focus({ workspace = "e-1" }))

-- ── Apps ────────────────────────────────────────────────────────────────────
hl.bind(mod .. " + Return", hl.dsp.exec_cmd("kitty"), { description = "Terminal" })
hl.bind(mod .. " + B", hl.dsp.exec_cmd("firefox"), { description = "Browser" })
hl.bind(mod .. " + E", hl.dsp.exec_cmd("nautilus"), { description = "Files" })
hl.bind(mod .. " + D", hl.dsp.exec_cmd("fuzzel"))
hl.bind(mod .. " + V", hl.dsp.exec_cmd("cliphist list | fuzzel --dmenu | cliphist decode | wl-copy"), { description = "Clipboard history" })
hl.bind(mod .. " + P", hl.dsp.exec_cmd("hyprpicker -a"))
hl.bind(mod .. " + C", hl.dsp.exec_cmd("gnome-calculator"), { description = "Calculator" })
hl.bind(mod .. " + K", hl.dsp.global("keybind-overlay:toggle"), { dont_inhibit = true, description = "Keyboard shortcuts" })

-- ── Screenshots ─────────────────────────────────────────────────────────────
hl.bind("Print", hl.dsp.exec_cmd("grim"), { description = "Screenshot" })
hl.bind(mod .. " + Print", hl.dsp.exec_cmd('grim -g "$(slurp)"'))  -- drag a region

-- ── Sound and session ───────────────────────────────────────────────────────
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { locked = true })
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), { locked = true, repeating = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind(mod .. " + L", hl.dsp.exec_cmd("hyprlock"))
hl.bind(mod .. " + CTRL + ALT + Delete", hl.dsp.exec_cmd("systemctl poweroff"))

-- ── Resize mode ─────────────────────────────────────────────────────────────
hl.bind(mod .. " + R", hl.dsp.submap("resize"))
hl.define_submap("resize", function()
    hl.bind("Right", hl.dsp.window.resize({ x = 30, y = 0, relative = true }))
    hl.bind("Left", hl.dsp.window.resize({ x = -30, y = 0, relative = true }))
    hl.bind("Up", hl.dsp.window.resize({ x = 0, y = -30, relative = true }))
    hl.bind("Down", hl.dsp.window.resize({ x = 0, y = 30, relative = true }))
    hl.bind("Escape", hl.dsp.submap("reset"))
end)
