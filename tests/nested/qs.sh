#!/usr/bin/env bash
# The overlay inside the nested desktop: qs.sh start | stop | call state
set -eu
P="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"; R="$P/run/desk${KO_DESK:-1}"; T="$P/run/set"; [ -d "$T" ] || T="$P/tests/nested/set"
export HYPRLAND_CONFIG="$P/keybindings.example.lua"          # unless the settings name another
S=$(hyprctl instances -j | jq -c --argjson p "$(cat "$R/pid")" '.[]|select(.pid==$p)'); export HYPRLAND_INSTANCE_SIGNATURE=$(jq -r .instance <<<"$S") WAYLAND_DISPLAY=$(jq -r .wl_socket <<<"$S") KEYBIND_OVERLAY_TEST=1 KEYBIND_OVERLAY_PALETTE="${KEYBIND_OVERLAY_PALETTE:-$T/palette.json}" KEYBIND_OVERLAY_SETTINGS="${KEYBIND_OVERLAY_SETTINGS:-$T/config.toml}"
case $1 in
start) "$0" stop; quickshell --no-color -p "$P/shell" > "$R/qs.log" 2>&1 & echo $! > "$R/qs.pid"; disown ;;
stop) [ -f "$R/qs.pid" ] && tr '\0' ' ' 2>/dev/null < "/proc/$(cat "$R/qs.pid" 2>/dev/null)/cmdline" | grep -q "$P/shell" && { p=$(cat "$R/qs.pid"); kill "$p"; for _ in 1 2 3 4 5 6 7 8; do [ -d "/proc/$p" ] || break; sleep .05; done; [ ! -d "/proc/$p" ] || kill -9 "$p"; }; rm -f "$R/qs.pid" ;;
call) shift; quickshell ipc --pid "$(cat "$R/qs.pid")" call keybind-overlay "$@" ;;
shot) grim -o "$2" "$3" ;;
raw) grim -t ppm -o "$2" - ;;
wall) "$0" nowall; WALL="$2" quickshell --no-color -p "$P/tests/nested/wall" > "$R/wall.log" 2>&1 & echo $! > "$R/wall.pid"; disown ;;
nowall) [ -f "$R/wall.pid" ] && tr "\\0" " " < "/proc/$(cat "$R/wall.pid")/cmdline" 2>/dev/null | grep -q nested/wall && kill "$(cat "$R/wall.pid")"; rm -f "$R/wall.pid" ;;
esac
