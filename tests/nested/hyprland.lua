-- Config of the NESTED test Hyprland. Never loaded by the real session.
local ROOT = os.getenv("KO_ROOT")
hl.monitor({ output = "WAYLAND-1", mode = "640x360@60", position = "6000x0", scale = 1 })
hl.monitor({ output = "T1", mode = "2560x1440@180", position = "1920x0", scale = 1.25 })
hl.monitor({ output = "T2", mode = "1920x1080@240", position = "0x0", scale = 1 })
hl.config({
    input = { kb_layout = "de" },
    general = { gaps_in = 5, gaps_out = 10, border_size = 1 },
    decoration = { rounding = 10, blur = { enabled = true, size = 6, passes = 3 } },
    animations = { enabled = false },
    misc = { disable_hyprland_logo = true, disable_splash_rendering = true, force_default_wallpaper = 0,
             background_color = "0xff204060", disable_autoreload = true },
    ecosystem = { no_update_news = true, no_donation_nag = true },
})
hl.layer_rule({ no_anim = true, match = { namespace = "^(keybind-overlay)$" } })
package.path = ROOT .. "/hypr/?.lua;" .. package.path
hl.bind("SUPER + K", require("keybind-overlay"), { dont_inhibit = true, description = "Keyboard shortcuts" })
local ok, extra = pcall(dofile, ROOT .. "/run/binds.lua")
if not ok then print("no run/binds.lua: " .. tostring(extra)) end
