#!/bin/bash
# magic C-only extraction (coupling + to substrate, cthresh 0) of a pfd / charge_pump / pfd_cp layout into a drop-in
# netlist: layout/pex.sh's "c" run alone (the R+C run is left out: C only was asked for), then layout/pexfix.py.
# Run from the repo root inside the tools image:
#   tools/osic-mac layout/gen/pfdcp_pex.sh <gds> <top> [ref=layout/ref/<top>.spice] [out=layout/pex/<top>.spice]
set -eu
GDS=$(realpath $1); TOP=$2; REF=$(realpath ${3:-layout/ref/$TOP.spice})
OUTF=${4:-layout/pex/$TOP.spice}; mkdir -p "$(dirname $OUTF)"; OUTF=$(realpath "$OUTF")
REPO=$(pwd); RCF=$PDK_ROOT/$PDK/libs.tech/magic/ihp-sg13g2.magicrc
W=$REPO/build/pex_$TOP/c; rm -rf "$W"; mkdir -p "$W"; cd "$W"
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
feedback save extract_feedback.txt
ext2spice lvs
ext2spice cthresh 0
ext2spice -o ${TOP}_raw.spice
quit -noprompt
EOT
magic -dnull -noconsole -rcfile $RCF pex.tcl > magic.log 2>&1
[ -s ${TOP}_raw.spice ] || { echo "magic: no netlist, see $W/magic.log"; exit 1; }
cd "$REPO"
echo "shorted / warnings in magic.log:"; grep -ci "short" $W/magic.log || true
MV=$(magic -dnull -noconsole --version 2>/dev/null | head -1)
# the reference may hold std-cell subckts first: hand pexfix only the top subckt's port line
grep -i "^\.subckt $TOP " "$REF" > $W/ports.spice; echo ".ends" >> $W/ports.spice
python3 layout/pexfix.py $W/${TOP}_raw.spice $W/ports.spice "$OUTF" \
  "magic $MV (ihp-sg13g2 tech) C-only extraction of $(basename $GDS) (cthresh 0); ports in $(basename $REF) order, substrate = VSS"
