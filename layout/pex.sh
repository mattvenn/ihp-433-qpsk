#!/bin/bash
# magic (IHP sg13g2 tech) parasitic extraction of a layout into a drop-in netlist for simulation.
# Run from the repo root, inside the tools image:
#   tools/osic-mac layout/pex.sh [gds=layout/ring5.gds] [top=ring5] [ref=layout/ref/<top>.spice] [out=layout/pex/<top>.spice]
# Two magic runs in build/pex_<top>/: c (C only: cthresh 0, coupling + to substrate) and rc (+ extresist).
# Then layout/rcfix.py (undo extresist's double-counted C to VSS, per net, against the c run) and layout/pexfix.py
# (ports in the reference's .subckt order, substrate node renamed to VSS) write <out>.
set -eu
GDS=$(realpath ${1:-layout/ring5.gds}); TOP=${2:-ring5}; REF=$(realpath ${3:-layout/ref/$TOP.spice})
OUTF=${4:-layout/pex/$TOP.spice}; mkdir -p "$(dirname $OUTF)"; OUTF=$(realpath "$OUTF")
REPO=$(pwd); RCF=$PDK_ROOT/$PDK/libs.tech/magic/ihp-sg13g2.magicrc
for MODE in c rc; do
  W=$REPO/build/pex_$TOP/$MODE; rm -rf "$W"; mkdir -p "$W"; cd "$W"
  if [ $MODE = rc ]; then R1="extresist tolerance 10
extresist"; R2="ext2spice extresist on"; else R1=""; R2=""; fi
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
ext2sim labels on
ext2sim
$R1
ext2spice lvs
ext2spice cthresh 0
$R2
ext2spice -o ${TOP}_raw.spice
quit -noprompt
EOT
  magic -dnull -noconsole -rcfile $RCF pex.tcl > magic.log 2>&1
  [ -s ${TOP}_raw.spice ] || { echo "magic $MODE: no netlist, see $W/magic.log"; exit 1; }
  cd "$REPO"
done
W=build/pex_$TOP
python3 layout/rcfix.py $W/rc/${TOP}_raw.spice $W/c/${TOP}_raw.spice $W/rc/${TOP}_rcfix.spice
python3 layout/pexfix.py $W/c/${TOP}_raw.spice "$REF" $W/c/${TOP}_c.spice \
  "magic C-only extraction of $(basename $GDS); ports in $(basename $REF) order, substrate = VSS"
MV=$(magic -dnull -noconsole --version 2>/dev/null | head -1)
python3 layout/pexfix.py $W/rc/${TOP}_rcfix.spice "$REF" "$OUTF" \
  "magic $MV (ihp-sg13g2 tech) R+C extraction of $(basename $GDS); coupling double count of extresist fixed (C to VSS per net scaled to the C-only extraction); ports in $(basename $REF) order, substrate = VSS"
