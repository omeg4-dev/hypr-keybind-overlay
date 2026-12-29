#!/usr/bin/env bash
# (Re)start a nested test desktop with two virtual screens on a hidden workspace: [KO_DESK=1..] up.sh [down]
set -eu
P="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"; D="${KO_DESK:-1}"; R="$P/run/desk$D"
inst() { hyprctl instances -j | jq -r --argjson p "$(cat "$R/pid" 2>/dev/null || echo 0)" '.[]|select(.pid==$p).instance'; }
old=$(inst); if [ -n "$old" ] && [ "$old" != "$HYPRLAND_INSTANCE_SIGNATURE" ]; then kill "$(cat "$R/pid")"; for _ in $(seq 30); do [ -z "$(inst)" ] && break; sleep .1; done; fi
[ "${1:-up}" = down ] && { rm -f "$R/pid"; exit 0; }
hyprctl dispatch "hl.dsp.exec_cmd(\"[workspace ${KO_WS:-8} silent] $P/tests/nested/start.sh $D\")" >/dev/null
s=; for _ in $(seq 60); do sleep .1; s=$(inst); [ -n "$s" ] && hyprctl -i "$s" -j monitors >/dev/null 2>&1 && break; done
sleep .4
hyprctl -i "$s" output create headless T1 >/dev/null; hyprctl -i "$s" output create headless T2 >/dev/null
hyprctl -i "$s" eval 'hl.monitor({ output = "WAYLAND-1", disabled = true })' >/dev/null; sleep .4
hyprctl -i "$s" -j monitors | jq -c '[.[]|[.name,.width,.scale]]'; echo "errors: [$(hyprctl -i "$s" configerrors | tr -d '\n ')]"
