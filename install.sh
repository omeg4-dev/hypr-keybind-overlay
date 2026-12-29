#!/usr/bin/env bash
# Sets keybind-overlay up for you; safe to run again. It never edits your Hyprland config, it prints the lines to add. Way back: uninstall.sh
set -eu
P="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; C="${XDG_CONFIG_HOME:-$HOME/.config}"
for x in quickshell python3 hyprctl; do command -v "$x" >/dev/null || { echo "missing: $x"; exit 1; }; done
python3 -c 'import sys, ctypes; sys.exit(sys.version_info < (3, 11)) if ctypes.CDLL("libxkbcommon.so.0") else 0' || { echo "needs Python 3.11 and libxkbcommon"; exit 1; }
command -v lua >/dev/null || echo "note: without lua, shortcuts without a description only show their command"
mkdir -p "$C/keybind-overlay" "$C/systemd/user"
[ -e "$C/keybind-overlay/config.toml" ] || cp "$P/config.example.toml" "$C/keybind-overlay/config.toml"
[ -e "$C/hypr/keybind-overlay.lua" ] || ln -s "$P/hypr/keybind-overlay.lua" "$C/hypr/keybind-overlay.lua"
sed "s|@DIR@|$P|" "$P/keybind-overlay.service" > "$C/systemd/user/keybind-overlay.service"
systemctl --user daemon-reload; systemctl --user restart keybind-overlay.service; sleep 1
systemctl --user is-active --quiet keybind-overlay.service || { systemctl --user status --no-pager keybind-overlay.service; exit 1; }
rg() { grep -rqs "$1" "$C/hypr" --include='*.lua' --exclude=keybind-overlay.lua; }
rg 'require("keybind-overlay")\|require, "keybind-overlay"' && { echo "running"; exit 0; }
cat <<T
Running. Add to your Hyprland config:

  hl.bind("SUPER + K", require("keybind-overlay"), { dont_inhibit = true, description = "Keyboard shortcuts" })
  hl.layer_rule({ no_anim = true, match = { namespace = "^(keybind-overlay)\$" } })

and where your programs are started (hl.on("hyprland.start", ...)):

  hl.exec_cmd("systemctl --user restart keybind-overlay.service")
T
