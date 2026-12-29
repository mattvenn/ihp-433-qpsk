#!/bin/bash
# R+C magic extraction of one of the ring / DAC cells (Claude, 2026-12-29), for IR drop. From the repo root:
#   tools/osic-mac layout/gen/rd_pexrc.sh <top>     # top: ring_vco | coarse_dac | ring_dac -> layout/pex/<top>_rc.spice
# layout/pex.sh (C and RC runs, extresist tolerance 10) on the joint-labelled copy build/ring_dac/<top>_pex.gds,
# then rd_rcfix.py (layout/rcfix.py's rescaling, with the substrate named "vss" as these cells name it;
# rcfix.py looks for "VSS" and so leaves the double-counted C in place), pexfix (ports in the top cell's own .subckt order) and
# rd_pexbody.py (resistor-body caps onto the resistor ends).
set -eu
TOP=$1; REPO=$(pwd); W=$REPO/build/pex_$TOP; mkdir -p build/ring_dac/rc
grep -i "^\.subckt $TOP " layout/ref/$TOP.spice > build/ring_dac/rc/${TOP}_ports.spice
layout/pex.sh build/ring_dac/${TOP}_pex.gds $TOP build/ring_dac/rc/${TOP}_ports.spice build/ring_dac/rc/${TOP}_rc0.spice
grep -i "short" $W/c/magic.log $W/rc/magic.log && echo "WARNING: shorted nets" || echo "magic logs: no 'shorted' warnings"
python3 layout/gen/rd_rcfix.py $W/rc/${TOP}_raw.spice $W/c/${TOP}_raw.spice $W/rc/${TOP}_rcfix.spice
python3 layout/pexfix.py $W/rc/${TOP}_rcfix.spice build/ring_dac/rc/${TOP}_ports.spice layout/pex/${TOP}_rc.spice \
  "magic $(magic -dnull -noconsole --version 2>/dev/null | head -1) (ihp-sg13g2 tech) R+C extraction of $TOP.gds (extresist tolerance 10); extresist's double-counted C to vss rescaled per net to the C-only run; ports in layout/ref/$TOP.spice order, substrate = vss"
python3 layout/gen/rd_pexbody.py layout/pex/${TOP}_rc.spice build/ring_dac/${TOP}_bodies.json
