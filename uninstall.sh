#!/usr/bin/env bash
# Stops keybind-overlay and removes what install.sh made. Your config.toml stays; the lines in your Hyprland config are yours to remove first.
set -eu
C="${XDG_CONFIG_HOME:-$HOME/.config}"
systemctl --user stop keybind-overlay.service || true
rm -f "$C/systemd/user/keybind-overlay.service"; systemctl --user daemon-reload
[ ! -L "$C/hypr/keybind-overlay.lua" ] || rm "$C/hypr/keybind-overlay.lua"
echo "removed"
