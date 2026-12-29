-- What the shortcut for keybind-overlay does. In your config:
--   hl.bind("SUPER + K", require("keybind-overlay"), { dont_inhibit = true, description = "Keyboard shortcuts" })
-- It shows or hides the overlay. Shortcuts are paused while that is open, so should it ever freeze, the next press restarts it.
local RESTART = os.getenv("KEYBIND_OVERLAY_RESTART") or "systemctl --user restart keybind-overlay.service"
local asked, answered, restarted = 0, 0, 0

function keybind_overlay_heard() answered = answered + 1 end    -- the overlay calls this once for every signal it gets

return function()                                               -- Hyprland runs it when K goes down and again when it goes up
    asked = asked + 1
    local mine = asked
    hl.dispatch(hl.dsp.global("keybind-overlay:toggle"))
    hl.timer(function()
        if answered >= mine then return end
        answered = asked
        if os.time() - restarted > 3 then restarted = os.time(); hl.exec_cmd(RESTART) end
    end, { timeout = 700, type = "oneshot" })
end
