#!/usr/bin/env bash
# The key tests on three nested desktops at once, about 30 s. all.sh [names of keys.py parts]
P="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"; cd "$P"; parts=("${@:-all edge storm}"); read -ra parts <<<"${parts[*]}"; i=0; rc=0; pids=()
make -s test-tools; [ -f run/binds.lua ] || python3 tests/nested/mirror.py keybindings.example.lua
for p in "${parts[@]}"; do i=$((i + 1)); ( export KO_DESK=$i; sleep "$(((i - 1) * 2))"; tests/nested/up.sh >/dev/null && timeout 90 python3 tests/nested/keys.py "$p" > "run/desk$i/$p.txt" 2>&1; r=$?; tests/nested/qs.sh stop; tests/nested/up.sh down; exit $r ) & pids+=($!); done
for x in "${pids[@]}"; do wait "$x" || rc=1; done
i=0; for p in "${parts[@]}"; do i=$((i + 1)); echo "== $p"; cat "run/desk$i/$p.txt"; done; exit $rc
