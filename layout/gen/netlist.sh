#!/bin/bash
# Netlist the divider's xschem sheets (tspc23, std23, divider, ring_vco for the clock buffer) headless into
# build/divider/xschem/, the source of the divider blocks' LVS references. Run from the repo root in the tools image:
#   tools/osic-mac bash layout/gen/netlist.sh
set -eu
OUT=$(pwd)/build/divider/xschem; mkdir -p "$OUT"
cd xschem
for s in tspc23 std23 divider ring_vco; do
  xschem -n -s -q -x -o "$OUT" $s.sch > "$OUT/$s.log" 2>&1 || true
  grep -qi "is missing\|error" "$OUT/$s.log" && { echo "$s: problem, see $OUT/$s.log"; exit 1; }
  echo "$s -> $OUT/$s.spice"
done
