#!/bin/bash
# C-only magic extraction (coupling + to substrate, cthresh 0) of one of the ring / DAC cells, then
# layout/pexfix.py (ports in layout/ref/<top>.spice order, substrate = vss). Claude, 2026-12-29. From the repo root:
#   tools/osic-mac layout/gen/rd_pex.sh <top>        # top: ring_vco | coarse_dac | ring_dac -> layout/pex/<top>.spice
set -eu
TOP=$1; REPO=$(pwd); GDS=$REPO/layout/$TOP.gds
# the generator's copy with the resistor joints labelled (otherwise identical), if there is one
[ -f $REPO/build/ring_dac/${TOP}_pex.gds ] && GDS=$REPO/build/ring_dac/${TOP}_pex.gds
W=$REPO/build/ring_dac/pex_$TOP; rm -rf "$W"; mkdir -p "$W"; cd "$W"
cat > pex.tcl <<EOT
gds read $GDS
load $TOP
flatten ${TOP}_flat
load ${TOP}_flat
cellname delete $TOP
cellname rename ${TOP}_flat $TOP
select top cell
extract do local
extract all
ext2spice lvs
ext2spice cthresh 0
ext2spice -o ${TOP}_raw.spice
quit -noprompt
EOT
magic -dnull -noconsole -rcfile $PDK_ROOT/$PDK/libs.tech/magic/ihp-sg13g2.magicrc pex.tcl > magic.log 2>&1
[ -s ${TOP}_raw.spice ] || { echo "magic: no netlist, see $W/magic.log"; exit 1; }
cd "$REPO"
grep -i "short" $W/magic.log && echo "WARNING: shorted nets, see $W/magic.log" || echo "magic log: no 'shorted' warnings"
grep -i "^\.subckt $TOP " layout/ref/$TOP.spice > $W/ports.spice   # the top cell's own port line
python3 layout/pexfix.py $W/${TOP}_raw.spice $W/ports.spice layout/pex/$TOP.spice \
  "magic $(magic -dnull -noconsole --version 2>/dev/null | head -1) (ihp-sg13g2 tech) C-only extraction of $TOP.gds; ports in layout/ref/$TOP.spice order, substrate = vss"
python3 layout/gen/rd_pexbody.py layout/pex/$TOP.spice build/ring_dac/${TOP}_bodies.json
