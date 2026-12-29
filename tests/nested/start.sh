#!/usr/bin/env bash
# Starts the nested test Hyprland. up.sh runs this through the live hyprctl, so it opens silently on an unused workspace.
set -u
P="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"; R="$P/run/desk${1:-1}"; mkdir -p "$R"
export HYPRLAND_NO_SD_VARS=1 HYPRLAND_NO_SD_NOTIFY=1 HYPRLAND_NO_SD_TARGET=1 KO_ROOT="$P" KO_DESK="${1:-1}" KEYBIND_OVERLAY_RESTART="$P/tests/nested/qs.sh start"
echo $$ > "$R/pid"
exec Hyprland --config "$P/tests/nested/hyprland.lua" > "$R/hyprland.log" 2>&1
